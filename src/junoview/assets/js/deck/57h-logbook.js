/* 57h-logbook.js: a logbook, the word processor beside the slides.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Logbooks ----
     One running text. A logbook's words are `pres.flow`: one text, kept
     as a text box keeps its words (paragraphs, their levels and markers,
     and a paragraph's own style, alignment and page break; see the
     paragraph, 20-notes-and-tables.js). Each page is a slide (A4 by
     default) with one box marked `flow`, sitting in the margins (pres.lbm,
     mm), which shows its share of the running text. Everything else on a
     page (a picture, a figure, a chart, a table) is an object on that
     slide like any other, fixed on its page.

     How the text is laid over the pages. The whole text is laid out once,
     as one column the width of the margins, with floats in it where it
     must not go: a band at every page's foot (the bottom margin, the gap,
     the next page's top margin) and a rectangle round every picture that
     wraps. The browser's line layout pushes any line that would cross a
     band below it, so a paragraph breaks across pages line by line and
     wraps round a picture as it would round any float. Each page's box
     shows the column moved up by that many pages and clipped to its
     margins. No paragraph is ever split in the model, nothing is measured
     to decide where a page ends, and the caret, selection, arrow keys and
     Backspace cross from page to page because it is all one editable.
     There is one float per side per band, so a picture on the left and
     one on the right can share a page.

     In the editor the logbook is always in Scroll view (54b), spaced like
     paper. The page you are on is the live slide and its flow box is not
     clipped: it lies over every other page's picture, lined up with them
     (the bands are the real distance from one page's margin to the next
     one's), so you type into the whole document at once. The other pages'
     pictures draw everything but the running text. The page the caret is
     on becomes the page you are on after a pause, so an inserted picture
     lands where you are writing.

     Printed, exported or presented, each page draws its own share: the
     column laid out with the page's own height between bands, moved up
     and clipped to the margins.

     Wrapping uses Word's names: Square (text down both sides where both
     have room to read, else the side with more room or the side you
     choose; see 57t), Top and bottom (above and below only), Behind text
     and In front of text. A picture, figure, chart, table, shape or code
     box wraps Square unless told otherwise; a text box floats in front.
     a.wrap is 'square' | 'tb' | 'behind' | 'front'; a.wside is 'l' | 'r'
     (the side the text goes) or 'big' (the wider side only); absent means
     both sides, as in Word.

     Pages come and go by themselves: as the text runs past the last page
     a new one is made, and an empty page at the end that holds nothing
     else is removed. A page break (Ctrl+Enter, or the ribbon) starts its
     paragraph on a new page, and a heading never ends a page alone. Both
     are bands added after the text is laid out (lbSettle). */
  var LB_M=25.4;                 /* Word's Normal margins, mm */
  var LB_SIZE=1.31;              /* 11 pt on an A4 page (11 / 842 pt) */
  var LB_LH=1.3,LB_PAFT=0.55;
  var LB_GAP_MM=3.2;             /* the distance a picture keeps from text */
  var LB_EXTRA=2;                /* pages laid out past the last one */
  var LB_MARGINS=[['Normal',{t:25.4,r:25.4,b:25.4,l:25.4}],
    ['Narrow',{t:12.7,r:12.7,b:12.7,l:12.7}],
    ['Moderate',{t:25.4,r:19.05,b:25.4,l:19.05}],
    ['Wide',{t:25.4,r:50.8,b:25.4,l:50.8}]];
  /* a box's look the whole running text shares: changed on one page's
     box, every page's follows (lbSync) */
  var LB_STYLE=['size','font','color','lh','pspace','paft','align','ind',
    'b','i','u','strike'];
  var lbPitch=0;                 /* the column's page step in the editor */
  var lbPic=0;                   /* drawing a scroll-view picture (54b) */
  /* [{p, f}] bands lbSettle added, by section: the live one's here, the
     others' in the layout kept for each (lbLayoutOf) */
  var lbForcedBy={};
  var lbFnBy={};                  /* the live section's notes, by section */
  var lbSettleT=null,lbGoT=null,lbBusy=false;
  var lbKeepTx=null;             /* the element typed in, kept over a redraw */
  /* the margins of section `key`: its own (57h7), else the logbook's;
     with no key, those of the section of the page on screen */
  function lbMarg(key){
    if(key==null) key=lbKey(((pres&&pres.slides)||[])[cur]);
    var own=typeof lbSpOf==='function'?lbSpOf(key).m:null;
    return own||lbMargLb();
  }
  function lbMargLb(){
    var m=pres&&pres.lbm;
    if(m&&isFinite(m.t)&&isFinite(m.r)&&isFinite(m.b)&&isFinite(m.l))
      return m;
    return LB_MARGINS[0][1];
  }
  /* the margins as a page's percentages */
  function lbGeom(pg,m){
    var w=pg.mm[0],h=pg.mm[1];
    return {x:m.l/w*100,y:m.t/h*100,w:Math.max(5,(w-m.l-m.r)/w*100),
      h:Math.max(5,(h-m.t-m.b)/h*100)};
  }
  function lbBodyIdx(s){
    var an=(s&&s.annots)||[];
    for(var i=0;i<an.length;i++) if(an[i]&&an[i].flow) return i;
    return -1;
  }
  function lbBodyOf(s){var i=lbBodyIdx(s);return i<0?null:s.annots[i];}
  function lbFlowObj(){
    if(!pres.flow||typeof pres.flow!=='object') pres.flow={k:'text',text:''};
    pres.flow.k='text';
    return pres.flow;
  }
  /* ---- Sections ----
     A logbook's section is the strip's section (s.sec, sectionRuns): a
     run of pages under a heading in the thumbnails, with a tab at the
     foot, folded and moved as a presentation's are. Each section has its
     own running text (the first run, with no sec, is pres.flow; every
     other is pres.flows[id]) and starts on a page of its own, like Word's
     "Section break (next page)". A section is laid out alone: only the one
     you are in is the editable column, every other section's pages are
     pictures drawn from their own text when they come near, and an export
     lays each out on its own (lbLayoutOf, below). */
  function lbKey(s){return (s&&s.sec)||'';}
  function lbFlowOf(key){
    if(!key) return lbFlowObj();
    if(!pres.flows||typeof pres.flows!=='object') pres.flows={};
    var f=pres.flows[key];
    if(!f||typeof f!=='object') f=pres.flows[key]={k:'text',text:''};
    f.k='text';
    return f;
  }
  /* the same, only to read: a column leaving the page asks for its words
     after an undo has taken its section away, and an empty section made by
     asking would be an edit, which ends the redo */
  function lbFlowSeen(key){
    return key&&!(pres.flows&&pres.flows[key])?{k:'text',text:''}
      :lbFlowOf(key);
  }
  /* is this box a section's running text? */
  function lbFlowIs(a){
    return a===pres.flow||Object.keys(pres.flows||{}).some(function(k){
      return pres.flows[k]===a;});
  }
  /* where a section's pages are: {at, n} */
  function lbRunOf(key){
    var sl=pres.slides||[],at=-1,n=0;
    for(var i=0;i<sl.length;i++)
      if(lbKey(sl[i])===key){if(at<0) at=i;n++;}
    return {at:Math.max(0,at),n:n};
  }
  function lbLiveKey(){return lbKey((pres.slides||[])[cur]);}
  /* the sections in order: [{id, at, n, name}] */
  function lbSecList(){
    return sectionRuns().map(function(r){
      return {id:r.id,at:r.at,n:r.n,name:r.id?secName(r.id):''};});
  }
  /* One section is no section; several are all named. A logbook in one
     piece keeps its words in pres.flow and its pages untagged. Once it has
     two sections, the first is named like the rest (after its first
     heading), so each heads its pages in the thumbnails alike. Joined back
     into one, it is one piece again. */
  function lbSecShape(){
    var sl=pres.slides,ids={},bare=0;
    sl.forEach(function(s){if(s.sec) ids[s.sec]=1; else bare++;});
    var n=Object.keys(ids).length;
    if(n===1&&!bare){
      var id=Object.keys(ids)[0],f=lbFlowOf(id);
      pres.flow={k:'text',text:f.text||''};
      if(f.html) pres.flow.html=f.html;
      sl.forEach(function(s){delete s.sec;});
      delete pres.flows[id];
      lbPnMove(id,'');
      if(typeof lbSpMove==='function') lbSpMove(id,'');
      if(pres.sections) delete pres.sections[id];
      if(pres.sections&&!Object.keys(pres.sections).length) delete pres.sections;
      if(pres.flows&&!Object.keys(pres.flows).length) delete pres.flows;
      return true;
    }
    if(n>=1&&bare){
      var fl=lbFlowObj(),ps=parasFrom(fl,fl.text,fl.html||''),nm='';
      for(var i=0;i<ps.length&&!nm;i++)
        if(LB_HEADS[ps[i].st]) nm=paraPlain(ps[i].h).replace(/\u200b/g,'').trim();
      var nid=secId();
      secMap()[nid]={name:lbSecFreeName(nm||'Start')};
      lbFlowOf(nid);
      pres.flows[nid]={k:'text',text:fl.text||''};
      if(fl.html) pres.flows[nid].html=fl.html;
      pres.flow={k:'text',text:''};
      lbPnMove('',nid);   /* its page numbers go with it */
      if(typeof lbSpMove==='function') lbSpMove('',nid);   /* and its page */
      sl.forEach(function(s){if(!s.sec) s.sec=nid;});
      var tx=lbTx();
      if(tx&&!tx._lbKey&&lbTxMine(tx)){tx._lbKey=nid;}
      if(lbForcedBy['']){lbForcedBy[nid]=lbForcedBy[''];delete lbForcedBy[''];}
      return true;
    }
    return false;
  }
  function lbBodyNew(key){
    /* (a page of section `key`, on that section's paper) */
    var g=lbGeom(key!=null&&typeof lbSpPage==='function'?lbSpPage(key):pageOf(),
      lbMarg(key));
    var a={k:'text',flow:1,x:g.x,y:g.y,w:g.w,h:0,fh:g.h,size:LB_SIZE,
      bg:0,lock:'pos',text:'',lh:LB_LH,paft:LB_PAFT,name:'Running text'};
    var src=null;
    (pres.slides||[]).some(function(s){src=lbBodyOf(s);return !!src;});
    if(src) LB_STYLE.forEach(function(k){
      if(src[k]!=null) a[k]=src[k]; else delete a[k];});
    return a;
  }
  function lbPageNew(key){
    var s=emptySlide();
    s.annots=[lbBodyNew(key||'')];
    if(key) s.sec=key;
    /* on its section's own paper, if it has one */
    var own=typeof lbSpOf==='function'?lbSpOf(key||'').pg:'';
    if(own) s.page=own;
    /* a border or a colour every page wears (Background, Apply to All
       pages) is worn by the page the words run onto next */
    var all=(pres&&pres.slides)||[],f=all[0];
    ['border','bg'].forEach(function(k){
      if(!f||!f[k]) return;
      var v=JSON.stringify(f[k]);
      if(all.every(function(x){return x&&x[k]&&JSON.stringify(x[k])===v;}))
        s[k]=JSON.parse(v);
    });
    return s;
  }
  /* a page that holds nothing but its share of the text */
  function lbPageBare(s){
    if(!s) return false;
    if(s.notes&&String(s.notes).trim()) return false;
    return (s.annots||[]).every(function(a){return !a||a.flow;});
  }
  /* Every page has its box, in the margins, with the one look. One pass
     puts it right after a page made by the strip's controls, a .pptx, an
     undo, or a change of margin or page size. Returns whether it changed
     anything. */
  function lbEnsure(styleFrom){
    if(!isLogbook()) return false;
    var changed=false;
    if(!pres.slides.length){pres.slides.push(lbPageNew());changed=true;}
    var src=styleFrom||lbBodyOf(pres.slides[cur])||null;
    pres.slides.forEach(function(s){
      if(!s.annots) s.annots=[];
      var i=lbBodyIdx(s);
      if(i<0){
        var keep=cur;cur=pres.slides.indexOf(s);
        try{s.annots.unshift(lbBodyNew());}finally{cur=keep;}
        changed=true;i=0;
      }
      /* the box goes first, so every object on the page draws over it */
      if(i>0){s.annots.unshift(s.annots.splice(i,1)[0]);changed=true;}
      /* a second one (a copy pasted) is words of its own, not the text */
      for(var j=1;j<s.annots.length;j++)
        if(s.annots[j]&&s.annots[j].flow){delete s.annots[j].flow;changed=true;}
      /* a section with its own paper has every page on it (57h7), and its
         own margins round the text */
      var sp=pres.lbsp&&pres.lbsp[lbKey(s)];
      if(sp&&sp.pg&&s.page!==sp.pg){s.page=sp.pg;changed=true;}
      var a=s.annots[0],g=lbGeom(pageOf(s),lbMarg(lbKey(s)));
      ['x','y','w'].forEach(function(k){
        if(Math.abs((+a[k]||0)-g[k])>0.01){a[k]=g[k];changed=true;}});
      if(Math.abs((+a.fh||0)-g.h)>0.01){a.fh=g.h;changed=true;}
      if(a.lock!=='pos'){a.lock='pos';changed=true;}
      if(a.text||a.html){delete a.html;a.text='';changed=true;}
      ['rot','anim','motion','fit','ncol','arc','warp','hide','priv','anch']
        .forEach(function(k){if(a[k]!=null){delete a[k];changed=true;}});
      if(src&&src!==a) LB_STYLE.forEach(function(k){
        if(src[k]!==a[k]){
          if(src[k]==null) delete a[k]; else a[k]=src[k];
          changed=true;
        }
      });
    });
    lbFlowObj();
    /* a section no page is in any more (joined, deleted, undone) takes
       its words with it */
    if(pres.flows&&typeof pres.flows==='object'){
      var used={};
      pres.slides.forEach(function(s){if(s.sec) used[s.sec]=1;});
      Object.keys(pres.flows).forEach(function(id){
        if(!used[id]){delete pres.flows[id];changed=true;}});
      if(!Object.keys(pres.flows).length) delete pres.flows;
    }
    /* nor do its page numbers outlive it */
    if(pres.lbpn){
      var secs={};
      pres.slides.forEach(function(s){secs[lbKey(s)]=1;});
      Object.keys(pres.lbpn).forEach(function(id){
        if(!secs[id]){lbPnPut(pres,id);changed=true;}});
    }
    /* ...nor its own page set-up */
    if(pres.lbsp&&typeof pres.lbsp==='object'){
      var secs2={};
      pres.slides.forEach(function(s){secs2[lbKey(s)]=1;});
      Object.keys(pres.lbsp).forEach(function(id){
        if(!secs2[id]){delete pres.lbsp[id];changed=true;}});
      if(!Object.keys(pres.lbsp).length) delete pres.lbsp;
    }
    if(lbSecShape()) changed=true;
    if(!pres.slides.some(function(s){return !s.sec;})
       &&(pres.flow.text||pres.flow.html)){
      pres.flow={k:'text',text:''};changed=true;
    }
    return changed;
  }
  /* the deck changed (markDirty): a style set on one page's box reaches
     every page, and the text is laid out again soon */
  function lbAfterEdit(){
    if(!isLogbook()||lbBusy) return;
    lbBusy=true;
    try{
      lbEnsure();
      /* pictures in line and their lines kept together */
      lbObjGc();
      lbObjAdopt();
    }finally{lbBusy=false;}
    lbLitWords();
    lbSettleSoon(30);
  }
  /* ---- the layout --------------------------------------------------- */
  /* what an object does to the text round it */
  var LB_WRAPS=[['inline','In line with text'],['square','Square'],['tb','Top and bottom'],
    ['behind','Behind text'],['front','In front of text']];
  function lbWrapOf(o){
    if(!o||o.flow||o.hide||(o.priv&&!privShown())) return '';
    if(o.wrap==='square'||o.wrap==='tb'||o.wrap==='behind'||o.wrap==='front'
       ||o.wrap==='inline')
      return o.wrap;
    if(isShapeText(o)) return 'square';   /* as a shape's */
    if(o.k==='text'||o.k==='arrow'||o.k==='line') return 'front';
    return 'square';
  }
  /* ---- The room an object takes ----
     It is the room of what is drawn, which its box does not always say: a
     text box or a code box is as tall as its words, a line has two ends, a
     picture turned on its side is as wide as it was tall. A box is measured
     drawn at the paper's size, out of sight, as the column is (lbMeasure),
     so a page is laid out the same on screen and off it, and the measure is
     kept until the box changes. */
  /* a layer the size of the paper, out of sight */
  function lbHost(pg){
    var host=document.createElement('div');
    host.className='annot-layer lb-measure';
    host.style.cssText='position:absolute;left:-40000px;top:0;width:'
      +(pg.mm[0]/25.4*96).toFixed(1)+'px;height:'+(pg.mm[1]/25.4*96).toFixed(1)
      +'px;visibility:hidden;pointer-events:none;contain:layout style;';
    deckEl.appendChild(host);
    return host;
  }
  var lbDrawnOf=new WeakMap();
  /* its width and height in percent of the page, before it is turned */
  function lbDrawn(s,a){
    if(a.w>0&&a.h>0&&!autoTall(a)) return [+a.w,+a.h];
    var as=Object.assign({},a,{x:0,y:0,anch:'',rot:0,anim:null,oid:''}),
      own=JSON.stringify([pageOf(s).mm,as]),had=lbDrawnOf.get(a);
    if(had&&had.own===own&&had.gen===deckGen&&had.of===pres) return had.wh;
    /* (what its references, values and citations say is in its words) */
    var say=a.k!=='text'?'':a.bib?bibBoxText(a,false)
      :figSubst(String(a.html||a.text||''),a);
    if(!had||had.own!==own||had.say!==say){
      as.oid=a.oid;
      had={own:own,say:say,wh:lbDrawnNow(s,as)};
      if(!had.wh) return [+a.w||30,+a.fh||+a.h||(+a.size||1.8)*1.4];
      lbDrawnOf.set(a,had);
    }
    had.gen=deckGen;had.of=pres;
    return had.wh;
  }
  function lbDrawnNow(s,a){
    var pg=pageOf(s);
    return lbDrawnIn(s,a,function(host){
      var e=host.querySelector('.an-item');
      return e&&e.offsetHeight?[e.offsetWidth/pg.mm[0]*25.4/96*100,
        e.offsetHeight/pg.mm[1]*25.4/96*100]:null;
    });
  }
  /* an object drawn by itself on a page of slide `s` out of sight: what
     `read` makes of that page, or null */
  function lbDrawnIn(s,a,read){
    if(!deckEl) return null;
    var host=lbHost(pageOf(s)),was=[mode,selAnnot,selSet,paintSlide],out=null;
    mode='view';selAnnot=null;selSet=[];paintSlide=s;
    try{
      renderAnnots(host,Object.assign({},s,{annots:[a]}));
      out=read(host);
    }catch(e2){
      if(window.console&&console.error) console.error('Junoview: a box',e2);
    }finally{
      mode=was[0];selAnnot=was[1];selSet=was[2];paintSlide=was[3];
      host.remove();
    }
    return out;
  }
  /* its outline on its page, in percent: {l, r, t, b} */
  function lbOutline(s,a){
    if(a.k==='arrow'){
      var X=[+a.x1||0,+a.x2||0],Y=[+a.y1||0,+a.y2||0],mm=pageOf(s).mm;
      arrowMids(a).forEach(function(m){X.push(+m[0]||0);Y.push(+m[1]||0);});
      if(X.length<3&&!a.bend&&+a.curve){   /* how far it bows */
        var dx=(X[1]-X[0])*mm[0],dy=(Y[1]-Y[0])*mm[1],
          n=(+a.curve/2)*Math.min(mm[0],mm[1])/(Math.sqrt(dx*dx+dy*dy)||1);
        X.push((X[0]+X[1])/2-dy*n/mm[0]);Y.push((Y[0]+Y[1])/2+dx*n/mm[1]);
      }
      return {l:Math.min.apply(null,X),r:Math.max.apply(null,X),
        t:Math.min.apply(null,Y),b:Math.max.apply(null,Y)};
    }
    var d=lbDrawn(s,a),p=anchorPos(a,d[0],d[1]);
    return turnedBounds({l:p.x,r:p.x+d[0],t:p.y,b:p.y+d[1]},turnOf(a),pageOf(s));
  }
  /* the outline of the caption tied to a picture, when it sits against it
     (above or below, within 6% of the page) */
  function lbCapBox(s,o,y0,y1){
    if(!o.cap||typeof capOfFig!=='function') return null;
    var ci=capOfFig(s,o);
    var cp=ci>=0?s.annots[ci]:null;
    if(!cp||cp.hide) return null;
    var q=lbOutline(s,cp);
    return q.t>y1+6||q.b<y0-6?null:q;
  }
  /* what the words round an object keep clear of: its outline, with the
     caption tied to it */
  function lbClear(s,o){
    var q=lbOutline(s,o),cb=lbCapBox(s,o,q.t,q.b);
    return cb?{l:Math.min(q.l,cb.l),r:Math.max(q.r,cb.r),t:Math.min(q.t,cb.t),
      b:Math.max(q.b,cb.b)}:q;
  }
  /* the rectangles text keeps out of, in the column's px from its top
     left: c = {W, H, bx, by, bw, bh, pitch, n} -- the page's size, the
     margins' box, the page step, the pages there are */
  function lbExclusions(c){
    var ex=[],gap=LB_GAP_MM/c.mmW*c.W,both=[];
    var total=(c.n+LB_EXTRA)*c.pitch;
    for(var j=0;j<c.n+LB_EXTRA;j++){
      var oy=j*c.pitch;
      ex.push({t:oy+c.bh,b:oy+c.pitch,s:'F'});
      /* in columns, a page of the layout is one column of a page: its
         page, and how far across that page the column starts */
      var nc=c.cols||1,cx=(j%nc)*(c.bw+(c.cg||0));
      var s=j<c.n?pres.slides[c.at0+Math.floor(j/nc)]:null;
      if(!s) continue;
      (s.annots||[]).forEach(function(o){
        var wm=lbWrapOf(o);
        if(wm!=='square'&&wm!=='tb') return;
        var q=lbClear(s,o);
        var l=q.l/100*c.W-c.bx-cx-gap,r=q.r/100*c.W-c.bx-cx+gap;
        var t=q.t/100*c.H-c.by-gap+oy,b=q.b/100*c.H-c.by+gap+oy;
        t=Math.max(t,oy);b=Math.min(b,oy+c.bh);
        if(b<=t||r<=0||l>=c.bw) return;
        l=Math.max(0,l);r=Math.min(c.bw,r);
        var room=Math.max(2.2*c.font,c.bw*0.12);
        /* `o`: a band across the column that something on the page makes */
        if(wm==='tb'){ex.push({t:t,b:b,s:'F',o:1});return;}
        var big=(l>=c.bw-r)?'l':'r';
        var side=o.wside==='l'?'l':o.wside==='r'?'r':o.wside==='big'?big:'b';
        /* both sides (as Word does by default) where each side has room to
           read; the gaps that make the jump are 57t's, not a float */
        if(side==='b'){
          if(l>=room&&c.bw-r>=room){both.push({t:t,b:b,l:l,r:r});return;}
          side=big;
        }
        /* the text on the left: the picture and everything right of it
           is kept clear; a sliver too narrow to read goes too */
        if(side==='l'){
          if(l<room) ex.push({t:t,b:b,s:'F',o:1});
          else ex.push({t:t,b:b,s:'R',l:l});
        } else {
          if(c.bw-r<room) ex.push({t:t,b:b,s:'F',o:1});
          else ex.push({t:t,b:b,s:'L',r:r});
        }
      });
    }
    (c.forced||[]).forEach(function(f){
      /* a table's header, repeated at the top of the page */
      if(f.th!=null){
        if(f.p<c.n+LB_EXTRA) ex.push({t:f.p*c.pitch,b:f.p*c.pitch+f.th,s:'F'});
        return;
      }
      if(f.p<c.n+LB_EXTRA)
        ex.push({t:f.p*c.pitch+f.f*c.bh,b:(f.p+1)*c.pitch,s:'F'});
    });
    return {ex:ex,total:total,both:both};
  }
  /* the column in horizontal slabs where what is kept clear stays the
     same: one float down each side a slab (a picture on the left and one
     on the right of a page can share it; two full-height floats could
     not, as the right one is pushed below the left) */
  function lbSlabs(ex,total,bw){
    var ys=[0,total];
    ex.forEach(function(e){ys.push(e.t,e.b);});
    ys=ys.filter(function(v,i,a){return v>=0&&v<=total&&a.indexOf(v)===i;})
      .sort(function(a,b){return a-b;});
    var out=[];
    for(var k=0;k+1<ys.length;k++){
      var a=ys[k],b=ys[k+1];
      if(b-a<0.01) continue;
      var L=0,R=0,full=false;
      ex.forEach(function(e){
        if(e.t<b-0.001&&e.b>a+0.001){
          if(e.s==='F') full=true;
          else if(e.s==='L') L=Math.max(L,e.r);
          else R=Math.max(R,bw-e.l);
        }
      });
      if(full||L+R>=bw-0.5){L=bw/2;R=bw/2;}
      var last=out[out.length-1];
      if(last&&Math.abs(last.L-L)<0.01&&Math.abs(last.R-R)<0.01) last.h+=b-a;
      else out.push({h:b-a,L:L,R:R});
    }
    return out;
  }
  /* The right half is the column's remainder: two halves each rounded up
     can be wider than the column by a hundredth of a px, and the right
     one then drops under the left, leaving a page with no foot. */
  function lbFloatHtml(slabs,bw){
    var h='',w=+bw.toFixed(2);
    slabs.forEach(function(s){
      var ht=s.h.toFixed(2)+'px',l=+s.L.toFixed(2),
        r=Math.max(0,Math.min(+s.R.toFixed(2),w-l));
      h+='<div class="lb-fl" style="width:'+l.toFixed(2)+'px;height:'+ht
        +'"></div><div class="lb-fr" style="width:'+r.toFixed(2)
        +'px;height:'+ht+'"></div>';
    });
    return h;
  }
  /* The sizes a box's column is laid out at are always the paper's. The
     column is set at the page's real size at 96 dpi (an A4 page is
     794 x 1123) and drawn scaled (k) to the page on screen, so a line
     breaks at the same word at every zoom, in the editor, the show, the
     PDF and the standalone page. It is computed from the model and the
     layer's height alone, with no measuring, so an export's page is laid
     out as it is drawn. Every length here is the paper's. */
  function lbCtx(layer,a,s){
    var H=layerH(layer)||720,pg=pageOf(s);
    var H0=pg.mm[1]/25.4*96,W0=pg.mm[0]/25.4*96,k=H/H0;
    var live=mode==='edit'&&!lbPic&&!lbMeasuring;
    /* the section's own pages, and the bands its own layout added */
    var key=lbKey(s),run=lbRunOf(key),idx=(pres.slides||[]).indexOf(s);
    var forced,fnp;
    if(lbMeasuring&&lbMeasuring.key===key){forced=lbMeasuring.forced;fnp=[];}
    else if(live||(lbPic&&lbPic.key===key)){
      forced=lbForcedBy[key]||(lbForcedBy[key]=[]);fnp=lbFnBy[key]||[];}
    else{var L0=lbLayoutOf(key);forced=L0.forced;fnp=L0.fnp||[];}
    /* A section in columns (57h7) is laid out as one column a column
       wide, every page of it `cols` pages of that layout (n), and drawn
       a page's columns side by side (lbFloat). bwAll is the margins'
       width, cg the gap between columns; `at` and `rows` count pages. */
    var cols=typeof lbSpCols==='function'?lbSpCols(key):1;
    var bwAll=a.w/100*W0,cg=cols>1?LB_SP_GAP/25.4*96:0;
    var rows=Math.max(1,run.n);
    return {W:W0,H:H0,k:k,mmW:pg.mm[0],bx:a.x/100*W0,by:a.y/100*H0,
      bw:cols>1?(bwAll-(cols-1)*cg)/cols:bwAll,bwAll:bwAll,cols:cols,cg:cg,
      bh:(a.fh||80)/100*H0,
      pitch:live&&lbPitch>H*0.5?lbPitch/k:H0,
      n:rows*cols,rows:rows,at:Math.max(0,idx-run.at),at0:run.at,key:key,
      forced:forced,fnp:fnp,fn0:lbFnOffset(key),
      font:H0*(a.size||LB_SIZE)/100*(typeof lbSpFontK==='function'?lbSpFontK(key):1),
      live:live};
  }
  /* ---- A section laid out on its own, off the page ----
     A section you are not writing in, an export, or a contents page's
     page numbers: its column is laid out once at the paper's size, out of
     sight, and what it found (the bands its page breaks and headings
     added, how many pages it takes, the page each paragraph starts on) is
     kept until its words, pictures or page change. */
  var lbCache={},lbMeasuring=null;
  function lbSigOf(key){
    var run=lbRunOf(key),fl=lbFlowOf(key),o=[fl.text||'',fl.html||'',
      pres.lbm||null,pres.page||'',run.n,pres.lbfn||null,
      pres.lbhy||0,pres.lblang||'',
      /* the typefaces and the word styles, and what it counts from the
         other sections */
      pres.lbfont||null,pres.tstyles||null,lbNums(key,true),
      pres.lbln?1:0,   /* line numbers */
      /* its own page set-up and columns (57h7) */
      (pres.lbsp&&pres.lbsp[key])||null,
      typeof lbSpCols==='function'?lbSpCols(key):1];
    for(var j=0;j<run.n;j++){
      var s=pres.slides[run.at+j];
      o.push(s.page||'');
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        if(a.flow){o.push(LB_STYLE.map(function(k){return a[k];}));return;}
        var w=lbWrapOf(a);
        if(w==='square'||w==='tb') o.push([lbClear(s,a),w,a.wside||'']);
      });
    }
    return JSON.stringify(o);
  }
  function lbLayoutOf(key){
    var c=lbCache[key];
    if(c&&c.of===pres&&c.gen===deckGen) return c;
    var sig=lbSigOf(key);
    if(c&&c.of===pres&&c.sig===sig){c.gen=deckGen;return c;}
    c=lbMeasure(key);
    c.sig=sig;c.gen=deckGen;c.of=pres;
    lbCache[key]=c;
    return c;
  }
  /* what a scroll-view picture of page k shows of the running text: none
     in the section you are writing in, its section's words elsewhere */
  function lbPicSig(k){
    var key=lbKey(pres.slides[k]);
    if(key===lbLiveKey()) return 'L';
    var fl=lbFlowOf(key),c=lbCache[key];
    var ln=lbLnOn();
    return 'O'+strHashLb(String(fl.html||fl.text||''))+'|'
      +(c&&c.of===pres?JSON.stringify(c.forced):'')
      +(ln?'|'+ln.m+ln.n+(ln.m==='doc'?lbLnBefore(key):''):'')
      +'|'+lbNums(key);
  }
  /* What a section's words count from the rest of the logbook, as text:
     what its citations, references and values read, the numbers its notes
     go on from, and its headings', tables' and equations'. `flat`: but
     for page numbers (numsIn, 41). */
  function lbNums(key,flat){
    var fl=lbFlowOf(key),h=String(fl.html||fl.text||''),o=numsIn(h,flat);
    if(h.indexOf('data-fn="')>=0) o.push(lbFnOffset(key));
    if(h.indexOf('data-en="')>=0){
      var en=lbEnNumbers();
      lbEnIdsOf(key).forEach(function(id){o.push(en[id]||0);});
    }
    if(pres.lbhn||/data-(?:lbl|eqn)=|"tcap"/.test(h)){
      var ps=refIndex().open.paras||{};
      Object.keys(ps).forEach(function(k){
        var t=ps[k];
        if(t&&k.slice(0,k.lastIndexOf('|'))===key)
          o.push([k,t.sn||'',t.n||'']);});
    }
    return o.length?JSON.stringify(o):'';
  }
  function strHashLb(v){
    var h=5381;
    for(var i=0;i<v.length;i++) h=((h<<5)+h+v.charCodeAt(i))|0;
    return h+':'+v.length;
  }
  /* the room over each paragraph in points, as a page adds it up: what the
     one before leaves under it, and its own */
  function lbRooms(tx){
    var was=null;
    return paraEls(tx).map(function(el){
      var c=getComputedStyle(el),v=[c.marginTop,c.paddingTop,c.paddingBottom,
        c.marginBottom].map(function(x){return (parseFloat(x)||0)*0.75;}),
        g=v[1]+(was?was[2]+Math.max(was[3],v[0]):v[0]);
      was=v;
      return g;
    });
  }
  /* `rows` asks for its lines too: {pg, t, b, i, last}, the page, its top
     and foot in mm from the top of the page, its paragraph and whether it
     is that paragraph's last. And for its `rooms` (lbRooms). */
  function lbMeasure(key,rows){
    var run=lbRunOf(key),out={forced:[],n:Math.max(1,run.n),pp:[]};
    var s=pres.slides[run.at],a=s&&lbBodyOf(s);
    if(!a||!deckEl) return out;
    var pg=pageOf(s),host=lbHost(pg);
    host._hPass={h:pg.mm[1]/25.4*96};
    lbMeasuring={key:key,forced:out.forced};
    var ps=paintSlide;
    try{
      lbRenderBody(host,s,a,0,false,function(d){host.appendChild(d);});
      var d2=host.lastElementChild;
      if(d2&&d2._lb){
        var r=lbSettleCore(d2);
        out.n=r.n;out.pp=r.pp;out.fnp=r.fnp;out.lns=r.lns;
        if(rows) out.rooms=lbRooms(d2.querySelector('.lb-tx'));
        if(rows) out.rows=r.M.U.map(function(u){
          var c=d2._lb;
          function mm(v){return (v-u.pg*c.pitch+c.by)/c.H*pg.mm[1];}
          return {pg:u.pg,t:mm(u.t),b:mm(u.b),i:u.i,last:u.k===r.M.P[u.i].n-1};
        });
      }
    }catch(e){
      if(window.console&&console.error) console.error('Junoview: section layout',e);
    }finally{
      lbMeasuring=null;paintSlide=ps;
      host.remove();
    }
    return out;
  }
  /* put the floats in and the column where this page shows it */
  function lbFloat(d2){
    var c=d2._lb,wrap=d2.firstElementChild;
    if(!c||!wrap) return;
    var x=lbExclusions(c);
    c.across=x.ex.filter(function(e){return e.o;});
    /* columns: the floats a hair narrower than a column, which the
       browser's own division of the width may make a 64th of a px less
       than the column's sum (the right half would drop below the left) */
    var fw=c.cols>1?c.bw-0.1:c.bw;
    var html=lbFloatHtml(lbSlabs(x.ex,x.total,fw),fw);
    if(wrap._fl!==html){
      $$('.lb-fl,.lb-fr',wrap).forEach(function(n){n.remove();});
      wrap.insertAdjacentHTML('afterbegin',html);
      wrap._fl=html;
    }
    /* the pictures text goes down both sides of: its gaps, once the
       column is on the page to be measured */
    d2._lbBoth=x.both;
    if(d2.isConnected) lbGaps(d2);
    /* the paper's column, scaled to the page and moved up to this
       page's share */
    wrap.style.transformOrigin='0 0';
    /* a section in columns is drawn in them, a row of them a page, unless
       it is being measured (lbSettleCore) */
    var multi=c.cols>1&&!c.flat;
    wrap.style.width=(multi?c.cols*+c.bw.toFixed(2)+(c.cols-1)*+c.cg.toFixed(2)
      :c.bw).toFixed(2)+'px';
    if(typeof lbColsStyle==='function') lbColsStyle(wrap,c,multi);
    wrap.style.fontSize=c.font.toFixed(3)+'px';
    /* Extra float bands let text grow, but must not extend the scroller
       beyond the pages that exist. Their layout remains measurable. */
    wrap.style.height=Math.max(c.bh,(multi?c.rows:c.n)*c.pitch-c.by).toFixed(2)+'px';
    /* a letter in the margin is outside the column, and so is half of the
       line down each side of a table, and a highlight that reaches past
       the first word of a line (20d) */
    var marg=!!wrap.querySelector('p[data-dc^="m"],p[data-tbl],[data-hs]')
      ||!!lbLnOn();
    wrap.style.overflow=marg?'visible clip':'clip';
    if(d2.classList.contains('lb-dcm')!==marg) d2.classList.toggle('lb-dcm',marg);
    wrap.style.transform='scale('+c.k.toFixed(5)+') translateY('
      +(-c.at*c.pitch).toFixed(2)+'px)';
    /* a row over pages, its cells where the bands now leave them */
    var txr=d2.isConnected&&wrap.querySelector('.lb-tx');
    if(txr&&txr.querySelector('p[data-rsp]')) lbRspLay(txr,c);
  }
  /* An empty line that starts a page is on that page. A page break is a
     band put in from the paragraph to its page's foot, and the
     paragraph's first line, finding no room beside it, goes below it on
     the next page. An empty line needs no room, so it would stay in the
     hair's width between the band's two halves. An empty paragraph that
     starts a page is therefore marked (data-pbe, drawn only: paraAttrs
     does not read it) and laid out as a box that cannot sit beside the
     band (deck.css), so it goes below as its words would. Kept in step
     with every keystroke and every drawing. */
  function lbPbMark(tx){
    if(!tx) return;
    for(var p=tx.firstElementChild;p;p=p.nextElementSibling){
      if(p.tagName!=='P') continue;
      /* a prompt is gone once there are words */
      if(p.hasAttribute('data-ph')&&!paraEmpty(p)) p.removeAttribute('data-ph');
      /* (words in its first node: not empty, and not asked) */
      var n0=p.firstChild,none=!(n0&&n0.nodeType===3&&n0.nodeValue.length>1)
        &&paraEmpty(p)&&!p.hasAttribute('data-obj')&&!p.hasAttribute('data-tbl');
      var want=none&&p.getAttribute('data-pb')==='1',gone=none&&!want;
      if(want!==p.hasAttribute('data-pbe')){
        if(want) p.setAttribute('data-pbe','1');
        else p.removeAttribute('data-pbe');
      }
      /* nor does an empty line stay in a page's foot, where its words
         would not be: a run of them would be swallowed by the gap between
         pages */
      if(gone!==p.hasAttribute('data-emp')){
        if(gone) p.setAttribute('data-emp','1');
        else p.removeAttribute('data-emp');
      }
    }
  }
  /* what the column draws over its words, on column context c */
  function lbDress(tx,c){
    lbPbMark(tx);
    /* its language, and whether its words are broken */
    lbLangDress(tx);
    /* footnote marks count on from the sections before this one */
    tx.style.counterReset='lbfn '+(c.fn0||0);
    lbFnDecorate(tx);
    /* endnotes' marks and notes, numbered */
    lbEnDecorate(tx);
    /* citations drawn as what they read */
    lbCiteDecorate(tx);
    /* and references, and each labelled equation's number */
    if(typeof lbRefDecorate==='function') lbRefDecorate(tx);
    /* a named value as what it says */
    lbValDecorate(tx);
    /* a comment's words highlighted */
    lbCmtDecorate(tx);
    /* a table's rows with all their cells, before they are laid out */
    if(tx.querySelector('p[data-tbl]')){lbTblNorm(tx);lbTblDress(tx);lbTpDress(tx);}
    /* and each picture's line as tall as its picture */
    if(tx.querySelector('p[data-obj]')) lbObjDecorate(tx,c);
    /* a picture's line or a table that ends the text has a line after it
       to type on (the stored words drop an empty last line) */
    var lastP=tx.lastElementChild;
    /* a linked note's paragraphs belong to the note and are not typed in */
    if(tx.querySelector('p[data-nt]')) jnLbDress(tx);
    if(lastP&&(lastP.hasAttribute('data-obj')||lastP.hasAttribute('data-tbl')
       ||lastP.hasAttribute('data-nt'))){
      var tail=document.createElement('p');tail.className='an-p';
      tail.appendChild(document.createElement('br'));
      tx.appendChild(tail);
    }
  }
  /* ---- the running text's box, drawn (paintAnnots calls this for the
     box marked `flow` on a logbook's page) ---------------------------- */
  function lbRenderBody(layer,s,a,i,editing,place){
    var d2=document.createElement('div');
    var live=editing&&!lbPic;
    d2.className='an-item an-text nobg lb-body'+(live?' lb-live':'')
      +(selAnnot===i?' sel':'');
    d2.style.left=a.x+'%';d2.style.top=a.y+'%';
    d2.style.width=a.w+'%';d2.style.height=(a.fh||80)+'%';
    d2.style.maxWidth='none';
    if(a.color) d2.style.color=tokVal(a.color);
    if(a.b) d2.style.fontWeight='700';
    if(a.i) d2.style.fontStyle='italic';
    if(a.align) d2.style.textAlign=a.align;
    /* the page's own typeface, else the logbook's (Design › Fonts) */
    var lbf=pres.lbfont||{};
    if(a.font||lbf.t) d2.style.fontFamily=fontCss(a.font||lbf.t);
    if(lbf.h) d2.style.setProperty('--lb-hfont',fontCss(lbf.h));
    if(a.lh) d2.style.lineHeight=a.lh;
    if(a.pspace) d2.style.setProperty('--an-pspace',a.pspace+'em');
    if(a.paft) d2.style.setProperty('--an-paft',a.paft+'em');
    if(a.ind) d2.style.setProperty('--an-ind',a.ind+'em');
    d2.setAttribute('data-idx',i);
    d2._lb=lbCtx(layer,a,s);
    d2._lbPres=pres;
    /* Note what the page already holds when it is first drawn, so a
       picture put in next is known as new and goes in line after the
       caret (lbObjAdopt). Typing alone is not an edit, so waiting for
       the first edit would treat the new picture as old. */
    if(live&&typeof lbObjAdopt==='function'&&typeof lbSeenOids!=='undefined'
       &&!(lbSeenOids&&lbSeenOids.of===pres)) lbObjAdopt();
    var wrap=document.createElement('div');wrap.className='lb-flow';
    var key=d2._lb.key,fl=lbFlowOf(key),tx=null,reuse=false;
    /* The element being typed in is moved, not rebuilt. A redraw that
       only moved the pages (one more page, the caret's page becoming the
       one you are on) would build a new one and leave Ctrl+Z with nothing
       to undo, since the box's undo is its element's. Only within its own
       section: another section's words are another text. */
    if(live&&lbKeepTx&&lbKeepTx._lbKey===key){tx=lbKeepTx;reuse=true;}
    if(live) lbKeepTx=null;
    if(!tx){
      tx=document.createElement('div');tx.className='an-tx lb-tx';
      tx._lbKey=key;
      tx._tfxK=d2._lb.H/SW_REF_H;   /* the paper's own lengths */
      /* a picture in the editor's column draws no words: the live page's
         box lies over it with every word of its section (another
         section's picture draws its own) */
      if(!(lbPic&&lbPic.key===key))
        parasDraw(tx,parasFrom(fl,fl.text,fl.html||''));
    }
    wrap.appendChild(tx);d2.appendChild(wrap);
    lbDress(tx,d2._lb);
    /* ...and again when the box opens for typing. A text with a citation
       or an equation is drawn again from its words then (restoreSource,
       so a token opens as its token), and that bare drawing lacks the
       picture lines as tall as their pictures, the table rows, the note
       marks and the line after a final picture. Without them the page
       would move the picture to the next page and back, redrawing every
       few frames. */
    tx._redress=function(){
      var b=tx.closest&&tx.closest('.lb-body');
      if(!b||!b._lb) return;
      lbDress(tx,b._lb);
      lbFloat(b);
    };
    lbFloat(d2);
    lbFnPaint(d2,d2._lb.fnp);
    lbThPaint(d2);
    /* its lines' numbers, as the section was last laid out */
    if(lbLnOn()&&!lbMeasuring&&!(lbPic&&lbPic.key===key))
      lbLnTake(d2,((live?lbCache[key]:lbLayoutOf(key))||{}).lns);
    if(live){
      tx._lbLayer=layer;
      tx._lbPres=pres;tx._lbName=pres&&pres.name;
      /* the section is read off the element each time: a logbook's first
         section named as a second one arrives (lbSecShape) is the same
         words under a new id */
      if(!reuse) editableText(layer,tx,
        function(){return textPage(lbFlowSeen(tx._lbKey),0).t;},
        function(v,r,ps){
          /* a column whose words were taken over by a change of sections
             (57k) writes nothing back as it goes */
          if(tx.__lbDead||!lbTxMine(tx)) return;
          if(r) parasStore(lbFlowOf(tx._lbKey),0,ps||parasParse(r.html,null));
          else textPageSet(lbFlowOf(tx._lbKey),0,v,'');
        },i,true,
        function(){return textPage(lbFlowSeen(tx._lbKey),0).h;},
        function(){return parasOf(lbFlowSeen(tx._lbKey),0);});
      lbWire(d2,tx,i);
    }
    place(d2);
    /* on the page now, so the gaps can be measured, and after its
       equations are typeset: a gap put into an equation's LaTeX first
       would split it where MathJax cannot find it */
    var tps=(typeset&&String(fl.text||'').indexOf('$')>=0)?typeset(d2):null;
    /* and a cell merged down is as tall as its rows */
    function laid(){
      lbRsp(tx,d2._lb);
      lbTblTall(tx,d2._lb);lbTblSeg(tx,d2._lb);lbGaps(d2);
    }
    if(tps&&typeof tps.then==='function')
      tps.then(function(){if(d2.isConnected) laid();});
    else laid();
  }
  /* A column is written back only to the file it was drawn for. A Word
     file opened with another logbook on screen becomes the file before its
     pages are drawn, and the column still there would put the other
     logbook's words in its first section. */
  function lbTxMine(tx){
    return !!pres&&(tx._lbPres===pres||tx._lbName===pres.name);
  }
  /* ---- after the page is on screen: the column's real step, the bands
     that break pages, and the number of pages --------------------------- */
  function lbLive(){
    if(!isLogbook()||mode!=='edit'||deckEl.hidden) return null;
    return stage.querySelector('.slide.sv-live .lb-body.lb-live')
      ||stage.querySelector('.slide .lb-body.lb-live');
  }
  /* the distance from one page's top to the next one's in the column */
  function lbMeasurePitch(){
    var live=stage.querySelector('.slide.sv-live')
      ||stage.querySelector('.slide');
    if(!live) return 0;
    var lr=live.getBoundingClientRect(),best=0;
    [cur+1,cur-1].some(function(k){
      var sl=(typeof svSlots!=='undefined')&&svSlots[k];
      if(!sl||!sl.el||!sl.el.isConnected) return false;
      var r=sl.el.getBoundingClientRect();
      if(!r.height) return false;
      /* the page before may be another section's, on other paper: the
         step is this page's height and the gap after it */
      best=k>cur?r.top-lr.top:lr.top-r.top-r.height+lr.height;
      return true;
    });
    if(!best){
      /* one page: the step it would have, the page and the column's gap */
      var cs=getComputedStyle(live);
      best=lr.height+(parseFloat(cs.marginBottom)||0)
        +(parseFloat(cs.marginTop)||0);
      if(best<lr.height+4) best=lr.height+22;
    }
    return best;
  }
  /* Zoom changes the gap between pages on screen, which is a fixed number
     of screen px, so the step from page to page in the paper's lengths
     changes with every zoom. The render at the new zoom could measure it
     before the scroll view had resized the pages, drawing lines across
     the gap. So it is measured again once they have, and the column
     settled to it. */
  var lbZoomT=null;
  function lbZoomSettle(){
    if(!isLogbook()) return;
    clearTimeout(lbZoomT);
    lbZoomT=setTimeout(function(){
      requestAnimationFrame(function(){
        var d2=lbLive();
        if(!d2||!d2._lb) return;
        var p=lbMeasurePitch();
        if(p&&Math.abs(p-lbPitch)>0.3){
          lbPitch=p;d2._lb.pitch=p/d2._lb.k;lbFloat(d2);
        }
        lbSettle(d2,false);
      });
    },120);
  }
  function lbAfterRender(){
    var d2=lbLive();
    if(!d2) return;
    var p=lbMeasurePitch();
    if(p&&Math.abs(p-lbPitch)>0.3){
      lbPitch=p;d2._lb.pitch=p/d2._lb.k;lbFloat(d2);
    }
    lbSettle(d2,false);
  }
  function lbSettleSoon(ms){
    clearTimeout(lbSettleT);
    lbSettleT=setTimeout(function(){
      var d2=lbLive();
      if(d2) lbSettle(d2,true);
    },ms==null?140:ms);
  }
  /* where a paragraph's first and last lines are, in the column (the
     paper's lengths: what is on screen, over the scale) */
  function lbLines(p,top,sc){
    var r=document.createRange();r.selectNodeContents(p);
    lbDcSkip(p,r);
    var rs=r.getClientRects(),out=null;sc=sc||1;
    for(var k=0;k<rs.length;k++){
      if(!rs[k].height) continue;
      if(!out) out={t:(rs[k].top-top)/sc,b:(rs[k].bottom-top)/sc,
        fb:(rs[k].bottom-top)/sc};
      else out.b=Math.max(out.b,(rs[k].bottom-top)/sc);
    }
    if(!out){
      var pr=p.getBoundingClientRect();
      out={t:(pr.top-top)/sc,b:(pr.bottom-top)/sc,fb:(pr.bottom-top)/sc};
    }
    /* the page a line is on is the page its middle is on: a big heading's
       glyphs stand a little above the first line of its page */
    out.m=(out.t+out.fb)/2;
    return out;
  }
  var LB_HEADS={title:1,subtitle:1,h1:1,h2:1,h3:1};
  /* The settle. Page breaks and headings, then the count of pages.
     All of it in one task, so the browser paints only what it ends as. */
  function lbSettle(d2,fromTyping){
    var c=d2._lb;
    if(!c) return;
    var was=JSON.stringify(c.forced||[]);
    /* the room of what is on the pages now: a box may have grown */
    var tx0=d2.querySelector('.lb-tx');
    if(tx0) lbObjDecorate(tx0,c);
    lbFloat(d2);
    /* every band's gaps, including the ones typing left for later */
    lbGaps(d2);
    var r=lbSettleCore(d2);
    if(!r) return;
    /* what the live column found is what the section's layout is */
    lbCache[c.key]={forced:c.forced.slice(),n:r.n,pp:r.pp,fnp:r.fnp,lns:r.lns,
      sig:lbSigOf(c.key),gen:deckGen,of:pres};
    lbFnBy[c.key]=r.fnp;
    lbLnTake(d2,r.lns);
    lbCountSync();
    lbReviewSync();
    if(typeof lbSecDoorsSync==='function') lbSecDoorsSync();
    /* Layout's buttons say the page set-up of the section now on screen */
    if(typeof lbSpSync==='function') lbSpSync();
    if(typeof lbNavSoon==='function') lbNavSoon();
    if(typeof lbProofSoon==='function') lbProofSoon();
    valDrawSoon();
    /* a citation added or moved renumbers the others */
    var txc=d2.querySelector('.lb-tx');
    if(txc&&txc.querySelector('.lb-cite')){
      var cmap=citeOrder();
      $$('.lb-cite',txc).forEach(function(sp){lbCiteLabel(sp,cmap);});
    }
    /* ...and a target added or moved renumbers the references and the
       equations (drawn only, so no undo step) */
    if(txc&&typeof refRelabel==='function') refRelabel(txc);
    /* a table's totals follow the numbers above them; what one now
       says may be wider, so the text is settled once more */
    if(txc&&lbSumSync(txc)) lbSettleSoon(0);
    /* and the reference list its citations */
    if(txc&&lbBibFollow(txc)){
      if(txc.__jvFlush) txc.__jvFlush();
      lbSettleSoon(0);
    }
    var changed=lbPageCount(r.n,c.key);
    if(lbLookChanged()&&lbRelayoutAll()) changed=true;
    /* the pictures in line are drawn where their lines now are */
    var moved=!changed&&lbObjPlace(d2);
    if(changed||moved){lbRerender(fromTyping);lbObjFollow();}
    else if(JSON.stringify(c.forced)!==was){
      /* the line being typed may have gone on to the next page */
      if(fromTyping) lbCaretReveal('typed'); else svPaintSoonLb();
    }
    /* the pages' thumbnails, from the column as it now lies (50) */
    if(typeof miniLbSoon==='function') miniLbSoon();
  }
  /* The size, spacing and face of the running text are the whole
     logbook's: set while writing in one section, they are another number
     of pages for the others too. */
  var lbLookWas=null;
  function lbLookChanged(){
    var a=lbBodyOf(pres.slides[cur]),was=lbLookWas,
      l=JSON.stringify(LB_STYLE.map(function(k){return a?a[k]:0;}));
    lbLookWas={of:pres,l:l};
    return !!was&&was.of===pres&&was.l!==l;
  }
  /* the bands, the pages and each paragraph's page, for any column (the
     live one, or one laid out off the page): c.forced is filled in place */
  function lbSettleCore(d2){
    var c=d2._lb,wrap=d2.firstElementChild,tx=wrap&&wrap.querySelector('.lb-tx');
    if(!c||!tx) return null;
    /* A section in columns is measured as the one column it is laid out
       as, then drawn in its columns again: all in this task, so the
       browser paints only the columns. */
    if(c.cols>1&&!c.flat){
      c.flat=1;
      try{lbFloat(d2);return lbSettleCore(d2);}
      finally{c.flat=0;lbFloat(d2);lbFnPaint(d2,c.fnp);}
    }
    var ps=paraEls(tx),forced=c.forced,M=null;
    lbPbMark(tx);
    lbRsp(tx,c);       /* a row taller than a page, over pages */
    lbTblTall(tx,c);   /* a cell merged down, as tall as its rows */
    /* The notes' bands at the pages' feet are found again each round
       until the marks stay on the pages their notes were measured for,
       starting from where the last settle found them, if it did (a settle
       with no line more or less lays nothing out again). */
    var hasFn=!!tx.querySelector('sup[data-fn]'),fnBands=[],fnp=[];
    if(hasFn&&tx._lbFnOk) fnBands=forced.filter(function(f){return f.fn;});
    tx._lbFnOk=false;
    for(var round=0;round<6;round++){
      /* the page breaks, headings, lines kept together, widows and
         orphans (57h2) */
      M=lbBreaks(d2,tx,ps,c,fnBands);
      if(!hasFn) break;
      var got=lbFnPlace(d2,tx,c);
      fnp=got.fnp;
      if(JSON.stringify(got.bands)===JSON.stringify(fnBands)){tx._lbFnOk=true;break;}
      fnBands=got.bands;
    }
    c.fnp=fnp;
    lbFnPaint(d2,fnp);
    lbTblSeg(tx,c);lbThPaint(d2);
    /* The pages it takes: the last line's page, and no fewer than the
       last page holding something else. Also the page each paragraph
       starts on (a contents page's numbers, a thumbnail's words). */
    var n=1,pp=[];
    if(M.U.length!==0) M.P.forEach(function(p){
      pp.push(Math.max(0,M.U[p.u].pg));
      n=Math.max(n,Math.floor((M.U[p.u+p.n-1].b-1)/c.pitch)+1);
    });
    /* the last page break's band, not a note's. The notes' bands are in
       the same list, so without the filter a footnote in a two-line
       logbook would be read as a page break and make an empty page 2. */
    var lastBreak=null;
    forced.forEach(function(fb){if(!fb.fn&&fb.th==null) lastBreak=fb;});
    if(lastBreak){
      var fp=lastBreak.p+1;
      if(fp>=n) n=fp+1;
    }
    /* ...and a page holding only notes (a mark on the last line) */
    fnp.forEach(function(e){if(e.p+1>n) n=e.p+1;});
    /* in columns, a page is every `cols` pages of the layout */
    var nc=c.cols||1;
    if(nc>1){
      n=Math.ceil(n/nc);
      pp=pp.map(function(v){return Math.floor(v/nc);});
    }
    return {n:Math.max(1,n),pp:pp,fnp:fnp,M:M,
      lns:lbLnOn()&&M?lbLnLines(M,c):null};
  }
  function svPaintSoonLb(){
    if(typeof svNearSoon==='function') svNearSoon();
  }
  /* The live column laid out now, not in a moment. Before the words
     become a step of the file's undo (histTyped): the pictures and pages
     still stood where the words before had put them, so words the text's
     own undo had taken away matched no step, became one, and the undo
     after it brought them all back. */
  function lbSettleNow(){
    var d2=lbLive();
    if(d2&&d2._lb&&!(lbTx()||{}).__lbDead) lbSettle(d2);
  }
  /* Two undo steps of a logbook that differ only in what the layout
     makes of the same words: where a picture in line (and its caption)
     stands and on which page, and empty pages at the end. The text's own
     Ctrl+Z, taking words away, comes back to a step of the file's undo
     with the pictures placed afresh, a hair from where an earlier layout
     (another zoom, another session) had put them. Compared exactly, that
     step was missed and the words came back at the next Ctrl+Z.
     Zero-width spaces are not words either, nor a figure id minted for
     numbering (histCapsUsed). */
  function lbHistSame(a,b){
    if(a===b) return true;
    if(!isLogbook()||typeof a!=='string'||typeof b!=='string') return false;
    try{return lbHistKey(JSON.parse(a),histCapsUsed(a))
      ===lbHistKey(JSON.parse(b),histCapsUsed(b));}
    catch(e){return false;}
  }
  function lbHistKey(d,used){
    var held=[],sl=d.slides||[];
    sl.forEach(function(s){
      var out={},figOf={};
      (s.annots||[]).forEach(function(a){
        if(a&&a.cap&&!used[a.cap]) delete a.cap;});
      (s.annots||[]).forEach(function(a,i){
        if(!a||a.wrap!=='inline') return;
        out[i]=1;
        var ci=capOfFig(s,a);
        if(ci>=0){out[ci]=1;figOf[ci]=a;}
      });
      s.annots=(s.annots||[]).filter(function(a,i){
        if(!out[i]) return true;
        var c={};
        Object.keys(a).forEach(function(k){
          if(k!=='x'&&k!=='y'&&k!=='anch') c[k]=a[k];});
        /* a caption keeps where it is from its picture: the layout moves
           the two together, and moving the caption is an edit */
        var f=figOf[i];
        if(f){
          c.dx=Math.round(((+a.x||0)-(+f.x||0))*10)/10;
          c.dy=Math.round(((+a.y||0)-(+f.y||0))*10)/10;
        }
        held.push(JSON.stringify(c));
        return false;
      });
    });
    while(sl.length>1&&lbPageBare(sl[sl.length-1])) sl.pop();
    /* (a page made by the layout is named when it is made) */
    sl.forEach(function(s){delete s.sid;});
    held.sort();
    /* (a picture's line is stored empty by older files, as a zero-width
       space by newer ones) */
    return JSON.stringify([d,held]).split(String.fromCharCode(8203)).join('');
  }
  /* Nothing changed since the last undo step was taken. A change the
     layout makes on its own (a page, a picture following its line) is
     part of that step, not one of its own (lbPageCount, lbObjPlace). */
  function lbHistClean(){
    return histSnap!=null&&histState()===histSnap;
  }
  /* pages made or taken away at the end; true when the count changed */
  function lbPageCount(n,key,quiet){
    var sl=pres.slides,ch=false;
    key=key||'';
    var run=lbRunOf(key);
    if(!run.n) return false;
    /* A page made or taken away follows from the words, so it belongs to
       the undo step that changed them. When that step is already taken
       (a picture deleted, then the text laid out again), the page goes
       into it. Left out, Ctrl+Z in the text took the page as a step of
       its own and undid only that, again at every press. */
    var adopt=(run.n<n||(run.n>n&&run.n>1
      &&lbPageBare(sl[run.at+run.n-1])))&&lbHistClean();
    /* pages come and go at the end of the section's own run; a page added
       or taken before the page on screen moves it along */
    while(run.n<n){
      var at=run.at+run.n,keep=cur;cur=at-1;
      var pgNew;
      try{pgNew=lbPageNew(key);}finally{cur=keep;}
      /* its id with it: given one later, the file would count as changed */
      pgNew.sid='s'+Math.random().toString(36).slice(2,8);
      sl.splice(at,0,pgNew);
      if(cur>=at) cur++;
      run.n++;ch=true;
    }
    /* an empty page at the end goes even while it is the page on screen
       (the caret's page catches up a moment later): the one before it is */
    while(run.n>n&&run.n>1&&lbPageBare(sl[run.at+run.n-1])){
      var gone=run.at+run.n-1;
      sl.splice(gone,1);
      if(cur>gone||(cur===gone&&cur>0)) cur--;
      run.n--;ch=true;
    }
    if(cur>sl.length-1) cur=sl.length-1;
    if(ch&&!quiet){
      markDirty('laid');
      if(typeof renderFilm==='function') renderFilm();
    }
    if(ch&&adopt) histSnap=histState();
    return ch;
  }
  /* every section laid out again (margins, page size or orientation
     changed, or a deck arrived), and each one's pages made to fit */
  function lbRelayoutAll(){
    if(!isLogbook()) return false;
    var any=false;
    lbSecList().forEach(function(r){
      /* a column whose words a change of sections took over (57k) says
         nothing of them any more; one split at the top of a page would
         otherwise keep the page, empty */
      if(r.id===lbLiveKey()&&lbLive()&&!(lbTx()||{}).__lbDead) return;
      var L=lbLayoutOf(r.id);
      if(lbPageCount(L.n,r.id,true)) any=true;
    });
    if(any){
      markDirty('laid');
      if(typeof renderFilm==='function') renderFilm();
    }
    return any;
  }
  /* ---- the caret, kept across a redraw -------------------------------- */
  function lbTx(){
    var d2=lbLive();
    return d2?d2.querySelector('.lb-tx'):null;
  }
  function lbOffIn(p,node,off){
    var r=document.createRange();
    try{r.setStart(p,0);r.setEnd(node,off);}catch(e){return 0;}
    return r.toString().length;
  }
  function lbCaretGet(){
    var tx=lbTx();
    if(!tx||document.activeElement!==tx) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0),ps=paraEls(tx);
    var pa=paraAt(tx,r.startContainer,r.startOffset),
        pb=paraAt(tx,r.endContainer,r.endOffset);
    if(!pa||!pb) return null;
    var out={a:ps.indexOf(pa),ao:lbOffIn(pa,r.startContainer,r.startOffset),
      b:ps.indexOf(pb),bo:lbOffIn(pb,r.endContainer,r.endOffset)};
    /* in a table row, which cell and where in it; an empty cell has no
       words to count a place by */
    var cel=function(n){var e=n.nodeType===1?n:n.parentNode;
      return e&&e.closest?e.closest('span[data-td]'):null;};
    var ca=cel(r.startContainer),cb=cel(r.endContainer);
    if(ca&&pa.contains(ca)){
      out.ca=lbTblCells(pa).indexOf(ca);out.cao=lbOffIn(ca,r.startContainer,r.startOffset);}
    if(cb&&pb.contains(cb)){
      out.cb=lbTblCells(pb).indexOf(cb);out.cbo=lbOffIn(cb,r.endContainer,r.endOffset);}
    return out;
  }
  function lbPoint(p,off){
    var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),t,left=off,
      lastAtom=null;
    while((t=w.nextNode())){
      /* an atom (a footnote's mark, a citation) is stepped over whole:
         a place inside it is the place just after it */
      var atom=t.parentNode&&t.parentNode.closest
        ?t.parentNode.closest('[contenteditable="false"]'):null;
      if(atom&&(atom===p||!p.contains(atom))) atom=null;
      if(atom){
        if(atom===lastAtom) continue;
        lastAtom=atom;
        var len=atom.textContent.length,par=atom.parentNode,
          ix=Array.prototype.indexOf.call(par.childNodes,atom);
        if(left===0) return [par,ix];
        if(left<=len) return [par,ix+1];
        left-=len;
        continue;
      }
      if(left<=t.nodeValue.length) return [t,left];
      left-=t.nodeValue.length;
    }
    return [p,p.childNodes.length&&p.lastChild.nodeName!=='BR'?p.childNodes.length:0];
  }
  function lbCaretPut(c){
    var tx=lbTx();
    if(!tx||!c) return false;
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    else if(document.activeElement!==tx){
      try{tx.focus({preventScroll:true});}catch(e){}
      liveEdOn(tx);
    }
    var ps=paraEls(tx);
    if(!ps.length) return true;
    var pa=ps[Math.min(c.a,ps.length-1)],pb=ps[Math.min(c.b,ps.length-1)];
    /* (`plain`: places in the plain words, as Find counts them) */
    var A=c.plain?lbDrawnAt(pa,c.ao,c.a===c.b&&c.ao===c.bo):lbPoint(pa,c.ao),
      B=c.plain?lbDrawnAt(pb,c.bo,true):lbPoint(pb,c.bo);
    /* back into the very cell */
    var cA=c.ca!=null&&lbTblCells(pa)[c.ca],cB=c.cb!=null&&lbTblCells(pb)[c.cb];
    if(cA) A=lbPoint(cA,c.cao||0);
    if(cB) B=lbPoint(cB,c.cbo||0);
    try{
      var r=document.createRange();
      r.setStart(A[0],A[1]);r.setEnd(B[0],B[1]);
      var s=window.getSelection();s.removeAllRanges();s.addRange(r);
    }catch(e){}
    return true;
  }
  function lbCaretTo(pi,off){
    var d2=lbLive();
    if(!d2) return;
    lbCaretPut({a:pi,ao:off,b:pi,bo:off});
  }
  /* a new logbook opens ready to type, the caret on its first line: once
     the page is drawn, and again once the question that names it closes */
  function lbCaretStart(){
    setTimeout(function(){if(isLogbook()) lbCaretTo(0,0);},60);
  }
  /* A switch of the logbook's (Number headings, Track changes) is one
     step of the file's undo, with the words typed before it a step of
     their own. It is also a step of the words' own undo while the caret
     is in them, so Ctrl+Z there reaches it in its turn. `after` draws
     what it changes. */
  function lbSwitch(key,after){
    flushTextEdits();histTyped();
    var el=lbEditor(),of=pres,now=!pres[key];
    function put(on){
      if(on) pres[key]=1; else delete pres[key];
      after();
    }
    put(now);
    markDirty();
    if(el) edSwitch(el,function(back){
      if(pres!==of) return;
      put(back?!now:now);
      markDirty(true);histTyped();
    });
  }
  /* ---- Page changes among the words' steps ----
     Margins, the paper, headers and footers, page numbers, hyphenation
     and line numbers belong to the file, but Ctrl+Z with the caret in the
     words undoes the words. Such a change made with the caret in the
     words is therefore a step of theirs, in its place (edSwitch). Where
     the words have no step left, Ctrl+Z goes on into the file's, the
     caret staying where it is. */
  var LB_FILE_KEYS=['lbm','page','head','foot','lbpn','lbeo','lbhy','lblang',
    'lbln','lbfont','lbsp'];
  var lbFileWas=null;
  function lbFileNow(){
    var o={};
    LB_FILE_KEYS.forEach(function(k){if(pres[k]!=null) o[k]=pres[k];});
    /* (a section's paper, not a page's: how many pages there are is the
       words' doing) */
    if((pres.slides||[]).some(function(s){return s.page;})){
      o.pages={};
      pres.slides.forEach(function(s){
        if(o.pages[lbKey(s)]==null) o.pages[lbKey(s)]=s.page||'';});
    }
    return JSON.stringify(o);
  }
  function lbFileMark(){
    lbFileWas=isLogbook()?{of:pres,s:lbFileNow()}:null;
  }
  /* what was typed until now is a step of its own, before the change */
  function lbFileBefore(){flushTextEdits();histTyped();}
  function lbFileStep(){
    if(!isLogbook()){lbFileWas=null;return;}
    var was=lbFileWas,el,of=pres,now=lbFileNow();
    lbFileWas={of:of,s:now};
    if(!was||was.of!==of||was.s===now) return;
    el=lbEditor();
    if(el&&el.__jvJ) edSwitch(el,function(back){
      if(pres===of) lbFilePut(back?was.s:now);});
  }
  function lbFilePut(s){
    var o=JSON.parse(s);
    flushTextEdits();
    lbPaperPts(pres.page,o.page);
    LB_FILE_KEYS.forEach(function(k){
      if(o[k]!=null) pres[k]=o[k]; else delete pres[k];});
    pres.slides.forEach(function(x){
      var p=o.pages&&o.pages[lbKey(x)];
      if(p) x.page=p; else delete x.page;
    });
    lbEnsure();
    lbFileMark();
    markDirty(true);histTyped();
    lbRelayoutAll();
    lbRerender();
    lbMarginsSync();lbOrientSync();
    if(typeof syncFurnBtns==='function') syncFurnBtns();
  }
  /* the words of the column on screen, a paragraph a string */
  function lbWordsHad(){
    var t=lbTx();
    return t?{k:t._lbKey,w:paraEls(t).map(function(p){return p.textContent;})}:null;
  }
  /* the place just after what differs between two of those: null when no
     word does, or they are not the same section's */
  function lbChangedAt(was,now){
    if(!was||!now||was.k!==now.k) return null;
    var a=was.w,b=now.w,i=0,x=a.length-1,y=b.length-1;
    while(i<=x&&i<=y&&a[i]===b[i]) i++;
    if(i>x&&i>y) return null;
    while(x>=i&&y>=i&&a[x]===b[y]){x--;y--;}
    if(y<i) return i?{a:i-1,ao:b[i-1].length,b:i-1,bo:b[i-1].length}
      :{a:0,ao:0,b:0,bo:0};
    var q=b[y],p=x>=i?a[x]:'',pre=0,n=0,top=Math.min(q.length,p.length);
    if(y===i&&x>=i) while(pre<q.length&&q[pre]===a[i][pre]) pre++;
    top=Math.min(top,q.length-pre);
    if(x===i) top=Math.min(top,p.length-(y===i?pre:0));
    while(n<top&&q[q.length-1-n]===p[p.length-1-n]) n++;
    return {a:y,ao:q.length-n,b:y,bo:q.length-n};
  }
  /* A section break taken back: the words of the section the caret was in
     are the end of the section before it again. The caret's own place
     there, or null when the two are not that. */
  function lbJoinedAt(was,now,c){
    if(!was||!now||was.k===now.k||!was.w.length) return null;
    var k=now.w.length-was.w.length,h=now.w[k];
    if(k<0||h.slice(-was.w[0].length||h.length)!==was.w[0]) return null;
    if(was.w.slice(1).join('\n')!==now.w.slice(k+1).join('\n')) return null;
    var d=h.length-was.w[0].length,o={};
    Object.keys(c).forEach(function(q){o[q]=c[q];});
    if(!c.a) o.ao+=d;
    if(!c.b) o.bo+=d;
    o.a+=k;o.b+=k;
    return o;
  }
  /* on into the file's own steps. The caret goes to the words the step
     changed, and stays where it is when it changed none. */
  function lbHistOn(back){
    if(!isLogbook()||!(back?undoStack:redoStack).length) return;
    /* (a page with no words has no place to name) */
    var c=lbCaretGet()||{a:0,ao:1e6,b:0,bo:1e6};
    flushTextEdits();lbSettleNow();histTyped();
    var had=lbWordsHad();
    if(back) undo(); else redo();
    /* (typed in again first: a column at rest draws its equations as
       maths, which has other letters) */
    var tx=lbTx();
    if(tx&&!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    var has=lbWordsHad(),at=lbChangedAt(had,has)||lbJoinedAt(had,has,c);
    lbCaretPut(at||c);
    if(at) lbCaretReveal();
  }
  /* draw the page again with the caret where it was and the column where
     it was */
  /* ...and its undo with it. Lifting the element out of the page for a
     moment can blur it, and a blur closes the box's undo journal (edStop):
     the journal it had goes back on once it is typed in again */
  function lbJournalBack(t,j){
    if(!t||!j||t.__jvJ===j) return;
    if(t.__jvJ) edStop(t);
    t.__jvJ=j;
    try{j.mo.observe(t,{subtree:true,childList:true,attributes:true,
      attributeOldValue:true,characterData:true,characterDataOldValue:true});}
    catch(e){}
  }
  /* Brings the caret into view. The browser does this as you type, but a
     redraw of the pages put the view back where the redraw had found it,
     so text typed after a page break could land out of sight. The stage
     is scrolled no further than it takes to show the caret; nothing moves
     when it is already on screen or when words are highlighted. `how`:
     'typed' when typing moved it, true with a new page begun. */
  function lbCaretReveal(how){
    var tx=lbTx();
    if(!tx||document.activeElement!==tx) return;
    /* (the line being typed may have a place of its own: 57q4) */
    if(how&&lbFocusTw()){lbFocusCentre();return;}
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return;
    var r=s.getRangeAt(0);
    var rr=r.getClientRects()[0]||r.getBoundingClientRect();
    if(!rr||(!rr.height&&!rr.top)){
      var pp=paraAt(tx,r.startContainer,r.startOffset);
      if(!pp) return;
      rr=pp.getBoundingClientRect();
    }
    var sr=stage.getBoundingClientRect(),pad=28,dy=0;
    /* a new page begun (Ctrl+Enter): the caret a third of the way down
       the view, with the page it starts in sight, not on the last line */
    if(how===true&&rr.bottom>sr.top+sr.height*0.7)
      dy=rr.top-(sr.top+sr.height*0.33);
    else if(rr.bottom>sr.bottom-pad) dy=rr.bottom-(sr.bottom-pad);
    else if(rr.top<sr.top+pad) dy=rr.top-(sr.top+pad);
    if(Math.abs(dy)<1) return;
    /* the scroll is the caret's, not one to settle on another page (54b) */
    if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
    stage.scrollTop+=dy;
  }
  /* The caret in a box on the page (a caption, a text box), as a function
     that puts it back once the page is drawn again: the pictures under a
     caption move as it grows by a line. Null with no box being typed in. */
  function lbBoxCaret(){
    var el=activeTextEditable(),sel=window.getSelection(),
      it=el&&!el.classList.contains('lb-tx')?el.closest('.an-item[data-idx]'):null,
      a=it&&((pres.slides[cur]||{}).annots||[])[+it.getAttribute('data-idx')];
    if(!a||!sel||!sel.rangeCount) return null;
    var r=sel.getRangeAt(0);
    if(!el.contains(r.startContainer)||!el.contains(r.endContainer)) return null;
    var o=runOffsets(el,r);
    return function(){
      var i=((pres.slides[cur]||{}).annots||[]).indexOf(a);
      if(i>=0) fontRunPut({idx:String(i),o:o});
    };
  }
  /* whether the column is open with no caret in it: the Format panel holds
     it while one of its fields has the focus (30b fmpHold) */
  function lbHeld(t){return !!(t&&t.__tfxHold&&document.activeElement!==t);}
  function lbRerender(reveal){
    var c=lbCaretGet(),t=lbTx(),j=t&&t.__jvJ,box=c?null:lbBoxCaret();
    /* Called again from inside a redraw (the settle after it moved a
       picture), the element is still the one being moved, with the
       caret lifted out of it for the moment. It is kept again, or the
       inner redraw would build a new one and the words' undo would be
       left on the old. The outer redraw puts the caret back. */
    var inner=!!(t&&t.__lbMoving),held=lbHeld(t);
    flushTextEdits();
    if((c||inner||held)&&t&&!t.__lbDead){lbKeepTx=t;t.__lbMoving=1;}
    var keep=svFromScroll;svFromScroll=true;
    try{renderSlide();}finally{svFromScroll=keep;lbKeepTx=null;}
    if(t&&!inner) delete t.__lbMoving;
    if(c){lbCaretPut(c);if(!(t&&t.__lbDead)) lbJournalBack(lbTx(),j);}
    if(c&&reveal) lbCaretReveal('typed');
    if(box) box();
  }
  /* a redraw of the page's layer (a zoom), with the column being typed in
     kept over it: the same element, its caret and its undo, as lbRerender
     keeps them. With no caret in the text the redraw is run as it is. */
  function lbKeeping(fn){
    var c=lbCaretGet(),t=lbTx(),j=t&&t.__jvJ;
    if(!(c||lbHeld(t))||!t||t.__lbDead){fn();return;}
    flushTextEdits();
    lbKeepTx=t;t.__lbMoving=1;
    try{fn();}finally{lbKeepTx=null;delete t.__lbMoving;}
    if(!c) return;
    lbCaretPut(c);
    lbJournalBack(lbTx(),j);
  }
  /* the page the caret is on, in the column */
  function lbCaretPage(){
    var c=(lbLive()||{})._lb,y=lbCaretDown();
    if(y==null) return -1;
    /* (in columns a row of them is a page: rows, not the layout's n) */
    return c.at0+Math.max(0,Math.min((c.rows||c.n)-1,
      Math.floor((y+1)/c.pitch)));
  }
  /* How far down the column the caret is, in the paper's px, or null. By
     its middle, as a line's page is (lbLines): on a page's first line the
     caret's top is a pixel above the page's start and would count for the
     previous page. */
  function lbCaretDown(){
    var d2=lbLive(),tx=lbTx();
    if(!d2||!tx||document.activeElement!==tx) return null;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return null;
    var r=s.getRangeAt(0).cloneRange();r.collapse(true);
    var rr=r.getClientRects()[0]||r.getBoundingClientRect();
    if(!rr||(!rr.height&&!rr.top)){
      var pp=paraAt(tx,r.startContainer,r.startOffset);
      if(!pp) return null;
      rr=pp.getBoundingClientRect();
    }
    return (rr.top+(rr.height||0)/2-tx.getBoundingClientRect().top)/d2._lb.k;
  }
  /* whether the caret's line is below the words of the last page */
  function lbPastFoot(){
    var c=(lbLive()||{})._lb,y=lbCaretDown();
    return y!=null&&y>((c.rows||c.n)-1)*c.pitch+c.bh;
  }
  /* go to page k with the caret and the column as they are (`still`: the
     page is where it was scrolled to, and stays there) */
  function lbGoPage(k,still){
    if(k<0||k===cur||k>=pres.slides.length) return;
    var c=lbCaretGet(),t=lbTx(),j=t&&t.__jvJ;
    flushTextEdits();
    if((c||lbHeld(t))&&t&&!t.__lbDead){lbKeepTx=t;t.__lbMoving=1;}
    var keep=svFromScroll;svFromScroll=true;
    try{go(k);}finally{svFromScroll=keep;lbKeepTx=null;}
    if(t) delete t.__lbMoving;
    if(c){lbCaretPut(c);if(!(t&&t.__lbDead)) lbJournalBack(lbTx(),j);}
    if(!c) return;
    /* (the caret put back is not the caret moved: lbFollowCaret) */
    if(still) clearTimeout(lbGoT); else lbCaretReveal();
  }
  /* The page the caret moved to becomes the page you are on. A caret that
     is out of view was put back after a redraw, not moved: the view stays
     where it was scrolled to. */
  function lbFollowCaret(){
    clearTimeout(lbGoT);
    lbGoT=setTimeout(function(){
      var s=window.getSelection();
      if(!s||!s.rangeCount||!s.isCollapsed) return;
      var k=lbCaretPage();
      if(k>=0&&k!==cur&&lbCaretSeen()) lbGoPage(k);
    },650);
  }
  function lbCaretSeen(){
    var s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null,
      q=r&&r.getClientRects()[0],v=stage.getBoundingClientRect();
    if(r&&!q){
      var p=paraAt(lbTx(),r.startContainer,r.startOffset);
      q=p&&p.getBoundingClientRect();
    }
    return !!q&&q.bottom>v.top&&q.top<v.bottom;
  }
  /* ---- the running text's keys and clicks ----------------------------- */
  function lbWire(d2,tx,idx){
    /* one click puts the caret where you clicked, as on paper */
    d2.addEventListener('click',function(e){
      if(lbFnClick(e)) return;      /* a note opens to type in */
      lbCmtClick(e);                /* highlighted words open their card */
      if(tool!=='select'||tx.isContentEditable) return;
      if(e.target.closest&&e.target.closest('.an-resize,.an-rot,.an-adj')) return;
      /* Opened, the words are drawn again, and an equation above the line
         pressed has another height until it is set: the caret is found from
         where that line's paragraph is then. */
      function at(x,y){
        var r=document.caretRangeFromPoint?document.caretRangeFromPoint(x,y):null;
        return r&&tx.contains(r.startContainer)?r:null;
      }
      var r0=at(e.clientX,e.clientY),
        p0=r0&&paraAt(tx,r0.startContainer,r0.startOffset),
        k=p0?paraEls(tx).indexOf(p0):-1,b0=p0&&p0.getBoundingClientRect();
      tx._beginEdit();
      try{
        var p1=paraEls(tx)[k],b1=p1&&p1.getBoundingClientRect(),
          r=b1&&at(e.clientX+b1.left-b0.left,e.clientY+b1.top-b0.top)
            ||at(e.clientX,e.clientY);
        if(r){
          var s=window.getSelection();s.removeAllRanges();s.addRange(r);}
      }catch(err){}
    });
    /* A picture on another page lies under the live column. The live
       page's box covers the whole column, so a press on another page's
       picture goes to that page, as a press on its margin does (54b), and
       picks the picture. */
    d2.addEventListener('mousedown',function(e){
      if(e.button!==0) return;
      if(e.target.closest&&e.target.closest('.lb-fnarea')){
        e.stopPropagation();return;}
      /* A picture behind the text lies under the words, which take every
         press. Alt+click on it, or a press on it where no letter is (a
         margin, between lines, past a line's end), picks it up. */
      var bh=lbBehindAt(d2,e.clientX,e.clientY);
      if(bh>=0&&(e.altKey||!lbOnWords(e.clientX,e.clientY))){
        e.preventDefault();e.stopPropagation();
        flushTextEdits();
        /* the keys are the picture's now (Delete, the arrows) */
        var fe=document.activeElement;
        if(fe&&tx.contains(fe)&&fe.blur) fe.blur();
        var bL=d2.parentNode,bS=pres.slides[cur];
        selectAnnot(bL,bh,false);
        /* (not Alt's drag, which copies) */
        startMove(bL,bS,bh,{clientX:e.clientX,clientY:e.clientY,
          preventDefault:function(){}});
        return;
      }
      var hit=lbObjectAt(e.clientX,e.clientY);
      if(hit<0) return;
      e.preventDefault();e.stopPropagation();
      flushTextEdits();
      if(typeof svGoTo==='function') svGoTo(hit,e.clientX,e.clientY);
    },true);
    lbColWire(d2);                  /* a table's column lines */
    lbRowWire(d2);                  /* and the lines under its rows */
    /* the text's own keys are wired once: the element moves from page to
       page with them */
    lbTrackWire(tx);                /* tracked changes */
    if(tx._lbWired) return;
    tx._lbWired=true;
    var endT=0,endGo=null;
    tx.addEventListener('keydown',function(e){
      /* End stops in front of a reference that ends the line (the browser
         keeps out of an atom): it goes on past it, before the next key */
      if(endGo) endGo();
      if(e.key==='End'&&!e.ctrlKey&&!e.metaKey&&!e.altKey){
        var sE=window.getSelection(),pE=sE&&sE.focusNode
          &&tx.contains(sE.focusNode)
          ?paraAt(tx,sE.focusNode,sE.focusOffset):null;
        endGo=function(){
          clearTimeout(endT);endGo=null;
          lbEndPastAtom(tx,e.shiftKey,pE);
        };
        endT=setTimeout(endGo,0);
      }
      /* Enter in a quote or a checklist (lbEnterBlock) */
      if(e.key==='Enter'&&!e.shiftKey&&!e.ctrlKey&&!e.metaKey&&!e.altKey
         &&!e.defaultPrevented&&lbEnterBlock(tx,e)) return;
      /* Backspace and Delete beside a gap reach the letter past it */
      lbGapKey(e,tx);
      /* a table row's own keys first */
      if(lbTblKey(e,tx)) return;
      /* the keys that move through the text (57h8) */
      if(lbMoveKey(e,tx)) return;
      if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey){
        e.preventDefault();e.stopPropagation();
        lbPageBreak(tx);
        return;
      }
      /* Word's key for a footnote */
      if((e.key==='f'||e.key==='F')&&e.ctrlKey&&e.altKey&&!e.shiftKey){
        e.preventDefault();e.stopPropagation();
        lbFnInsert();
        return;
      }
      /* and Word's for an endnote */
      if((e.key==='d'||e.key==='D')&&e.ctrlKey&&e.altKey&&!e.shiftKey){
        e.preventDefault();e.stopPropagation();
        lbEnInsert();
        return;
      }
      /* Word's keys for Heading 1, 2 and 3 */
      var hk=/^Digit([123])$/.exec(e.code||'');
      if(hk&&e.ctrlKey&&e.altKey&&!e.shiftKey&&!e.metaKey){
        e.preventDefault();e.stopPropagation();
        lbStyle('h'+hk[1]);
        return;
      }
      /* ...and Normal: Ctrl+Alt+0 beside them, and Word's Ctrl+Shift+N
         where the browser lets a page have it (Chrome keeps it for a
         private window) */
      if((e.code==='Digit0'&&e.ctrlKey&&e.altKey&&!e.shiftKey&&!e.metaKey)
         ||(e.code==='KeyN'&&e.ctrlKey&&e.shiftKey&&!e.altKey&&!e.metaKey)){
        e.preventDefault();e.stopPropagation();
        lbStyle('');
        return;
      }
      /* and Ctrl+Shift+G for Word count (the words button that is shown) */
      if(e.code==='KeyG'&&e.ctrlKey&&e.shiftKey&&!e.altKey&&!e.metaKey){
        var wcb=$('#sht-words');
        if(!(wcb&&wcb.offsetWidth)) wcb=$('#lb-count');
        if(wcb&&!wcb.offsetWidth) wcb=null;
        if(wcb){
          e.preventDefault();e.stopPropagation();
          wcb.click();
          return;
        }
      }
      /* A picture's own line is never merged. Backspace at the start of
         the line after it (or Delete at the end of the line before it)
         would merge into that line, which is not text: the browser would
         remove the line, the picture would wrap Square where it stood, and
         the words would run up beside it. An empty line beside it is
         deleted; from a line of words the picture is selected. */
      /* Nor is a table's row: the line beside it would run into a cell. */
      if(e.key==='Backspace'||e.key==='Delete'){
        var so=window.getSelection();
        if(so&&so.rangeCount&&so.isCollapsed){
          var ro=so.getRangeAt(0),po=paraAt(tx,ro.startContainer,ro.startOffset);
          var back=e.key==='Backspace';
          var nb=po&&(back?po.previousElementSibling:po.nextElementSibling);
          var atEdge=false;
          if(po&&nb&&nb.hasAttribute&&!po.hasAttribute('data-tbl')
             &&(nb.hasAttribute('data-obj')||nb.hasAttribute('data-tbl'))){
            if(back) atEdge=paraAtStart(po,ro.startContainer,ro.startOffset);
            else {
              var rest=document.createRange();
              rest.setStart(ro.startContainer,ro.startOffset);
              rest.setEnd(po,po.childNodes.length);
              atEdge=!String(rest.toString()).length;
            }
          }
          if(atEdge){
            e.preventDefault();e.stopPropagation();
            var other=back?po.nextElementSibling:po.previousElementSibling;
            if(paraEmpty(po)&&other&&other.tagName==='P'
               &&!other.hasAttribute('data-obj')
               &&!other.hasAttribute('data-tbl')){
              edOp(tx,function(){po.parentNode.removeChild(po);});
              var ix=paraEls(tx).indexOf(other);
              if(ix>=0){
                if(back) lbCaretTo(ix,0);
                else {
                  var rr=document.createRange();rr.selectNodeContents(other);
                  rr.collapse(false);so.removeAllRanges();so.addRange(rr);
                }
              }
              if(tx.__jvSoon) tx.__jvSoon();
              lbSettleSoon(0);
            }
            /* beside a picture, a line of words picks the picture up */
            else if(nb.hasAttribute('data-obj'))
              lbPickInLine(nb.getAttribute('data-obj'));
            return;
          }
          if(lbEmptyLineOut(tx,po,nb,back,ro)){
            e.preventDefault();e.stopPropagation();return;}
        }
      }
      /* Backspace at the start of a paragraph that begins a page: the
         break goes first, as Word's does */
      if(e.key==='Backspace'&&!e.ctrlKey){
        var s=window.getSelection();
        if(!s||!s.rangeCount||!s.isCollapsed) return;
        var r=s.getRangeAt(0),p=paraAt(tx,r.startContainer,r.startOffset);
        if(p&&p.getAttribute('data-pb')==='1'
           &&paraAtStart(p,r.startContainer,r.startOffset)){
          e.preventDefault();e.stopPropagation();
          edOp(tx,function(){p.removeAttribute('data-pb');
            p.removeAttribute('data-pbe');});
          if(tx.__jvSoon) tx.__jvSoon();
          lbSettleSoon(0);
        }
        /* and at the start of a table's caption: its number, then the line */
        else if(p&&p.getAttribute('data-st')==='tcap'
           &&paraAtStart(p,r.startContainer,r.startOffset)){
          e.preventDefault();e.stopPropagation();
          paraEdit(tx,[p],function(q){q.st='';});
          lbSettleSoon(0);
        }
      }
    },true);
    tx.addEventListener('input',function(e){
      /* Enter after a heading gives normal text, and a break or a split's
         mark stays with the first half only */
      if(e.inputType==='insertParagraph'){
        var s=window.getSelection();
        var r=s&&s.rangeCount?s.getRangeAt(0):null;
        var p=r?paraAt(tx,r.startContainer,r.startOffset):null;
        var prev=p&&p.previousElementSibling;
        if(p&&prev){
          if(p.getAttribute('data-pb')==='1'&&prev.getAttribute('data-pb')==='1')
            p.removeAttribute('data-pb');
          p.removeAttribute('data-cont');
          p.removeAttribute('data-ph');   /* one paragraph's prompt */
          if(LB_HEADS[p.getAttribute('data-st')]&&paraEmpty(p))
            p.removeAttribute('data-st');
          /* a table has one caption: the half with the words, or the first */
          if(p.getAttribute('data-st')==='tcap'&&prev.getAttribute('data-st')==='tcap')
            (paraEmpty(prev)&&!paraEmpty(p)?prev:p).removeAttribute('data-st');
          /* a drop cap belongs to one paragraph, the one its letter is in */
          if(p.hasAttribute('data-dc')&&prev.hasAttribute('data-dc'))
            (paraEmpty(prev)&&!paraEmpty(p)?prev:p).removeAttribute('data-dc');
          /* a label belongs to one heading or equation: the half with no
             words in it does not keep the copy Enter made */
          var lp=p.getAttribute('data-lbl');
          if(lp&&lp===prev.getAttribute('data-lbl')){
            if(paraEmpty(p)||!paraEmpty(prev)) p.removeAttribute('data-lbl');
            else prev.removeAttribute('data-lbl');
          }
          /* nor is the half with no formula a numbered equation */
          [p,prev].forEach(function(q){
            if(q.hasAttribute('data-eqn')&&!paraEqnOk(null,q))
              q.removeAttribute('data-eqn');
            if(q.hasAttribute('data-eqno')&&!q.hasAttribute('data-lbl')
               &&!q.hasAttribute('data-eqn')) refEqPut(q,'','');
          });
        }
        /* a checklist's next line: its box, in a step of its own after this
           one */
        if(tx._lbBox) Promise.resolve().then(tx._lbBox);
        tx._lbBox=null;
      }
      /* an empty line that starts a page, marked as it is typed in or
         emptied (lbPbMark) */
      lbPbMark(tx);
      lbDcFit(tx);
      /* a footnote's mark redrawn by the editor is an atom again */
      lbFnDecorate(tx);
      lbEnDecorate(tx);
      /* and a table row keeps its cells */
      if(tx.querySelector('p[data-tbl]')){
        if(lbTblNorm(tx)) paraDecorate(tx);
        lbTblDress(tx);
        lbTpDress(tx);
        var tAt=lbTblAt();
        if(tAt&&lbTblTall(tx,(tx.closest('.lb-body')||{})._lb)) lbTblSync();
      }
      /* the lines across a picture jump it again, before the page is
         painted */
      var bd=tx.closest('.lb-body');
      if(bd&&(bd._lbBoth&&bd._lbBoth.length||tx.querySelector('lb-gap')))
        lbGaps(bd,true);
      /* A line past the foot of the last page is on no page, and out of
         the window: its page is made now, not when the typing rests. */
      lbSettleSoon(lbPastFoot()?0:null);
      /* a folded group's pop-up is not left open over the line typed */
      $$('.rbn-foldmenu:not([hidden])',deckEl).forEach(overlayHide);
    });
    /* typing in it selects its box, so the ribbon's text tools (the
       font, its size and colour, bold) are the ones on show */
    tx.addEventListener('focus',function(){
      lbFnDecorate(tx);
      var layer=tx._lbLayer;
      if(selAnnot!==idx&&layer&&layer.isConnected) selectAnnot(layer,idx);
      lbFollowCaret();
    });
    tx.addEventListener('keyup',function(){lbFollowCaret();});
    tx.addEventListener('mouseup',function(){lbFollowCaret();});
  }
  /* Enter leaves a quote from an empty line of it, as it leaves a list,
     and an empty caption of a table.
     After a checklist line the new line has its box, and Enter on a line
     that is only a box takes the box off and ends the checklist. True when
     the key was taken here. */
  function lbEnterBlock(tx,e){
    tx._lbBox=null;
    var s=window.getSelection();
    if(!s||!s.rangeCount||!s.isCollapsed) return false;
    var r=s.getRangeAt(0),p=paraAt(tx,r.startContainer,r.startOffset);
    if(!p) return false;
    if(/^(quote|tcap)$/.test(p.getAttribute('data-st')||'')&&paraEmpty(p)){
      e.preventDefault();e.stopImmediatePropagation();
      paraEdit(tx,[p],function(q){q.st='';});
      return true;
    }
    var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),n=null,k;
    while((k=w.nextNode())) if(k.nodeValue.length){n=k;break;}
    if(!n||!/^[\u2610\u2611]/.test(n.nodeValue)) return false;
    if(!String(p.textContent||'').replace(/^[\u2610\u2611]/,'').trim()){
      e.preventDefault();e.stopImmediatePropagation();
      edOp(tx,function(){
        n.nodeValue=n.nodeValue.replace(/^[\u2610\u2611]\s?/,'');
      });
      if(tx.__jvSoon) tx.__jvSoon();
      return true;
    }
    /* the line made by this Enter gets its box once it is there, which
       the input says: on a timer it would come after the next key when the
       page is busy */
    tx._lbBox=function(){
      var s2=window.getSelection();
      if(!s2.rangeCount) return;
      var r2=s2.getRangeAt(0),p2=paraAt(tx,r2.startContainer,r2.startOffset);
      if(!p2||p2===p||/^[\u2610\u2611]/.test(String(p2.textContent||'')))
        return;
      var t=document.createTextNode(LB_CHK_OPEN+' ');
      edOp(tx,function(){p2.insertBefore(t,p2.firstChild);});
      var r3=document.createRange();r3.setStart(t,2);r3.collapse(true);
      s2.removeAllRanges();s2.addRange(r3);
      if(tx.__jvSoon) tx.__jvSoon();
    };
    return false;
  }
  /* the caret (or, with Shift, the end of the highlight) right in front of
     an atom the caret steps over -- a reference, a citation -- goes past it.
     `from` is the paragraph End was pressed in: a note's mark at its end can
     send the browser on to the next one, and the caret comes back */
  function lbEndPastAtom(tx,ext,from){
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount) return;
    var n=sel.focusNode,o=sel.focusOffset,nx=null;
    if(!n||!tx.contains(n)) return;
    if(from&&from.parentNode===tx&&!from.contains(n)){
      var end=from.childNodes.length;
      if(end&&from.lastChild.nodeName==='BR') end--;
      if(ext) sel.extend(from,end); else sel.collapse(from,end);
      return;
    }
    if(n.nodeType===3){
      if(o<n.length) return;
      var up=n;nx=n.nextSibling;
      while(!nx&&up.parentNode&&up.parentNode!==tx
            &&up.parentNode.tagName!=='P'){up=up.parentNode;nx=up.nextSibling;}
    } else nx=n.childNodes[o];
    if(!nx||nx.nodeType!==1||nx.getAttribute('contenteditable')!=='false')
      return;
    var p=nx.parentNode,k=Array.prototype.indexOf.call(p.childNodes,nx)+1;
    if(ext) sel.extend(p,k); else sel.collapse(p,k);
  }
  /* the live page's picture behind its text at the point, the top one, or
     -1 */
  function lbBehindAt(body,x,y){
    var L=body&&body.parentNode;
    if(!L||!L.querySelectorAll) return -1;
    var its=$$('.an-item.lb-behind[data-idx]',L);
    for(var j=its.length-1;j>=0;j--){
      var r=its[j].getBoundingClientRect();
      if(x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom)
        return +its[j].getAttribute('data-idx');
    }
    return -1;
  }
  /* whether a letter of the text is at the point */
  function lbOnWords(x,y){
    var r=null;
    try{r=document.caretRangeFromPoint?document.caretRangeFromPoint(x,y)
      :null;}catch(err){r=null;}
    var n=r&&r.startContainer;
    if(!n||n.nodeType!==3||!n.length) return false;
    var o=Math.min(r.startOffset,n.length-1),k,rg=document.createRange();
    for(k=Math.max(0,o-1);k<=o;k++){
      rg.setStart(n,k);rg.setEnd(n,k+1);
      var b=rg.getBoundingClientRect();
      if(x>=b.left-1&&x<=b.right+1&&y>=b.top&&y<=b.bottom) return true;
    }
    return false;
  }
  /* the page whose picture (not the live one) holds an object at the
     point, or -1 */
  function lbObjectAt(x,y){
    if(typeof svSlots==='undefined') return -1;
    var els=document.elementsFromPoint(x,y);
    for(var i=0;i<els.length;i++){
      var e=els[i];
      if(e.closest&&e.closest('.lb-body')) continue;
      var pic=e.closest&&e.closest('.sv-pic');
      if(!pic) continue;
      /* The page's picture is inert, so its objects are never the
         element at a point: each one's box is asked, the top one first.
         One behind the text leaves the press to the words. */
      var its=$$('.an-item[data-idx]',pic),on=false;
      for(var j=its.length-1;j>=0&&!on;j--){
        var it=its[j];
        if(it.closest('.lb-body')||it.classList.contains('lb-behind')) continue;
        var r=it.getBoundingClientRect();
        on=x>=r.left&&x<=r.right&&y>=r.top&&y<=r.bottom;
      }
      if(!on) return -1;
      for(var k=0;k<svSlots.length;k++)
        if(svSlots[k]&&svSlots[k].el===pic) return k;
      return -1;
    }
    return -1;
  }
  /* ---- the ribbon's doors ----------------------------------------------- */
  function lbEditor(){
    var ae=activeTextEditable();
    return (ae&&ae.classList.contains('lb-tx'))?ae:null;
  }
  /* the caret in the running text, putting it there when it is not (where
     it last was, else at the start) -- the doors act on what you are
     writing, as a word processor's always do */
  function lbEnsureEditor(){
    var tx=lbEditor();
    if(tx) return tx;
    var t2=lbTx();
    if(!t2) return null;
    if(!lbCaretLast()) t2._beginEdit();
    return lbTx();
  }
  function lbPageBreak(tx){
    tx=tx||lbEnsureEditor();
    if(!tx) return;
    var s=window.getSelection();
    if(!s||!s.rangeCount) return;
    /* on an empty line the line itself starts the page, and so does the
       paragraph when the caret is at its start (a split there would leave
       an empty heading, with a number, on the page before); elsewhere the
       paragraph is split at the caret, as Enter splits it */
    var r0=s.getRangeAt(0),p0=s.isCollapsed?paraAt(tx,r0.startContainer,r0.startOffset):null;
    var whole=!!p0&&(paraEmpty(p0)||(!!p0.previousElementSibling
      &&!p0.hasAttribute('data-pb')&&!p0.hasAttribute('data-tbl')
      &&paraAtStart(p0,r0.startContainer,r0.startOffset)));
    /* the split and the break are one step of Ctrl+Z */
    edOp(tx,function(){
      if(!whole){
        lbSelOut(tx);
        document.execCommand('insertParagraph');
      }
      var r=s.getRangeAt(0),p=paraAt(tx,r.startContainer,r.startOffset);
      if(!p) return;
      p.setAttribute('data-pb','1');
      p.removeAttribute('data-cont');
      if(LB_HEADS[p.getAttribute('data-st')]&&paraEmpty(p))
        p.removeAttribute('data-st');
      lbPbMark(tx);
    });
    paraDecorate(tx);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    /* the caret is on the new page now: so is the view, once the pages
       have settled (a break is put in by this code, not typed, so the
       browser does not bring the caret into view for it) */
    [60,260].forEach(function(ms){
      setTimeout(function(){lbCaretReveal(true);},ms);});
  }
  /* the words highlighted, which a break goes in place of: deleted, or
     marked so with changes tracked, the caret after them */
  function lbSelOut(tx){
    var s=window.getSelection();
    if(s.isCollapsed) return;
    if(!lbTrackOn()){paraDelSel(tx);return;}
    var r=s.getRangeAt(0).cloneRange();
    lbTrackDelRange(tx,r);lbTrackMerge(tx);
    r.collapse(false);
    s.removeAllRanges();s.addRange(r);
  }
  /* A paragraph's style: Normal, Title, Subtitle, Heading 1-3, Quote. A
     heading has no bullet. */
  var LB_STYLES=[['','Normal'],['title','Title'],['subtitle','Subtitle'],
    ['h1','Heading 1'],['h2','Heading 2'],['h3','Heading 3'],
    ['quote','Quote'],['pre','Code block']];
  function lbStyle(st){
    /* a note's words being typed in, as a logbook's (59b) */
    var jt=typeof jnTxEl==='function'?jnTxEl():null;
    /* ...and on a notes page with none being written, a new note in that
       style, as a logbook's style puts the caret in its words */
    if(!jt&&typeof isNotesPage==='function'&&isNotesPage()){
      if(typeof jnPageB!=='undefined'&&jnPageB&&!jnPageB.take){
        jnPageB.takeOpen('text');
        setTimeout(function(){if(jnTxEl()) lbStyle(st);},60);
      }
      return;
    }
    if(!jt&&!lbEnsureEditor()) return;
    /* pressed again in a code block, the lines are ordinary */
    var tx0=jt||lbEditor();
    if(st==='pre'&&tx0){
      var ps0=paraTouched(tx0,true);
      if(ps0.length&&ps0.every(paraIsCode)) st='';
    }
    paraCmd(function(p){
      p.st=st||'';
      if(LB_HEADS[st]||st==='pre'){p.list='';p.lvl=0;p.start=0;}
      if(st==='pre'){p.al='';delete p.lh;delete p.sb;delete p.sa;delete p.dc;}
    });
    lbStyleSync();
    if(!jt) lbSettleSoon(0);
  }
  /* the style the caret's paragraph has, pressed on the ribbon */
  function lbStyleSync(){
    var tx=(typeof jnTxEl==='function'&&jnTxEl())||lbEditor(),st=null;
    if(tx){
      var ps=paraTouched(tx,true);
      if(ps.length){
        st=ps[0].getAttribute('data-st')||'';
        if(!ps.every(function(p){return (p.getAttribute('data-st')||'')===st;}))
          st=null;
      }
    }
    $$('.lb-st',deckEl).forEach(function(b){
      b.setAttribute('aria-pressed',String(st!==null&&b.dataset.st===st));});
    $$('.lb-stm',deckEl).forEach(function(b){
      b.setAttribute('aria-pressed',String(st!==null&&b.dataset.st===st));});
  }
  /* alignment, a paragraph at a time in the running text */
  function lbAlign(al){
    /* and a note's words, a paragraph at a time, as here */
    var tx=lbEditor()||(typeof jnTxEl==='function'?jnTxEl():null);
    if(!tx) return false;
    var v={left:'',center:'c',right:'r',justify:'j'}[al];
    if(v==null) return false;
    /* in a table, the cells' words */
    if(lbTblPick()) return lbTblAlign(v||'l');
    paraCmd(function(p){p.al=v;});
    return true;
  }
  /* ---- Line and paragraph spacing (Word's) ----------------------------- */
  var LB_LHS=[[0,'Normal'],[1,'1.0'],[1.15,'1.15'],[1.5,'1.5'],[2,'2.0'],
    [2.5,'2.5'],[3,'3.0']];
  var LB_PTS=[0,3,6,8,10,12,18,24,36,48];
  function lbSpacing(k,v){
    if(!lbEnsureEditor()) return;
    paraCmd(function(p){
      if(k==='lh'){if(v) p.lh=v; else delete p.lh;}
      else if(k==='sb'||k==='sa'){
        if(v===''||v==null) delete p[k]; else p[k]=+v;}
      else if(k==='add-sb') p.sb=12;
      else if(k==='rm-sb') p.sb=0;
      else if(k==='add-sa') p.sa=8;
      else if(k==='rm-sa') p.sa=0;
    });
    lbSpacingSync();
    lbSettleSoon(0);
  }
  function lbSpacingSync(){
    var tx=lbEditor(),at=null;
    if(tx){
      var ps=paraTouched(tx,true);
      if(ps.length) at=paraAttrs(ps[0]);
    }
    var lh=at&&at.lh?at.lh:0;
    var t=$('#lb-lh-t');
    if(t){
      var nm='Line spacing';
      LB_LHS.forEach(function(e){if(e[0]===lh&&lh) nm='Line spacing '+e[1];});
      if(t.textContent!==nm) t.textContent=nm;
    }
    $$('#lb-lh-menu .dc-mi[data-lh]').forEach(function(b){
      b.setAttribute('aria-checked',String(+b.dataset.lh===lh));});
    [['#lb-sb','sb'],['#lb-sa','sa']].forEach(function(e){
      var s=$(e[0]);
      if(!s) return;
      var v=(at&&at[e[1]]!=null)?String(at[e[1]]):'';
      if(v&&!s.querySelector('option[value="'+v+'"]')){
        var o=document.createElement('option');o.value=v;o.textContent=v+' pt';
        s.appendChild(o);
      }
      if(s.value!==v) s.value=v;
    });
  }
  function lbSpacingBoot(){
    var b=$('#lb-lh'),m=$('#lb-lh-menu');
    if(b&&m){
      LB_LHS.forEach(function(e){
        var it=document.createElement('button');it.type='button';
        it.className='dc-mi';it.dataset.lh=String(e[0]);
        it.setAttribute('role','menuitemradio');
        it.textContent=e[0]?e[1]:'Normal (the style’s)';
        it.addEventListener('mousedown',function(ev){ev.preventDefault();});
        it.addEventListener('click',function(){
          overlayHide(m);b.setAttribute('aria-expanded','false');
          lbSpacing('lh',e[0]);});
        m.appendChild(it);
      });
      [['add-sb','Add space before paragraph'],['rm-sb','Remove space before paragraph'],
       ['add-sa','Add space after paragraph'],['rm-sa','Remove space after paragraph']]
        .forEach(function(e,i){
          if(!i) menuHead(m,'space before and after');
          var it=document.createElement('button');it.type='button';
          it.className='dc-mi';it.textContent=e[1];
          it.addEventListener('mousedown',function(ev){ev.preventDefault();});
          it.addEventListener('click',function(){
            overlayHide(m);b.setAttribute('aria-expanded','false');
            lbSpacing(e[0]);});
          m.appendChild(it);
        });
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        lbSpacingSync();
        if(m.hidden){overlayShow(b,m);b.setAttribute('aria-expanded','true');
          floatMenu(b,m);}
        else{overlayHide(m);b.setAttribute('aria-expanded','false');}
      });
    }
    [['#lb-sb','sb'],['#lb-sa','sa']].forEach(function(e){
      var s=$(e[0]);
      if(!s) return;
      var o=document.createElement('option');o.value='';o.textContent='Normal';
      s.appendChild(o);
      LB_PTS.forEach(function(v){
        var o2=document.createElement('option');o2.value=String(v);
        o2.textContent=v+' pt';s.appendChild(o2);
      });
      s.addEventListener('change',function(){lbSpacing(e[1],s.value);});
    });
  }
  /* margins: the boxes of the pages of the section the caret is in, or
     of every page (Layout's This section / Whole logbook, 57h7), and the
     text laid out again */
  function lbSetMargins(m){
    lbFileBefore();
    var v={t:m.t,r:m.r,b:m.b,l:m.l};
    if(typeof lbSpScope==='function'&&lbSpScope()==='sec') lbSpSetM(lbLiveKey(),v);
    else {
      pres.lbm=v;
      if(typeof lbSpPut==='function')
        lbSecList().forEach(function(r){lbSpPut(r.id,{m:null});});
    }
    lbEnsure();
    markDirty();
    lbRelayoutAll();
    lbRerender();
    lbMarginsSync();
  }
  function lbMarginsSync(){
    var m=lbMarg(),hit='';
    LB_MARGINS.forEach(function(e){
      var v=e[1];
      if(v.t===m.t&&v.r===m.r&&v.b===m.b&&v.l===m.l) hit=e[0];});
    var t=$('#lb-margins-t');
    if(t) t.textContent=hit?('Margins: '+hit):'Margins: Custom';
  }
  /* portrait or landscape: the paper of the page on screen, turned */
  function lbOrient(land){
    var base=lbPaperOf();
    if(base){lbPaper(base,land);return;}
    var mm=pageOf().mm,a=Math.min(mm[0],mm[1]),b=Math.max(mm[0],mm[1]);
    lbPaperSet(land?pageOwnId(b,a):pageOwnId(a,b));
  }
  /* which paper the page on screen is on, either way up ('' for a size
     of its own) */
  function lbPaperOf(){
    var mm=pageOf().mm,hit='';
    LB_PAPERS.forEach(function(e){
      if(!hit&&((Math.abs(mm[0]-e[3])<0.6&&Math.abs(mm[1]-e[4])<0.6)
         ||(Math.abs(mm[0]-e[4])<0.6&&Math.abs(mm[1]-e[3])<0.6))) hit=e[0];});
    return hit;
  }
  /* the paper size, on Layout beside Margins (Word's Size): [key, name,
     size, width, height in mm] */
  var LB_PAPERS=[['a4','A4','21 \u00d7 29.7 cm',210,297],
    ['a5','A5','14.8 \u00d7 21 cm',148,210],
    ['a3','A3','29.7 \u00d7 42 cm',297,420],
    ['b5','B5','17.6 \u00d7 25 cm',176,250],
    ['lt','Letter','21.59 \u00d7 27.94 cm (US)',215.9,279.4],
    ['lg','Legal','21.59 \u00d7 35.56 cm (US)',215.9,355.6],
    ['tb','Tabloid','27.94 \u00d7 43.18 cm (US)',279.4,431.8]];
  function lbPaperName(base){
    for(var i=0;i<LB_PAPERS.length;i++)
      if(LB_PAPERS[i][0]===base) return LB_PAPERS[i][1];
    return 'Custom';
  }
  /* paper `base`'s page id one way up: A4 and Letter are page presets,
     the others a size of their own in mm (pageOwn) */
  function lbPaperId(base,land){
    if(base==='a4'||base==='lt') return base+(land?'l':'p');
    var e=null;
    LB_PAPERS.forEach(function(x){if(x[0]===base) e=x;});
    if(!e) return land?'a4l':'a4p';
    return land?pageOwnId(e[4],e[3]):pageOwnId(e[3],e[4]);
  }
  function lbPaper(base,land){lbPaperSet(lbPaperId(base,land));}
  /* `n`, a share of an A4 page's height, as the share of this logbook's
     own page that is the same size in points */
  function lbPt(n){
    return Math.round(n*297/pageById(pres&&pres.page).mm[1]*1000)/1000;
  }
  /* the whole logbook goes onto other paper: a text size is a share of the
     page's height, so each is stated again to stay the size it is in
     points, as in Word */
  function lbPaperPts(from,to){
    var k=pageById(from).mm[1]/pageById(to).mm[1];
    if(!isFinite(k)||Math.abs(k-1)<0.001) return;
    function put(o,def){
      if(!o||typeof o!=='object'||(o.size==null&&def==null)) return;
      o.size=Math.round((+o.size||def)*k*1000)/1000;
    }
    pres.slides.forEach(function(s){(s.annots||[]).forEach(function(a){
      if(a) put(a,a.flow?LB_SIZE:null);});});
    ['head','foot'].forEach(function(w){
      var v=pres[w];
      if(!v||typeof v!=='object') return;
      put(v,1.15);put(v.first);put(v.even);
    });
  }
  /* the paper of the section the caret is in, or of every page */
  function lbPaperSet(id){
    lbFileBefore();
    if(typeof lbSpScope==='function'&&lbSpScope()==='sec') lbSpSetPg(lbLiveKey(),id);
    else {
      lbPaperPts(pres.page,id);
      pres.page=id;
      pres.slides.forEach(function(s){delete s.page;});
      if(typeof lbSpPut==='function')
        lbSecList().forEach(function(r){lbSpPut(r.id,{pg:null});});
    }
    lbEnsure();
    markDirty();
    lbRelayoutAll();
    lbRerender();
    lbOrientSync();
  }
  /* ---- Fonts for the whole logbook ----
     Design › Fonts: one typeface for every page's words and one for its
     headings (Title to Heading 3), kept on the logbook (`lbfont`), so a
     page added later has them too. Picking the words' typeface clears a
     page's own. One step of Undo. */
  function lbFontSet(k,v){
    lbFileBefore();
    var f={};
    if(pres.lbfont) Object.keys(pres.lbfont).forEach(function(x){
      f[x]=pres.lbfont[x];});
    if(v) f[k]=v; else delete f[k];
    if(f.t||f.h) pres.lbfont=f; else delete pres.lbfont;
    if(k==='t') pres.slides.forEach(function(s){
      (s.annots||[]).forEach(function(a){if(a.flow) delete a.font;});});
    markDirty();
    lbRelayoutAll();
    lbRerender();
    lbFontSync();
    toast((k==='h'?'Headings':'The words')+' are in '
      +(v?fontLabel(v):(k==='h'?'the words’ typeface':'the default typeface'))
      +' on every page');
  }
  function lbFontSync(){
    var f=pres.lbfont||{};
    var t=$('#lb-font-t'),h=$('#lb-hfont-t');
    if(t) t.textContent=f.t?fontLabel(f.t):'Default';
    if(h) h.textContent=f.h?fontLabel(f.h):'As the words';
  }
  function lbFontBoot(){
    [['t','#lb-font','#lb-font-menu','Default'],
     ['h','#lb-hfont','#lb-hfont-menu','As the words']].forEach(function(x){
      var b=$(x[1]),m=$(x[2]);
      if(!b||!m) return;
      [{id:'',label:x[3],css:''}].concat(FONTS).forEach(function(fo){
        var r=document.createElement('button');r.type='button';
        r.className='dc-mi lb-mi lb-tickmi';r.dataset.font=fo.id;
        r.setAttribute('role','menuitemradio');
        r.textContent=fo.label;
        if(fo.css) r.style.fontFamily=fo.css;
        r.addEventListener('click',function(){
          overlayHide(m);b.setAttribute('aria-expanded','false');
          lbFontSet(x[0],fo.id);});
        m.appendChild(r);
      });
      b.addEventListener('click',function(e){
        e.stopPropagation();
        var open=m.hidden;
        if(open){
          var now=(pres.lbfont||{})[x[0]]||'';
          $$('.dc-mi[data-font]',m).forEach(function(r){
            r.setAttribute('aria-checked',String(r.dataset.font===now));});
          overlayShow(b,m);b.setAttribute('aria-expanded','true');
          /* the list of fonts is taller than a small window */
          floatMenu(b,m);
        } else {overlayHide(m);b.setAttribute('aria-expanded','false');}
      });
    });
  }
  function lbOrientSync(){
    var land=pageOf().aw>pageOf().ah;
    var p=$('#lb-portrait'),l=$('#lb-landscape');
    if(p) p.setAttribute('aria-pressed',String(!land));
    if(l) l.setAttribute('aria-pressed',String(land));
    var t=$('#lb-size-t');
    if(t) t.textContent='Size: '+lbPaperName(lbPaperOf());
  }
  /* how an object wraps: the Object tab's group on a logbook */
  function lbWrapSet(w){
    var s=pres.slides[cur];
    var idxs=selSet.length?selSet.slice():[selAnnot];
    var any=false;
    idxs.forEach(function(i){
      var o=typeof i==='number'&&s.annots[i];
      if(!o||o.flow) return;
      any=true;
    });
    if(!any) return;
    /* in line with the text, or out of it */
    if(w==='inline'){lbObjWrapInline();return;}
    var s0=pres.slides[cur],a0=s0&&typeof selAnnot==='number'?s0.annots[selAnnot]:null;
    /* out of its line and wrapped are one undo step: the history settled
       first, then both changes, then one step */
    var out=!!(a0&&a0.wrap==='inline'&&w.indexOf('side:')!==0);
    if(out){histSettle();lbObjOutOfLine(a0);}
    fmtApply(function(o){
      if(o.flow) return;
      if(w.indexOf('side:')===0){
        var sd=w.slice(5);
        if(sd) o.wside=sd; else delete o.wside;
        if(lbWrapOf(o)!=='square') o.wrap='square';
      } else o.wrap=w;
    },out);
    if(out) markDirty();
    lbWrapSync();
    lbSettleSoon(0);
  }
  function lbWrapSync(){
    var g=$('#lb-wrapgrp');
    if(!g) return;
    var s=pres.slides[cur],o=s&&s.annots&&typeof selAnnot==='number'
      ?s.annots[selAnnot]:null;
    var on=!!(isLogbook()&&o&&!o.flow);
    /* the styles are the words': with an object selected they would change
       a paragraph that is out of sight */
    $$('.rbn-lbstyles .lb-st,#lb-stmore',deckEl).forEach(function(b){
      if(b.disabled!==on) b.disabled=on;});
    /* a caption goes where its picture goes */
    if(on&&o.capOf&&capTargetOf(s,o)) on=false;
    var w=on?lbWrapOf(o):'';
    $$('.lb-wrap',g).forEach(function(b){
      b.hidden=!on;
      b.setAttribute('aria-pressed',String(on&&b.dataset.wrap===w));});
    var sd=$('#lb-wside');
    if(sd){
      sd.hidden=!on;
      sd.disabled=!on||w!=='square';
      sd.value=on?(o.wside||''):'';
    }
  }
  /* ---- the words -------------------------------------------------------- */
  /* every section's words, in order */
  function lbAllText(skip){
    return lbSecList().map(function(r){
      if(skip!=null&&r.id===skip) return '';
      return textPage(lbFlowOf(r.id),0).t||'';
    }).filter(function(t){return t;}).join(String.fromCharCode(10));
  }
  function lbWordsIn(t){return (String(t||'').match(/[^\s]+/g)||[]).length;}
  /* (the count itself is 57h6-logbook-word-count.js) */
  /* ---- The Navigation pane (Word's) ----
     Where the slide strip is in a presentation. It has two tabs, as
     Word's pane has: Pages, the strip itself (every page a thumbnail,
     under its section's heading, folded and moved as a presentation's
     are), and Headings, the document's headings indented by level (under
     their section's name when there are several), a click going to one.
     Built from the running text each time it is shown or the text
     changes, never stored. */
  var lbNavTab='pages';
  var LB_NAVTAB_KEY='junoview:deck:lbnavtab';
  function lbNavBoot(){
    lbNavTab=lsGet(LB_NAVTAB_KEY)==='heads'?'heads':'pages';
  }
  function lbNavEl(){
    var el=$('#lb-nav');
    if(el) return el;
    el=document.createElement('nav');
    el.id='lb-nav';el.className='dc-block lb-nav';
    el.setAttribute('aria-label','Navigation');
    var h=document.createElement('div');h.className='lb-nav-h';
    h.setAttribute('role','tablist');
    [['pages','Pages','See every page'],
     ['heads','Headings','See every heading']]
      .forEach(function(t){
        var b=document.createElement('button');b.type='button';
        b.className='lb-nav-tab';b.dataset.navtab=t[0];
        b.setAttribute('role','tab');b.title=t[2];
        b.textContent=t[1];
        b.addEventListener('click',function(){lbNavTabSet(t[0]);});
        h.appendChild(b);
      });
    /* the dock's two buttons, as every panel's title row has them */
    var acts=document.createElement('span');
    acts.className='pane-head-actions';
    acts.innerHTML='<button class="dbtn dock-auto" type="button"'
      +' data-dock-auto="film" title="Hide this side until you point at its'
      +' tabs">Auto-hide</button><button class="dbtn dc-icon dock-shut"'
      +' type="button" data-dock-shut="film" aria-label="Collapse"'
      +' title="Collapse to its tab">'+bic('chevs')+'</button>';
    h.appendChild(acts);
    var list=document.createElement('div');list.className='lb-nav-list';
    lbNavFootWire(el);   /* the pane: the blank space under the rows too */
    /* the Headings tab's own tick: each paragraph's first sentence */
    var opt=document.createElement('label');opt.className='lb-nav-opt';
    opt.title='List the first sentence of every paragraph';
    var ck=document.createElement('input');ck.type='checkbox';
    ck.className='lb-nav-first';ck.checked=lbFirstOn();
    ck.addEventListener('change',function(){
      lsSet(LB_FIRST_KEY,ck.checked?'on':'',true);
      lbNavSig='';lbNavSync();
    });
    opt.appendChild(ck);
    opt.appendChild(document.createTextNode(' First sentences'));
    el.appendChild(h);el.appendChild(opt);el.appendChild(list);
    /* its keys are its own (the arrows, Enter), but the file's still reach
       the file: undo, redo, save */
    el.addEventListener('keydown',function(e){
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^[zZyY]$/.test(e.key)) return;
      keysHeld(e);
    });
    var col=$('#deck-create')||deckEl,film=col.querySelector('.dc-film');
    if(film) col.insertBefore(el,film); else col.appendChild(el);
    return el;
  }
  function lbNavTabSet(t){
    lbNavTab=t==='heads'?'heads':'pages';
    lsSet(LB_NAVTAB_KEY,lbNavTab==='heads'?'heads':'',true);
    lbNavSig='';
    lbNavSync();
    if(lbNavTab==='pages'&&typeof renderFilm==='function') renderFilm();
  }
  function lbNavToggle(on){
    /* (the column coming or going fits the pages to the room again) */
    dockToggle('film',on);
    var d2=lbLive();
    if(d2){lbPitch=lbMeasurePitch()||lbPitch;d2._lb.pitch=lbPitch/d2._lb.k;lbFloat(d2);}
  }
  /* the headings of every section: [{key, i, st, t, sec}] -- the live
     section's read off its column, where the words are now */
  function lbHeadings(){
    var out=[],live=lbTx(),secs=lbSecList();
    secs.forEach(function(r){
      var ps;
      if(live&&live._lbKey===r.id)
        ps=paraEls(live).map(function(e){
          return {st:e.getAttribute('data-st')||'',h:e.innerHTML};});
      else{
        var fl=lbFlowOf(r.id);
        ps=parasFrom(fl,fl.text,fl.html||'');
      }
      ps.forEach(function(p,i){
        if(LB_HEADS[p.st]) out.push({key:r.id,i:i,st:p.st,
          t:valSubst(paraPlain(p.h)).replace(/\u200b/g,'').trim(),
          sec:secs.length>1?(r.id?secName(r.id):(pres.name||'Start')):''});
      });
    });
    return out;
  }
  /* ---- First sentences (a reverse outline) ----
     With the tick on, the Headings tab lists under each heading the first
     sentence of every paragraph of words beneath it, so the argument the
     text makes can be read down the pane and a paragraph that does not
     belong shows. A click goes to the paragraph. Lists made from the text
     (contents, references, abbreviations), tables, code and pictures are
     not paragraphs of words. */
  var LB_FIRST_KEY='junoview:deck:lbnavfirst',LB_FIRST_MAX=110;
  function lbFirstOn(){return lsGet(LB_FIRST_KEY)==='on';}
  /* a paragraph's first sentence, as the pane says it */
  function lbFirstOf(t){
    t=String(t||'').replace(/\u200b/g,'').replace(/\s+/g,' ').trim();
    if(!t) return '';
    var s=lbProofSents(t)[0],one=s?t.slice(s[0],s[1]):t;
    if(one.length>LB_FIRST_MAX)
      one=one.slice(0,LB_FIRST_MAX).replace(/\s+\S*$/,'')
        +String.fromCharCode(8230);
    return one;
  }
  /* the Headings tab's rows: `heads` as they are, and between them a row
     for each paragraph of words ({key, i, t, first: 1}) */
  function lbNavRows(heads){
    if(!lbFirstOn()) return heads;
    var out=[],live=lbTx(),hi=0,lv=0;
    var LV={title:1,h1:1,subtitle:2,h2:2,h3:3};
    lbSecList().forEach(function(r){
      var ps;
      if(live&&live._lbKey===r.id)
        ps=paraEls(live).map(function(e){
          return {st:e.getAttribute('data-st')||'',h:e.innerHTML,
            tbl:e.hasAttribute('data-tbl')};});
      else{
        var fl=lbFlowOf(r.id);
        ps=parasFrom(fl,fl.text,fl.html||'');
      }
      ps.forEach(function(p,i){
        if(LB_HEADS[p.st]){
          if(heads[hi]) out.push(heads[hi]);
          hi++;lv=LV[p.st]||1;
          return;
        }
        if(p.tbl||LB_PROOF_SKIP.test(p.st||'')||p.st==='en') return;
        /* a citation, a reference and a value as they read on the page */
        var t=lbFirstOf(figSubst(paraPlain(p.h),null));
        /* (`lv`: how deep the heading over it is, to sit under it) */
        if(t) out.push({key:r.id,i:i,st:'',t:t,first:1,lv:lv});
      });
    });
    return out;
  }
  var lbNavSig='';
  function lbNavSync(){
    var show=isLogbook()&&mode==='edit'&&!deckEl.hidden
      &&!deckEl.classList.contains('strip-off');
    deckEl.classList.toggle('lb-nav-on',show);
    deckEl.classList.toggle('lb-nav-heads',show&&lbNavTab==='heads');
    var b=$('#lb-headings');
    if(b) b.setAttribute('aria-pressed',String(show));
    var el=$('#lb-nav');
    if(!show){if(el) el.hidden=true;return;}
    el=lbNavEl();el.hidden=false;dockAutoPaint();
    $$('.lb-nav-tab',el).forEach(function(t){
      t.setAttribute('aria-selected',String(t.dataset.navtab===lbNavTab));});
    var list=el.querySelector('.lb-nav-list');
    list.hidden=lbNavTab!=='heads';
    var opt=el.querySelector('.lb-nav-opt');
    if(opt) opt.hidden=lbNavTab!=='heads';
    if(lbNavTab!=='heads') return;
    var heads=lbHeadings();
    /* numbered headings are listed with their numbers, as the page and the
       contents show them */
    if(pres.lbhn&&typeof refHeadNo==='function'){
      var hc=[0,0,0];
      heads.forEach(function(h){
        if(/^h[123]$/.test(h.st)) h.no=refHeadNo(hc,h.st);});
    }
    /* with a word limit set, each Heading 1 says its words */
    var say=typeof lbWcNavSay==='function'?lbWcNavSay():null;
    var rows=lbNavRows(heads);
    var sig=JSON.stringify(rows)+(say?JSON.stringify(say):'');
    if(sig===lbNavSig&&list.firstChild){lbNavHere();return;}
    lbNavSig=sig;
    list.innerHTML='';
    if(!rows.length){
      var none=document.createElement('p');none.className='lb-nav-none';
      none.textContent='Headings you give paragraphs (Home › Styles) are listed here.';
      list.appendChild(none);
      return;
    }
    var lastSec=null;
    rows.forEach(function(hd){
      if(hd.first){
        var fb=document.createElement('button');fb.type='button';
        fb.className='lb-nav-i lb-nav-p lb-nav-pl'+(hd.lv||0);
        fb.textContent=hd.t;
        fb.title='Go to this paragraph';
        fb.addEventListener('click',function(){lbGoPara(hd.i,hd.key);});
        list.appendChild(fb);
        return;
      }
      if(hd.sec&&hd.key!==lastSec){
        lastSec=hd.key;
        var sh=document.createElement('div');sh.className='lb-nav-sec';
        sh.textContent=hd.sec;
        list.appendChild(sh);
      }
      var b=document.createElement('button');b.type='button';
      b.className='lb-nav-i lb-nav-'+hd.st;
      b.textContent=(hd.no?hd.no+String.fromCharCode(8194):'')
        +(hd.t||'(empty heading)');
      b.title='Go to “'+(hd.t||'heading')+'”';
      b.dataset.i=hd.i;b.dataset.key=hd.key||'';
      b.addEventListener('click',function(){lbGoPara(hd.i,hd.key);});
      lbNavDragWire(b,hd);
      if(say) lbWcNavMark(b,hd,say);
      list.appendChild(b);
    });
    lbNavHere();
  }
  /* ---- A heading moves its part ----
     A heading dragged in the Headings list onto another moves with
     everything under it (its words and lower headings) to before that one;
     dropped on the last one's lower half, or on the list's foot, it goes to
     the end. Alt+Up and Alt+Down on a heading's row move it past the part
     before or after. The notes and the references a logbook ends with are
     under no heading, so they stay where they are. Within one section's
     words; one step of Undo. */
  var LB_HLV={title:0,subtitle:1,h1:1,h2:2,h3:3},lbNavDrag=null;
  var LB_END_ST=/^(bibh|bib|enh|en)$/;
  /* where a part goes when it is put last: before those lists */
  function lbPartsEnd(ps){
    var k=ps.length;
    for(var j=k-1;j>=0;j--){
      if(LB_END_ST.test(ps[j].getAttribute('data-st')||'')) k=j;
      else if(!paraEmpty(ps[j])||ps[j].hasAttribute('data-obj')) break;
    }
    return k;
  }
  function lbPartEnd(ps,i){
    var lv=LB_HLV[ps[i].getAttribute('data-st')||''];
    if(lv==null) return i+1;
    var e=i+1;
    while(e<ps.length){
      var s=ps[e].getAttribute('data-st')||'';
      if((LB_HEADS[s]&&LB_HLV[s]<=lv)||LB_END_ST.test(s)) break;
      e++;
    }
    return e;
  }
  function lbMovePart(key,i,to){
    if(!lbEnterSection(key)) return false;
    var tx=lbTx();
    if(!tx) return false;
    /* a column at rest is not read back into the file, so the move would
       be drawn and never kept */
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    var ps=paraEls(tx);
    if(!ps[i]) return false;
    var e=lbPartEnd(ps,i);
    if(to>=i&&to<=e) return false;
    var name=valSubst(paraPlain(ps[i].innerHTML)).replace(/\u200b/g,'').trim();
    var at=to>i?to-(e-i):to;
    /* the caret on the heading before and after, for undo and redo */
    lbCaretTo(i,0);
    edOp(tx,function(){
      var frag=document.createDocumentFragment();
      var mv=ps.slice(i,e);
      mv.forEach(function(p){frag.appendChild(p);});
      var before=ps[to]||null;
      if(before) tx.insertBefore(frag,before);
      else tx.appendChild(frag);
      lbVerMoved(tx,mv);
      lbCaretTo(at,0);
    });
    paraDecorate(tx);
    if(tx.__jvSoon) tx.__jvSoon();
    if(typeof tx.__jvFlush==='function') tx.__jvFlush();
    lbNavSig='';
    setTimeout(function(){lbNavSync();lbGoPara(at,key);},0);
    toast('Moved “'+(name||'the heading')+'” and what is under it');
    return true;
  }
  /* the heading before or after at the same level or above, for the keys */
  function lbMovePartBy(key,i,dir){
    if(!lbEnterSection(key)) return;
    var tx=lbTx(),ps=tx?paraEls(tx):[];
    if(!ps[i]) return;
    var lv=LB_HLV[ps[i].getAttribute('data-st')||''];
    if(dir>0){
      var e=lbPartEnd(ps,i);
      while(e<ps.length&&LB_END_ST.test(ps[e].getAttribute('data-st')||'')) e++;
      if(e>=ps.length) return;
      var s=ps[e].getAttribute('data-st')||'';
      if(LB_HLV[s]!==lv) return;
      lbMovePart(key,i,lbPartEnd(ps,e));
    } else {
      for(var j=i-1;j>=0;j--){
        var sj=ps[j].getAttribute('data-st')||'';
        if(LB_HEADS[sj]&&LB_HLV[sj]<=lv){
          if(LB_HLV[sj]===lv) lbMovePart(key,i,j);
          return;
        }
      }
    }
  }
  /* is the pointer past the last heading of the words being moved: on its
     row's lower half, or below the rows */
  function lbNavLast(list,e){
    var bs=$$('.lb-nav-i[data-i]',list).filter(function(b){
      return lbNavDrag&&(b.dataset.key||'')===lbNavDrag.key;});
    var b=bs[bs.length-1],r=b&&b.getBoundingClientRect();
    return b&&b===$$('.lb-nav-i[data-i]',list).pop()
      &&e.clientY>r.top+r.height/2?b:null;
  }
  function lbNavFootWire(list){
    function mark(b){
      $$('.lb-nav-last',list).forEach(function(x){
        if(x!==b) x.classList.remove('lb-nav-last');});
      if(b){b.classList.remove('lb-nav-drop');b.classList.add('lb-nav-last');}
    }
    /* (asked before the rows' own, which put a part before theirs) */
    list.addEventListener('dragover',function(e){
      var b=lbNavDrag&&lbNavLast(list,e);
      mark(b);
      if(b){e.preventDefault();e.stopPropagation();}
    },true);
    list.addEventListener('dragleave',function(e){
      if(!list.contains(e.relatedTarget)) mark(null);});
    list.addEventListener('drop',function(e){
      var b=lbNavDrag&&lbNavLast(list,e);
      mark(null);
      if(!b) return;
      e.preventDefault();e.stopPropagation();
      var d=lbNavDrag;lbNavDrag=null;
      if(!lbEnterSection(d.key)) return;
      lbMovePart(d.key,d.i,lbPartsEnd(paraEls(lbTx())));
    },true);
  }
  function lbNavDragWire(b,hd){
    b.draggable=true;
    b.addEventListener('dragstart',function(e){
      lbNavDrag={i:hd.i,key:hd.key||''};
      try{e.dataTransfer.effectAllowed='move';
        e.dataTransfer.setData('text/plain',hd.t||'');}catch(x){}
      b.classList.add('lb-nav-dragging');
    });
    b.addEventListener('dragend',function(){
      lbNavDrag=null;b.classList.remove('lb-nav-dragging');
      $$('.lb-nav-drop,.lb-nav-last').forEach(function(x){
        x.classList.remove('lb-nav-drop','lb-nav-last');});
    });
    b.addEventListener('dragover',function(e){
      if(!lbNavDrag||lbNavDrag.key!==(hd.key||'')) return;
      e.preventDefault();b.classList.add('lb-nav-drop');
    });
    b.addEventListener('dragleave',function(){b.classList.remove('lb-nav-drop');});
    b.addEventListener('drop',function(e){
      if(!lbNavDrag||lbNavDrag.key!==(hd.key||'')) return;
      e.preventDefault();b.classList.remove('lb-nav-drop');
      var d=lbNavDrag;lbNavDrag=null;
      lbMovePart(d.key,d.i,hd.i);
    });
    b.addEventListener('keydown',function(e){
      if(!e.altKey||e.ctrlKey||e.metaKey) return;
      if(e.key!=='ArrowUp'&&e.key!=='ArrowDown') return;
      e.preventDefault();e.stopPropagation();
      lbMovePartBy(hd.key||'',hd.i,e.key==='ArrowDown'?1:-1);
    });
    b.title=b.title+'. Drag to move this part';
  }
  /* The heading the caret is under, lit in the list, as Word's
     Navigation pane shows where you are, by the caret or, scrolled away
     from it, by what is on screen. */
  var lbNavHereF=0;
  function lbNavHereSoon(){
    if(lbNavHereF) return;
    lbNavHereF=requestAnimationFrame(function(){lbNavHereF=0;lbNavHere();});
  }
  function lbNavHere(){
    var el=$('#lb-nav'); if(!el||el.hidden||lbNavTab!=='heads') return;
    var bs=$$('.lb-nav-i[data-i]',el); if(!bs.length) return;
    var i=lbNavAt(); if(i==null) return;
    var key=lbLiveKey(),order=lbSecList().map(function(r){return r.id||'';});
    var kAt=order.indexOf(key),hit=null,was=$$('.lb-nav-i.here',el);
    bs.forEach(function(b){
      var bk=b.dataset.key||'',at=order.indexOf(bk);
      if(at<kAt||(bk===key&&+b.dataset.i<=i)) hit=b;
    });
    if(was.length===(hit?1:0)&&was[0]===(hit||undefined)) return;
    was.forEach(function(b){
      b.classList.remove('here');b.removeAttribute('aria-current');});
    if(!hit) return;
    hit.classList.add('here');hit.setAttribute('aria-current','location');
    /* a long list keeps it in sight, unless the list is being read */
    if(!el.matches(':hover')&&hit.scrollIntoView)
      hit.scrollIntoView({block:'nearest'});
  }
  /* The paragraph you are at, of the live section: the caret's while it is
     in view, else the one a third of the way down the view (-1 above the
     first). */
  function lbNavAt(){
    var tx=lbTx(),c=lbCaretSeen()?lbCaretGet():null;
    if(c||!tx) return c?c.a:null;
    var v=stage.getBoundingClientRect(),y=v.top+v.height/3,
      ps=paraEls(tx),lo=0,hi=ps.length;
    while(lo<hi){
      var m=(lo+hi)>>1;
      if(ps[m].getBoundingClientRect().top<=y) lo=m+1; else hi=m;
    }
    return lo-1;
  }
  /* into section `key`: its first page becomes the one you are on, so its
     column is the live one */
  function lbEnterSection(key){
    if(key==null||key===lbLiveKey()) return !!lbTx();
    var run=lbRunOf(key);
    if(!run.n) return false;
    flushTextEdits();
    go(run.at);
    return !!lbTx();
  }
  /* the caret to the very start or end of the logbook, in view */
  function lbGoEnd(end){
    var L=lbSecList(),key=L.length?L[end?L.length-1:0].id:'';
    if(!lbEnterSection(key)) return;
    var tx=lbTx(),n=tx?paraEls(tx).length:0;
    if(!n) return;
    lbGoPara(end?n-1:0,key);
    if(end) lbCaretTo(n-1,(paraEls(tx)[n-1].textContent||'').length);
    lbCaretReveal(true);
  }
  /* Delete on an empty line, or Backspace after one, takes out the line
     and leaves the paragraph of words as it is. The browser joins the two
     under the first one's style, which would make the text after an
     emptied heading a heading, with its label. */
  function lbEmptyLineOut(tx,po,nb,back,r){
    function plain(q){
      return q&&q.tagName==='P'&&!['data-obj','data-tbl','data-pb']
        .some(function(k){return q.hasAttribute(k);});
    }
    var gone=back?nb:po,stay=back?po:nb;
    if(!plain(gone)||!plain(stay)||lbTrackOn()||!paraEmpty(gone)
       ||paraEmpty(stay)) return false;
    /* (a list's own Backspace takes it off the list first) */
    if(back&&(stay.hasAttribute('data-list')
       ||!paraAtStart(stay,r.startContainer,r.startOffset))) return false;
    edOp(tx,function(){gone.parentNode.removeChild(gone);});
    lbCaretTo(paraEls(tx).indexOf(stay),0);
    if(tx.__jvSoon) tx.__jvSoon();
    lbSettleSoon(0);
    return true;
  }
  /* to paragraph i (of section `key`): its page, the caret at its start,
     it in view */
  function lbGoPara(i,key){
    if(!lbEnterSection(key)) return;
    var tx=lbTx();
    if(!tx) return;
    var p=paraEls(tx)[i];
    if(!p) return;
    lbCaretTo(i,0);
    var r=p.getBoundingClientRect(),sr=stage.getBoundingClientRect();
    if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
    stage.scrollTop+=r.top-sr.top-40;
    lbFollowCaret();
  }
  /* Find lands on words in the running text: `start` and `len` in the
     plain text, where paragraphs are joined by "\n" */
  /* A place `o` letters into the plain words of paragraph `p` (paraPlain: a
     tracked deletion is left out, a line break and the edge between two
     cells are a letter each, an equation is its code) as a place in what is
     drawn: [node, offset]. Where something stands between two letters an
     `end` is its near side and a start its far one. */
  function lbDrawnAt(p,o,end){
    var seen=0,hit=null,done=false;
    function piece(L,at){
      if(done) return;
      if(end?o<=seen+L:o<seen+L){hit=at(Math.max(0,o-seen));done=true;}
      else if(o===seen+L) hit=at(L);
      seen+=L;
    }
    function beside(n){
      var par=n.parentNode,ix=[].indexOf.call(par.childNodes,n);
      return function(k){return [par,ix+(k>0?1:0)];};
    }
    (function walk(e){
      for(var c=e.firstChild;c&&!done;c=c.nextSibling){
        if(c.nodeType===3){
          piece(c.nodeValue.length,(function(t){
            return function(k){return [t,k];};})(c));
          continue;
        }
        if(c.nodeType!==1||c.nodeName==='DEL') continue;
        if(c.nodeName==='BR'){
          /* (a block's last <br> is the browser's placeholder) */
          if(c.nextSibling||!(e===p||e.hasAttribute('data-td')
             ||e.hasAttribute('data-tp'))) piece(1,beside(c));
          continue;
        }
        if(paraCellGap(c)) piece(1,(function(a,b){
          return function(k){return k?[b,0]:[a,a.childNodes.length];};
        })(c.previousSibling,c));
        /* an atom is stepped over whole */
        if(c.getAttribute('contenteditable')==='false'){
          var raw=c.querySelector('.lb-ref-raw');
          piece((raw||c).textContent.length,beside(c));
          continue;
        }
        walk(c);
      }
    })(p);
    return hit||[p,0];
  }
  /* Places in the running text on the page, by letters of its plain words
     (paragraphs joined by "\n"). at(): the caret those words have, for
     lbCaretPut. range(): the same as a range of the page, which moves no
     caret. from(): the letter a caret is at. */
  function lbPlaces(){
    var tx=lbTx();
    if(!tx) return null;
    var fl=lbFlowOf(tx._lbKey),els=paraEls(tx),n=0;
    var ps=parasFrom(fl,fl.text,fl.html||'').map(function(p){
      var o={s:n,e:n+paraPlain(p.h).length};
      n=o.e+1;
      return o;});
    function para(k){
      var lo=0,hi=ps.length-1,m;
      while(lo<hi){m=(lo+hi)>>1;if(ps[m].e<k) lo=m+1; else hi=m;}
      return lo;
    }
    function caret(start,len){
      if(!ps.length||start>ps[ps.length-1].e) return null;
      var a=para(start),b=para(start+len);
      return {a:a,ao:start-ps[a].s,b:b,bo:start+len-ps[b].s,plain:1};
    }
    return {key:tx._lbKey,at:caret,
      range:function(start,len){
        var c=caret(start,len);
        if(!c||!els[c.a]||!els[c.b]) return null;
        var A=lbDrawnAt(els[c.a],c.ao,!len),B=lbDrawnAt(els[c.b],c.bo,true),
          r=document.createRange();
        try{r.setStart(A[0],A[1]);r.setEnd(B[0],B[1]);}
        catch(e){return null;}
        return r;
      },
      from:function(c){
        var p=c&&ps[c.a];
        return p?Math.min(p.s+c.ao,p.e):0;
      }};
  }
  function lbRevealText(start,len,key){
    if(!lbEnterSection(key)) return;
    var pl=lbPlaces(),c=pl&&pl.at(start,len);
    if(!c) return;
    lbCaretPut(c);
    var s=window.getSelection();
    if(s&&s.rangeCount){
      var rr=s.getRangeAt(0).getBoundingClientRect(),sr=stage.getBoundingClientRect();
      if(rr.top<sr.top+30||rr.bottom>sr.bottom-30){
        if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
        stage.scrollTop+=rr.top-sr.top-sr.height/3;
      }
    }
    lbFollowCaret();
  }
  /* A page's words for a thumbnail (miniDiagram: the library's preview,
     the Files pane's). The open logbook's are read off its column, where
     they are; another one's -- a preview borrows `pres` while it draws
     another deck -- are its text shared out over its pages by length,
     which is what a thumbnail can show of it. In a line of the contents,
     or of a list of figures, the page number stands off from the words. */
  function lbShareText(s){
    return lbShareParas(s).map(function(p){
      var h=String(p.h||'');
      return paraPlain(/^(toc[123]|lof|lot)$/.test(p.st)
        ?h.replace(/(<\/a>)(?=[^<>]+$)/,'$1\u2003'):h);}).join('\n');
  }
  function lbShareParas(s){
    var deck=pres,k=(deck&&deck.slides)?deck.slides.indexOf(s):-1;
    if(k<0||!deck.flow) return [];
    /* the page's own section, and its place in it */
    var key=lbKey(s),run=lbRunOf(key),kk=k-run.at;
    var fl=key?((deck.flows||{})[key]||{text:''}):deck.flow;
    var ps=parasFrom(fl,fl.text,fl.html||'');
    if(!ps.length) return [];
    var d2=lbLive(),from=-1,to=-1,open=d2&&d2._lbPres===deck;
    if(open&&d2._lb.key===key){
      var tx=d2.querySelector('.lb-tx'),c=d2._lb;
      if(tx){
        var top=tx.getBoundingClientRect().top,lo=kk*c.pitch,hi=lo+c.bh;
        paraEls(tx).forEach(function(p,i){
          var L=lbLines(p,top,c.k);
          if(L.b>lo+1&&L.t<hi-1){if(from<0) from=i;to=i+1;}
        });
      }
    } else if(open){
      /* another section of the open logbook: where its own layout put
         each paragraph */
      var pp=lbLayoutOf(key).pp||[];
      pp.forEach(function(pg,i){
        if(pg===kk){if(from<0) from=i;to=i+1;}
        else if(pg<kk&&i+1<pp.length&&pp[i+1]>kk){from=i;to=i+1;}
      });
    }
    if(from<0){
      var lens=ps.map(function(p){return paraPlain(p.h).length+40;});
      var total=lens.reduce(function(a,b){return a+b;},0),n=Math.max(1,run.n);
      var at=0;
      ps.forEach(function(p,i){
        var pg=Math.min(n-1,Math.floor(at/total*n));
        if(pg===kk){if(from<0) from=i;to=i+1;}
        at+=lens[i];
      });
    }
    /* (a named value as what it says) */
    return from<0?[]:ps.slice(from,to).map(function(p){
      return valHas(p.h)?Object.assign({},p,{h:valSubst(p.h,true)}):p;});
  }
  /* an undo or a redo is about to put other words in the model (10-decks
     histRestore): the live column, drawn again from them, must not write
     its own back as it leaves the page */
  function lbHistIn(){
    if(!isLogbook()) return;
    var tx=lbTx();
    if(tx){
      if(tx.__jvFlush) tx.__jvFlush();
      tx.__lbDead=1;
    }
    lbCache={};lbForcedBy={};lbFnBy={};
    lbNavSig='';
  }
  /* ---- the kind's arrival and departure (kindApply) ------------------- */
  /* a logbook opens with its page about the width it would be on paper
     at 100%, not shrunk to fit its height into the window */
  var lbArrived=null;
  /* the page's width fitted to the window, as lbOpenZoom measures it, or 0 */
  function lbFitW(){
    var pg=pageOf(),cs=getComputedStyle(stage);
    var rw=stage.clientWidth-(parseFloat(cs.paddingLeft)||0)
      -(parseFloat(cs.paddingRight)||0)-16;
    var rh=stage.clientHeight-(parseFloat(cs.paddingTop)||0)
      -(parseFloat(cs.paddingBottom)||0)-16;
    if(rw<200||rh<200) return 0;
    return Math.min(rw,rh*pg.aw/pg.ah);
  }
  /* The zoom a logbook was left at, by name, for the visit and across a
     reload, as a size of the page on paper: coming back to it from
     another tab or after a refresh shows its page as large as it was. A
     zoom still the one it opened with is not kept, and it opens as new. */
  var LB_ZOOM_KEY='jv-lbzoom';
  function lbZoomAll(){
    try{return JSON.parse(lsGet(LB_ZOOM_KEY)||'{}')||{};}catch(e){return {};}
  }
  function lbZoomKeep(){
    if(typeof isLogbook!=='function'||!isLogbook()||!pres||!pres.name) return;
    lbCaretFor=null;
    var f=lbFitW(),nat=pageOf().mm[0]/25.4*96,all=lbZoomAll();
    if(!f||!nat) return;
    if(!deckZoom||(lbAutoZoom!==null&&deckZoom===lbAutoZoom)) delete all[pres.name];
    else all[pres.name]=Math.round(deckZoom*f/nat*1000)/1000;
    lsSet(LB_ZOOM_KEY,JSON.stringify(all),true);
  }
  function lbZoomBack(){
    var s=+lbZoomAll()[String(pres&&pres.name||'')];
    var f=lbFitW(),nat=pageOf().mm[0]/25.4*96;
    if(!(s>0)||!f||!nat) return false;
    deckZoom=Math.min(6,Math.max(0.1,s*nat/f));
    lbAutoZoom=null;
    return true;
  }
  /* The zoom across a change of page size that is not made with the Layout
     buttons (Undo, an older version): the page keeps its size on paper,
     or, at the zoom it opened with, is fitted as it is on opening. Asked
     before the change, put after it; null where there is no logbook. */
  function lbZoomHeld(){
    if(!isLogbook()) return null;
    var f=lbFitW(),nat=pageOf().mm[0];
    if(!f||!deckZoom||deckZoom===lbAutoZoom) return {s:0};
    return {s:deckZoom*f/nat};
  }
  function lbZoomPut(z){
    deckZoom=0;
    if(!z||!isLogbook()) return;
    var f=lbFitW();
    if(z.s&&f) deckZoom=Math.min(6,Math.max(0.1,z.s*pageOf().mm[0]/f));
    else lbOpenZoom();
  }
  function lbOpenZoom(){
    var pg=pageOf(),cs=getComputedStyle(stage);
    var rw=stage.clientWidth-(parseFloat(cs.paddingLeft)||0)
      -(parseFloat(cs.paddingRight)||0)-16;
    var rh=stage.clientHeight-(parseFloat(cs.paddingTop)||0)
      -(parseFloat(cs.paddingBottom)||0)-16;
    if(rw<200||rh<200){lbZoomOwed();return;}
    var fit=Math.min(rw,rh*pg.aw/pg.ah);
    var want=Math.min(rw-40,pg.mm[0]/25.4*96);
    if(want>fit) deckZoom=Math.min(6,want/fit);
    lbAutoZoom=deckZoom;
  }
  /* Arriving from a notes page the stage is not laid out yet, so there is
     nothing to measure: the zoom is set once it is. */
  var lbOwedT=null;
  function lbZoomOwed(){
    if(lbOwedT) return;
    var p0=pres;
    lbOwedT=setTimeout(function(){
      if(pres===p0&&isLogbook()&&!deckZoom&&!deckEl.hidden
         &&stage.clientHeight>=200){
        if(!lbZoomBack()) lbOpenZoom();
        applyZoom();
      }
      lbOwedT=null;
    },0);
  }
  /* A pane docked beside a logbook (Notes, References) takes its width
     from the stage, but the page keeps the zoom it opened with, so a line
     of its words would run on under the pane. While the zoom is still
     that one, a pane docking or going re-fits the page to the room there
     is, as opening the logbook does; a zoom chosen by hand is kept. 05
     syncPaneDock calls this before it fits the page, and so does a window
     made wider or narrower. */
  var lbAutoZoom=null;
  function lbDockZoom(){
    if(typeof isLogbook!=='function'||!isLogbook()||mode!=='edit') return;
    if(deckZoom!==lbAutoZoom&&(deckZoom||lbAutoZoom!==null)) return;
    deckZoom=0;
    lbOpenZoom();
    lbAutoZoom=deckZoom;
  }
  /* After a reload the zoom can be set before the ribbon and the tabs
     under the page have their height: the fit is measured too tall and
     the page comes out smaller than it was left. Measured again once they
     are in place. */
  function lbZoomCheck(){
    var p0=pres,f0=lbFitW(),w0=stage.clientWidth;
    setTimeout(function(){
      if(pres!==p0||!isLogbook()||mode!=='edit'||deckEl.hidden) return;
      var f=lbFitW();
      if(!f||!f0||(Math.abs(f-f0)<1&&Math.abs(stage.clientWidth-w0)<1)) return;
      if(!lbZoomBack()){deckZoom=0;lbOpenZoom();}
      applyZoom();
    },0);
  }
  var lbNavT=null;
  function lbNavSoon(){
    clearTimeout(lbNavT);
    lbNavT=setTimeout(lbNavSync,400);
  }
  function lbKindIn(on){
    if(on&&!lbZoomBack()&&(lbArrived!==pres||!deckZoom)) lbOpenZoom();
    if(on&&lbArrived!==pres) lbZoomCheck();
    if(on) lbArrive();
    lbNavSync();
    lbWrapSync();
    if(typeof lbProofKind==='function') lbProofKind(on);
    lbCountSync();
    if(typeof lbFocusKind==='function') lbFocusKind();
  }
  /* Runs when a logbook arrives on screen, or another one replaces it.
     The ribbon must show this logbook's margins and paper, and a file
     whose pages' boxes are not where its margins say is corrected. */
  function lbArrive(){
    lbArrived=pres;
    /* the day's words count from here: the count it opened with, the
       first time today (57h6 lbDayStart), before a word is typed */
    if(typeof lbDayStart==='function') lbDayStart(lbWordsNow());
    lbForcedBy={};lbFnBy={};lbCache={};lbPitch=0;
    if(lbEnsure()) markDirty(true);
    lbMarginsSync();lbOrientSync();lbCountSync();lbFontSync();
    if(typeof lbReviewSync==='function') lbReviewSync();
    lbCaretArrive();
  }
  /* A logbook always has a caret, as Word's document does: arriving with
     nothing selected puts it back where it was left, or at the start, so
     the Home tab's words groups are there at once rather than appearing
     on the first click. (Where it was is lbCaretWas, 57o.) */
  var lbCaretFor=null;
  function lbCaretArrive(){
    /* once an arrival: a new file, or this one again after it was left
       (lbZoomKeep clears lbCaretFor), never on every redraw */
    if(lbCaretFor===pres) return;
    lbCaretFor=pres;
    var p0=pres;
    setTimeout(function(){
      if(pres!==p0||mode!=='edit'||!isLogbook()||deckEl.hidden) return;
      /* a page of the project is over the logbook: the keys and a paste are
         that page's, and the caret waits until the logbook shows */
      if($('#deck-folder')||(typeof projPageKey==='string'&&projPageKey)){
        lbCaretFor=null;return;}
      if(activeTextEditable()||typeof selAnnot==='number'
         ||(selSet&&selSet.length)) return;
      var ae=document.activeElement;
      if(ae&&ae!==document.body&&!deckEl.contains(ae)) return;
      if(ae&&/^(INPUT|TEXTAREA|SELECT)$/.test(ae.tagName)) return;
      /* (the page is where it was left, with the caret wherever it is) */
      var keepTop=stage.scrollTop,back=viewBack();
      if(lbCaretLast()){if(!back) lbCaretReveal(true);return;}
      lbCaretPut({a:0,ao:0,b:0,bo:0});
      if(stage.scrollTop!==keepTop) stage.scrollTop=keepTop;
    },60);
  }
  /* ---- A logbook's own right-click menu ----
     A writer's menu for the caret or the highlighted words, as Word's is:
     the clipboard, the words, the paragraph, and what goes in at the
     caret, the choices of each behind its name. Most rows press the
     ribbon's own control. A right-click on the words is the browser's, for
     its spelling; this menu comes from a right-click beside them (the
     margin), Shift+right-click on them, or the menu key. In a table it is
     the other way round: a right-click there is for its rows and columns,
     and Shift has the spelling. */
  function lbMenu(ev,inTbl){
    var old=$('#lb-menu'); if(old) old.remove();
    var m=cmMenu('lb-menu'),b=cmSecs(m),sec=b.sec,row=b.row;
    /* a press here keeps the caret and the highlighted words */
    m.addEventListener('mousedown',function(e){e.preventDefault();});
    var sel=window.getSelection();
    var words=!!(sel&&sel.rangeCount&&!sel.isCollapsed&&String(sel).trim());
    function press(id){
      return function(){
        var b=$(id);
        if(!b||b.disabled){toast('Not available here',4000);return;}
        b.click();
      };
    }
    sec('clip');
    if(words){
      row('Cut','Ctrl+X',press('#hm-cut'),null,'cut');
      row('Copy','Ctrl+C',press('#hm-copy'),null,'copy');
    }
    row('Paste','Ctrl+V',press('#hm-paste'),null,'paste');
    lbTblCtx(sec,row,ev);
    if(words){
      sec('face');
      row('Bold','Ctrl+B',press('#fmt-bold'),null,'<b class="cm-ic">B</b>');
      row('Italic','Ctrl+I',press('#fmt-ital'),null,'<i class="cm-ic">I</i>');
      row('Underline','Ctrl+U',press('#fmt-under'),null,
        '<u class="cm-ic">U</u>');
      var cs=typeof selRunWordStyle==='function'?selRunWordStyle():'';
      sec('wstyle');
      Object.keys(TSTYLE_WORD).forEach(function(id){
        cmOn(row(TSTYLE_WORD[id].label,'',function(){wordStyleSelection(id);}),
          cs===id);
      });
      var hr=hohRun(),hon=!!hr&&hohMarked(hr.el,hr.o.s,hr.o.e);
      sec('blank');
      cmOn(row('Blank in handouts','',function(){hohWordsSet(!hon);},
        'Leave a line to write on in a printed handout','blanks'),hon);
      sec('link');
      row('Link','Ctrl+K',press('#tx-link'),null,'link');
    }
    /* the paragraph's style, the one it has ticked */
    var tx=lbEditor(),st=null;
    if(tx){
      var ps=paraTouched(tx,true);
      if(ps.length){
        st=ps[0].getAttribute('data-st')||'';
        if(!ps.every(function(p){return (p.getAttribute('data-st')||'')===st;}))
          st=null;
      }
    }
    var stNow='';
    sec('style');
    LB_STYLES.forEach(function(p){
      var on=st!==null&&st===p[0];
      if(on) stNow=p[1];
      cmOn(row(p[1],'',function(){lbStyle(p[0]);}),on);
    });
    sec('list');
    row('Bullets','',press('#fmt-bullets'),null,'bullets');
    row('Numbers','',press('#fmt-numbers'),null,'numlist');
    row('Outdent','Ctrl+Alt+[',function(){lbEnsureEditor();listIndent(true);},
      null,'outdent');
    row('Indent','Ctrl+Alt+]',function(){lbEnsureEditor();listIndent(false);},
      null,'indent');
    /* in a numbered list, its three */
    var atN=tx?listNumAt(tx):-1;
    if(atN>=0&&listRunOf(paraEls(tx).map(paraAttrs),atN)){
      sec('listnum');
      LIST_NUMS.forEach(function(k){
        row(k[1],'',function(){listNumDo(k[0]);});});
    }
    sec('align');
    [['left','alignleft','Left'],['center','aligncentre','Centre'],
     ['right','alignright','Right'],['justify','alignjustify','Justify']]
      .forEach(function(p){
        row(p[2],'',function(){
          lbEnsureEditor();if(lbAlign(p[0])) lbSettleSoon(0);},null,p[1]);
      });
    /* where a page may end in it (a heading is always kept with what it
       heads) */
    var ks=lbKeepState();
    sec('keep');
    if(!ks.head) LB_KEEPS.forEach(function(k){
      cmOn(row(k[1],'',function(){lbKeepToggle(k[0]);},k[2]),ks[k[0]]);});
    sec('para');
    /* the paragraph left out of the line numbers */
    if(lbLnOn()) cmOn(row('Leave out of line numbers','',lbLnSkip,null,
      'numbers'),lbLnSkipped().on);
    /* a paragraph with an equation in it */
    var eqp=tx?{el:tx,ps:paraTouched(tx,true).filter(eqIsPara)}:null;
    if(eqp&&eqp.ps.length) cmOn(row('Number the equation','',eqNumberDo,
      'Let other text refer to the equation by number','numbers'),eqNumbered(eqp));
    /* a code block of Mermaid text */
    var mb=lbCodeBlock();
    if(mb&&mmdLooks(mb.text)) row('Draw as a diagram','',mmdFromBlock,
      'Show the diagram in place of its code','diagram');
    sec('insert');
    row('Footnote','Ctrl+Alt+F',press('#lb-fn'),null,'footer');
    row('Endnote','Ctrl+Alt+D',press('#lb-en'),null,'numlist');
    row('Citation','',press('#lb-cite'),null,'quote');
    /* a Cross-reference, never "Reference", which reads as a source */
    row('Cross-reference','',function(){
      if(typeof refDlgNote==='function') refDlgNote();
      if(typeof refDlgOpen==='function') refDlgOpen($('#lb-ref'),{});},
      'Refer to a figure, table, equation or heading','tag');
    row('Named value','',function(){valShow(true);},
      'Keep a number or word in one place','values');
    row('Page break','',press('#lb-pagebreak'),null,'pagep');
    sec('comment');
    row('New comment','Ctrl+Alt+M',press('#lb-cmnew'),null,'comment');
    cmLay(m,b.all,[['clip'],
      ['rowcol',{fly:'Cells',ic:'cellmerge',of:['cells','cellsize']},
       {fly:'Table',ic:'table',of:['table']}],
      [{fly:'Word style',ic:'textfx',of:['face','wstyle','blank']},'link'],
      [{fly:'Paragraph style',ic:'styles',of:['style'],say:stNow},
       {fly:'List',ic:'bullets',of:['list','listnum']},
       {fly:'Align',ic:'alignleft',of:['align']},
       {fly:'At the end of a page',ic:'pagep',of:['keep']},'para'],
      [{fly:'Insert',ic:'plus',of:['insert']},'comment']]);
    var ft=document.createElement('div');ft.className='cm-foot';
    ft.textContent=inTbl?'For spelling, Shift+right-click'
      :'For spelling, right-click the words';
    m.appendChild(ft);
    floatAt(m,ev);
    return m;
  }
  /* A right-click on the words, or on a note being typed, is the
     browser's: its menu has the spelling. In a table, on the page around
     them, with Shift, or from the menu key or Shift+F10 (no mouse button),
     it is the logbook's menu. A picture or box on the page keeps the object menu. */
  function lbMenuEvent(ev){
    if(mode!=='edit'||deckEl.hidden||!isLogbook()) return;
    var t=ev.target;
    if(!t||!t.closest||!stage.contains(t)) return;
    var layer=t.closest('.annot-layer'); if(!layer) return;
    var it=t.closest('.an-item');
    if(it){
      var a=((pres.slides[cur]||{}).annots||[])[+it.getAttribute('data-idx')];
      if(!(a&&a.flow)) return;
    }
    /* a linked note's own menu */
    var nq=jnLbAt(t);
    if(nq){ev.preventDefault();ev.stopPropagation();jnLbMenu(nq,ev);return;}
    var tx=t.closest('.lb-tx');
    /* (a touch held still sends one of its own, with no browser menu) */
    var inTbl=!!(tx&&t.closest('p[data-tbl]'));
    if(ev.isTrusted&&ev.button===2&&ev.shiftKey===inTbl
       &&(tx||t.isContentEditable)){
      ev.stopPropagation();
      /* words not open for typing are opened at the point, so the menu is
         the one for words being typed */
      if(tx&&!tx.isContentEditable) lbCaretAtPoint(ev.clientX,ev.clientY,false);
      return;
    }
    ev.preventDefault();ev.stopPropagation();
    if(inTbl&&!tx.isContentEditable) lbCaretAtPoint(ev.clientX,ev.clientY,false);
    lbMenu(ev,inTbl);
  }
  /* ---- A press beside the words is a press in the words ----
     The running text's box is the column between the margins, so a press
     in a margin, or on the dark beside the page, would be a press on the
     bare page: it would let go of the text, leaving no caret, and a drag
     begun there would draw a selection box over nothing. As on paper and
     in Word, the margin belongs to the words beside it: a press there puts
     the caret at the nearest place in the text, and a drag from there
     highlights to wherever it is let go. A press on a picture, a handle, a
     note, a header being typed or a button is still its own. Taken at
     mousedown, in capture, before the page's own mousedown (25) lets go;
     another page's picture is held off at pointerdown (54b). */
  var lbMg=null;                  /* the margin press in hand: {tx, at} */
  function lbBarePress(t){
    if(!t||!t.closest||!stage.contains(t)) return false;
    if(t.closest('.an-item,.lb-hf-ed,.lb-hf-bar,.lb-fnarea,.lb-fned,.sv-sep,'
      +'button,input,select,textarea,a,label')) return false;
    var cls=String((t.getAttribute&&t.getAttribute('class'))||'');
    /* a handle, a guide, a selection's frame: anything of an object's */
    if(/(^|\s)an-/.test(cls)) return false;
    return true;
  }
  /* the place in the column nearest a point of the window, as a range */
  function lbTextPoint(tx,x,y){
    if(!document.caretRangeFromPoint) return null;
    var r=tx.getBoundingClientRect();
    var cx=Math.max(r.left+2,Math.min(r.right-2,x));
    var cy=Math.max(r.top+2,Math.min(r.bottom-2,y));
    /* straight across first; then a little up and down, past a picture
       lying over the column there or the gap between two pages */
    var steps=[0,-6,6,-14,14,-26,26,-44,44,-70,70,-110,110,-170,170,-260,260];
    for(var i=0;i<steps.length;i++){
      var yy=cy+steps[i];
      if(yy<r.top+1||yy>r.bottom-1) continue;
      var g=null;
      try{g=document.caretRangeFromPoint(cx,yy);}catch(e){g=null;}
      if(g&&tx.contains(g.startContainer)){
        /* never inside a picture's own line or another atom */
        var el=g.startContainer.nodeType===1?g.startContainer
          :g.startContainer.parentNode;
        var atom=el&&el.closest?el.closest('[contenteditable="false"]'):null;
        if(atom&&tx.contains(atom)) continue;
        /* and on the line there: over the band between two pages the
           browser can answer with a place pages away */
        var gr=g.getClientRects()[0];
        if(!gr||!gr.height) gr=el&&el.getBoundingClientRect();
        if(gr&&(yy<gr.top-40||yy>gr.bottom+40)) continue;
        return g;
      }
    }
    return null;
  }
  /* whether a press is one for the words: on the bare page, with the
     arrow, and nothing armed that is picking objects */
  function lbMarginPress(e){
    if(e.button!==0||e.ctrlKey||e.metaKey||e.altKey) return false;
    if(e.pointerType&&e.pointerType!=='mouse') return false;
    if(!isLogbook()||mode!=='edit'||tool!=='select'||deckEl.hidden) return false;
    if((typeof seqOn==='function'&&seqOn())
       ||(typeof matchArm!=='undefined'&&matchArm)
       ||(typeof lnkPickOn==='function'&&lnkPickOn())) return false;
    return lbBarePress(e.target);
  }
  /* Another page's picture acts at pointerdown (54b: the press goes to
     that page, and no mousedown follows). It is held off here so the
     mousedown comes and is the words'. Nothing is prevented at
     pointerdown: a header being typed, a note, a menu, and everything else
     that closes on a mousedown outside it still hears one. */
  function lbMarginPointer(e){
    lbMg=null;
    if(lbMarginPress(e)) e.stopPropagation();
  }
  /* the caret put at point (x, y) of the window, the text opened for
     typing; Shift carries the highlight on from where the caret was */
  function lbCaretAtPoint(x,y,shift){
    var tx=lbTx();
    if(!tx||tx.__lbDead) return null;
    var sel=window.getSelection();
    var was=(tx.isContentEditable&&document.activeElement===tx
      &&sel&&sel.rangeCount&&tx.contains(sel.anchorNode))
      ?{n:sel.anchorNode,o:sel.anchorOffset}:null;
    /* opened for typing first: words that are not being typed in cannot
       be highlighted, and no place among them is found from a point */
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    else if(document.activeElement!==tx){
      try{tx.focus({preventScroll:true});}catch(e2){}
    }
    var g=lbTextPoint(tx,x,y);
    if(!g) return tx.isContentEditable?tx:null;
    try{
      sel=window.getSelection();
      if(shift&&was&&tx.contains(was.n)){
        sel.setBaseAndExtent(was.n,was.o,g.startContainer,g.startOffset);
      } else {
        sel.removeAllRanges();sel.addRange(g);
      }
    }catch(e3){}
    return tx;
  }
  function lbMarginDown(e){
    lbMg=null;
    if(!lbMarginPress(e)) return;
    var tx=lbCaretAtPoint(e.clientX,e.clientY,e.shiftKey);
    if(!tx) return;
    e.preventDefault();e.stopPropagation();
    lbMg={tx:tx,at:Date.now()};
  }
  /* A press on a citation, a reference, a value or a note's number, none of
     which can be typed in: the browser would put the caret at the start of
     the text. It goes beside the thing pressed, on the side of the press,
     and a drag from there highlights as one from a margin does. */
  var LB_ATOMS='.lb-cite,.lb-ref,.lb-val,sup[data-fn],sup[data-en]';
  function lbAtomDown(e){
    if(e.button!==0||e.ctrlKey||e.metaKey||e.altKey||e.defaultPrevented) return;
    if(!isLogbook()||mode!=='edit'||tool!=='select'||deckEl.hidden) return;
    if((typeof matchArm!=='undefined'&&matchArm)
       ||(typeof lnkPickOn==='function'&&lnkPickOn())) return;
    var tx=lbTx(),a=e.target&&e.target.closest&&e.target.closest(LB_ATOMS);
    if(!a||!tx||tx.__lbDead||!tx.contains(a)||a.closest('p[data-nt]')) return;
    var b=a.getBoundingClientRect(),after=e.clientX>b.left+b.width/2;
    /* (opened for typing, the words are drawn again: the same one of them) */
    var n=$$(LB_ATOMS,tx).indexOf(a);
    if(!tx.isContentEditable&&tx._beginEdit) tx._beginEdit();
    else if(document.activeElement!==tx){
      try{tx.focus({preventScroll:true});}catch(e2){}
    }
    if(!a.isConnected) a=$$(LB_ATOMS,tx)[n];
    if(!a||!tx.isContentEditable) return;
    e.preventDefault();
    var p=a.parentNode,o=[].indexOf.call(p.childNodes,a)+(after?1:0),
      s=window.getSelection();
    try{
      if(e.shiftKey&&s.rangeCount&&tx.contains(s.anchorNode)) s.extend(p,o);
      else s.collapse(p,o);
    }catch(e3){}
    lbMg={tx:tx,at:Date.now(),atom:1};
  }
  function lbMarginMove(e){
    if(!lbMg) return;
    if(!(e.buttons&1)){lbMarginUp();return;}
    var tx=lbMg.tx;
    if(!tx.isConnected){lbMg=null;return;}
    var g=lbTextPoint(tx,e.clientX,e.clientY),sel=window.getSelection();
    if(!g||!sel||!sel.rangeCount||!tx.contains(sel.anchorNode)) return;
    e.preventDefault();
    try{sel.extend(g.startContainer,g.startOffset);}catch(e2){}
  }
  function lbMarginUp(){
    if(!lbMg) return;
    lbMg.at=Date.now();
    var m=lbMg;
    /* the click that follows this press is not the page's to hear */
    setTimeout(function(){if(lbMg===m) lbMg=null;},60);
    lbFollowCaret();
  }
  /* the mouse events a press makes after it: the page hears none of them */
  function lbMarginEat(e){
    if(!lbMg||lbMg.atom) return;
    if(e.type==='click'&&Date.now()-lbMg.at>400){lbMg=null;return;}
    e.stopPropagation();
  }
  function lbMarginBoot(){
    if(!stage) return;
    stage.addEventListener('pointerdown',lbMarginPointer,true);
    stage.addEventListener('mousedown',lbMarginDown,true);
    stage.addEventListener('mousedown',lbAtomDown,true);
    document.addEventListener('pointermove',lbMarginMove,true);
    document.addEventListener('pointerup',lbMarginUp,true);
    document.addEventListener('pointercancel',lbMarginUp,true);
    ['mouseup','click'].forEach(function(n){
      stage.addEventListener(n,lbMarginEat,true);});
    document.addEventListener('mousedown',lbDragDown,true);
    document.addEventListener('mousemove',lbDragMove,true);
    document.addEventListener('mouseup',lbDragEnd,true);
    document.addEventListener('dragstart',lbDragEnd,true);
  }
  /* ---- A drag over the words keeps to the words ----
     A drag begun in the words is the browser's own highlighting. Over
     anything that is not the words (a picture lying on its line, a pane,
     the space beside the page) or out of the view (up over the ribbon,
     down past its foot, where the view scrolls), the browser puts the
     moving end at that thing's place in the page, far up or down the
     text and often at its very start. As in Word, the moving end goes to
     the words nearest the pointer within the view instead: after the
     browser has moved it, and each frame while the view scrolls. */
  var lbDrag=null;               /* {ev, x, y, raf} while words are dragged */
  function lbDragDown(e){
    lbDragEnd();
    if(!isLogbook()||mode!=='edit'||deckEl.hidden) return;
    /* Shift with the right button is the logbook's menu (lbMenuEvent).
       The press must not stretch the highlight to the pointer, as Shift
       with the left button does: on the highlight it keeps it, and
       anywhere else it puts the caret there, as a plain right-click does */
    if(e.button===2&&e.shiftKey){
      var t2=lbTx();
      if(!t2||!t2.contains(e.target)) return;
      e.preventDefault();
      var s2=window.getSelection(),on=false;
      if(s2&&s2.rangeCount&&!s2.isCollapsed){
        var rs=s2.getRangeAt(0).getClientRects();
        for(var i=0;i<rs.length&&!on;i++)
          on=e.clientX>=rs[i].left&&e.clientX<=rs[i].right
            &&e.clientY>=rs[i].top&&e.clientY<=rs[i].bottom;
      }
      if(!on) lbCaretAtPoint(e.clientX,e.clientY,false);
      return;
    }
    if(e.button!==0) return;
    var tx=lbTx();
    if(!tx||!tx.isContentEditable||!tx.contains(e.target)) return;
    lbDrag={ev:e,x:e.clientX,y:e.clientY,raf:0};
  }
  /* A press on words not being typed in (a picture was selected, or Escape
     let go of them) that nothing else on the page took: startMove hands it
     here. Once it is a drag the words are opened where the press was and
     highlighted from there, as from a margin. A press that stays put is a
     click (lbWire). */
  function lbDragShut(e){
    var tx=lbTx();
    if(!tx||tx.__lbDead||!tx.contains(e.target)||e.shiftKey||e.ctrlKey
       ||e.metaKey||e.altKey) return;
    lbDrag={ev:e,x:e.clientX,y:e.clientY,raf:0,shut:true};
  }
  function lbDragMove(e){
    if(!lbDrag) return;
    if(lbDrag.shut){
      var d=lbDrag;
      if(!(e.buttons&1)){lbDragEnd();return;}
      if(Math.abs(e.clientX-d.x)+Math.abs(e.clientY-d.y)<5) return;
      lbDragEnd();
      if(lbCaretAtPoint(d.x,d.y,false)){
        lbMg={tx:lbTx(),at:Date.now()};lbMarginMove(e);}
      return;
    }
    /* (a press another handler took is no highlighting) */
    if(!(e.buttons&1)||lbDrag.ev.defaultPrevented){lbDragEnd();return;}
    lbDrag.x=e.clientX;lbDrag.y=e.clientY;
    if(!lbDrag.raf) lbDrag.raf=requestAnimationFrame(lbDragFix);
  }
  function lbDragFix(){
    var d=lbDrag; if(!d) return;
    d.raf=0;
    var tx=lbTx(),sel=window.getSelection();
    if(!tx||!sel||!sel.rangeCount||!tx.contains(sel.anchorNode)) return;
    var sr=stage.getBoundingClientRect();
    var x=Math.max(sr.left+2,Math.min(sr.right-2,d.x)),
        y=Math.max(sr.top+2,Math.min(sr.bottom-2,d.y));
    var out=x!==d.x||y!==d.y;
    if(!out){
      var el=document.elementFromPoint(x,y);
      if(!el||tx.contains(el)) return;
    }
    var g=lbTextPoint(tx,x,y);
    /* no words near (a page's empty foot): below the last line, the end
       of the text; above the first, its start */
    if(!g){
      var tr=tx.getBoundingClientRect(),ps=paraEls(tx);
      var p=y>tr.bottom?ps[ps.length-1]:y<tr.top?ps[0]:null;
      if(p){g=document.createRange();g.selectNodeContents(p);g.collapse(y<tr.top);}
    }
    if(g&&!(sel.focusNode===g.startContainer&&sel.focusOffset===g.startOffset))
      try{sel.extend(g.startContainer,g.startOffset);}catch(e2){}
    if(out) d.raf=requestAnimationFrame(lbDragFix);
  }
  function lbDragEnd(){
    if(lbDrag&&lbDrag.raf) cancelAnimationFrame(lbDrag.raf);
    lbDrag=null;
  }
  /* the ribbon's doors, wired once */
  /* ---- Date and time, symbol, checklist ----
     All three put plain characters into the running text, so they are
     words like any other: they travel to .docx, PDF, a paste and the
     version history unchanged, and Ctrl+Z takes them back. A checklist's
     box is ☐ or ☑ at the start of a paragraph; a click on it ticks it, and
     Checklist puts one on each paragraph the caret or the selection is in
     (or takes them off again). */
  var LB_SYMS=['\u00b1','\u00d7','\u00f7','\u2248','\u2260','\u2264',
    '\u2265','\u221e','\u00b0','\u00b5','\u00c5','\u03a9','\u2030',
    '\u221a','\u2211','\u222b','\u2202','\u2207','\u221d',
    '\u03b1','\u03b2','\u03b3','\u03b4','\u03b5','\u03b8','\u03bb',
    '\u03c0','\u03c1','\u03c3','\u03c4','\u03c6','\u03c7',
    '\u03c8','\u03c9','\u0394','\u03a3','\u03a6','\u03a8',
    '\u2192','\u2190','\u2191','\u2193','\u21d2','\u21d4','\u2194',
    '\u00b7','\u2022','\u2026','\u2013','\u2014','\u2032','\u2033',
    '\u00a9','\u00ae','\u2122','\u00a7','\u00b6','\u2020','\u2713',
    '\u2717','\u00bd','\u00bc','\u00b2','\u00b3','\u2080','\u2081',
    '\u2082','\u20ac','\u00a3','\u00a5'];
  var LB_CHK_OPEN='\u2610',LB_CHK_DONE='\u2611';
  var lbInsRange=null;
  /* the caret in the running text, kept as a menu opens over it */
  function lbInsKeep(){
    var tx=lbEditor()||null,s=window.getSelection();
    if(tx&&s&&s.rangeCount&&tx.contains(s.getRangeAt(0).startContainer))
      lbInsRange=s.getRangeAt(0).cloneRange();
  }
  /* words in at the caret, one step of the journal */
  function lbInsText(txt){
    var tx=lbEnsureEditor(); if(!tx) return false;
    var s=window.getSelection();
    if(lbInsRange&&tx.contains(lbInsRange.startContainer)){
      s.removeAllRanges();s.addRange(lbInsRange);
    }
    lbInsRange=null;
    if(!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)){
      toast('Click in the text where it should go first');return false;}
    if(tx.__jvFlush) tx.__jvFlush();
    if(lbTrackOn()) lbTrackInsert(tx,txt);
    else edOp(tx,function(){
      var r=s.getRangeAt(0);
      r.deleteContents();
      var n=document.createTextNode(txt);
      r.insertNode(n);
      var r2=document.createRange();r2.setStartAfter(n);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    var d2=lbLive(); if(d2) lbSettle(d2,false);
    return true;
  }
  /* the formats a date and a time are written in, today's */
  function lbDateForms(now){
    now=now||new Date();
    var lg=now.toLocaleDateString(undefined,{day:'numeric',month:'long',
      year:'numeric'});
    var wd=now.toLocaleDateString(undefined,{weekday:'long',day:'numeric',
      month:'long',year:'numeric'});
    var tm=now.toLocaleTimeString(undefined,{hour:'2-digit',minute:'2-digit'});
    var iso=now.getFullYear()+'-'+('0'+(now.getMonth()+1)).slice(-2)+'-'
      +('0'+now.getDate()).slice(-2);
    return [[lg,'The date'],[now.toLocaleDateString(),'Short'],
      [iso,'Year-month-day (sorts in order)'],[wd,'With the day'],
      [tm,'The time'],[lg+', '+tm,'The date and the time']];
  }
  function lbDateMenu(m){
    m.innerHTML='';
    menuHead(m,'date and time');
    lbDateForms().forEach(function(f){
      var b=document.createElement('button');
      b.type='button';b.className='dc-mi';
      b.innerHTML='<span>'+esc(f[0])+'</span> <span class="lb-insw">'
        +esc(f[1])+'</span>';
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(m);lbInsText(f[0]);});
      m.appendChild(b);
    });
    /* a lab notebook's entry: the date and time as a heading of its own */
    var st=document.createElement('button');
    st.type='button';st.className='dc-mi';
    st.innerHTML='<span>Entry heading</span> <span class="lb-insw">'
      +'day, date and time</span>';
    st.addEventListener('mousedown',function(e){e.preventDefault();});
    st.addEventListener('click',function(e){
      e.stopPropagation();overlayHide(m);lbStamp();});
    m.appendChild(st);
  }
  function lbStamp(){
    var tx=lbEnsureEditor(); if(!tx) return;
    var s=window.getSelection();
    if(lbInsRange&&tx.contains(lbInsRange.startContainer)){
      s.removeAllRanges();s.addRange(lbInsRange);}
    lbInsRange=null;
    if(!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)){
      toast('Click in the text where the entry starts first');return;}
    var f=lbDateForms(),now=new Date();
    var txt=f[3][0]+', '+f[4][0];
    if(tx.__jvFlush) tx.__jvFlush();
    edOp(tx,function(){
      var r=s.getRangeAt(0);
      var p0=paraAt(tx,r.startContainer,r.startOffset);
      var p=document.createElement('p');
      p.setAttribute('data-st','h2');
      p.setAttribute('data-stamp',now.toISOString());
      p.textContent=txt;
      var nx=document.createElement('p');nx.appendChild(document.createElement('br'));
      if(p0&&p0.parentNode){
        if(paraEmpty(p0)){p0.parentNode.replaceChild(p,p0);}
        else p0.parentNode.insertBefore(p,p0.nextSibling);
      } else tx.appendChild(p);
      p.parentNode.insertBefore(nx,p.nextSibling);
      var r2=document.createRange();r2.setStart(nx,0);r2.collapse(true);
      s.removeAllRanges();s.addRange(r2);
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    var d2=lbLive(); if(d2) lbSettle(d2,false);
  }
  /* the symbols, the ones used lately first */
  function lbSymRecent(){
    try{var a=JSON.parse(localStorage.getItem('jv-lb-syms')||'[]');
      return Array.isArray(a)?a.filter(function(x){return typeof x==='string'
        &&x.length<=2;}).slice(0,10):[];}catch(e){return [];}
  }
  function lbSymMenu(m){
    m.innerHTML='';
    function grid(list){
      var g=document.createElement('div');g.className='lb-symgrid';
      list.forEach(function(ch){
        var b=document.createElement('button');
        b.type='button';b.className='lb-sym';b.textContent=ch;
        b.title='U+'+ch.charCodeAt(0).toString(16).toUpperCase()
          .padStart(4,'0');
        b.addEventListener('mousedown',function(e){e.preventDefault();});
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(m);
          if(lbInsText(ch)){
            var a=lbSymRecent().filter(function(x){return x!==ch;});
            a.unshift(ch);
            try{localStorage.setItem('jv-lb-syms',JSON.stringify(a.slice(0,10)));}
            catch(e2){}
          }
        });
        g.appendChild(b);
      });
      m.appendChild(g);
    }
    var rec=lbSymRecent();
    if(rec.length){menuHead(m,'used lately');grid(rec);}
    menuHead(m,'symbols');
    grid(LB_SYMS);
  }
  /* ---- the checklist: ☐ / ☑ at the start of each paragraph in reach */
  function lbChkToggleParas(){
    var tx=lbEnsureEditor(); if(!tx) return;
    var s=window.getSelection();
    if(!s.rangeCount||!tx.contains(s.getRangeAt(0).startContainer)){
      toast('Click in the paragraphs that should be a checklist first');return;}
    if(tx.__jvFlush) tx.__jvFlush();
    var ps=(typeof paraTouched==='function')?paraTouched(tx):[];
    if(!ps.length){
      var r0=s.getRangeAt(0),p0=paraAt(tx,r0.startContainer,r0.startOffset);
      if(p0) ps=[p0];
    }
    if(!ps.length) return;
    function lead(p){
      var w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT),n;
      while((n=w.nextNode())) if(n.nodeValue.length) return n;
      return null;
    }
    var all=ps.every(function(p){
      var n=lead(p),c=n&&n.nodeValue.charAt(0);
      return c===LB_CHK_OPEN||c===LB_CHK_DONE;});
    /* a caret at the start of a paragraph about to get a box goes after
       the box, so the words typed next follow it */
    var cr0=s.isCollapsed?s.getRangeAt(0):null;
    var cp0=cr0?paraAt(tx,cr0.startContainer,cr0.startOffset):null;
    var atStart=!!(cp0&&(paraEmpty(cp0)
      ||paraAtStart(cp0,cr0.startContainer,cr0.startOffset)));
    var after=null;
    /* (only the box's own characters are put in or taken out: a node given
       new words whole loses the caret or the highlight in it) */
    edOp(tx,function(){
      ps.forEach(function(p){
        var n=lead(p);
        if(all){
          if(n) n.deleteData(0,/^[\u2610\u2611]\s?/.exec(n.nodeValue)[0].length);
        } else if(!(n&&/^[\u2610\u2611]/.test(n.nodeValue))){
          if(n){
            n.insertData(0,LB_CHK_OPEN+' ');
            if(p===cp0&&atStart) after=[n,2];
          } else{
            var br=p.querySelector('br');
            var t=document.createTextNode(LB_CHK_OPEN+' ');
            if(br) p.insertBefore(t,br); else p.appendChild(t);
            if(p===cp0) after=[t,2];
          }
        }
      });
      if(after){
        var ra=document.createRange();ra.setStart(after[0],after[1]);
        ra.collapse(true);s.removeAllRanges();s.addRange(ra);
      }
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    var d2=lbLive(); if(d2) lbSettle(d2,false);
  }
  /* a click on a box ticks it (or unticks it): the character under the
     pointer, read by caretRangeFromPoint, and only when the pointer is
     on it */
  function lbChkClick(e){
    if(!isLogbook()||e.button!==0||e.shiftKey||e.ctrlKey||e.metaKey) return;
    var live=lbEditor(),tx=live||lbTx();
    if(!tx||!tx.contains(e.target)) return;
    /* not being typed in yet: the click opens the text first, and the
       box is looked for again in the text it opened */
    if(!live){
      var x=e.clientX,y=e.clientY;
      setTimeout(function(){lbChkAt(x,y);},40);
      return;
    }
    if(lbChkAt(e.clientX,e.clientY)){e.preventDefault();e.stopPropagation();}
  }
  function lbChkAt(x,y){
    var tx=lbEditor(); if(!tx) return false;
    var cr=document.caretRangeFromPoint?document.caretRangeFromPoint(x,y):null;
    if(!cr||cr.startContainer.nodeType!==3||!tx.contains(cr.startContainer))
      return false;
    var n=cr.startContainer,o=cr.startOffset,at=-1;
    [o,o-1].forEach(function(k){
      if(at<0&&k>=0&&k<n.nodeValue.length){
        var c=n.nodeValue.charAt(k);
        if(c===LB_CHK_OPEN||c===LB_CHK_DONE) at=k;
      }
    });
    if(at<0) return false;
    var rr=document.createRange();rr.setStart(n,at);rr.setEnd(n,at+1);
    var b=rr.getBoundingClientRect();
    if(x<b.left-2||x>b.right+2||y<b.top-2||y>b.bottom+2) return false;
    if(tx.__jvFlush) tx.__jvFlush();
    edOp(tx,function(){
      var c=n.nodeValue.charAt(at);
      n.replaceData(at,1,c===LB_CHK_OPEN?LB_CHK_DONE:LB_CHK_OPEN);
      /* the press put the caret beside the box: past it, the words typed
         next follow the box and are not in front of it */
      var s=window.getSelection();
      if(s.isCollapsed&&s.anchorNode===n&&s.anchorOffset>=at
         &&s.anchorOffset<at+2) s.collapse(n,Math.min(n.length,at+2));
    });
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    var d2=lbLive(); if(d2) lbSettle(d2,false);
    return true;
  }
  function lbInsBoot(){
    [['lb-date','lb-date-menu',lbDateMenu],['lb-symbol','lb-symbol-menu',
      lbSymMenu]].forEach(function(p){
      var b=$('#'+p[0]),m=$('#'+p[1]);
      if(!b||!m) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();lbInsKeep();});
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(m.hidden){lbInsKeep();p[2](m);overlayShow(b,m);floatMenu(b,m);
          b.setAttribute('aria-expanded','true');}
        else{overlayHide(m);b.setAttribute('aria-expanded','false');}
      });
    });
    var ck=$('#lb-check');
    if(ck){
      ck.addEventListener('mousedown',function(e){e.preventDefault();});
      ck.addEventListener('click',function(e){
        e.stopPropagation();lbChkToggleParas();});
    }
    document.addEventListener('click',lbChkClick,true);
  }
  function lbBoot(){
    document.addEventListener('contextmenu',lbMenuEvent,true);
    lbMarginBoot();
    lbNavBoot();
    $$('.lb-st',deckEl).forEach(function(b){
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){
        lbStyle(b.dataset.st);
        /* folded away, the gallery hangs over the page: a style picked
           puts it away, and so does typing (lbWire) */
        var m=b.closest('.rbn-foldmenu');
        if(m) overlayHide(m);
      });
    });
    /* the gallery's More: every style, by name */
    var smb=$('#lb-stmore'),smm=$('#lb-stmore-menu');
    if(smb&&smm){
      $$('.rbn-lbstyles .lb-st',deckEl).forEach(function(t){
        var b=document.createElement('button');b.type='button';
        b.className='dc-mi lb-mi lb-stm';b.dataset.st=t.dataset.st;
        b.textContent=t.textContent.trim();b.title=t.title;
        b.addEventListener('mousedown',function(e){e.preventDefault();});
        b.addEventListener('click',function(){
          overlayHide(smm);smb.setAttribute('aria-expanded','false');
          lbStyle(b.dataset.st);});
        smm.appendChild(b);
      });
      /* the word styles, under the paragraph styles (on the row too when
         the window has the room) */
      var wh=document.createElement('div');wh.className='hd-lab';
      wh.textContent='Word styles';smm.appendChild(wh);
      Object.keys(TSTYLE_WORD).forEach(function(id){
        var b=document.createElement('button');b.type='button';
        b.className='dc-mi lb-mi lb-csm';b.dataset.cs=id;
        b.textContent=TSTYLE_WORD[id].label;
        b.addEventListener('mousedown',function(e){e.preventDefault();});
        b.addEventListener('click',function(){
          overlayHide(smm);smb.setAttribute('aria-expanded','false');
          if(!wordStyleSelection(id))
            toast('Highlight some words first',4000);});
        smm.appendChild(b);
      });
      smb.addEventListener('mousedown',function(e){e.preventDefault();});
      smb.addEventListener('click',function(e){
        e.stopPropagation();
        var open=smm.hidden;
        if(open){overlayShow(smb,smm);smb.setAttribute('aria-expanded','true');
          floatMenu(smb,smm);}
        else{overlayHide(smm);smb.setAttribute('aria-expanded','false');}
      });
    }
    var pb=$('#lb-pagebreak');
    if(pb){
      pb.addEventListener('mousedown',function(e){e.preventDefault();});
      pb.addEventListener('click',function(){lbPageBreak();});
    }
    /* Size, as Margins */
    var zb=$('#lb-size'),zm=$('#lb-size-menu');
    if(zb&&zm){
      LB_PAPERS.forEach(function(e){
        var b=document.createElement('button');b.type='button';
        b.className='dc-mi lb-mi lb-tickmi';b.dataset.paper=e[0];
        b.setAttribute('role','menuitemradio');
        b.textContent=e[1]+', '+e[2];
        b.addEventListener('click',function(){
          overlayHide(zm);zb.setAttribute('aria-expanded','false');
          lbPaper(e[0],pageOf().aw>pageOf().ah);});
        zm.appendChild(b);
      });
      zb.addEventListener('click',function(e){
        e.stopPropagation();
        var open=zm.hidden;
        /* a tick beside the paper the pages have */
        if(open) $$('.dc-mi[data-paper]',zm).forEach(function(x){
          x.setAttribute('aria-checked',String(x.dataset.paper===lbPaperOf()));});
        if(open){overlayShow(zb,zm);zb.setAttribute('aria-expanded','true');
          floatMenu(zb,zm);}
        else{overlayHide(zm);zb.setAttribute('aria-expanded','false');}
      });
    }
    var mb=$('#lb-margins'),mm=$('#lb-margins-menu');
    if(mb&&mm){
      LB_MARGINS.forEach(function(e){
        var b=document.createElement('button');b.type='button';
        b.className='dc-mi lb-mi lb-tickmi';
        b.setAttribute('role','menuitemradio');
        var v=e[1];b._lbm=v;
        var cm=function(x){return (x/10).toFixed(2).replace(/\.?0+$/,'');};
        b.textContent=e[0]+', '+(v.t===v.l?cm(v.t)+' cm all round'
          :cm(v.t)+' cm top and bottom, '+cm(v.l)+' cm sides');
        b.addEventListener('click',function(){
          overlayHide(mm);mb.setAttribute('aria-expanded','false');
          lbSetMargins(v);});
        mm.appendChild(b);
      });
      mb.addEventListener('click',function(e){
        e.stopPropagation();
        var open=mm.hidden;
        /* a tick beside the margins the pages have */
        if(open){
          var m0=lbMarg();
          $$('.dc-mi',mm).forEach(function(x){
            var w=x._lbm;
            x.setAttribute('aria-checked',String(!!w&&w.t===m0.t&&w.r===m0.r
              &&w.b===m0.b&&w.l===m0.l));});
        }
        if(open){overlayShow(mb,mm);mb.setAttribute('aria-expanded','true');
          floatMenu(mb,mm);}
        else{overlayHide(mm);mb.setAttribute('aria-expanded','false');}
      });
    }
    var po=$('#lb-portrait'),la=$('#lb-landscape');
    if(po) po.addEventListener('click',function(){lbOrient(false);});
    if(la) la.addEventListener('click',function(){lbOrient(true);});
    var hd=$('#lb-headings');
    if(hd) hd.addEventListener('click',function(){lbNavToggle();});
    var toc=$('#lb-toc');
    if(toc){
      toc.addEventListener('mousedown',function(e){e.preventDefault();});
      toc.addEventListener('click',function(){lbTocInsert();});
    }
    /* References › Captions › List of figures, List of tables */
    [['#lb-lof','figure'],['#lb-lot','table']].forEach(function(d){
      var b=$(d[0]);
      if(!b) return;
      b.addEventListener('mousedown',function(e){e.preventDefault();});
      b.addEventListener('click',function(){lbListInsert(d[1]);});
    });
    $$('.lb-wrap',deckEl).forEach(function(b){
      b.addEventListener('click',function(){lbWrapSet(b.dataset.wrap);});});
    var sd=$('#lb-wside');
    if(sd) sd.addEventListener('change',function(){lbWrapSet('side:'+sd.value);});
    /* the caret moving through the running text: its paragraph's style
       pressed on the ribbon */
    document.addEventListener('selectionchange',function(){
      if(!isLogbook()) return;
      lbStyleSync();
      lbSpacingSync();
      lbNavHereSoon();
    });
    stage.addEventListener('scroll',function(){
      if(isLogbook()) lbNavHereSoon();},{passive:true});
    lbSpacingBoot();
    lbFontBoot();
    lbKeepBoot();
    lbHyphBoot();lbDcBoot();
    lbLnBoot();
    lbTplBoot();
    lbInsBoot();
  }
