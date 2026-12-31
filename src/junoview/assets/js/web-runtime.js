/* The generated application is already on the page. This bridge is
   installed before app.js (build_web writes it into the page's <head>,
   where a separate file would cost a round trip before the body could
   parse) and accepts imports while Python starts.

   Python starts when it is wanted, not from <head>. Creating the worker
   there would download its ~7 MB of Pyodide alongside the page's own
   files, and the welcome screen could not be clicked for several seconds
   on a slow link. So it starts on the first thing that needs it (any call
   below, or the page saying a notebook is about to be opened with
   semPy.start: the Open dialog, a file dragged over the window), and
   otherwise once the page has loaded and gone quiet, so it is usually
   ready before the first file arrives. Calls made before it is ready
   queue. */
(function(){
  var jobs=new Map(),serial=0,worker=null,failure=null,started=false;
  var holds=0,idleDue=false;
  var resolveReady,rejectReady;
  var ready=new Promise(function(resolve,reject){resolveReady=resolve;rejectReady=reject;});
  ready.catch(function(){});
  function fail(error){
    failure=error instanceof Error?error:new Error(String(error));
    rejectReady(failure);
    jobs.forEach(function(job){job.reject(failure);});jobs.clear();
    if(worker) worker.terminate();
  }
  function start(){
    if(started) return;
    started=true;
    try{
      worker=new Worker('web-worker.js');
      worker.onmessage=function(event){
        var msg=event.data;
        if(msg.type==='ready'){
          resolveReady();document.dispatchEvent(new Event('sem:pyready'));return;
        }
        if(msg.type==='fatal'){fail(new Error(msg.error));return;}
        var job=jobs.get(msg.id);if(!job) return;jobs.delete(msg.id);
        if(msg.error) job.reject(new Error(msg.error));else job.resolve(msg.result);
      };
      worker.onerror=function(e){fail(new Error(e.message||'Python could not start in this browser. Reload to try again.'));};
      worker.onmessageerror=function(){fail(new Error('Python could not send the notebook back. Reload to try again.'));};
    }catch(e){fail(e);}
  }
  /* `held`: '' or what the notebook is from (an address, or 'drop'). Its
     figures' scripts wait for a yes. */
  function call(method,name,text,taken,held){
    start();
    if(failure) return Promise.reject(failure);
    return new Promise(function(resolve,reject){
      var id=++serial;jobs.set(id,{resolve:resolve,reject:reject});
      try{worker.postMessage({id:id,method:method,name:name,text:text,
        taken:taken||[],held:String(held||'')});}
      catch(e){jobs.delete(id);reject(e);}
    });
  }
  /* The page can ask the quiet-time start to wait while it downloads
     something the visitor is waiting for (the example, already rendered):
     on a slow link 7 MB of Pyodide would share the line with it. A
     call, or start(), still starts Python at once. */
  function hold(){
    holds++;
    var done=false,timer;
    function release(){
      if(done) return;
      done=true;holds--;clearTimeout(timer);
      if(!holds&&idleDue) start();
    }
    /* a download that never ends must not keep Python waiting forever */
    timer=setTimeout(release,15000);
    return release;
  }
  window.semPy={ready:ready,start:start,hold:hold,
    parse:function(name,text,taken,held){
      return call('parse',name,text,taken,held);},
    parseB64:function(name,text,taken,held){
      return call('parseB64',name,text,taken,held);},
    importPptx:function(name,text){return call('importPptx',name,text);},
    /* one step of a trace into a repository's files (app.js) */
    repoTrace:function(reqJson){return call('repoTrace','',reqJson);}
  };
  /* An address that names one of the site's presentations (#/learn/<id>,
     68-learn.js): the slide's picture fills the window from the first paint
     until the show is up, and the file is asked for now, beside the page's
     own scripts. web-loader.html has the rules that hide the page behind
     it. A project's page, the site's or a link's (#/open/, 60h), is drawn
     for the window, so there is no picture of it (`n` is 0): the page's own
     colour stands there. A link's own page adds ?l=, which keeps a service
     worker from answering with an earlier build's page (sw.js); it has done
     its work. */
  window.__jvCover=function(id,n){
    var root=document.documentElement,light=false,
      pic=id&&n!==0?'learn/'+id+'/'+(n||1)+'.webp':'';
    try{light=localStorage.getItem('plotline-theme')==='light';}catch(e){}
    root.classList.toggle('jv-learn',!!id);
    root.classList.toggle('jv-light',!!id&&!pic&&light);
    root.style.background=!id?''
      :pic?'#100e0b url("'+pic+'") center/contain no-repeat fixed'
      :light?'#fff':'#100e0b';
    /* asked for now, not when the stylesheets are in */
    if(pic){var im=new Image();im.fetchPriority='high';im.src=pic;}
  };
  if(/^\?l=/.test(location.search))
    history.replaceState(null,'',location.pathname+location.hash);
  var learn=/^#\/learn\/([a-z0-9-]{1,60})(?:\/([a-z0-9-]{1,60}))??(?:\/s(\d{1,3}))?$/
      .exec(location.hash),
    sets=' __JV_SETS__ '.split(' ');       /* the projects (web_learn.py) */
  if(/^#\/open\/https?[:%]/i.test(location.hash)) window.__jvCover('link',0);
  if(learn){
    var set=sets.indexOf(learn[1])>=0;
    window.__jvCover(set&&learn[2]||learn[1],
      set&&!learn[2]?0:+(learn[3]||1));
    window.__jvLearn={id:learn[1],
      file:fetch('learn/'+learn[1]+'/deck.json',{cache:'no-cache'})};
    window.__jvLearn.file.catch(function(){});
    hold();
  }
  /* once the page has loaded, at its first quiet moment: what nobody
     has asked for yet waits until the page itself is done */
  function settled(fn){
    function idle(){
      if(window.requestIdleCallback) window.requestIdleCallback(fn,{timeout:4000});
      else setTimeout(fn,200);
    }
    if(document.readyState==='complete') idle();
    else window.addEventListener('load',idle);
  }
  settled(function(){idleDue=true;if(!holds) start();});
  window.__jvBuild='__JV_VERSION__';
  window.__jvUpdateBar=function(says){
    if(document.getElementById('jv-newbuild')||!document.body) return;
    var bar=document.createElement('div');bar.id='jv-newbuild';
    bar.setAttribute('role','status');
    /* the page's own colours and type, where its stylesheet has them */
    bar.style.cssText='position:fixed;left:50%;top:10px;transform:translateX(-50%);'
      +'z-index:100000;display:flex;align-items:center;gap:10px;padding:8px 10px 8px 14px;'
      +'border-radius:10px;background:var(--chrome-2,#123);color:var(--chrome-ink,#e8f1f8);'
      +'border:1px solid var(--accent,#39a9c0);box-shadow:0 10px 30px var(--shadow,#0006);'
      +'font:13px var(--sans,system-ui,sans-serif);';
    var BTN='font:inherit;font-weight:600;padding:4px 11px;border-radius:7px;cursor:pointer;';
    var text=document.createElement('span');
    text.textContent=says||'A newer Junoview is available.';
    var reload=document.createElement('button');reload.textContent='Reload';
    reload.style.cssText=BTN+'background:var(--accent,#39a9c0);'
      +'color:var(--on-accent,#06222b);border:1px solid var(--accent,#39a9c0);';
    reload.addEventListener('click',function(){location.reload();});
    var later=document.createElement('button');later.textContent='Later';
    later.style.cssText=BTN+'background:var(--btn-bg,transparent);'
      +'color:inherit;border:1px solid var(--btn-border,#39a9c0);';
    /* Under whatever runs across the top of the window -- Home's links, a
       notebook's bar, the editor's tabs and ribbon -- never on it. Placed
       again as the window changes size and as a press changes the page. */
    function place(){
      var b=0;
      ['.welcome-links','#apptop','#deck .rbn-tabs','#deck #edit-tools']
        .forEach(function(q){
          var e=document.querySelector(q);
          if(!e||!e.getClientRects().length) return;
          var r=e.getBoundingClientRect();
          if(r.height&&r.top<160&&r.bottom<window.innerHeight/2&&r.bottom>b)
            b=r.bottom;
        });
      bar.style.top=Math.round(b+10)+'px';
    }
    function soon(){setTimeout(place,300);}
    later.addEventListener('click',function(){
      bar.remove();
      window.removeEventListener('resize',place);
      document.removeEventListener('click',soon,true);
    });
    bar.appendChild(text);bar.appendChild(reload);bar.appendChild(later);
    document.body.appendChild(bar);
    place();
    window.addEventListener('resize',place);
    document.addEventListener('click',soon,true);
  };
  /* A script of the page's own that did not arrive (a connection that
     dropped) leaves buttons that answer nothing. MathJax and the like come
     from elsewhere, and the page does without them. */
  window.addEventListener('error',function(e){
    var t=e.target;
    if(t&&t.tagName==='SCRIPT'&&String(t.src).indexOf(location.origin+'/')===0)
      window.__jvUpdateBar('Part of Junoview did not load.');
  },true);
  window.addEventListener('beforeinstallprompt',function(e){
    e.preventDefault();window.__jvInstall=e;
  });
  if('serviceWorker' in navigator){
    var hadWorker=!!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener('controllerchange',function(){
      /* a first visit's worker taking the page is no new build; the one
         after it is, in a tab left open since */
      if(!hadWorker){hadWorker=true;return;}
      /* unless the page came ahead of its worker and is that build already.
         A worker in charge has its own build's files and no other's, but
         this event comes while it is still clearing the last one's away */
      var worker=navigator.serviceWorker.controller;
      function tell(){
        if(!worker||worker.state!=='activated') return;
        caches.has('junoview-'+window.__jvBuild).then(function(mine){
          if(mine) return;
          window.__jvNewBuild=true;window.__jvUpdateBar();
        });
      }
      if(worker) worker.addEventListener('statechange',tell);
      tell();
    });
    /* The offline copy, in two halves. The service worker is registered
       once the page has loaded and installs only the app: the page and its
       files, all just downloaded. The heavy half (the Python runtime,
       MathJax, the example) is asked for once Python is up. By then the
       page's own downloads are done and the runtime, the biggest part, is
       already in the browser's cache. The pinned runtime files this visit
       used (Plotly, say) go along with it, so a deck that drew one
       presents offline. The worker answers when the copy is complete, and
       only then does the page say it works offline (sem:offline,
       window.__jvOffline). */
    settled(function(){
      navigator.serviceWorker.register('sw.js').catch(function(){});
    });
    ready.then(function(){return navigator.serviceWorker.ready;}).then(function(reg){
      if(!reg||!reg.active||typeof MessageChannel!=='function') return;
      var used=[];
      try{
        used=performance.getEntriesByType('resource').map(function(e){return e.name;});
      }catch(e){}
      var ch=new MessageChannel();
      ch.port1.onmessage=function(event){
        var msg=event.data||{};
        if(msg.type!=='warmed'||!msg.ok) return;
        window.__jvOffline=true;
        document.dispatchEvent(new Event('sem:offline'));
      };
      reg.active.postMessage({type:'warm',used:used},[ch.port2]);
    }).catch(function(){});
  }
})();
