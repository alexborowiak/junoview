/* 67-interactive-guides.js: a sign and an arrow at the next thing to
   click. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Interactive guides ----
     The lines objects snap to are the other guides (00-page.js).
     A guide goes through one feature in the file that is open. A
     presentation's guide adds a practice slide after the one on screen,
     with what the guide points at on it, and takes it away again when the
     guide ends. Started with no file of its kind open (from Home), a guide
     makes a practice file of its own: unsaved and off every list until it
     is changed after the guide (gdScratch).
     Each kind has its basics first (`tour`), which plays by itself the
     first time a file of that kind is opened.

     A step is a sign, drawn as Home's introduction draws its signs, and an
     arrow to the control. The guide presses nothing. A step is over when
     what it asks for has happened (`done`), when its control has been
     pressed (`click`), or when its Next is pressed (`next`). A step whose
     `needs` have gone (a pop-up shut, the selection lost) hands back to the
     step before it. A step already done when its turn comes is passed
     over.

     A step: say, sub (a second line), at (a selector, or a function giving
     an element or a rect; none puts the sign over the page), side (where
     the sign goes: below, above, left, right), enter(m), needs(m),
     done(m), click, next. m is the step's own memory. opt marks a step
     that is usually done already (the tab is showing): it is not counted
     in "2 of 5". */
  var GD_NS='http://www.w3.org/2000/svg',GD_GAP=54;
  var gdRun=null,gdWait=0,gdLayerEl=null;

  /* ---- what the steps read ---- */
  function gdObj(name){
    var s=pres&&pres.slides[cur],as=(s&&s.annots)||[];
    for(var i=0;i<as.length;i++)
      if(as[i]&&as[i].name===name) return {a:as[i],i:i};
    return null;
  }
  function gdObjEl(name){
    var o=gdObj(name);
    return o?$('#deck-stage .annot-layer .an-item[data-idx="'+o.i+'"]'):null;
  }
  /* the clone of a named object on this slide (one of its set, placed
     apart from it), and what draws it */
  function gdCloneOf(name){
    var o=gdObj(name),s=pres&&pres.slides[cur],as=(s&&s.annots)||[];
    if(!o||!o.a.cmp) return null;
    for(var i=0;i<as.length;i++){
      var a=as[i];
      if(i!==o.i&&a&&a.cmp===o.a.cmp&&a.cinst!==o.a.cinst) return {a:a,i:i};
    }
    return null;
  }
  function gdCloneEl(name){
    var c=gdCloneOf(name);
    return c?$('#deck-stage .annot-layer .an-item[data-idx="'+c.i+'"]'):null;
  }
  /* two boxes, in page percent, that do not overlap */
  function gdApart(a,b){
    return a.x+a.w<=b.x+0.5||b.x+b.w<=a.x+0.5
      ||a.y+a.h<=b.y+0.5||b.y+b.h<=a.y+0.5;
  }
  function gdPicked(names){
    var sel=cmpSelIdxs();
    return names.every(function(n){
      var o=gdObj(n);return !!o&&sel.indexOf(o.i)>=0;});
  }
  function gdLinked(n1,n2){
    var a=gdObj(n1),b=gdObj(n2);
    function to(x,y){
      return !!y.lid&&(x.lnk||[]).some(function(l){return l.of===y.lid;});}
    return !!(a&&b&&(to(a.a,b.a)||to(b.a,a.a)));
  }
  /* the tab is showing with its tools. In another arrangement of the
     ribbon (07) the tab may not be there, or hold something else: gdExpand
     asks for the tab the control is on */
  function gdOnTab(t){
    return rbnCurrentId()!=='default'
      ||(activeTab()===t&&!ribbonFolded());}
  function gdShown(sel){
    var e=$(sel);
    if(!e||e.hidden||e.closest('[hidden]')) return false;
    var r=e.getBoundingClientRect();
    return r.width>0&&r.height>0;
  }
  /* a logbook's Focus keeps a paragraph or a sentence lit (not Everything) */
  function gdFocusOn(){
    return typeof lbFocusMode==='function'&&!!lbFocusMode();
  }
  /* a row of the Style system's side list, and the Reset under it */
  function gdStyleRow(label){
    return $$('#dg-list .dg-row').filter(function(r){
      var n=$('.dg-name',r);return n&&n.textContent===label;})[0]||null;
  }
  function gdStyleOn(label){
    var r=gdStyleRow(label);
    return !!(r&&r.classList.contains('on'));
  }
  function gdStyleFix(label){
    var r=gdStyleRow(label),n=r&&r.nextElementSibling;
    return (n&&n.classList.contains('dg-rownote'))?$('.dg-cnt-fix',n):null;
  }
  /* a row of the Link pop-up, by what it says */
  function gdLinkRow(label){
    return $$('#cmp-link-menu .cmp-chk').filter(function(b){
      var s=$('span:not(.lnk-ic)',b);
      return s&&s.textContent===label;})[0]||null;
  }
  function gdLinkRowOn(label){
    var r=gdLinkRow(label);
    return !!(r&&r.classList.contains('on'));
  }
  /* a row of the Layers pane, by its name: the row, or its eye or lock */
  function gdLayerRow(name,part){
    var row=$$('#selpane-list .sp-row').filter(function(r){
      var t=$('.sp-t',r);return t&&t.textContent===name;})[0]||null;
    if(!row||!part) return row;
    return $$('.sp-act',row)[part==='eye'?0:1]||null;
  }
  function gdCodeBox(){
    var s=pres&&pres.slides[cur],as=(s&&s.annots)||[];
    for(var i=0;i<as.length;i++)
      if(as[i]&&as[i].k==='code') return {a:as[i],i:i};
    return null;
  }
  function gdCodeEl(q){
    var c=gdCodeBox();
    var el=c?$('#deck-stage .annot-layer .an-item[data-idx="'+c.i+'"]'):null;
    return (el&&q)?$(q,el):el;
  }
  /* the practice code box is running (53c's runs in hand) */
  function gdCodeRunning(){
    var c=gdCodeBox();
    return !!(c&&typeof cbOuts!=='undefined'&&cbRunOf(c.a));
  }
  /* what went wrong with the code's last run: 'load' when Python itself
     could not start (its first start needs the internet), 'code' for a
     mistake in the code, '' when it answered or has not run */
  function gdCodeWrong(){
    var c=gdCodeBox(),o=c&&c.a.out;
    if(!o||typeof o!=='object'||o.ok||gdCodeRunning()) return '';
    return /could not (load|start)|took too long/.test(o.t||'')?'load':'code';
  }
  /* where on the empty slide to click: its middle, as a rect */
  function gdSlideSpot(){
    var sl=$('#deck-stage .slide'),r=sl&&sl.getBoundingClientRect();
    if(!r||r.width<40) return null;
    return {left:r.left+r.width*0.3,top:r.top+r.height*0.42,
      width:r.width*0.4,height:r.height*0.2};
  }
  /* the steps both Link guides share: pick two, Link, tick what to match.
     ticked says the rows are ticked as the pop-up first opens */
  function gdLinkSteps(a,b,noun,rows,ticked){
    var both=function(){return gdPicked([a,b]);};
    var pop=function(){return !!$('#cmp-link-menu');};
    var steps=[
      {say:'Click this '+noun,
       at:function(){return gdObjEl(a);},
       done:function(){return gdPicked([a])||gdLinked(a,b);}},
      {say:'Hold Shift and click this '+noun,
       at:function(){return gdObjEl(b);},
       needs:function(){return gdPicked([a])||gdLinked(a,b);},
       done:function(){return both()||gdLinked(a,b);}},
      {say:'Click Object',opt:1,at:'#rbn-tab-object',
       needs:function(){return both()||gdLinked(a,b);},
       done:function(){return gdOnTab('object')||gdLinked(a,b);}},
      {say:'Click Link',at:'#fmt-cmp-link',
       needs:function(){return (both()&&gdOnTab('object'))||gdLinked(a,b);},
       done:function(){return pop()||gdLinked(a,b);}}];
    rows.forEach(function(label){
      steps.push({say:'Tick '+label,opt:ticked,side:'left',
        at:function(){return gdLinkRow(label);},
        needs:function(){return pop()||gdLinked(a,b);},
        done:function(){return gdLinkRowOn(label)||gdLinked(a,b);}});
    });
    steps.push({say:'Click Link',side:'left',at:'#cmp-link-menu .cmp-go',
      needs:function(){return pop()||gdLinked(a,b);},
      done:function(){return gdLinked(a,b);}});
    return steps;
  }
  /* the row of ribbon tabs, as one rect (the row's own box has none) */
  function gdTabRow(){
    var r=null;
    $$('.rbn-tabset .rbn-tab').forEach(function(t){
      var b=t.getBoundingClientRect();
      if(b.width<2) return;
      if(!r) r={left:b.left,top:b.top,right:b.right,bottom:b.bottom};
      else {r.left=Math.min(r.left,b.left);r.top=Math.min(r.top,b.top);
        r.right=Math.max(r.right,b.right);r.bottom=Math.max(r.bottom,b.bottom);}
    });
    return r?{left:r.left,top:r.top,width:r.right-r.left,
      height:r.bottom-r.top}:null;
  }
  /* The tab that brings a ribbon control out: another tab is showing, or
     the tools are folded away or on auto-hide. null while the control is
     out, and for one that is not on the ribbon. */
  function gdTabBtn(sel){
    var el=$(sel),g=el&&el.closest('#edit-tools .rbn-grp[data-tab]');
    if(!g) return null;
    if(g.dataset.tab===activeTab()&&!ribbonFolded()
       &&(!rbnAuto||deckEl.classList.contains('rbn-peek'))) return null;
    var b=$('#rbn-tab-'+g.dataset.tab),r=b&&b.getBoundingClientRect();
    return (r&&r.width>0)?b:null;
  }
  /* A control in a ribbon group folded for want of room is in the group's
     menu: its fold button, while that menu is shut */
  function gdFoldBtn(sel){
    var el=$(sel),mm=el&&el.closest('.rbn-foldmenu');
    if(!mm||!mm.hidden) return null;
    var g=el.closest('.rbn-grp'),b=g&&g.querySelector('.rbn-foldbtn');
    var r=b&&b.getBoundingClientRect();
    return (r&&r.width>0)?b:null;
  }
  function gdFoldName(sel){
    var b=gdFoldBtn(sel),t=b&&b.querySelector('span');
    return t?t.textContent.replace(/[ \s]*▾\s*$/,'').trim():'';
  }
  /* a guide as it runs: before a step whose control may be put away, a
     step that opens its tab and one that opens its fold (each passed over
     when there is nothing to open) */
  function gdExpand(g){
    var out=[];
    g.steps.forEach(function(st){
      if(typeof st.at==='string'&&st.at.indexOf('#rbn-tab-')!==0){
        var sel=st.at;
        /* over once the control is out where it can be pressed; while it
           is not on the page at all there is nothing to open. Never over
           while what the step needs is missing: a step that is over sends
           the guide on, not back to where the missing thing is asked for */
        var ok=function(m){return !st.needs||st.needs(m);};
        out.push({say:function(){
            var b=gdTabBtn(sel);return 'Click '+(b?b.textContent.trim():'');},
          opt:1,at:function(){return gdTabBtn(sel);},needs:st.needs,
          done:function(m){return (ok(m)&&!!$(sel)&&!gdTabBtn(sel))
            ||gdDone(st,m);}});
        var out1=function(m){return ok(m)&&!gdTabBtn(sel);};
        out.push({say:function(){return 'Click '+gdFoldName(sel);},opt:1,
          at:function(){return gdFoldBtn(sel);},needs:out1,
          done:function(m){return (out1(m)&&!!$(sel)&&!gdFoldBtn(sel))
            ||gdDone(st,m);}});
        var w={};
        Object.keys(st).forEach(function(k){w[k]=st[k];});
        w.needs=function(m){return out1(m)&&!gdFoldBtn(sel);};
        out.push(w);
      } else out.push(st);
    });
    var x={};
    Object.keys(g).forEach(function(k){x[k]=g[k];});
    x.steps=out;x.src=g;
    return x;
  }
  function gdSays(step){
    return typeof step.say==='function'?step.say():step.say;
  }
  /* "click this, then this tab": the opening of most guides */
  function gdPickSteps(name,noun,tab,tabSays){
    return [
      {say:'Click this '+noun,at:function(){return gdObjEl(name);},
       done:function(){return gdPicked([name]);}},
      {say:'Click '+tabSays,opt:1,at:'#rbn-tab-'+tab,
       needs:function(){return gdPicked([name]);},
       done:function(){return gdOnTab(tab);}}];
  }
  /* a notes page's board, and the note being written: in the box at the
     top of the page, or open over it */
  function gdJn(){return typeof jnPageB!=='undefined'&&jnUp()?jnPageB:null;}
  function gdJnEd(){
    var B=gdJn();
    if(B&&B.take) return B.take;
    return (B&&typeof jnOpenNow!=='undefined'&&jnOpenNow&&jnOpenNow.ed)||null;
  }
  function gdJnIn(q){var e=gdJnEd();return e?$(q,e.el):null;}
  /* the note being written, else the first one kept (a practice page
     starts with none), and its type */
  function gdJnKept(){
    var cs=(pres&&pres.cards)||[];
    for(var i=0;i<cs.length;i++) if(cs[i]&&!cs[i].bin&&!cs[i].arch) return cs[i];
    return null;
  }
  function gdJnNote(){var e=gdJnEd();return e?e.note():gdJnKept();}
  function gdJnType(){
    var n=gdJnNote();
    return n&&n.type&&pres?jnTypeOf(pres.name,n.type):null;
  }
  /* a field added: the note's own, or one more on its type than the type
     starts with (Add field puts a typed note's on its type). Pure. */
  function gdJnGrown(n,t,start){
    if(n&&Array.isArray(n.fields)&&n.fields.length) return true;
    if(!t) return false;
    var s=(start||[]).filter(function(x){return x.id===t.id;})[0];
    return (t.props||[]).length>(s?(s.props||[]).length:0);
  }
  function gdJnField(){return gdJnGrown(gdJnNote(),gdJnType(),jnTypesStart());}
  /* the field added, and where its value is written in the note */
  function gdJnNewField(){
    var n=gdJnNote(),t=gdJnType();
    if(n&&Array.isArray(n.fields)&&n.fields.length)
      return n.fields[n.fields.length-1];
    return t&&gdJnField()?t.props[t.props.length-1]:null;
  }
  function gdJnFieldEl(){
    var n=gdJnNote(),f=gdJnNewField();
    return n&&f&&gdJnEd()?document.getElementById('jnp-'+f.id+'-'+n.id):null;
  }
  function gdJnView(v){var B=gdJn();return !!B&&B.host.classList.contains('is-'+v);}
  /* a row of a note's Type menu, by its name; the type's row in Home's
     Filter */
  function gdJnTypeRow(name){
    return $$('.jn-typemenu button').filter(function(b){
      return b.textContent.trim()===name;})[0]||null;
  }
  function gdJnFiltRow(){
    var t=gdJnType();
    return t?$$('.jn-filtmenu button').filter(function(b){
      return b.textContent.trim()===t.name;})[0]||null:null;
  }
  /* the board shows the note's type on its own */
  function gdJnShows(){
    var B=gdJn(),t=gdJnType();
    return !!B&&!!t&&B.st.ntype===t.id;
  }
  /* the question on screen is this one ("New project") */
  function gdAsked(t){
    var a=$('#ask-t');
    return gdShown('#ask-dlg')&&!!a&&a.textContent===t;
  }
  /* the Projects guide's practice project, while it is the one in hand,
     the last file made in it, and that file's name in File control */
  function gdProjIn(){
    var r=gdRun;
    return r&&r.proj&&binderOn()===r.proj?r.proj:'';
  }
  function gdProjFileNow(){
    var m=(gdRun&&gdRun.made)||[];
    return m.length?m[m.length-1]:'';
  }
  function gdProjRow(){
    var f=gdProjFileNow();
    var r=f?$$('#deck-folder .fdp-row').filter(function(x){
      return x.dataset.deck===f;})[0]:null;
    return r?$('.ct-go',r):null;
  }
  function gdProjOpen(){
    var f=gdProjFileNow();
    return !!f&&!!pres&&pres.name===f&&!$('#deck-folder')&&!projPageKey;
  }

  /* ---- what a practice slide or file starts with ---- */
  function gdWords(x,y,w,said,style,name,more){
    var a={k:'text',x:x,y:y,w:w,text:said,oid:mintOid()};
    applyStyleTo(a,style||'body');
    if(name) a.name=name;
    Object.keys(more||{}).forEach(function(k){a[k]=more[k];});
    return a;
  }
  function gdTile(x,y,w,h,said,name,fill){
    return {k:'text',x:x,y:y,w:w,h:h,fh:h,text:said,size:2.6,va:'m',
      fit:'shrink',align:'center',bgc:fill||'@surface',bdc:'@line',
      color:fill?'#ffffff':'@ink',b:1,name:name,oid:mintOid()};
  }
  /* a small bar chart drawn as a picture, 4:3 */
  function gdPicture(x,y,w,name,bars,ink){
    var svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120">'
      +'<rect width="160" height="120" fill="#f6f3ec"/>'
      +'<path d="M18 104H146M18 104V14" stroke="#555" stroke-width="1.5"/>';
    bars.forEach(function(v,i){
      svg+='<rect x="'+(26+i*24)+'" y="'+(104-v)+'" width="16" height="'+v
        +'" fill="'+ink+'"/>';
    });
    svg+='</svg>';
    return {k:'image',x:x,y:y,w:w,h:Math.round(w*16/9*0.75*100)/100,
      src:'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg),
      alt:name,name:name,oid:mintOid()};
  }
  function gdTitle(said){return gdWords(5,6,90,said,'h1');}
  /* the text a practice logbook starts with: headings to list, a word
     twice, a sentence that runs on. A logbook's heading is a paragraph
     wearing a heading style (data-st), as its templates write them: an
     <h1> comes in as a plain line and Contents would list nothing. */
  var GD_LOG_TEXT='<p data-st="h1">Blocking over the Tasman Sea</p>'
    +'<p>A block is a high that sits still for days and turns the weather '
    +'aside. This note looks at how often it happens in summer and what '
    +'it does to the rain.</p><p data-st="h2">How often</p>'
    +'<p>Blocked days vary from from year to year, with no clear trend '
    +'over the last forty summers, although the wettest summers were '
    +'nearly all ones with few blocked days and the driest were nearly all '
    +'ones with many, which is the pattern this note sets out to explain '
    +'in the sections that follow.</p><p data-st="h2">What it does</p>'
    +'<p>A blocked week is dry and still. The rain goes round it.</p>';
  function gdBoardTiles(){
    return [gdTile(8,14,24,16,'Question','Question','#3c7a89'),
      gdTile(40,14,24,16,'Method','Method','#7a5c9e'),
      gdTile(72,14,24,16,'Result','Result','#b5651d'),
      gdTile(40,58,24,16,'Next steps','Next steps')];
  }

  /* ---- the guides, by kind ----
     kind: pres (presentations and posters), log (logbooks), star
     (starboards), notes (notes pages) or proj (projects). A project is no
     file of its own: its guide runs on a practice presentation and goes
     on in the practice project made from there (`here`), which is put
     away as the guide ends (gdProjAway). app.js GUIDE_MENU names the same
     guides, in the same order, with what the list says about each. */
  var GUIDES=[
    {id:'tour-pres',kind:'pres',name:'The basics',tour:1,
     end:'That is the editor',
     steps:[
      /* an empty slide has nothing on it to click: it is added to */
      {say:'This is the slide',sub:function(){
         var s=pres&&pres.slides[cur];
         return (s&&(s.annots||[]).length)?'Click anything on the slide to change it'
           :'Double-click the slide to add something';},
       at:'#deck-stage .slide',side:'right',next:1},
      {say:'Your slides',sub:'Drag a slide to move it',at:'#film-list',
       side:'right',next:1},
      {say:'Every tool is on these tabs',at:gdTabRow,next:1},
      {say:'Search finds any tool',sub:'Alt+Q',at:'#rbn-search',next:1},
      {say:'Junoview saves as you work',at:'#dc-save',next:1},
      {say:'Present from here',at:'#dc-play',next:1}]},
    {id:'styles',kind:'pres',name:'Style system',
     end:'Every heading matches now',
     practice:function(){
       var d=styleDef('h1')||{size:5};
       return [gdTitle('The summer mean'),
         gdWords(5,40,90,'How often the Tasman blocks','h1',null,
           {size:Math.round(d.size*1.3*10)/10,color:'@accent'})];
     },
     steps:[
      {say:'Click Home',opt:1,at:'#rbn-tab-home',
       done:function(){return gdOnTab('home')||!!$('#deck-design');}},
      {say:'Click Style system',at:'#dsg-design-btn',
       needs:function(){return gdOnTab('home');},
       done:function(){return !!$('#deck-design');}},
      {say:'Click Heading 1',opt:1,side:'right',
       at:function(){return gdStyleRow('Heading 1');},
       needs:function(){return !!$('#deck-design');},
       done:function(){return gdStyleOn('Heading 1');}},
      {say:'One heading does not match',sub:'Click Reset',side:'right',
       at:function(){return gdStyleFix('Heading 1');},
       needs:function(){return gdStyleOn('Heading 1');},
       done:function(){return gdStyleOn('Heading 1')
         &&!gdStyleFix('Heading 1');}},
      {say:'Click + to make every heading bigger',
       at:'#dg-body .dg-grp[data-group="size"] .dg-b[title="Bigger"]',
       needs:function(){return gdStyleOn('Heading 1');},
       enter:function(m){m.size=styleDef('h1').size;},
       done:function(m){return styleDef('h1').size>m.size+0.01;}},
      {say:'Click Close',at:'#dg-close',side:'left',
       done:function(){return !$('#deck-design');}}]},
    {id:'code',kind:'pres',name:'Runnable code',
     end:function(){
       return gdCodeWrong()==='load'
         ?'Python needs the internet the first time. Click Run again once '
           +'you are online'
         :'The answer shows under the code';},
     practice:function(){return [gdTitle('Code that runs on the slide')];},
     steps:[
      {say:'Click Insert',at:'#rbn-tab-images',
       done:function(){return gdOnTab('images')||!!gdCodeBox();}},
      {say:'Click Runnable code',at:'#et-runcode',
       needs:function(){return gdOnTab('images')||!!gdCodeBox();},
       done:function(){
         var b=$('#et-runcode');
         return !!gdCodeBox()
           ||!!(b&&b.getAttribute('aria-pressed')==='true');}},
      {say:'Click on the slide',side:'above',at:gdSlideSpot,
       needs:function(){
         var b=$('#et-runcode');
         return !!gdCodeBox()
           ||!!(b&&b.getAttribute('aria-pressed')==='true');},
       done:function(){return !!gdCodeBox();}},
      {say:'Type print(2 + 2)',side:'above',
       at:function(){return gdCodeEl();},
       needs:function(){return !!gdCodeBox();},
       done:function(m){
         var c=gdCodeBox(),t=c?String(c.a.text||''):'';
         var ta=gdCodeEl('textarea');
         if(ta) t=ta.value;
         if(t!==m.t){m.t=t;m.at=Date.now();return false;}
         return t.trim().length>2&&Date.now()-m.at>900;}},
      /* over once the answer is there, not as Run is pressed: Python can
         take a while to start the first time. It is over too when Python
         cannot start here, as no press of Run brings an answer then */
      {say:function(){return gdCodeRunning()?'Wait for the answer':'Click Run';},
       sub:function(){
         return gdCodeWrong()==='code'?'It shows an error: correct the code '
           +'first':'';},
       side:'left',
       /* Run is Stop while it runs, so the ring moves to the box */
       at:function(){
         return gdCodeEl(gdCodeRunning()?'':'.an-code-run');},
       needs:function(){return !!gdCodeBox();},
       done:function(m){
         var c=gdCodeBox(),on=gdCodeRunning();
         if(on!==!!m.on){m.on=on;gdRun.key='';}
         return !!(c&&!on&&c.a.out
           &&(c.a.out.ok||gdCodeWrong()==='load'));}}]},
    {id:'link',kind:'pres',name:'Link two pictures',
     end:'These two pictures stay the same size',
     practice:function(){
       return [gdTitle('Two summers'),
         gdPicture(5,24,50,'Big picture',[40,62,30,78,52],'#3c7a89'),
         gdPicture(62,24,28,'Small picture',[70,34,58,26,44],'#b5651d')];
     },
     steps:gdLinkSteps('Big picture','Small picture','picture',
       ['Width','Height'],1).concat([
      {say:'Drag a corner of this picture',sub:'The other picture follows',
       at:function(){return gdObjEl('Big picture');},
       needs:function(){return gdLinked('Big picture','Small picture');},
       enter:function(m){
         var o=gdObj('Big picture');m.w=o?o.a.w:0;
         /* both pictures are still picked from linking them, and a pick
            of two shows only the pair's corners: the step starts with
            this picture alone in hand, its own corners showing */
         var l=$('#deck-stage .annot-layer');
         if(o&&l) selectAnnot(l,o.i);},
       done:function(m){
         var o=gdObj('Big picture');
         return !!o&&Math.abs(o.a.w-m.w)>0.5&&!gdRun.down;}}])},
    {id:'linktext',kind:'pres',name:'Link text styles',
     end:'These two labels keep the same look',
     practice:function(){
       return [gdTitle('Two summers, side by side'),
         gdWords(5,40,40,'Blocked days','body','First label'),
         gdWords(55,40,40,'El Niño summers','body','Second label',
           {size:3.8,color:'@accent'})];
     },
     steps:gdLinkSteps('First label','Second label','label',
       ['Text style'],0).concat([
      {say:'Click this label and press Ctrl+B',sub:'Both go bold',
       at:function(){return gdObjEl('First label');},
       needs:function(){return gdLinked('First label','Second label');},
       enter:function(m){
         var o=gdObj('First label');m.b=o?!!o.a.b:false;},
       done:function(m){
         var o=gdObj('First label'),p=gdObj('Second label');
         return !!(o&&p&&!!o.a.b!==m.b&&!!p.a.b===!!o.a.b);}}])},
    {id:'layers',kind:'pres',name:'Layers',
     end:'Hidden, locked and kept in the list',
     practice:function(){
       return [gdTitle('Three boxes, one on another'),
         gdTile(14,30,34,34,'Back','Back','#3c7a89'),
         gdTile(30,40,34,34,'Middle','Middle','#7a5c9e'),
         gdTile(46,50,34,34,'Front','Front','#b5651d')];
     },
     steps:[
      {say:'Click View',opt:1,at:'#rbn-tab-view',
       done:function(){return gdOnTab('view')||gdShown('#selpane');}},
      {say:'Click Layers',at:'#objects-btn',
       done:function(){return gdShown('#selpane');}},
      {say:'Hide Front',sub:'Click the eye',side:'left',clear:'#selpane',
       at:function(){return gdLayerRow('Front','eye');},
       needs:function(){return gdShown('#selpane');},
       done:function(){var o=gdObj('Front');return !!(o&&o.a.hide);}},
      {say:'Lock Middle',sub:'Click the lock',side:'left',clear:'#selpane',
       at:function(){return gdLayerRow('Middle','lock');},
       needs:function(){return gdShown('#selpane');},
       done:function(){
         var o=gdObj('Middle');return !!(o&&lockMode(o.a));}}]},
    {id:'clone',kind:'pres',name:'Clones',
     end:'Change one clone and every clone follows',
     /* the box sits left of the middle: its clone has room beside it */
     practice:function(){
       return [gdTitle('One box, used again'),
         gdTile(10,34,30,22,'Our project','Logo','#3c7a89')];
     },
     steps:gdPickSteps('Logo','box','object','Object').concat([
      {say:'Click Clone',at:'#fmt-cmp-add',
       needs:function(){return gdPicked(['Logo'])&&gdOnTab('object');},
       done:function(){var o=gdObj('Logo');return !!(o&&o.a.cmp);}},
      /* then one is changed, to see the other follow. A set that keeps
         one spot puts its clones on the other slides: nothing here to
         move, and these two steps are passed over. */
      {say:'Drag the clone off the first box',opt:1,
       at:function(){return gdCloneEl('Logo');},
       needs:function(){var o=gdObj('Logo');return !!(o&&o.a.cmp);},
       done:function(){
         var o=gdObj('Logo'),c=gdCloneOf('Logo');
         return !c||(!gdRun.down&&gdApart(o.a,c.a));}},
      {say:'Drag a corner of the clone',
       sub:function(){
         var o=gdObj('Logo'),d=o&&o.a.cmp&&typeof cmpStore==='function'
           &&cmpStore()[o.a.cmp];
         return d&&typeof cmpLinks==='function'&&cmpLinks(d).size
           ?'The first box follows':'';},
       at:function(){return gdCloneEl('Logo');},
       needs:function(){var o=gdObj('Logo');return !!(o&&o.a.cmp);},
       enter:function(m){
         var c=gdCloneOf('Logo'),l=$('#deck-stage .annot-layer');
         m.w=c?c.a.w:0;
         if(c&&l) selectAnnot(l,c.i);},
       done:function(m){
         var c=gdCloneOf('Logo');
         return !c||(Math.abs(c.a.w-m.w)>0.5&&!gdRun.down);}}])},
    {id:'anim',kind:'pres',name:'Animation',
     end:'The box arrives on a click now',
     practice:function(){
       return [gdTitle('Something that arrives'),
         gdTile(30,36,40,26,'Arrives on a click','Box','#7a5c9e')];
     },
     steps:gdPickSteps('Box','box','animation','Animation').concat([
      {say:'Click Float in',at:'#anim-strip [data-effect="rise"]',
       needs:function(){return gdPicked(['Box'])&&gdOnTab('animation');},
       done:function(){var o=gdObj('Box');return !!(o&&o.a.anim);}},
      {say:'Click Preview',at:'#anim-preview',click:1,
       needs:function(){return gdPicked(['Box'])&&gdOnTab('animation');}}])},
    {id:'story',kind:'pres',name:'The Story',
     end:'Each picture is one click of the slide',
     practice:function(){
       return [gdTitle('Three things, one at a time'),
         gdTile(6,34,26,22,'First','First','#3c7a89'),
         gdTile(37,34,26,22,'Second','Second','#7a5c9e'),
         gdTile(68,34,26,22,'Third','Third','#b5651d')]
         /* one click each: a build step is one anim.order */
         .map(function(a,i){if(i) a.anim={type:'fade',order:i};return a;});
     },
     steps:[
      {say:'Click Animation',opt:1,at:'#rbn-tab-animation',
       done:function(){return gdOnTab('animation')||storyOpen();}},
      {say:'Click Story',at:'#anim-story',
       done:function(){return storyOpen();}},
      {say:'Click a picture',sub:'The slide shows that click',side:'above',
       at:function(){return $$('#story-strip .story-stop')[2]||null;},
       needs:function(){return storyOpen();},click:1}]},
    {id:'versions',kind:'pres',name:'Slide versions',
     end:'Present shows the main version',
     practice:function(){
       return [gdTitle('A slide to try two ways'),
         gdTile(30,36,40,26,'The first way','Way','#3c7a89')];
     },
     steps:[
      {say:'Click Home',opt:1,at:'#rbn-tab-home',
       done:function(){return gdOnTab('home');}},
      {say:'Click New version',at:'#hm-version',click:1,
       needs:function(){return gdOnTab('home');}},
      {say:'Change this version',sub:'The first version stays as it was',
       at:'#deck-stage .slide',side:'right',next:1}]},
    {id:'history',kind:'pres',name:'History',
     end:'Every version, kept as you work',
     steps:[
      {say:'Click Home',opt:1,at:'#rbn-tab-home',
       done:function(){return gdOnTab('home');}},
      {say:'Click History',at:'#hm-history',
       needs:function(){return gdOnTab('home');},
       done:function(){return !!$('#deck-history');}},
      /* over once the list is there to read, not as the window opens:
         the versions take a moment to be read. The sign goes under the
         list, off the buttons beside it. */
      {say:function(){return $('#dh-list .dh-snap')?'Each row is a version'
         :'Versions show here';},
       sub:function(){return $('#dh-list .dh-snap')
         ?'Click a version to see what changed':'';},
       at:'#dh-list',side:'below',next:1,
       needs:function(){return !!$('#deck-history');},
       done:function(m){
         var on=!!$('#dh-list .dh-snap');
         if(on!==!!m.on){m.on=on;gdRun.key='';}
         return !!m.next||(on&&gdHit('.dh-snap')&&!gdRun.down);}}]},
    {id:'scroll',kind:'pres',name:'Scroll view',
     end:'One long page of every slide',
     steps:[
      {say:'Click View',opt:1,at:'#rbn-tab-view',
       done:function(){return gdOnTab('view');}},
      {say:'Click Scroll view',at:'#vw-scroll',click:1,
       needs:function(){return gdOnTab('view');}}]},

    {id:'tour-log',kind:'log',name:'The basics',tour:1,
     end:'That is the logbook',
     steps:[
      {say:'This is the page',sub:'Click anywhere and type',
       at:'#deck-stage',side:'right',next:1},
      {say:'Every page',sub:'Click a page to go there',at:'#film-list',
       side:'right',next:1},
      {say:'Every tool is on these tabs',at:gdTabRow,next:1},
      {say:'The words so far',at:'#sht-words',side:'above',next:1},
      {say:'Search finds any tool',sub:'Alt+Q',at:'#rbn-search',next:1},
      {say:'Junoview saves as you work',at:'#dc-save',next:1}]},
    {id:'proof',kind:'log',name:'Proofread',
     end:'Each line is one thing to look at',
     steps:[
      {say:'Click Review',opt:1,at:'#rbn-tab-lbreview',
       done:function(){return gdOnTab('lbreview')||gdShown('#proofpane');}},
      {say:'Click Proofread',at:'#lb-proof',
       done:function(){return gdShown('#proofpane');}},
      /* a text with nothing to find says so, and Next ends the guide */
      {say:function(){
         return $('#proofpane-body .cmt-empty')?'Nothing to look at in this text'
           :'Click a line to go to it';},side:'left',next:1,
       at:function(){
         return $('#proofpane-body button,#proofpane-body .pf-row')
           ||$('#proofpane-body');},
       needs:function(){return gdShown('#proofpane');},click:1,
       done:function(m){
         if(m.next) return true;
         return !$('#proofpane-body .cmt-empty')&&!!m.pressed&&!gdRun.down;}}]},
    {id:'track',kind:'log',name:'Track changes',own:1,
     end:'Accepted changes are plain text again',
     steps:[
      {say:'Click Review',opt:1,at:'#rbn-tab-lbreview',
       done:function(){return gdOnTab('lbreview');}},
      {say:'Click Track changes',at:'#lb-track',
       needs:function(){return gdOnTab('lbreview')||lbTrackOn();},
       done:function(){return lbTrackOn();}},
      {say:'Type a few words in the text',sub:'Your words are marked as new',
       at:'#deck-stage',side:'right',next:1,
       needs:function(){return lbTrackOn();}},
      {say:'Click Accept all',at:'#lb-accall',click:1}]},
    {id:'contents',kind:'log',name:'Contents',own:1,
     end:'Press Contents again for new headings',
     steps:[
      {say:'Click where the contents list goes',at:'#deck-stage',
       side:'right',next:1},
      {say:'Click References',opt:1,at:'#rbn-tab-lbrefs',
       done:function(){return gdOnTab('lbrefs');}},
      {say:'Click Contents',at:'#lb-toc',click:1,
       needs:function(){return gdOnTab('lbrefs');}}]},
    {id:'focus',kind:'log',name:'Focus',
     end:'Only the words being written stay lit',
     steps:[
      {say:'Click View',opt:1,at:'#rbn-tab-view',
       done:function(){return gdOnTab('view')||gdShown('#lb-focus-menu');}},
      {say:'Click Focus',at:'#lb-focus',
       done:function(){return gdShown('#lb-focus-menu')||gdFocusOn();}},
      /* the first row, Everything, is Focus off: the guide rings the
         paragraph, and either part kept lit finishes it */
      {say:'Click The paragraph being written',side:'left',
       at:'#lb-focus-menu [data-focus="para"]',
       needs:function(){return gdShown('#lb-focus-menu')||gdFocusOn();},
       done:gdFocusOn}]},

    {id:'tour-star',kind:'star',name:'The basics',tour:1,
     end:'That is the starboard',
     steps:[
      {say:'One board with no edges',sub:'Scroll to pan, Ctrl+scroll to zoom',
       at:'#deck-stage',side:'right',next:1},
      {say:'See everything at once',at:'#sb-fit',next:1},
      {say:'Back to the starting point',at:'#sb-start-go',next:1},
      {say:'Every tool is on these tabs',at:gdTabRow,next:1},
      {say:'Present from the starting point',at:'#dc-play',next:1}]},
    {id:'start',kind:'star',name:'Starting point',own:1,
     end:'The board opens and presents from there',
     steps:[
      {say:'Click See everything',at:'#sb-fit',click:1},
      {say:'Zoom in on a box',sub:'Ctrl+scroll over the box',
       at:'#deck-stage',side:'right',next:1},
      {say:'Click Set starting point',at:'#sb-start-set',click:1},
      {say:'Click See everything',at:'#sb-fit',click:1},
      {say:'Click Starting point',at:'#sb-start-go',click:1}]},

    {id:'notes',kind:'notes',name:'Notes',own:1,
     end:'Notes of one type, as a table',
     steps:[
      {say:'Click Take a note',at:'#deck-notes .jn-take-in',
       done:function(){return !!gdJnNote();}},
      /* the title, which the table's first column shows */
      {say:'Give the note a title',sub:'Click here and type',next:1,
       at:function(){return gdJnIn('.jn-ed-title');},
       needs:function(){return !!gdJnNote();}},
      /* a narrow note keeps its options behind This note */
      {say:function(){return gdJnIn('.jn-o-type')&&gdShown('.jn-o-type')
         ?'Click Type':'Click This note';},
       at:function(){return gdJnIn('.jn-o-type')&&gdShown('.jn-o-type')
         ?gdJnIn('.jn-o-type'):gdJnIn('.jn-ed-opts');},
       needs:function(){return !!gdJnEd()||!!gdJnType();},
       done:function(){return gdShown('.jn-typemenu')||!!gdJnType();}},
      {say:'Click Idea',sub:'Or another type',side:'right',
       at:function(){return gdJnTypeRow('Idea');},
       needs:function(){return gdShown('.jn-typemenu')||!!gdJnType();},
       done:function(){return !!gdJnType();}},
      {say:'Click Add field',
       at:function(){return gdJnIn('.jn-prop-new');},
       needs:function(){return (!!gdJnEd()&&!!gdJnType())||gdJnField();},
       done:function(){return gdShown('.jn-fieldask')||gdJnField();}},
      {say:'Name the field, then click Add field',side:'right',
       at:'.jn-fieldask .jn-fa-add',
       needs:function(){return gdShown('.jn-fieldask')||gdJnField();},
       done:gdJnField},
      /* a field's column shows in the table once a note says something
         for it */
      {say:'Write something in the field',next:1,at:gdJnFieldEl,
       needs:function(){return !!gdJnEd()&&gdJnField();}},
      {say:'Click Close',
       at:function(){return gdJnIn('.jn-close');},
       needs:function(){return !!gdJnEd()||(!!gdJnKept()&&!!gdJnType());},
       done:function(){return !gdJnEd()&&!!gdJnKept()&&!!gdJnType();}},
      {say:'Click Type',sub:'Under Filter',at:'#jn-f-type',
       needs:function(){return !gdJnEd()&&!!gdJnType();},
       done:function(){return gdShown('.jn-filtmenu')||gdJnShows();}},
      {say:function(){var t=gdJnType();return 'Click '+(t?t.name:'the type');},
       side:'right',at:gdJnFiltRow,
       needs:function(){return gdShown('.jn-filtmenu')||gdJnShows();},
       done:gdJnShows},
      {say:'Click Board',at:'#jn-vw-board',needs:gdJnShows,
       done:function(){return gdJnView('board');}},
      {say:'Click Table',at:'#jn-vw-table',needs:gdJnShows,
       done:function(){return gdJnView('table');}}]},

    {id:'project',kind:'proj',name:'Projects',
     end:'Every file in the project, in one place',
     here:function(run){return !!run.proj&&binderOn()===run.proj;},
     steps:[
      {say:'Click File',at:'#dc-file',
       done:function(){return gdShown('#dc-menu')||gdAsked('New project')
         ||!!gdProjIn();}},
      {say:'Click Project',sub:'Under New',side:'right',
       at:'#dc-menu .dc-mi[data-for="welcome-newfolder"]',
       needs:function(){return gdShown('#dc-menu')||gdAsked('New project')
         ||!!gdProjIn();},
       done:function(){return gdAsked('New project')||!!gdProjIn();}},
      {say:'Name the project, then click Create',at:'#ask-ok',
       needs:function(){return gdAsked('New project')||!!gdProjIn();},
       done:function(){return !!gdProjIn();}},
      {say:'Click File control',opt:1,at:'#rbn-tab-folder',
       needs:function(){return !!gdProjIn();},
       done:function(){return gdOnTab('folder');}},
      {say:'Click Presentation',sub:'A new file in the project',
       at:'#fc-new-pres',
       needs:function(){return !!gdProjIn()&&(gdOnTab('folder')
         ||gdAsked('New presentation')||!!gdProjFileNow());},
       done:function(){return gdAsked('New presentation')||!!gdProjFileNow();}},
      {say:'Click Create',at:'#ask-ok',
       needs:function(){return gdAsked('New presentation')||!!gdProjFileNow();},
       done:function(){return !!gdProjFileNow();}},
      {say:'Open the file with a double-click',at:gdProjRow,
       needs:function(){return !!gdProjFileNow();},
       done:gdProjOpen},
      {say:'Click File control',sub:'To come back to every file',side:'above',
       at:'#sht-contents',
       needs:function(){return !!gdProjIn();},
       done:function(){return !!$('#deck-folder');}}]}];

  function gdFind(id){
    return GUIDES.filter(function(g){return g.id===id;})[0]||null;
  }
  /* which guides a file is for */
  function gdKindOf(p){
    var k=presKind(p);
    return k==='logbook'?'log':k==='starboard'?'star':k==='notes'?'notes'
      :'pres';
  }
  function gdTourOf(kind){
    return GUIDES.filter(function(g){return g.kind===kind&&g.tour;})[0]
      ||null;
  }

  /* ---- drawing ---- */
  function gdSvg(tag,attrs){
    var e=document.createElementNS(GD_NS,tag);
    Object.keys(attrs).forEach(function(k){e.setAttribute(k,attrs[k]);});
    return e;
  }
  function gdF(v){return Math.round(v*10)/10;}
  function gdSeeded(n){
    return function(){
      n=(n+0x6D2B79F5)|0;
      var t=Math.imul(n^(n>>>15),1|n);
      t=(t+Math.imul(t^(t>>>7),61|t))^t;
      return ((t^(t>>>14))>>>0)/4294967296;
    };
  }
  /* a box as chalk draws one: round twice, the sides a little bowed */
  function gdRoughBox(x,y,w,h,rnd){
    var d='',j=function(a){return (rnd()-0.5)*a;};
    for(var pass=0;pass<2;pass++){
      var o=pass?2.5:1,
        p=[[x+j(4),y+j(3)],[x+w+j(4),y+j(3)],[x+w+j(3),y+h+j(4)],
          [x+j(3),y+h+j(4)]];
      d+=(d?' ':'')+'M'+gdF(p[0][0]-o)+' '+gdF(p[0][1]+j(1.5));
      for(var i=1;i<=4;i++){
        var a=p[i-1],b=p[i%4];
        d+=' Q'+gdF((a[0]+b[0])/2+j(3))+' '+gdF((a[1]+b[1])/2+j(3))
          +' '+gdF(b[0]+(i===4?o*2:0))+' '+gdF(b[1]+(i===4?j(2):0));
      }
    }
    return d;
  }
  /* a curved arrow and its head */
  function gdArrow(sx,sy,ex,ey,bend){
    var dx=ex-sx,dy=ey-sy,n=Math.sqrt(dx*dx+dy*dy)||1,
      nx=-dy/n,ny=dx/n,
      c1x=sx+dx*0.4+nx*bend,c1y=sy+dy*0.4+ny*bend,
      c2x=ex-dx*0.3+nx*bend*0.6,c2y=ey-dy*0.3+ny*bend*0.6,
      a=Math.atan2(ey-c2y,ex-c2x),L=12,sp=0.5;
    return {body:'M'+gdF(sx)+' '+gdF(sy)+' C'+gdF(c1x)+' '+gdF(c1y)+' '
        +gdF(c2x)+' '+gdF(c2y)+' '+gdF(ex)+' '+gdF(ey),
      head:'M'+gdF(ex-L*Math.cos(a-sp))+' '+gdF(ey-L*Math.sin(a-sp))
        +' L'+gdF(ex)+' '+gdF(ey)+' L'+gdF(ex-L*Math.cos(a+sp))+' '
        +gdF(ey-L*Math.sin(a+sp))};
  }
  function gdLayer(){
    var l=gdLayerEl;
    if(l&&l.isConnected) return l;
    l=gdLayerEl=document.createElement('div');
    l.id='gd-layer';l.className='gd-layer';
    var defs=gdSvg('svg',{class:'gd-defs',width:'0',height:'0'});
    var fl=gdSvg('filter',{id:'gd-pencil',filterUnits:'userSpaceOnUse',
      x:'-200',y:'-200',width:'6000',height:'6000'});
    fl.appendChild(gdSvg('feTurbulence',{type:'fractalNoise',
      baseFrequency:'0.9',numOctaves:'2',seed:'7',result:'n'}));
    fl.appendChild(gdSvg('feDisplacementMap',{in:'SourceGraphic',in2:'n',
      scale:'1.8',xChannelSelector:'R',yChannelSelector:'G'}));
    defs.appendChild(fl);l.appendChild(defs);
    document.body.appendChild(l);
    return l;
  }
  function gdTarget(step){
    var t=step.at;
    return typeof t==='function'?t():(t?$(t):null);
  }
  /* in a narrow window the title row and the ribbon scroll sideways: a
     button past their end is brought in before the sign points at it.
     The row alone moves; scrollIntoView would shift the whole page. */
  function gdBring(step){
    var el=gdTarget(step);
    if(!el||!el.getBoundingClientRect) return;
    var r=el.getBoundingClientRect(),p=el.parentElement;
    if(r.width<2||r.width>window.innerWidth
       ||(r.left>=0&&r.right<=window.innerWidth)) return;
    while(p&&p!==document.body){
      if(p.scrollWidth>p.clientWidth+1
         &&/auto|scroll/.test(getComputedStyle(p).overflowX)){
        var b=p.getBoundingClientRect();
        p.scrollLeft+=r.left+r.width/2-b.left-b.width/2;
        return;
      }
      p=p.parentElement;
    }
  }
  function gdRectOf(step){
    var el=gdTarget(step);
    if(!el) return null;
    var r=el.getBoundingClientRect?el.getBoundingClientRect():el;
    if(!r||r.width<2||r.height<2) return null;
    if(r.right<0||r.bottom<0||r.left>window.innerWidth
       ||r.top>window.innerHeight) return null;
    return {left:r.left,top:r.top,width:r.width,height:r.height,
      right:r.left+r.width,bottom:r.top+r.height};
  }
  /* where the sign goes: the side asked for, else the first with room */
  function gdPlace(r,w,h,side){
    var W=window.innerWidth,H=window.innerHeight,M=10,
      cx=r.left+r.width/2,cy=r.top+r.height/2;
    function cl(v,lo,hi){return Math.max(lo,Math.min(hi,v));}
    var at={
      below:{x:cl(cx-w/2,M,W-w-M),y:r.bottom+GD_GAP},
      above:{x:cl(cx-w/2,M,W-w-M),y:r.top-GD_GAP-h},
      right:{x:r.right+GD_GAP,y:cl(cy-h/2,M,H-h-M)},
      left:{x:r.left-GD_GAP-w,y:cl(cy-h/2,M,H-h-M)}};
    var order=[side||'below','below','above','right','left'];
    for(var i=0;i<order.length;i++){
      var p=at[order[i]];
      if(p.x>=M&&p.y>=M&&p.x+w<=W-M&&p.y+h<=H-M)
        return {x:p.x,y:p.y,side:order[i]};
    }
    /* no side has room (the target fills the window): inside the foot of
       what shows of it, clear of the first lines, where typing starts */
    return {x:cl(cx-w/2,M,W-w-M),y:cl(Math.min(r.bottom,H)-h-16,M,H-h-M),
      side:''};
  }
  /* a sign with nothing to point at sits low over the middle of the page */
  function gdOverPage(w,h){
    var sl=$('#deck-stage .slide')||$('#deck-stage'),
      st=sl?sl.getBoundingClientRect()
        :{left:0,width:window.innerWidth,bottom:window.innerHeight};
    return {x:Math.max(10,Math.min(window.innerWidth-w-10,
        st.left+st.width/2-w/2)),
      y:Math.max(10,Math.min(window.innerHeight-h-10,st.bottom-h-28))};
  }
  function gdInk(p,dur,delay){
    var L=Math.ceil(p.getTotalLength())+2;
    p.style.strokeDasharray=L+' '+(L+8);
    if(!p.animate){p.style.strokeDashoffset='0px';return;}
    p.animate([{strokeDashoffset:(L+4)+'px'},{strokeDashoffset:'0px'}],
      {duration:dur,delay:delay,easing:'cubic-bezier(.65,0,.35,1)',
       fill:'both'});
  }
  function gdButton(cls,id,said,fn){
    var b=document.createElement('button');
    b.type='button';b.className=cls;if(id) b.id=id;
    b.textContent=said;
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  /* what the step points at has been off the screen for a while: not on
     its way, but put away or gone */
  function gdLost(run){return !!run.gone&&Date.now()-run.gone>1500;}
  /* the sign for this step, where the target is now. fresh draws it in;
     otherwise it is only moved */
  function gdDraw(fresh){
    var run=gdRun,step=run.guide.steps[run.i],layer=gdLayer();
    if(fresh&&step.at) gdBring(step);
    var r=step.at?gdRectOf(step):null;
    if(!step.at||r) run.gone=0;
    else {
      if(!run.gone) run.gone=Date.now();
      /* a target not on screen yet: nothing is drawn until it is. One that
         does not come leaves the sign over the page, with no arrow: a
         guide that is on can always be read and stopped */
      if(!gdLost(run)){if(fresh){run.key='';gdClear();} return;}
    }
    var key=r?[gdF(r.left),gdF(r.top),gdF(r.width),gdF(r.height),
      window.innerWidth,window.innerHeight].join()
      :'page'+window.innerWidth+'x'+window.innerHeight;
    if(!fresh&&key===run.key) return;
    var first=fresh||!run.sign;
    run.key=key;
    gdClear();
    var sign=document.createElement('div');sign.className='gd-sign';
    var note=document.createElement('div');note.className='gd-note';
    note.setAttribute('role','status');   /* read out as it comes */
    var t=document.createElement('span');t.className='gd-t';
    t.textContent=gdSays(step);note.appendChild(t);
    var sub=typeof step.sub==='function'?step.sub():step.sub;
    if(sub){
      var s=document.createElement('span');s.className='gd-s';
      s.textContent=sub;note.appendChild(s);
    }
    var foot=document.createElement('span');foot.className='gd-foot';
    var n=document.createElement('span');n.className='gd-n';
    n.textContent=run.guide.name+', '+gdCount(run.guide,run.i);
    foot.appendChild(n);
    foot.appendChild(gdButton('gd-stop','gd-stop',
      run.guide.tour?'Skip':'Stop guide',gdStop));
    var back=gdBackTo(run);
    if(back>=0) foot.appendChild(gdButton('gd-stop','gd-back','Back',
      function(){if(gdRun===run&&!run.ended) gdEnter(back);}));
    if(step.next) foot.appendChild(gdButton('gd-next','gd-go','Next',
      function(){if(gdRun===run) run.m.next=true;gdTick();}));
    note.appendChild(foot);
    sign.appendChild(note);layer.appendChild(sign);
    var w=note.offsetWidth,h=note.offsetHeight;
    /* `clear`: a panel the sign keeps off as a whole (the names in it
       are what to read), the arrow still reaching in to the target */
    var pr=r,ce=r&&step.clear?$(step.clear):null,cr=ce&&ce.getBoundingClientRect();
    if(cr&&cr.width>1){
      var L=Math.min(r.left,cr.left),T=Math.min(r.top,cr.top),
        R=Math.max(r.right,cr.right),B=Math.max(r.bottom,cr.bottom);
      pr={left:L,top:T,right:R,bottom:B,width:R-L,height:B-T};
    }
    var p=r?gdPlace(pr,w,h,step.side):gdOverPage(w,h);
    note.style.left=gdF(p.x)+'px';note.style.top=gdF(p.y)+'px';
    var svg=gdSvg('svg',{class:'gd-ink'});
    var rnd=gdSeeded(1325+run.i);
    var box=gdSvg('path',{class:'gd-box',d:gdRoughBox(p.x,p.y,w,h,rnd)});
    svg.appendChild(box);
    var paths=[];
    if(r&&p.side){
      var sx,sy,ex,ey,cx=r.left+r.width/2,cy=r.top+r.height/2;
      if(p.side==='below'||p.side==='above'){
        sx=Math.max(p.x+18,Math.min(p.x+w-18,cx));
        ex=Math.max(r.left+6,Math.min(r.right-6,sx));
        sy=p.side==='below'?p.y-7:p.y+h+7;
        ey=p.side==='below'?r.bottom+7:r.top-7;
      } else {
        sy=Math.max(p.y+14,Math.min(p.y+h-14,cy));
        ey=Math.max(r.top+6,Math.min(r.bottom-6,sy));
        sx=p.side==='right'?p.x-7:p.x+w+7;
        ex=p.side==='right'?r.right+7:r.left-7;
      }
      var bend=(run.i%2?-1:1)*9;
      var a=gdArrow(sx,sy,ex,ey,bend),g=gdArrow(sx+1.5,sy+1,ex+0.5,ey,bend+4);
      var ghost=gdSvg('path',{class:'gd-arrow gd-ghost',d:g.body}),
        body=gdSvg('path',{class:'gd-arrow',d:a.body}),
        head=gdSvg('path',{class:'gd-arrow',d:a.head});
      svg.appendChild(ghost);svg.appendChild(body);svg.appendChild(head);
      paths=[ghost,body,head];
    }
    sign.insertBefore(svg,note);
    /* a ring round the thing to click */
    var ring=null;
    if(r){
      ring=document.createElement('div');ring.className='gd-ring';
      ring.style.left=gdF(r.left-4)+'px';ring.style.top=gdF(r.top-4)+'px';
      ring.style.width=gdF(r.width+8)+'px';
      ring.style.height=gdF(r.height+8)+'px';
      layer.appendChild(ring);
    }
    run.sign=sign;run.ring=ring;
    if(!first) return;
    /* drawn in: the box, the words written from the left, then the arrow */
    gdInk(box,360,0);
    if(note.animate) note.animate(
      [{clipPath:'inset(-14px 100% -14px -14px)'},
       {clipPath:'inset(-14px -14px -14px -14px)'}],
      {duration:Math.max(300,Math.min(560,w*1.6)),delay:120,
       easing:'cubic-bezier(.4,0,.6,1)',fill:'both'});
    if(paths.length){
      gdInk(paths[0],380,380);gdInk(paths[1],380,380);
      gdInk(paths[2],160,720);
    }
    if(ring&&ring.animate) ring.animate([{opacity:0},{opacity:1}],
      {duration:240,delay:760,fill:'both'});
  }
  /* "2 of 5": the steps that are always shown, this one or the next */
  function gdCount(g,i){
    var all=0,at=0;
    g.steps.forEach(function(st,j){
      if(st.opt) return;
      all++;
      if(j<=i) at++;
    });
    if(g.steps[i].opt) at++;
    return Math.min(at,all)+' of '+all;
  }
  /* Back: the sign before this one, when it waits for a press or for Next.
     One that waits for something to be so (a tab open, a box picked) is
     done already and would be passed over again, so Back stops there; an
     opening step with nothing left to open is stepped past. -1: none. */
  function gdBackTo(run){
    var steps=run.guide.steps;
    for(var j=run.i-1;j>=0;j--){
      var st=steps[j];
      if(st.opt&&gdDone(st,{})) continue;
      return (!st.done&&(st.next||st.click))?j:-1;
    }
    return -1;
  }
  function gdClear(){
    if(!gdRun) return;
    if(gdRun.sign) gdRun.sign.remove();
    if(gdRun.ring) gdRun.ring.remove();
    gdRun.sign=gdRun.ring=null;
  }

  /* ---- practice files ----
     name -> 'guide' while its guide runs, 'done' after. A practice file is
     written nowhere but this browser's drafts, is on no list and closes
     without asking. Changed after its guide, it is a file like any other.
     Kept in localStorage so a reload still knows it; no guide runs on over
     a reload, so every guide read here is over. */
  var GD_SCRATCH_KEY='junoview:guide-practice';
  var gdScratch=(function(){
    var out={};
    try{
      var o=JSON.parse(localStorage.getItem(GD_SCRATCH_KEY)||'{}');
      if(o&&typeof o==='object'&&!Array.isArray(o))
        Object.keys(o).forEach(function(n){out[n]='done';});
    }catch(e){}
    return out;
  })();
  function gdScratchSave(){
    try{localStorage.setItem(GD_SCRATCH_KEY,JSON.stringify(gdScratch));}
    catch(e){}
  }
  function gdScratchIs(name){
    return !!name&&!!gdScratch
      &&Object.prototype.hasOwnProperty.call(gdScratch,name);
  }
  function gdScratchHeld(){return !!pres&&gdScratchIs(pres.name);}
  /* the practice file becomes a file of its own: listed, and saved where
     files are saved */
  function gdScratchKeep(){
    if(!gdScratchHeld()) return;
    var nm=pres.name;
    delete gdScratch[nm];gdScratchSave();
    notePresentationOpen(nm);
  }
  /* an edit (markDirty): one made after the guide is the user's own */
  function gdScratchEdit(quiet){
    if(quiet||!gdScratchHeld()) return;
    if(gdScratch[pres.name]==='done'&&!gdRun) gdScratchKeep();
  }
  /* a practice file closed is gone */
  function gdScratchGone(name){
    if(!gdScratchIs(name)) return;
    delete gdScratch[name];gdScratchSave();
  }
  function gdScratchName(g){
    var base=g.tour?({pres:'Presentation',log:'Logbook',star:'Starboard'}
      [g.kind]+' basics'):g.name+' guide';
    return gdScratchIs(base)?base:kindFreeName(base);
  }
  /* a file of the guide's kind, made for it, on screen */
  function gdScratchOpen(g){
    deckLeaving();
    var name=gdScratchName(g),d;
    if(g.kind==='log'){
      d=lbTplBuild({html:function(){return GD_LOG_TEXT;}});
    } else if(g.kind==='star'){
      var b=emptySlide();b.annots=gdBoardTiles();
      d=sbDress({name:name,kind:'starboard',slides:[b]});
    } else if(g.kind==='notes'){
      d={kind:'notes',cards:[],slides:[emptySlide()]};
    } else {
      var s=emptySlide();
      s.annots=g.practice?g.practice():[gdTitle(g.name)];
      d={slides:[s]};
    }
    d.name=name;
    if(typeof draftDel==='function') draftDel(name);
    gdScratch[name]='guide';gdScratchSave();
    pres=d;tplWas='blank';
    source='auto';cur=0;activePane=-1;selAnnot=null;selSet=[];
    openDeck('edit');
    gdScratchClear(name);
    return name;
  }
  /* the practice files of guides that are over, never changed since: one
     more guide does not leave one more tab */
  function gdScratchClear(but){
    Object.keys(gdScratch).forEach(function(n){
      if(n===but||gdScratch[n]!=='done') return;
      if(typeof draftDel==='function') draftDel(n);
      closeOpenPresentation(n);
    });
    renderPresTabs();
  }
  /* ---- a practice slide leaves nothing behind ----
     A guide on a practice slide may change more than the slide: a style
     every heading wears, a linked copy's definition, the undo steps. The
     file as it was is kept as the guide starts and put back as it ends
     (unless the slide is kept), when the file is left for another, and
     after a reload in the middle of a guide (the copy waits in IndexedDB
     under GD_BEFORE_KEY, its file's name in localStorage). */
  var GD_BEFORE_KEY='junoview:guide-before',gdBefore=null;
  /* where the practice slide (by its sid) is in the file on screen, with
     the versions made of it: {at,n}, or null */
  function gdPracticeAt(sid){
    for(var i=0,sl=(pres&&pres.slides)||[];sid&&i<sl.length;i++)
      if(sl[i]&&sl[i].sid===sid) return altRun(i)||{at:i,n:1};
    return null;
  }
  function gdBeforeTake(sid){
    gdBefore={name:pres.name,sid:sid,deck:JSON.stringify(pres),
      u:undoStack.slice(),r:redoStack.slice(),h:histSnap,
      m:histHeadMarks.slice(),
      on:histOthN};   /* what others did since comes too (histOthersOn) */
    try{localStorage.setItem(GD_BEFORE_KEY,pres.name);}catch(e){}
    if(typeof idbPut==='function')
      idbPut(GD_BEFORE_KEY,{name:gdBefore.name,sid:sid,deck:gdBefore.deck})
        .catch(function(){});
    return gdBefore;
  }
  function gdBeforeForget(){
    gdBefore=null;
    try{localStorage.removeItem(GD_BEFORE_KEY);}catch(e){}
    if(typeof idbDel==='function') idbDel(GD_BEFORE_KEY).catch(function(){});
  }
  /* the file put back as it was before the guide: on screen in place, with
     its undo steps; otherwise its browser copy */
  function gdBeforeBack(b){
    if(!b) return;
    var p=gdPracticeAt(b.sid);
    gdBeforeForget();   /* first: the file may be saved again (gdPracticeOn) */
    if(pres&&pres.name===b.name){
      pres=JSON.parse(b.deck);
      if(b.on!=null) histOthersOn(pres,b.on);
      if(b.u){undoStack=b.u;redoStack=b.r;histSnap=b.h;histHeadMarks=b.m;}
      /* on the slide gone to since, or the one the practice slide follows */
      if(p&&cur>=p.at) cur=cur<p.at+p.n?p.at-1:cur-p.n;
      cur=Math.max(0,Math.min(cur,pres.slides.length-1));
      activePane=-1;selAnnot=null;selSet=[];
      normSections();markDirty(true);refresh();
    } else if(typeof draftSet==='function') draftSet(b.name,b.deck,true);
  }
  /* a guide's practice slide is in the file on screen: no versions of the
     file are kept, and it is written nowhere but the drafts */
  function gdPracticeOn(){
    return !!(gdBefore&&pres&&pres.name===gdBefore.name);
  }
  /* the file is being left (deckLeaving) or named (renamePresentation):
     its guide ends first */
  function gdLeaving(){if(gdPracticeOn()) gdStop();}
  /* a file opened after a reload in the middle of its guide (deckArriving) */
  function gdArriving(){
    var nm;
    try{nm=localStorage.getItem(GD_BEFORE_KEY);}catch(e){nm=null;}
    if(!nm||gdRun||!pres||pres.name!==nm||typeof idbGet!=='function') return;
    idbGet(GD_BEFORE_KEY).then(function(rec){
      if(gdRun||!pres||pres.name!==nm) return;
      /* no practice slide in it: a newer copy of the file, not to be
         written over with an older one */
      if(!rec||rec.name!==nm||!gdPracticeAt(rec.sid)){gdBeforeForget();return;}
      gdBeforeBack({name:rec.name,sid:rec.sid,deck:rec.deck});
    }).catch(function(){});
  }
  /* a presentation's practice slide, after the one on screen */
  function gdPracticeAdd(g){
    var s=emptySlide();
    s.annots=g.practice();
    s.sid='gd'+mintOid();
    gdBeforeTake(s.sid);
    var here=pres.slides[cur];
    if(here&&here.sec) s.sec=here.sec;
    pres.slides.splice(cur+1,0,s);
    cur=cur+1;activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
    return s.sid;
  }
  function gdPracticeDrop(run){
    if(run.before){gdBeforeBack(run.before);return;}
    if(!pres||pres.name!==run.name) return;
    var i=-1;
    pres.slides.forEach(function(s,j){if(s&&s.sid===run.practice) i=j;});
    /* with the versions made of it */
    var ar=i<0?null:altRun(i),at=ar?ar.at:i,n=ar?ar.n:1;
    if(i<0||pres.slides.length<=n) return;
    pres.slides.splice(at,n);i=at;
    cur=Math.max(0,Math.min(i-1,pres.slides.length-1));
    activePane=-1;selAnnot=null;selSet=[];
    normSections();markDirty();refresh();
  }
  /* ---- the Projects guide's practice project ----
     New project, pressed while the guide waits for it, makes a project
     kept in this browser with no folder (57v folderNew asks
     gdProjPractice). The project and the files made in it while the guide
     runs are put away as it ends, unless kept; a file copied or moved in
     stays, as a file of its own. */
  function gdProjPractice(){
    return !!gdRun&&!gdRun.ended&&gdRun.guide.id==='project'&&!gdRun.proj;
  }
  /* the run's practice project, for this window: a reload in the middle of
     the guide puts it away as the drafts are back (gdBoot) */
  var GD_PROJ_KEY='junoview:guide-project';
  function gdProjNote(run){
    ssSet(GD_PROJ_KEY,run
      ?JSON.stringify({proj:run.proj,made:run.made,deck:run.deck}):'');
  }
  function gdProjLeft(){
    var rec=null;
    try{rec=JSON.parse(ssGet(GD_PROJ_KEY)||'null');}catch(e){}
    if(!rec||gdRun) return;
    gdProjNote(null);gdProjAway(rec);
  }
  function gdProjMade(bn){
    if(gdProjPractice()){gdRun.proj=bn;gdRun.made=[];gdProjNote(gdRun);}
  }
  /* a file made in a project (57w projNewMake, 59c's notes page) */
  function gdProjFile(bn,name){
    if(gdRun&&gdRun.proj&&gdRun.proj===bn){
      gdRun.made.push(name);gdProjNote(gdRun);
    }
  }
  function gdProjAway(run){
    var bn=run.proj;
    run.proj='';
    /* renamed or deleted meanwhile: not the guide's to put away */
    if(!bn||!projRec(bn)) return;
    var gone=(run.made||[]).concat([bn]);
    var onIt=!!pres&&(gone.indexOf(pres.name)>=0||binderOn()===bn);
    if(typeof flushTextEdits==='function') flushTextEdits();
    if($('#deck-folder')) folderPageClose();
    if(projPageKey) projPageClose(true);
    if(binderCtx&&binderCtx.name===bn) binderCtx=null;
    /* the practice presentation the guide began on, back in their place */
    if(onIt&&run.deck){
      var shown=!deckEl.hidden;
      if(shown) deckLeaving();
      pres=JSON.parse(run.deck);
      tplWas='blank';source='auto';cur=0;activePane=-1;selAnnot=null;selSet=[];
      if(shown) openDeck('edit');
    }
    gone.forEach(function(n){
      closeOpenPresentation(n);
      if(n!==(pres&&pres.name)&&presentationByName(n)) deletePresByName(n);
    });
    renderPresTabs();
    toast('The practice project is put away',5000);
  }

  /* ---- running ---- */
  /* the file the guide runs in is on screen, or (`here`) where it goes on;
     on a practice slide, that slide. Gone to a slide of the person's own,
     the guide is over before anything there can be changed: what is changed
     while a guide runs goes when the file is put back. A page of a
     project's own (File control) covers the file, so a guide about the
     file is over there too */
  function gdHere(run){
    var p=run.practice?gdPracticeAt(run.practice):null;
    return !deckEl.hidden&&mode==='edit'&&!!pres
      &&(run.guide.kind==='proj'||!projUp())
      &&(pres.name===run.name||!!(run.guide.here&&run.guide.here(run)))
      &&(!run.practice||(!!p&&cur>=p.at&&cur<p.at+p.n));
  }
  /* the pointer, while a guide runs: a step about a drag waits for the
     button to come up, and one about a control that is redrawn as it is
     pressed reads the press here. What was pressed is kept with what it
     was in at that moment: Run's icon has no parent a tick later. */
  function gdPress(e){
    if(!gdRun) return;
    gdRun.down=e.type==='pointerdown';
    if(!gdRun.down) return;
    gdRun.hit=[];
    for(var n=e.target;n&&n.nodeType===1;n=n.parentNode) gdRun.hit.push(n);
    /* a step done by pressing its control */
    var step=!gdRun.ended&&gdRun.guide.steps[gdRun.i];
    if(step&&step.click){
      var el=gdTarget(step);
      if(el&&el.contains&&el.contains(e.target)) gdRun.m.pressed=true;
    }
  }
  function gdHit(sel){
    return !!gdRun&&(gdRun.hit||[]).some(function(n){
      return n.matches(sel);});
  }
  function gdDone(step,m){
    if(step.done) return step.done(m);
    if(step.next) return !!m.next;
    if(step.click) return !!m.pressed&&!gdRun.down;
    return false;
  }
  function gdEnter(i){
    var run=gdRun,step=run.guide.steps[i];
    run.i=i;run.m={};run.key='';run.hit=null;run.gone=0;
    if(step.enter) step.enter(run.m);
    gdDraw(true);
  }
  function gdTick(){
    var run=gdRun;
    if(!run) return;
    /* the last sign goes with the file too, and waits out a show */
    if(run.ended){
      var show=!deckEl.hidden&&mode!=='edit';
      if(!show&&!gdHere(run)) gdStop();
      else gdLayer().hidden=show;
      return;
    }
    /* left the file, or the editor: the guide is over */
    if(!gdHere(run)){gdStop();return;}
    /* Help or a tour is over the editor: the sign waits under it */
    var hd=$('#helpdlg'),tr=$('#tour');
    if((hd&&!hd.hidden)||(tr&&!tr.hidden)){gdClear();run.key='';return;}
    var steps=run.guide.steps,step=steps[run.i];
    /* the basics pass over a part of the window that is put away */
    if(gdDone(step,run.m)||(run.guide.tour&&step.next&&gdLost(run))){
      if(run.i+1>=steps.length){gdEnd();return;}
      gdEnter(run.i+1);
      return;
    }
    if(step.needs&&!step.needs(run.m)&&run.i>0){gdEnter(run.i-1);return;}
    gdDraw(!run.sign);
  }
  /* the guide after this one, of the same kind; the basics are not one */
  function gdNextOf(g){
    var same=GUIDES.filter(function(x){return x.kind===g.kind&&!x.tour;});
    return same[same.indexOf(g)+1]||null;
  }
  /* the list of every guide for the file on screen (app.js draws it) */
  function gdListOpen(){
    var b=$('#rbn-guides');
    if(APP.guidePanel&&pres)
      APP.guidePanel(b,projUp()?'proj':gdKindOf(pres));
  }
  /* the last sign: what was done and what next. The basics end on a
     choice: the guides to what Junoview does differently, or Skip. */
  function gdEnd(){
    var run=gdRun;
    gdClear();
    run.ended=true;
    var layer=gdLayer();
    var sign=document.createElement('div');sign.className='gd-sign gd-end';
    var note=document.createElement('div');note.className='gd-note';
    var t=document.createElement('span');t.className='gd-t';
    run.said=typeof run.guide.end==='function'?run.guide.end():run.guide.end;
    t.textContent=run.said;note.appendChild(t);
    var foot=document.createElement('span');foot.className='gd-foot';
    if(run.guide.tour){
      foot.appendChild(gdButton('gd-next','gd-more',
        'Show me what Junoview does differently',
        function(){gdStop();gdListOpen();}));
      foot.appendChild(gdButton('gd-stop','gd-done','Skip',gdStop));
    } else {
      if(run.practice) foot.appendChild(gdButton('gd-stop','gd-keep',
        'Keep this slide',function(){run.keep=true;gdStop();}));
      else if(run.proj) foot.appendChild(gdButton('gd-stop','gd-keep',
        'Keep this project',function(){run.keep=true;gdStop();}));
      var next=gdNextOf(run.guide.src||run.guide);
      if(next) foot.appendChild(gdButton('gd-next','gd-next',
        'Next guide: '+next.name,function(){gdStart(next.id);}));
      foot.appendChild(gdButton('gd-stop','gd-done','Done',gdStop));
    }
    note.appendChild(foot);
    sign.appendChild(note);layer.appendChild(sign);
    var w=note.offsetWidth,h=note.offsetHeight,p=gdOverPage(w,h);
    note.style.left=gdF(p.x)+'px';note.style.top=gdF(p.y)+'px';
    var svg=gdSvg('svg',{class:'gd-ink'});
    var box=gdSvg('path',{class:'gd-box',
      d:gdRoughBox(p.x,p.y,w,h,gdSeeded(1325))});
    svg.appendChild(box);sign.insertBefore(svg,note);
    gdInk(box,360,0);
    run.sign=sign;
  }
  /* the panes and views a guide may open, open or shut now */
  function gdOpenNow(){
    return {story:typeof storyOpen==='function'&&storyOpen(),
      sel:gdShown('#selpane'),proof:gdShown('#proofpane'),
      sv:typeof svOn!=='undefined'&&!!svOn,hist:!!$('#deck-history'),
      focus:gdFocusOn(),fold:ribbonFolded(),
      jnv:typeof jnPref==='function'?jnPref('view','grid'):''};
  }
  /* A guide leaves the editor as it found it: what it opened is shut
     again as it ends, so the next guide starts on the same page */
  function gdPutBack(was){
    if(!was||deckEl.hidden||mode!=='edit') return;
    var now=gdOpenNow();
    if(now.hist&&!was.hist&&typeof histPanelClose==='function')
      histPanelClose();
    if(now.story&&!was.story&&typeof storyShow==='function') storyShow(false);
    if(now.sel&&!was.sel&&typeof paneHide==='function') paneHide('selpane');
    if(now.proof&&!was.proof&&typeof paneHide==='function')
      paneHide('proofpane');
    if(now.sv&&!was.sv&&typeof svToggle==='function') svToggle();
    if(was.fold&&!now.fold) setRibbonFold(true);
    /* Focus is kept for every logbook: one the guide turned on goes off */
    if(now.focus&&!was.focus&&typeof LB_FOCUS_KEY!=='undefined'
       &&typeof lbFocusSync==='function'){
      lsSet(LB_FOCUS_KEY,'',true);lbFocusSync();}
    /* how notes are shown is kept for every notes page: back as it was */
    if(was.jnv&&now.jnv!==was.jnv&&typeof jnBoardsDraw==='function'){
      jnPrefSet('view',was.jnv);jnBoardsDraw();}
  }
  /* Escape ends a guide, once nothing else on screen takes it: a menu, a
     window, a pane's own Escape or leaving the text being typed in comes
     first */
  function gdKey(e){
    if(e.key!=='Escape'||!gdRun||e.defaultPrevented) return;
    if(overlayNow||$('#deck-history,#deck-design')) return;
    /* the Escape that ends a show is the show's (gdTick hides the sign) */
    if(gdLayerEl&&gdLayerEl.hidden) return;
    var t=e.target;
    if(t&&t.nodeType===1&&(t.isContentEditable
       ||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    gdStop();
  }
  function gdStop(){
    clearTimeout(gdWait);gdWait=0;
    if(!gdRun) return;
    var run=gdRun;
    clearInterval(run.timer);
    window.removeEventListener('resize',gdResize);
    window.removeEventListener('pointerdown',gdPress,true);
    window.removeEventListener('pointerup',gdPress,true);
    window.removeEventListener('keydown',gdKey);
    gdClear();
    gdRun=null;
    if(gdLayerEl) gdLayerEl.remove();
    gdLayerEl=null;
    gdPutBack(run.was);
    if(run.practice&&!run.keep) gdPracticeDrop(run);
    else if(run.before){
      gdBeforeForget();scheduleAutosave();
      if(typeof liveEdited==='function') liveEdited();
    }
    if(run.proj) gdProjNote(null);
    if(run.proj&&!run.keep) gdProjAway(run);
    if(gdScratch[run.name]==='guide'){
      gdScratch[run.name]='done';gdScratchSave();
    }
  }
  function gdResize(){if(gdRun&&!gdRun.ended) gdDraw(false);}
  function gdBegin(g,practice){
    gdStop();
    gdRun={guide:gdExpand(g),name:pres.name,practice:practice||'',i:0,m:{},key:'',
      sign:null,ring:null,ended:false,timer:0,down:false,hit:null,
      keep:false,before:practice&&gdBefore&&gdBefore.name===pres.name
        ?gdBefore:null,was:gdOpenNow(),
      /* the Projects guide's: its practice project, the files made in it,
         and the practice presentation it began on */
      proj:'',made:[],deck:g.kind==='proj'?JSON.stringify(pres):''};
    gdFirstSeen(g.kind);
    gdRun.timer=setInterval(gdTick,140);
    window.addEventListener('resize',gdResize);
    window.addEventListener('pointerdown',gdPress,true);
    window.addEventListener('pointerup',gdPress,true);
    window.addEventListener('keydown',gdKey);
    gdEnter(0);
  }
  /* Start a guide. A file of its kind being edited is where it runs (a
     presentation's on a practice slide); otherwise a practice file is made
     for it. The first sign comes once the file is on screen. */
  function gdStart(id){
    var g=gdFind(id);
    if(!g) return false;
    gdStop();
    /* nothing left open from the last go: History is a window of its own */
    dgClose();overlayCloseAll();
    if(typeof histPanelClose==='function') histPanelClose();
    /* a file that is on screen: not the one loaded under File control */
    var here=!deckEl.hidden&&mode==='edit'&&!!pres&&!projUp()
      &&gdKindOf(pres)===g.kind;
    var practice='';
    if(here&&gdScratchHeld()&&g.practice){
      /* another guide's practice file: this guide's takes its place */
      gdScratchOpen(g);
    } else if(here){
      if(g.practice&&!gdScratchHeld()) practice=gdPracticeAdd(g);
      /* a guide that changes a logbook or a board runs on a practice
         file: the file open is not its to change */
      else if(g.own&&!gdScratchHeld()) gdScratchOpen(g);
    } else gdScratchOpen(g);
    var tries=0,name=pres.name;
    (function wait(){
      if(!deckEl.hidden&&mode==='edit'&&pres&&pres.name===name){
        gdWait=0;gdBegin(g,practice);return;}
      if(++tries>100){gdWait=0;return;}   /* 20 s: it never came */
      gdWait=setTimeout(wait,200);
    })();
    return true;
  }
  /* ---- the first time ----
     The first file of a kind opened in this browser plays its basics. A
     browser that has had the editor's tour, or any guide of that kind, has
     seen them. */
  function gdFirstKey(kind){return 'junoview:guide-first-'+kind;}
  function gdFirstSeen(kind){
    try{localStorage.setItem(gdFirstKey(kind),'1');}catch(e){}
  }
  function gdFirstUse(m){
    if(m!=='edit'||gdRun||gdWait||!pres) return;
    var kind=projUp()?'':gdKindOf(pres),tour=kind&&gdTourOf(kind);
    if(!tour) return;
    try{
      if(localStorage.getItem(gdFirstKey(kind))
         ||localStorage.getItem('plotline-tour-editor')) return;
    }catch(e){return;}
    var name=pres.name;
    gdWait=setTimeout(function go(){
      gdWait=0;
      /* a project's page may have come up over the file since */
      if(gdRun||deckEl.hidden||mode!=='edit'||!pres||projUp()) return;
      /* a new file's own question comes first, and may name it */
      if($('#ask-dlg:not([hidden])')){
        name='';gdWait=setTimeout(go,400);return;}
      if((name&&pres.name!==name)||gdKindOf(pres)!==kind) return;
      gdBegin(tour,'');
    },900);
  }
  function gdBoot(){
    window.SemApp.guideStart=gdStart;
    window.SemApp.guideStop=gdStop;
    window.SemApp.guides=function(){
      return GUIDES.map(function(g){
        return {id:g.id,kind:g.kind,name:g.name,steps:g.steps.length,
          tour:!!g.tour};});
    };
    /* the kind of the file being edited, for the list of its guides */
    window.SemApp.guideKind=function(){
      return (!deckEl.hidden&&pres)?projUp()?'proj':gdKindOf(pres):'';
    };
    /* where a guide is, for the browser suite */
    window.SemApp.guideState=function(){
      if(!gdRun) return null;
      var s=gdRun.guide.steps[gdRun.i];
      return {id:gdRun.guide.id,step:gdRun.i,say:gdRun.ended?gdRun.said
        :gdSays(s),ended:gdRun.ended,drawn:!!gdRun.sign,name:gdRun.name,
        practice:!!gdRun.practice};
    };
    window.SemApp.guidePractice=function(name){return gdScratchIs(name);};
    draftsReady().then(gdProjLeft);
    /* Interactive guides, beside Search: the list of this kind's guides */
    var b=$('#rbn-guides');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();gdListOpen();});
  }
