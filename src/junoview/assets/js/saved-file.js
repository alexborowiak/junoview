/* saved-file.js: the script a saved presentation file carries.

   A .junoview.html is a real page, so the OS opens it in a browser. Open
   in Junoview opens the Junoview the file was saved from (or the one on
   the web) in a new tab, waits for that tab to say it is Junoview and
   ready, and hands it the presentation this file holds. The tab opens it
   through the same importer as File > Open, after asking.

   It is carried inside every saved file, so it knows nothing about the
   deck model and asks nothing of the page but three ids: #jv-open (the
   button), #jv-open-msg (what is happening) and the two JSON blocks,
   #junoview-open (where to open it) and the deck: #junoview-data-2 where
   the file writes each picture once, #junoview-data where it does not.
   It runs from file://, so it is ES5 with no fetch and no storage: only
   window.open, the address of the tab it opened, and postMessage. The
   message line starts out saying what to do where this script cannot run
   (an email's or a cloud drive's preview of the file), and the script
   replaces it as it starts. The deck goes nowhere but the tab
   that was opened, and only to that tab's own origin when it has one.

   The app pages embed this file as inert text (#jv-savedfile-js) and the
   save writes it into the file; nothing in the app runs it. */
(function(){
  'use strict';
  function $(id){return document.getElementById(id);}
  var cfg={};
  try{cfg=JSON.parse(($('junoview-open')||{}).textContent||'{}')||{};}
  catch(e){cfg={};}
  var data=$('junoview-data-2')||$('junoview-data');
  var btn=$('jv-open'),msg=$('jv-open-msg');
  var next=$('jv-open-next'),shut=$('jv-open-close');
  if(!data||!btn||!msg) return;

  /* where to try, in order: the Junoview this was saved from, then the
     one on the web. A file saved from a page opened off disk has a
     file: address, which a new tab can still open. On a website the file
     is opened by other people, and an address on the computer it was saved
     on is nothing to them. */
  var targets=[],HERE=/^(file:|https?:\/\/(localhost|127\.0\.0\.1)[:\/])/i;
  var site=/^https?:/i.test(location.href)&&!HERE.test(location.href);
  function add(u){
    u=String(u||'').split('#')[0];
    if(site&&HERE.test(u)) return;
    if(/^(https?|file):/i.test(u)&&targets.indexOf(u)<0) targets.push(u);
  }
  add(cfg.app);add(cfg.web);

  /* the name this file has now -- it may have been renamed since it was
     saved, and the name it was saved under is the fallback */
  function ownName(){
    var n=String(location.pathname||'').split('/').pop()||'';
    try{n=decodeURIComponent(n);}catch(e){}
    return /\.html?$/i.test(n)?n:String(cfg.file||'');
  }
  var at=-1,win=null,sent=false,timer=null;
  function say(t,kind){
    msg.textContent=t;
    msg.className='jv-msg'+(kind?' jv-'+kind:'');
  }
  function show(el,on){if(el) el.hidden=!on;}
  function host(u){
    var m=/^https?:\/\/([^\/?#]+)/i.exec(u||'');
    return m?m[1]:'this computer';
  }
  /* the deck is posted to the origin that was opened and nowhere else;
     a file: page has no origin to name, so it can only be '*' */
  function originOf(u){
    var m=/^(https?:\/\/[^\/?#]+)/i.exec(u||'');
    return m?m[1]:'*';
  }
  function open(i,auto){
    var u=targets[i]; if(!u) return;
    at=i;sent=false;
    show(next,false);show(shut,false);
    try{win=window.open(u+'#junoview-handoff','_blank');}
    catch(e){win=null;}
    if(!win){
      /* a tab opened with no click is a pop-up to the browser: then the
         button is the way, and saying so beats a page that just sits */
      if(auto){
        at=-1;
        say('Press Open in Junoview. (Allow pop-ups for this file and it '
          +'opens by itself next time.)');
        return;
      }
      say('The browser stopped the new tab opening. Allow pop-ups for '
        +'this file, then press Open in Junoview again.','warn');
      return;
    }
    say('Opening Junoview at '+host(u)+'…');
    wait();
  }
  /* A Junoview says "here" as soon as its page runs (app.js) and "ready"
     once it can take the deck. A file saved on another computer names
     that computer's Junoview first -- a file: path or a localhost address
     -- which is nothing here. When the tab says nothing within a few
     seconds and there is a next place, the same tab is sent there: an
     opener may move the tab it opened, so no second pop-up is needed. */
  var heard=false;
  function wait(){
    heard=false;
    clearTimeout(timer);
    timer=setTimeout(function(){
      if(sent||heard) return;
      if(targets[at+1]&&moveOn()) return;
      silent();
    },targets[at+1]?8000:20000);
  }
  function silent(){
    say('Junoview did not answer at '+host(targets[at])+'.','warn');
    offerNext();
  }
  function moveOn(){
    var was=targets[at],u=targets[at+1];
    try{
      if(!win||win.closed) return false;
      win.location.href=u+'#junoview-handoff';
    }catch(e){return false;}
    at++;
    say('Nothing answered at '+host(was)+'. Opening Junoview at '+host(u)
      +' instead…');
    wait();
    return true;
  }
  function offerNext(){
    if(!next) return;
    var u=targets[at+1];
    if(!u){show(next,false);return;}
    next.textContent='Open this file in Junoview at '+host(u)+' instead';
    show(next,true);
  }
  btn.addEventListener('click',function(){open(at>=0?at:0);});
  if(next) next.addEventListener('click',function(){open(at+1);});
  if(shut) shut.addEventListener('click',function(){
    window.close();
    /* a tab the browser will not let a page close stays; say so */
    setTimeout(function(){
      say('This tab can be closed now (Ctrl+W, or \u2318W on a Mac).','ok');
      show(shut,false);
    },300);
  });

  /* An older Junoview is not handed a file in the newer form. A file that
     writes each picture once (form 2, the block #junoview-data-2) is
     refused by an older Junoview, which would answer "no" with a toast in
     its own tab, and this page would say the answer was no. A
     Junoview that reads the form says so when it says it is ready
     (`reads`). One that does not is sent nothing, and this page says why
     and what to do. */
  var form2=data.id==='junoview-data-2';
  window.addEventListener('message',function(e){
    if(!win||e.source!==win) return;
    var d=e.data||{};
    if(d.junoview==='here'&&!sent){
      /* a Junoview, still loading: wait for it, however long it takes */
      heard=true;clearTimeout(timer);show(next,false);
      timer=setTimeout(function(){if(!sent) silent();},60000);
    } else if(d.junoview==='ready'&&!sent&&form2&&!(d.reads>=2)){
      sent=true;clearTimeout(timer);
      say('The Junoview at '+host(targets[at])+' is an older Junoview, '
        +'which does not open this file. Reload the Junoview at '
        +host(targets[at])+', then press Open in Junoview again.','warn');
      offerNext();
    } else if(d.junoview==='ready'&&!sent){
      sent=true;clearTimeout(timer);show(next,false);
      win.postMessage({junoview:'deck',text:data.textContent,
        file:ownName(),path:String(location.href||'')},
        originOf(targets[at]));
      say('Junoview is open in the next tab. It asks there before it '
        +'opens “'+(cfg.name||'this presentation')+'”.');
    } else if(d.junoview==='opened'){
      say('Opened in Junoview. This tab has done its job.','ok');
      show(shut,true);
    } else if(d.junoview==='declined'){
      say('Not opened, because the answer in Junoview was no. Press Open in '
        +'Junoview to ask again.');
    }
  });

  /* Opening the file opens Junoview straight away. The button stays for
     when the browser blocks a tab nobody clicked for, and for asking
     again. */
  open(0,true);
})();
