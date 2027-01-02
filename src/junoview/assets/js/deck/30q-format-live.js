/* 30q-format-live.js: the Format panel's boxes with something going on in
   them: a clip, a web page and a box of HTML. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a clip ----
     The Clip pane's controls are one set with a player in it, so they are
     not made twice. They stand in the panel while it shows the clip and the
     pane is shut, and fmpBuild sends them home first (mediaHome, 49). */
  function fmvOn(c){
    return !!c.a&&c.a.k==='video'&&!c.lb&&$('#mediapane').hidden;}
  function fmvSig(c){return c.a.vkey||'';}
  function fmvBuild(host){
    var b=document.createElement('div');
    b.className='mediapane';
    b.appendChild($('#mediapane-body'));
    host.appendChild(b);
    mediaPaneSync();
  }
  /* ---- The Format panel: a web page ---- */
  function fmvWeb(){var a=fmpCtx().a;return a&&a.k==='web'?a:null;}
  function fmvWebIs(a){return !!a&&a.k==='web';}
  function fmvWebOn(c){return fmvWebIs(c.a)&&!c.lb;}
  function fmvWebSig(c){return c.a.snap?'1':'';}
  function fmvWebBuild(host,c){
    var K=fmpKit(host,c),a=c.a,r=K.row();
    K.btn(r,'Change the address',function(){$('#fmt-weburl').click();},
      {icon:'link'});
    K.range({label:'Zoom',aria:'Zoom of the web page',min:25,max:300,step:5,
      unit:'%',words:'percent',tip:'How large the page is in its box',
      get:function(){return webZoomOf(fmvWeb());},
      put:function(v,commit){
        fmpObjs(fmvWebIs,function(x){
          v=Math.round(v);if(v===100) delete x.wz; else x.wz=v;},commit);}});
    K.lab('A picture of it');
    var no=K.add('div','fmp-note');
    no.textContent=a.snap?'Shown when there is no internet, in a PDF and in '
      +'a PowerPoint file'+(a.snapAt?'. Taken '+a.snapAt:'')
      :'Without one, a PDF and a PowerPoint file leave the page out';
    r=K.row();
    K.btn(r,a.snap?'Take a new one':'Take one',function(){
      webSnapTake(fmpCtx().i);},{icon:'image'});
    K.btn(r,'From a file',webSnapFile,{icon:'open'});
    if(a.snap) K.btn(r,'Remove',function(){
      fmpObjs(fmvWebIs,function(x){delete x.snap;delete x.snapAt;},true);},
      {icon:'trash'});
  }
  /* ---- The Format panel: a box of HTML ----
     Its two switches are the ones on the box's own tab, pressed there: what
     a browser lets a box of HTML do has one way in (hbChrome, 53d). */
  function fmvHtmlOn(c){return !!c.a&&c.a.k==='html'&&!c.lb;}
  function fmvHtmlSig(){return '';}
  function fmvHtmlTick(cls){
    return stage.querySelector('.an-item.an-html[data-idx="'+fmpCtx().i+'"] .'
      +cls+' input');}
  function fmvHtmlBuild(host,c){
    var K=fmpKit(host,c);
    K.btn(K.row(),'Edit HTML',function(){
      hbEditOpen(stage.querySelector('.annot-layer'),fmpCtx().i);},
      {icon:'pen'});
    [['an-html-js','Run scripts',
      'Let the scripts in this HTML run. Only do so for HTML you trust'],
     ['an-html-net','Load from the internet',
      'Let this HTML fetch pictures, fonts and data']].forEach(function(x){
      K.check(x[1],function(){var t=fmvHtmlTick(x[0]);return !!t&&t.checked;},
        function(){
          var t=fmvHtmlTick(x[0]);if(t) t.click();
          fmpStale();fxSyncAll();},x[2]);});
  }
