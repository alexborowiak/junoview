/* 36b-mermaid.js: a diagram typed as Mermaid text.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Mermaid diagrams ----
     Diagram (36-diagrams.js) places boxes and arrows to move about;
     Mermaid is the other way to make one: a few lines of text, drawn. They
     meet in the Diagram window, whose fifth kind is this.

     A Mermaid diagram is a picture that keeps its text: an ordinary
     `image` whose `src` is an SVG and whose `mmd` is {t the text, w and h
     the drawing's own size, c its colours, n the length of `src`}. It is
     selected, sized, cropped, captioned, animated, linked, set in line
     with a logbook's words and saved in the file as a picture is, and a
     Junoview that does not know Mermaid shows the picture. `n` detects a
     picture replaced by another (Replace, a project's file): its text no
     longer describes what it shows.

     The palette's colours apply wherever it is shown. `c` says which colour
     of the picture is which of the presentation's (app.js, MERMAID), and
     picSrc, which every surface asks for a picture's bytes, returns the
     picture in the colours of the slide it is on: a theme, a section, a
     light slide among dark ones, a logbook on paper. There is no library
     and no network; the text's own colours stay. */
  /* kind, the word on its button, what its text starts as */
  var MMD_KINDS=[
    ['flowchart','Flowchart','flowchart LR\n  A[Idea] --> B{Worth trying?}\n'
      +'  B -- Yes --> C[Try it]\n  B -- No --> D[Keep it for later]\n  C --> E[(Results)]'],
    ['sequence','Sequence','sequenceDiagram\n  participant U as User\n'
      +'  participant S as Server\n  U->>S: Ask for a page\n'
      +'  S-->>U: The page\n  Note over U,S: Every request is like this'],
    ['class','Class','classDiagram\n  Model <|-- OceanModel\n'
      +'  Model : +str name\n  Model : +run()\n  class OceanModel{\n'
      +'    +float depth\n    +mix()\n  }'],
    ['state','State','stateDiagram-v2\n  [*] --> Draft\n  Draft --> Review : send\n'
      +'  Review --> Draft : changes\n  Review --> Done : accept\n  Done --> [*]'],
    ['er','Entities','erDiagram\n  STATION ||--o{ READING : records\n'
      +'  READING }o--|| SENSOR : from\n  STATION {\n    string name\n    float lat\n  }'],
    ['gantt','Gantt','gantt\n  title The plan\n  dateFormat YYYY-MM-DD\n'
      +'  section Field\n    Collect  :a1, 2027-01-04, 20d\n'
      +'    Check  :after a1, 8d\n  section Writing\n    Draft  :2027-01-20, 18d'],
    ['pie','Pie','pie showData\n  title Where the time goes\n'
      +'  "Reading" : 30\n  "Coding" : 45\n  "Writing" : 25'],
    ['mindmap','Mind map','mindmap\n  root((Climate))\n    Ocean\n      Heat\n'
      +'      Salt\n    Air\n      Wind\n    Ice'],
    ['timeline','Timeline','timeline\n  title The project\n  2024 : Proposal\n'
      +'  2025 : Fieldwork : First results\n  2026 : Paper'],
    ['git','Git graph','gitGraph\n  commit\n  branch draft\n  commit\n  commit\n'
      +'  checkout main\n  merge draft']];
  var MMD_NAMES={'flowchart-v2':'Flowchart',flowchart:'Flowchart',
    sequence:'Sequence diagram',classDiagram:'Class diagram',
    'class':'Class diagram',stateDiagram:'State diagram',
    state:'State diagram',er:'Entity diagram',gantt:'Gantt chart',
    pie:'Pie chart',mindmap:'Mind map',timeline:'Timeline',
    gitGraph:'Git graph',quadrantChart:'Quadrant chart',xychart:'XY chart',
    journey:'Journey',requirement:'Requirement diagram',sankey:'Sankey diagram',
    block:'Block diagram',c4:'C4 diagram',packet:'Packet diagram',
    architecture:'Architecture diagram',kanban:'Kanban board',
    radar:'Radar chart',treemap:'Treemap'};
  function mmdWord(kind){return MMD_NAMES[kind]||'Diagram';}
  /* how a Mermaid text starts (comments, settings and a title in front of
     the first word allowed) */
  var MMD_FIRST=/^(?:\s*---\s*\n[\s\S]*?\n\s*---\s*\n|\s*%%[^\n]*\n|\s*\n)*\s*(flowchart|graph|sequenceDiagram|classDiagram(?:-v2)?|stateDiagram(?:-v2)?|erDiagram|gantt|pie|mindmap|timeline|gitGraph|quadrantChart|xychart(?:-beta)?|journey|requirementDiagram|sankey(?:-beta)?|block(?:-beta)?|C4(?:Context|Container|Component|Dynamic|Deployment)|packet(?:-beta)?|architecture(?:-beta)?|kanban|radar(?:-beta)?|treemap(?:-beta)?)\b/;
  /* text that is a diagram and not prose or code: it starts with a kind,
     and has something under it -- a lone "pie" or "graph" is a word */
  function mmdLooks(txt){
    var t=String(txt||'').replace(/\r/g,'');
    var f=/^\s*```\s*mermaid\s*\n([\s\S]*?)\n?```\s*$/.exec(t);
    if(f) return f[1];
    var m=MMD_FIRST.exec(t);
    if(!m) return '';
    var line=t.slice(m[0].length-m[1].length).split('\n'),w=m[1];
    if(line.length<2||!/\S/.test(line.slice(1).join(''))) return '';
    /* the kinds that are English words too: their own second word */
    if(/^(graph|flowchart)$/.test(w)
       &&!/^(graph|flowchart)[ \t]*(TB|TD|BT|RL|LR)?[ \t]*;?[ \t]*$/.test(line[0]))
      return '';
    if(/^(pie|block|journey|timeline|kanban|gantt|mindmap)$/.test(w)
       &&!/^\w+[ \t]*(showData|title\b.*)?[ \t]*$/.test(line[0])) return '';
    return t.replace(/\s+$/,'');
  }
  function isMmd(a){
    return !!(a&&a.k==='image'&&a.mmd&&typeof a.mmd==='object'
      &&typeof a.mmd.t==='string'&&a.mmd.t
      &&(!a.src||a.mmd.n===a.src.length||/;jvp=/.test(a.src.slice(0,60))));
  }
  /* the colours a diagram on slide s is drawn in */
  function mmdPal(s){
    var was=paintSlide;
    if(s) paintSlide=s;
    try{
      var look=slideLook(paintSlide||(pres&&pres.slides||[])[cur]),c=tokens().c;
      var solid=function(v,d){
        var p=parseColor(v);
        return p?'#'+[p.r,p.g,p.b].map(function(x){
          return ('0'+Math.round(x).toString(16)).slice(-2);}).join(''):d;
      };
      /* a box and a rule nobody has chosen are this slide's page's, not
         the presentation's: one white slide among dark ones has white
         boxes -- and a box its words would not read on is the page's
         colour with a little of theirs */
      var A=APP.mermaid,d=look.light===pageIsLight(deckPageBg())?c
        :look.light?TOKENS_LIGHT:TOKENS_DEFAULT.c;
      var page=solid(look.page,'#0b141d'),ink=solid(look.ink,'#ffffff'),
        box=solid(tokOwn('surface')||d.surface,'#16273a');
      if(A&&Math.abs(A.lum(box)-A.lum(ink))<0.3)
        box=A.col('ink%10page',{ink:ink,page:page});
      return {page:page,ink:ink,surface:box,accent:solid(c.accent,'#39a9c0'),
        line:solid(tokOwn('line')||d.line,'#8aa0b0'),
        quiet:solid(look.quiet,'#8aa0b0'),
        warm:solid(c.warm,'#ff6b57'),lift:solid(c.lift,'#f0a848'),
        series:chartPalette().map(function(v){return solid(v,'#4fb3d9');})};
    } finally{paintSlide=was;}
  }
  function mmdFont(){
    return fontCss(deckFace('body')||'')||'"IBM Plex Sans",system-ui,"Segoe UI",sans-serif';
  }
  function mmdUriOf(svg){
    var b=new TextEncoder().encode(svg),s='';
    for(var i=0;i<b.length;i+=8192)
      s+=String.fromCharCode.apply(null,b.subarray(i,i+8192));
    return 'data:image/svg+xml;base64,'+btoa(s);
  }
  function mmdSvgOf(uri){
    var m=/^data:image\/svg\+xml;base64,([\w+\/=]+)$/.exec(String(uri||''));
    if(!m) return '';
    try{
      var bin=atob(m[1]),b=new Uint8Array(bin.length);
      for(var i=0;i<bin.length;i++) b[i]=bin.charCodeAt(i);
      return new TextDecoder().decode(b);
    }catch(e){return '';}
  }
  /* The bytes of a picture as shown on slide s: its own, but for a Mermaid
     diagram in another palette's colours. Kept by the picture, so a redraw
     in the same colours is a lookup. */
  var mmdKept=null;
  function picSrc(a,s){
    if(!a) return '';
    /* a picture kept in its project's folder is drawn from the project */
    if(typeof projRefFix==='function') projRefFix(a);
    if(a.film&&isFilm(a)) return flmStill(a,s);   /* 48l */
    if(!a.mmd||!isMmd(a)) return a.src||'';
    if(!a.src){mmdDrawLater(a);return '';}
    var A=APP.mermaid,c=a.mmd.c;
    if(!A||!Array.isArray(c)||!c.length||/;jvp=/.test(a.src.slice(0,60))) return a.src;
    var pal=mmdPal(s),key=a.mmd.n+JSON.stringify(pal);
    if(!mmdKept) mmdKept=new WeakMap();
    var k=mmdKept.get(a);
    if(k&&k.key===key&&k.src===a.src) return k.out;
    var same=c.every(function(m){return A.col(m[1],pal)===m[0];});
    var svg=same?'':mmdSvgOf(a.src);
    var out=svg?mmdUriOf(A.tint(svg,c,pal)):a.src;
    mmdKept.set(a,{key:key,src:a.src,out:out});
    return out;
  }
  /* a diagram with text and no picture (a file written by hand or by a
     script): drawn when it is first shown */
  var mmdLater=null;
  function mmdDrawLater(a){
    if(!mmdLater) mmdLater=new WeakSet();
    if(mmdLater.has(a)||!APP.mermaid) return;
    mmdLater.add(a);
    var s=(pres.slides||[]).filter(function(x){
      return (x.annots||[]).indexOf(a)>=0;})[0];
    APP.mermaid.draw(a.mmd.t,mmdPal(s),mmdFont()).then(function(r){
      if(a.src) return;
      mmdPut(a,r,a.mmd.t);
      markDirty(true);
      if(s&&s===pres.slides[cur]) renderSlide();
      if(typeof renderFilm==='function') renderFilm();
    },function(){});
  }
  /* what was drawn, on picture a */
  function mmdPut(a,r,text){
    var was=a.mmd&&a.mmd.k?mmdWord(a.mmd.k):'';
    a.src=mmdUriOf(r.svg);
    a.mmd={t:text,k:r.kind||'',w:Math.round(r.w*10)/10,h:Math.round(r.h*10)/10,
      c:r.marks,n:a.src.length};
    if(!a.name||a.name===was) a.name=mmdWord(r.kind);
    /* it is no longer a picture from somewhere else */
    ['pf','fkey','fname','okey','psrc','ppath'].forEach(function(k){delete a[k];});
  }
  /* how large a drawing is on this page to begin with: its words (16 px in
     the drawing) a little smaller than the body text, and all of it inside
     the part of the page a diagram goes */
  function mmdSize(r,s){
    var pg=pageOf(s),mm=isLogbook()?0.2425:pg.mm[1]/720*1.5;
    var w=r.w*mm,h=r.h*mm,m=isLogbook()&&typeof lbMarg==='function'?lbMarg():null;
    var mw=m?pg.mm[0]-m.l-m.r:pg.mm[0]*0.84,mh=m?pg.mm[1]*0.6:pg.mm[1]*0.64;
    var k=Math.min(1,mw/w,mh/h);
    return {w:w*k/pg.mm[0]*100,h:h*k/pg.mm[1]*100};
  }
  function mmdPlace(r,text){
    var s=pres.slides[cur]; if(!s) return null;
    var z=mmdSize(r,s),a={k:'image',x:50-z.w/2,
      y:Math.max(2,(isLogbook()?50:56)-z.h/2),w:z.w,h:z.h,lockar:1};
    mmdPut(a,r,text);
    s.annots=s.annots||[];
    /* in an empty panel's place, as large as it fits there, with the
       panel's slot and motion */
    var p=isLogbook()?null:panelWaiting('picture'),at=p?s.annots.indexOf(p):-1;
    if(at>=0){
      var k=Math.min(p.w/a.w,p.h/a.h),pp=anchorPos(p,p.w,p.h);
      a.w*=k;a.h*=k;
      a.x=pp.x+(p.w-a.w)/2;a.y=pp.y+(p.h-a.h)/2;
      ['slot','anim','out','focus','paths','lid','oid','zk']
        .forEach(function(n){if(p[n]!=null) a[n]=p[n];});
      s.annots[at]=a;
    } else s.annots.push(a);
    markDirty();
    setTool('select');
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,s.annots.indexOf(a));}
    if(typeof renderFilm==='function') renderFilm();
    toast(mmdWord(r.kind)+' added');
    return a;
  }
  /* text edited: the same words' size as before, on the same top left
     corner, kept on the page; a crop was of the picture there was */
  function mmdRedraw(a,r,text,s){
    var pg=pageOf(s),old=a.mmd||{},k=(old.w>0)?(a.w||30)/old.w
      :mmdSize(r,s).w/r.w;
    var w=r.w*k,h=w*(r.h/r.w)*pg.mm[0]/pg.mm[1],fit=Math.min(1,96/w,96/h);
    var box=anchorPos(a,a.w,a.h);
    delete a.win;delete a.crop;
    mmdPut(a,r,text);
    a.w=w*fit;a.h=h*fit;
    if(!a.anch){
      a.x=Math.max(0,Math.min(box.x,100-a.w));
      a.y=Math.max(0,Math.min(box.y,100-a.h));
    }
    markDirty();renderSlide();
    if(typeof renderFilm==='function') renderFilm();
    if(isLogbook()&&typeof lbSettleSoon==='function'){lbRerender();lbSettleSoon(0);}
    if(typeof showFmt==='function') showFmt();
  }
  /* ---- the window ----
     The text and what it draws, side by side: drawn again as you type, the
     last good picture standing while a line is half written, and a fault
     said in words with its line marked in the margin. */
  var mmdUI=null,mmdTarget=null,mmdGot=null,mmdTick=0,mmdTm=0;
  function mmdEl(tag,cls,txt){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(txt!=null) e.textContent=txt;
    if(tag==='button') e.type='button';
    return e;
  }
  function mmdBuild(){
    if(mmdUI) return mmdUI;
    var d=mmdEl('div','aa-dlg'),u={d:d};
    d.id='mmd-dlg';d.hidden=true;
    d.setAttribute('role','dialog');d.setAttribute('aria-label','Mermaid diagram');
    var box=mmdEl('div','aa-box mmd-box'),head=mmdEl('div','aa-head');
    u.title=mmdEl('span','eq-t','Mermaid diagram');
    var x=mmdEl('button','dbtn dc-icon');
    x.innerHTML=bic('exit');x.title='Cancel (Esc)';x.setAttribute('aria-label','Cancel');
    x.addEventListener('click',mmdClose);
    head.appendChild(u.title);head.appendChild(mmdEl('span','deck-spring'));
    head.appendChild(x);
    u.kinds=mmdEl('div','mmd-kinds');
    u.kinds.setAttribute('role','group');
    u.kinds.setAttribute('aria-label','Start with an example');
    u.kinds.appendChild(mmdEl('span','mmd-lab','Start with'));
    MMD_KINDS.forEach(function(k){
      var b=mmdEl('button','dbtn rbn-sm',k[1]);
      b.title='Put the text of an example '+k[1].toLowerCase()
        +' in place of the text here (Ctrl+Z puts the text back)';
      b.addEventListener('click',function(){mmdExample(k[2]);});
      u.kinds.appendChild(b);
    });
    var body=mmdEl('div','mmd-body'),left=mmdEl('div','mmd-col'),
      right=mmdEl('div','mmd-col');
    var lab=mmdEl('label','mmd-lab','Mermaid text');
    var ed=mmdEl('div','mmd-ed');
    u.nums=mmdEl('div','mmd-nums');u.nums.setAttribute('aria-hidden','true');
    u.ta=mmdEl('textarea','mmd-text');
    u.ta.spellcheck=false;u.ta.setAttribute('wrap','off');
    u.ta.setAttribute('aria-label','Mermaid text');
    ed.appendChild(u.nums);ed.appendChild(u.ta);
    u.say=mmdEl('div','mmd-say');u.say.setAttribute('aria-live','polite');
    left.appendChild(lab);left.appendChild(ed);left.appendChild(u.say);
    right.appendChild(mmdEl('span','mmd-lab','Preview'));
    u.pv=mmdEl('div','mmd-pv');u.img=mmdEl('img');u.img.alt='';u.img.hidden=true;
    u.pv.appendChild(u.img);
    right.appendChild(u.pv);
    body.appendChild(left);body.appendChild(right);
    var foot=mmdEl('div','aa-foot'),more=mmdEl('a','mmd-help',
      'How Mermaid text is written');
    more.href='https://mermaid.js.org/syntax/flowchart.html';
    more.target='_blank';more.rel='noopener';
    foot.appendChild(more);foot.appendChild(mmdEl('span','deck-spring'));
    var no=mmdEl('button','dbtn','Cancel');
    no.setAttribute('data-dlg-cancel','1');
    no.addEventListener('click',mmdClose);
    u.go=mmdEl('button','dbtn primary','Insert');
    u.go.addEventListener('click',mmdDone);
    foot.appendChild(no);foot.appendChild(u.go);
    box.appendChild(head);box.appendChild(u.kinds);box.appendChild(body);
    box.appendChild(foot);d.appendChild(box);
    ($('#dgm-dlg')||deckEl).parentNode.appendChild(d);
    d.addEventListener('mousedown',function(e){if(e.target===d) mmdClose();});
    u.ta.addEventListener('input',function(){mmdNums();mmdSoon(260);});
    u.ta.addEventListener('scroll',function(){u.nums.scrollTop=u.ta.scrollTop;});
    u.ta.addEventListener('keydown',function(e){
      e.stopPropagation();
      if(e.key!=='Tab'||e.ctrlKey||e.metaKey||e.altKey) return;
      e.preventDefault();
      if(e.shiftKey) return;
      document.execCommand('insertText',false,'  ');
    });
    mmdUI=u;
    return u;
  }
  function mmdNums(){
    var u=mmdUI,n=u.ta.value.split('\n').length,h='';
    for(var i=1;i<=n;i++)
      h+='<span'+(mmdGot&&mmdGot.bad===i?' class="bad"':'')+'>'+i+'</span>';
    u.nums.innerHTML=h;
    u.nums.scrollTop=u.ta.scrollTop;
  }
  function mmdExample(text){
    var u=mmdUI;
    u.ta.focus();u.ta.select();
    /* as typing, so the box's own Ctrl+Z brings the text back */
    if(!document.execCommand('insertText',false,text)) u.ta.value=text;
    u.ta.scrollTop=0;
    mmdNums();mmdSoon(0);
  }
  function mmdSoon(ms){
    clearTimeout(mmdTm);
    mmdTm=setTimeout(mmdTry,ms);
  }
  function mmdSlide(){
    var t=mmdTarget;
    return (t&&t.a&&t.s)||pres.slides[cur];
  }
  function mmdTry(){
    var u=mmdUI; if(!u||u.d.hidden) return;
    var text=u.ta.value,tick=++mmdTick;
    u.go.disabled=true;
    if(!text.trim()){
      mmdGot=null;u.img.hidden=true;
      u.say.textContent='Type the text, or start with an example';
      u.say.className='mmd-say';
      mmdNums();
      return;
    }
    if(!mmdGot||!mmdGot.r){u.say.textContent='Drawing the diagram';u.say.className='mmd-say';}
    APP.mermaid.draw(text,mmdPal(mmdSlide()),mmdFont()).then(function(r){
      if(tick!==mmdTick||u.d.hidden) return;
      mmdGot={r:r,text:text,bad:0};
      u.img.src=mmdUriOf(r.svg);u.img.hidden=false;
      u.img.alt='The diagram this text draws';
      u.pv.classList.remove('stale');
      u.say.textContent=mmdWord(r.kind);u.say.className='mmd-say ok';
      u.go.disabled=false;
      mmdNums();
    },function(e){
      if(tick!==mmdTick||u.d.hidden) return;
      mmdGot={r:mmdGot&&mmdGot.r,text:'',bad:e.line||0};
      u.pv.classList.toggle('stale',!!mmdGot.r);
      u.say.textContent=e.say+'.';u.say.className='mmd-say bad';
      mmdNums();
    });
  }
  /* o: {a, s} to change a diagram, {text, done} to make one of some text */
  function mmdOpen(o){
    if(mode!=='edit'||!pres.slides[cur]||!APP.mermaid) return false;
    var u=mmdBuild();
    mmdTarget=o||{};mmdGot=null;
    var a=mmdTarget.a;
    u.title.textContent=a?'Edit the Mermaid diagram':'Mermaid diagram';
    u.go.textContent=a?'Update':'Insert';
    u.go.title=(a?'Put the new drawing in place of the one on the page'
      :'Put the diagram on this page')+' (Ctrl+Enter)';
    u.ta.value=a?a.mmd.t:(mmdTarget.text||MMD_KINDS[0][2]);
    u.img.hidden=true;u.pv.classList.remove('stale');
    u.pv.style.background=pageBgOf(mmdSlide())||'';
    if(a){
      var src=picSrc(a,mmdSlide());
      if(src){u.img.src=src;u.img.hidden=false;}
    }
    u.d.hidden=false;
    mmdNums();
    mmdTry();
    setTimeout(function(){
      try{u.ta.focus();u.ta.setSelectionRange(u.ta.value.length,u.ta.value.length);}
      catch(e){}
    },0);
    return true;
  }
  function mmdClose(){
    if(!mmdUI) return;
    mmdUI.d.hidden=true;
    mmdTick++;clearTimeout(mmdTm);
    mmdTarget=null;mmdGot=null;
  }
  function mmdDone(){
    var g=mmdGot,t=mmdTarget||{};
    if(!g||!g.r||!g.text||g.text!==mmdUI.ta.value){mmdTry();return;}
    mmdClose();
    if(t.a){
      var s=(pres.slides||[]).filter(function(x){
        return (x.annots||[]).indexOf(t.a)>=0;})[0];
      if(s) mmdRedraw(t.a,g.r,g.text,s);
      return;
    }
    if(t.done){t.done(g.r,g.text);return;}
    mmdPlace(g.r,g.text);
  }
  /* double-click, Enter, F2, the Object tab, the right-click menu */
  function mmdEdit(i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!isMmd(a)||lockedAll(a)) return false;
    return mmdOpen({a:a,s:s});
  }
  /* Mermaid text pasted on the page is its diagram; what cannot be drawn
     is a code box, as it would have been */
  function mmdPaste(txt){
    var t=mmdLooks(txt);
    if(!t||!APP.mermaid||mode!=='edit') return false;
    var s=pres.slides[cur];
    if(!s) return false;
    toast('Drawing the diagram');
    APP.mermaid.draw(t,mmdPal(s),mmdFont()).then(function(r){
      if(pres.slides[cur]!==s) return;
      mmdPlace(r,t);
      toast(mmdWord(r.kind)+' pasted. Double-click the diagram to change the '
        +'text; Ctrl+Shift+V pastes the text as words',7000);
    },function(e){
      if(pres.slides[cur]!==s) return;
      pasteCodeBox('```mermaid\n'+t+'\n```');
      toast('Pasted as a code box, not a diagram. '+e.say,7000);
    });
    return true;
  }
  /* ---- from a code box, and back ---- */
  function mmdFromCode(i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!a||a.k!=='code') return;
    mmdOpen({text:String(a.text||''),done:function(r,text){
      var at=(s.annots||[]).indexOf(a);
      if(at<0){mmdPlace(r,text);return;}
      var z=mmdSize(r,s),ap=anchorPos(a,a.w,0),n={k:'image',
        x:Math.max(0,Math.min(ap.x,100-z.w)),y:Math.max(0,Math.min(ap.y,100-z.h)),
        w:z.w,h:z.h,lockar:1};
      ['oid','grp','anim','out','rot','op','motion','mo'].forEach(function(k){
        if(a[k]!=null) n[k]=a[k];});
      mmdPut(n,r,text);
      s.annots[at]=n;
      markDirty();renderSlide();
      var l=stage.querySelector('.annot-layer');
      if(l) selectAnnot(l,at);
      if(typeof renderFilm==='function') renderFilm();
      toast(mmdWord(r.kind)+' drawn in place of the code box');
    }});
  }
  /* the text, as a code box under the diagram */
  function mmdToCode(i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!isMmd(a)) return;
    var ap=anchorPos(a,a.w,a.h),c=cbMake(a.mmd.t,'mermaid');
    c.x=Math.max(0,Math.min(ap.x,100-c.w));
    c.y=Math.min(90,ap.y+(a.h||20)+2);
    s.annots.push(c);
    markDirty();renderSlide();
    var l=stage.querySelector('.annot-layer');
    if(l) selectAnnot(l,s.annots.length-1);
    if(typeof renderFilm==='function') renderFilm();
  }
  /* ---- a .pptx and a Word file: a picture ----
     a PNG three times the size of the drawing (Word and older PowerPoints
     show no SVG), with the SVG beside it for a PowerPoint that does; the
     words of both say what the picture is of, and hold the text */
  function mmdPng(uri){
    return new Promise(function(res){
      var im=new Image();
      im.onload=function(){
        try{
          var w=im.naturalWidth||800,h=im.naturalHeight||600,
            k=Math.min(3,4000/Math.max(w,h));
          k=Math.max(k,Math.min(4000/Math.max(w,h),1600/Math.max(w,h)));
          var cv=document.createElement('canvas');
          cv.width=Math.max(1,Math.round(w*k));cv.height=Math.max(1,Math.round(h*k));
          cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);
          res(cv.toDataURL('image/png'));
        }catch(e){res('');}
      };
      im.onerror=function(){res('');};
      im.src=uri;
    });
  }
  function mmdAlt(a){
    if(!isMmd(a)) return a.alt||'';
    return (a.alt||a.name||'Diagram')+'\n\nMermaid text:\n'+a.mmd.t;
  }
  /* every Mermaid diagram's picture, and every other SVG picture (such as
     a page of a PDF), for an export that takes PNGs only, filed under the
     bytes the slide shows. An SVG picture would otherwise go into a .pptx
     as it was, which PowerPoint draws only beside a PNG. */
  function mmdOriginals(out,jobs){
    (pres.slides||[]).forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(!a||a.k!=='image') return;
        var src=picSrc(a,s);
        if(!/^data:image\/svg/.test(src)||out[src]!==undefined) return;
        out[src]=null;
        jobs.push(mmdPng(src).then(function(png){if(png) out[src]=png;}));
      });
    });
  }
  /* ---- a logbook's code block ----
     the lines of the block the caret is in, when they are Mermaid's; the
     picture goes in line where the block was */
  function lbCodeBlock(){
    var tx=lbTx(),sel=window.getSelection();
    if(!tx||!sel||!sel.rangeCount) return null;
    var p=paraAt(tx,sel.getRangeAt(0).startContainer,sel.getRangeAt(0).startOffset);
    var els=paraEls(tx),i=p?els.indexOf(p):-1;
    if(i<0) return null;
    if(!paraIsCode(els[i])) return null;
    var a=i,b=i;
    while(paraIsCode(els[a-1])) a--;
    while(paraIsCode(els[b+1])) b++;
    return {a:a,b:b,key:tx._lbKey,text:els.slice(a,b+1).map(function(e){
      return String(e.textContent||'').replace(/[\u200b\ufeff]/g,'')
        .replace(/\u00a0/g,' ');}).join('\n')};
  }
  function mmdFromBlock(){
    var bl=lbCodeBlock(); if(!bl) return false;
    mmdOpen({text:bl.text,done:function(r,text){
      var s=pres.slides[cur],z=mmdSize(r,s),a={k:'image',x:50-z.w/2,y:30,
        w:z.w,h:z.h,lockar:1};
      mmdPut(a,r,text);
      s.annots.push(a);
      ensureOids(s);
      var ps=lbObjWords(bl.key);
      ps.splice(bl.a,bl.b-bl.a+1,paraNew({obj:a.oid,al:'c'},'\u200b'));
      if(bl.a===ps.length-1) ps.push(paraNew({},''));
      lbSecStore(bl.key,ps);
      a.wrap='inline';
      markDirty();lbRerender();lbSettleSoon(0);
      toast(mmdWord(r.kind)+' drawn in place of the code block');
    }});
    return true;
  }
  /* the Diagram window's tile: lines of text, and what they draw */
  function mmdMini(){
    var col=function(t,f){return tokVal(t)||f;};
    var ink=col('@quiet','#8aa0b0'),acc=col('@accent','#39a9c0');
    var bar=function(x,y,w){return '<rect x="'+x+'" y="'+y+'" width="'+w
      +'" height="5" rx="1" fill="'+ink+'"/>';};
    var box=function(x,y){return '<rect x="'+x+'" y="'+y+'" width="26" height="17"'
      +' rx="2" fill="'+col('@surface','#16273a')+'" stroke="'+acc+'"/>';};
    return '<svg class="dgm-mini" viewBox="0 0 176 99" aria-hidden="true">'
      +'<rect width="176" height="99" fill="'+col('@page','#0b141d')+'"/>'
      +bar(14,26,58)+bar(22,38,46)+bar(22,50,52)+bar(22,62,34)
      +'<path d="M116 30V68M116 49H144" fill="none" stroke="'+ink+'"/>'
      +box(103,16)+box(103,66)+box(140,41)+'</svg>';
  }
  function mermaidBoot(){
    var f=$('#fmt-mmd');
    if(f) f.addEventListener('click',function(e){
      e.stopPropagation();
      if(typeof selAnnot==='number') mmdEdit(selAnnot);
    });
    /* a double-click on one opens its text */
    stage.addEventListener('dblclick',function(e){
      if(mode!=='edit'||tool!=='select'||cropMode) return;
      var t=e.target,el=t&&t.closest&&t.closest('.an-item.an-image[data-idx]');
      if(!el||t.closest('.an-resize,.an-rotate,.an-rotz')) return;
      if(mmdEdit(+el.getAttribute('data-idx'))){
        e.preventDefault();e.stopPropagation();
      }
    });
  }
