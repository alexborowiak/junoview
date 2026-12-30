/* 57h5-logbook-templates.js: what a new logbook can start as.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Starting a logbook from a template ----
     Nothing is added to a blank one. New logbook opens a blank logbook,
     the caret on its first line, and asks what it is called. Under that
     question are the things it can start as: Blank (pressed), and Report,
     Lab notebook, Thesis chapter, Meeting notes and Letter, each shown as
     the first page it makes, drawn by the pages' own drawing. The logbook
     behind the question becomes the one pressed at once. Enter names it.
     A template is data: paragraphs as the text keeps them, with the
     margins, line spacing, typeface, header and footer and whether its
     headings are numbered. Words the user is to write are prompts, as a
     presentation's are: an empty paragraph that says what goes in it
     (`ph`, data-ph), faint while you type, never in a print or an export,
     and gone on the first key. Today's date is written in as words.
     Save as template (File) keeps the logbook on screen, words and all,
     in this browser; it stands after the six, with Remove. */
  function paraPh(v){
    return String(v==null?'':v).replace(/[<>"&\u0000-\u001f]/g,'').slice(0,120);
  }
  function lbTp(words,at){
    return '<p'+(at?' '+at:'')+'>'+(words?esc(words):'')+'</p>';
  }
  function lbTph(prompt,at){
    return '<p'+(at?' '+at:'')+' data-ph="'+paraPh(prompt)+'"></p>';
  }
  /* a table: rows of words, `heads` of them the header, `ts` its look */
  function lbTpTable(id,rows,cw,heads,ts){
    return rows.map(function(r,i){
      return '<p data-tbl="'+id+'" data-cw="'+cw+'"'+(i<heads?' data-th="1"':'')
        +(ts?' data-ts="'+ts+'"':'')+'>'+r.map(function(c){
          return '<span data-td="1">'+esc(c)+'</span>';}).join('')+'</p>';
    }).join('');
  }
  function lbTpDate(k){return lbDateForms()[k||0][0];}
  var LB_TEMPLATES=[
    {id:'report',label:'Report',stem:'report',
     blurb:'Title block, numbered sections, the title at the top of each page',
     lbhn:1,head:{text:'{name}',align:'right',size:1.1,skipFirst:1},
     foot:{text:'Page {n} of {N}',align:'center',size:1.15},
     html:function(){
       return lbTph('Title of the report','data-st="title"')
         +lbTph('Who wrote it, and for whom','data-st="subtitle"')
         +lbTp(lbTpDate())
         +'<p data-sb="14"><b>Summary</b></p>'
         +lbTph('What was done, what was found and what follows, in four sentences')
         +lbTp('Introduction','data-st="h1"')+lbTph('What the report is about, and why')
         +lbTp('Methods','data-st="h1"')+lbTph('What was done, and with what')
         +lbTp('Results','data-st="h1"')+lbTph('What was found')
         +lbTp('Discussion','data-st="h1"')+lbTph('What the results mean, and how sure they are')
         +lbTp('Conclusions','data-st="h1"')+lbTph('What follows, and what is to be done')
         +lbTp('References','data-st="bibh"')+lbTph('References › Bibliography lists your sources here');
     }},
    {id:'lab',label:'Lab notebook',stem:'lab notebook',
     blurb:'An entry with its day and time, readings in a table, a checklist',
     head:{text:'{name}',align:'left',size:1.1},
     foot:{text:'Page {n} of {N}',align:'right',size:1.15},
     html:function(){
       return lbTph('Project or experiment','data-st="title"')
         +lbTph('Your name, group and notebook number','data-st="subtitle"')
         /* an entry stamp, as Insert › Date & time puts one in */
         +lbTp(lbTpDate(3)+', '+lbTpDate(4),'data-st="h2"')
         +lbTp('Aim','data-st="h3"')+lbTph('What this is to find out')
         +lbTp('Method','data-st="h3"')+lbTph('What was done, with settings, batches and lot numbers')
         +lbTp('Readings','data-st="h3"')
         +lbTpTable('lbtplr',[['Sample','Reading','Unit','Note'],['','','',''],
           ['','','',''],['','','','']],'3,2,2,5',1,'')
         +lbTp('Observations','data-st="h3"')+lbTph('What was seen, the unexpected too')
         +lbTp('Next','data-st="h3"')+lbTp(LB_CHK_OPEN+' ')+lbTp(LB_CHK_OPEN+' ')
         +lbTph('Next entry: Insert › Date & time › Entry heading','data-sb="18"');
     }},
    {id:'thesis',label:'Thesis chapter',stem:'chapter',
     blurb:'Numbered sections, wide left margin, one and a half lines, serif',
     lbhn:1,lbm:{t:25.4,r:25.4,b:25.4,l:38},box:{lh:1.8,font:'serif',align:'justify'},
     head:{text:'{name}',align:'right',size:1.1,skipFirst:1},
     foot:{text:'{n}',align:'center',size:1.15},
     html:function(){
       return lbTph('Chapter 1','data-st="subtitle"')
         +lbTph('Title of the chapter','data-st="title"')
         +lbTp('Introduction','data-st="h1"')+lbTph('The question, and how the chapter answers it')
         +lbTp('Background','data-st="h1"')+lbTph('What is known, and what is not')
         +lbTp('Methods','data-st="h1"')+lbTp('Data','data-st="h2"')
         +lbTph('Where the data are from')+lbTp('Analysis','data-st="h2"')
         +lbTph('What was done with the data')
         +lbTp('Results','data-st="h1"')+lbTph('What was found, a section for each finding')
         +lbTp('Discussion','data-st="h1"')+lbTph('What it means, beside what others have found')
         +lbTp('Summary','data-st="h1"')+lbTph('What the chapter has shown, and what the next one does')
         +lbTp('References','data-st="bibh"')+lbTph('References › Bibliography lists your sources here');
     }},
    {id:'meeting',label:'Meeting notes',stem:'meeting notes',
     blurb:'When, where and who, then the agenda, decisions and actions',
     foot:{text:'Page {n} of {N}',align:'center',size:1.15},
     html:function(){
       return lbTph('What the meeting is about','data-st="title"')
         +lbTpTable('lbtplm',[['Date',lbTpDate(3)],['Time',''],['Place',''],['Present',''],
           ['Apologies','']],'1,4',0,'rows first')
         +lbTp('Agenda','data-st="h2"')
         +lbTph('The first point','data-list="number"')
         +lbTph('The second point','data-list="number"')
         +lbTp('Notes','data-st="h2"')+lbTph('What was said')
         +lbTp('Decisions','data-st="h2"')+lbTph('What was decided','data-list="bullet"')
         +lbTp('Actions','data-st="h2"')
         +lbTpTable('lbtpla',[['Action','Who','By when'],['','',''],['','','']],'5,2,2',1,'soft');
     }},
    {id:'letter',label:'Letter',stem:'letter',
     blurb:'Your address, the date, theirs, and the letter',
     box:{font:'serif'},lbm:{t:25.4,r:28,b:25.4,l:28},
     foot:{text:'{n}',align:'center',size:1.15,skipFirst:1},
     html:function(){
       return lbTph('Your name','data-al="r" data-sa="0"')
         +lbTph('Your address','data-al="r" data-sa="0"')
         +lbTph('Your email or telephone','data-al="r" data-sa="18"')
         +lbTp(lbTpDate(),'data-sa="18"')
         +lbTph('Their name','data-sa="0"')+lbTph('Their address','data-sa="18"')
         +lbTp('Dear','data-sa="10"')
         +lbTph('What the letter is about','data-sa="10"')
         +lbTph('The letter')
         +lbTp('Yours sincerely,','data-sb="14" data-sa="42"')
         +lbTph('Your name');
     }}
  ];
  /* ---- a logbook made of one: its own deck, without a name ------------------- */
  function lbTplBuild(t){
    var d;
    if(t&&t.deck){
      d=deep(t.deck);d.kind='logbook';
    } else {
      var h=t?t.html():'';
      d={kind:'logbook',page:'a4p',slides:[],flow:{k:'text',text:''},
        foot:deep((t&&t.foot)||{text:'{n}',size:1.15,align:'center'})};
      if(t){
        if(t.head) d.head=deep(t.head);
        if(t.lbhn) d.lbhn=1;
        if(t.lbm) d.lbm=deep(t.lbm);
        var ps=parasParse(sanitizeRich(h).html,null);
        d.flow={k:'text',text:parasText(ps),html:parasHtml(ps)};
      }
      var keep=pres;pres=d;
      try{
        d.slides.push(lbPageNew());
        Object.keys((t&&t.box)||{}).forEach(function(k){
          d.slides[0].annots[0][k]=t.box[k];});
      }finally{pres=keep;}
    }
    d.name='';
    return d;
  }
  /* ---- what a card draws: the first page, by the pages' own drawing, small */
  var LB_TPL_H=142;
  function lbTplPage(d){
    var pg0=document.createElement('span');pg0.className='lb-tplpage';
    var keep={p:pres,paint:paintSlide,m:lbMeasuring,mode:mode,rv:revealCount,
      priv:privCtx},host=document.createElement('span');
    try{
      pres=d;
      var s=d.slides[0],pg=pageOf(s),W=Math.round(LB_TPL_H*pg.aw/pg.ah);
      pg0.style.width=W+'px';pg0.style.height=LB_TPL_H+'px';
      host.className='annot-layer lb-tplhost';
      host._hPass={h:LB_TPL_H};
      pg0.appendChild(host);
      /* (no layout of its own: the first page needs no page's end) */
      lbMeasuring={key:lbKey(s),forced:[]};
      paintSlide=s;
      var i=lbBodyIdx(s);
      /* what is placed on the page as well, drawn as a page is in the
         show, over or under the words as it is there. It is in the
         document while drawn, so a caption, a label and a table are
         measured. */
      if(s.annots.length>1){
        mode='view';revealCount=99999;privCtx=false;
        pg0.style.cssText+=';position:fixed;left:-99999px;top:0;';
        document.body.appendChild(pg0);
        paintAnnots(host,s);
        pg0.remove();
        pg0.style.position=pg0.style.left=pg0.style.top='';
      } else if(i>=0)
        lbRenderBody(host,s,s.annots[i],i,false,function(x){host.appendChild(x);});
    }catch(e){
      pg0.textContent='';pg0.remove();
    }finally{pres=keep.p;paintSlide=keep.paint;lbMeasuring=keep.m;
      mode=keep.mode;revealCount=keep.rv;privCtx=keep.priv;}
    pg0.setAttribute('aria-hidden','true');
    return pg0;
  }
  function lbTplCard(t,pressed,pick){
    var d=lbTplBuild(t),b=document.createElement('button');
    b.type='button';b.className='nt-card lb-tplcard';b.setAttribute('role','listitem');
    b.dataset.tpl=t?t.id:'blank';
    b.setAttribute('aria-pressed',String(!!pressed));
    b.appendChild(lbTplPage(d));
    var nm=document.createElement('span');nm.className='nt-name';
    nm.textContent=t?t.label:'Blank';
    b.appendChild(nm);
    b.title=t?(t.blurb||('Saved '+(t.when||''))):'An empty logbook';
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){e.stopPropagation();pick(t);});
    return b;
  }
  /* ---- your own, in this browser ------------------------------------------- */
  var LB_TPL_KEY='jv-lb-templates';
  var lbTplMine=[],lbTplGot=false;
  function lbTplNorm(v){
    var out=[];
    try{v=typeof v==='string'?JSON.parse(v):v;}catch(e){v=null;}
    (Array.isArray(v)?v:[]).forEach(function(t){
      if(!t||typeof t!=='object'||!t.deck||typeof t.deck!=='object') return;
      if(!/^[A-Za-z0-9_-]{1,40}$/.test(String(t.id||''))) return;
      var keep;
      try{keep=normPres(t.deck);}catch(e){return;}
      if(!keep||keep.kind!=='logbook') return;
      out.push({id:String(t.id),label:String(t.label||'Template').slice(0,60),
        when:String(t.when||'').slice(0,40),own:1,deck:keep});
    });
    return out;
  }
  function lbTplLoad(fn){
    if(lbTplGot){fn();return;}
    idbGet(LB_TPL_KEY).then(function(v){
      lbTplMine=lbTplNorm(v);lbTplGot=true;fn();
    },function(){lbTplGot=true;fn();});
  }
  function lbTplKeep(fn){
    if(typeof xtraOwe==='function') xtraOwe();
    var txt=JSON.stringify(lbTplMine.map(function(t){
      return {id:t.id,label:t.label,when:t.when,deck:t.deck};}));
    idbPut(LB_TPL_KEY,txt).then(function(){if(fn) fn();},function(e){
      toast('This browser had no room for the template: '+((e&&e.message)||e),8000);
    });
  }
  /* the logbook on screen without what is this file's alone */
  function lbTplOf(p){
    var d=deep(normPres(p));
    ['name','group','col','live','cbDir','sbv','sbl','pzMark','ownName','at',
     'media','cards','labels','folder','talkMins','notes','pad','lecs'
    ].forEach(function(k){delete d[k];});
    (d.slides||[]).forEach(function(s){delete s.comments;});
    return d;
  }
  function lbTplSave(){
    if(!isLogbook()){toast('Open a logbook to save it as a '
      +'template',4000);return;}
    flushTextEdits();
    var d=lbTplOf(pres),at={to:kitProj()?'proj':'mine'};
    askText({title:'Save as template',
      what:'Start new logbooks from this template.',
      label:'Name',value:kitShort(pres.name),ok:'Save',
      more:kitProj()?function(h){tplWhere(h,at);}:null},function(v){
      var nm=v&&String(v).trim().slice(0,60);
      if(!nm) return;
      /* a file of the project's */
      if(at.to==='proj'&&kitProj()){
        var bn=kitProj(),had=tplProjList(bn,'logbook').filter(function(x){
          return x.label===nm;})[0];
        if(tplProjPut(bn,{id:'u'+Date.now().toString(36),label:nm,kind:'logbook',
            when:lbDateForms()[1][0],deck:d,fid:had&&had.fid})){
          toast('“'+nm+'” is offered by New logbook in this project now',5000);
          return;
        }
      }
      lbTplLoad(function(){
        /* one of that name is replaced */
        lbTplMine=lbTplMine.filter(function(t){return t.label!==nm;});
        lbTplMine.push({id:'u'+Date.now().toString(36),label:nm,own:1,deck:d,
          when:lbDateForms()[1][0]});
        lbTplKeep(function(){toast('“'+nm+'” is offered by New logbook now',5000);});
      });
    });
  }
  /* ---- The logbook on screen, made from a template ------------------- */
  function lbTplApply(t,keepIt){
    if(!isLogbook()) return;
    flushTextEdits();
    var d=lbTplBuild(t),name=pres.name;
    lbHistIn();
    Object.keys(pres).forEach(function(k){if(k!=='name'&&k!=='kind') delete pres[k];});
    Object.keys(d).forEach(function(k){if(k!=='name'&&k!=='kind') pres[k]=d[k];});
    pres.name=name;
    cur=0;selAnnot=null;selSet=[];
    lbArrive();
    histReset();
    renderSlide();
    lbRelayoutAll();
    if(typeof renderFilm==='function') renderFilm();
    lbNavSync();
    if(keepIt) markDirty();
  }
  /* Under the question that names a new logbook (askText's `more`): what
     it starts as. `keepIt`: a file that is kept already (a project's) is
     kept as what it becomes. */
  /* `choice` ({}): nothing is made yet; the template picked is kept on it
     (choice.t) for the logbook made once the question is answered */
  function lbTplStrip(host,keepIt,inProject,choice){
    var now='blank',inp=$('#ask-in'),auto=inp?inp.value:'';
    var lab=document.createElement('div');lab.className='ask-lab lb-tpl-lab';
    lab.textContent='Start as';
    var grid=document.createElement('div');grid.className='nt-grid lb-tplgrid';
    grid.setAttribute('role','list');
    host.appendChild(lab);host.appendChild(grid);
    function pick(t){
      var id=t?t.id:'blank';
      if(id===now) return;
      now=id;
      if(choice) choice.t=t; else lbTplApply(t,keepIt);
      $$('.lb-tplcard',grid).forEach(function(b){
        b.setAttribute('aria-pressed',String(b.dataset.tpl===now));});
      /* a name nobody has typed says what it is */
      if(inp&&inp.value===auto){
        auto=inProject?(t?t.label:'Logbook'):kindFreeName(
          t?(t.stem||t.label):'logbook',choice?'':pres.name);
        inp.value=auto;
      }
      if(inp){inp.focus();inp.select();}
    }
    function draw(){
      grid.textContent='';
      [null].concat(LB_TEMPLATES).forEach(function(t){
        grid.appendChild(lbTplCard(t,(t?t.id:'blank')===now,pick));});
      /* the project's, then this browser's, each with Rename and Remove
         (57g2 tplTools) */
      tplProjList(kitProj(),'logbook').concat(lbTplMine).forEach(function(t){
        var w=document.createElement('span');w.className='lb-tplown';
        w.appendChild(lbTplCard(t,t.id===now,pick));
        w.appendChild(tplTools(t,draw));
        grid.appendChild(w);
      });
    }
    draw();
    if(!lbTplGot) lbTplLoad(function(){if(grid.isConnected&&lbTplMine.length) draw();});
  }
  function lbTplBoot(){
    var b=$('#mi-lbtpl');
    if(b) menuAction('#mi-lbtpl',tplSave);   /* every kind's */
  }
