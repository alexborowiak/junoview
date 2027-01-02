/* 30p-format-code.js: the Format panel's code: its colours, its language,
   its size and how much of it shows. Part of the deck editor's single IIFE
   (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a box of code ----
     Its ground and its border are the panel's Fill and Outline, as every
     box's are; absent, each is the colours' own. */
  function fmkIs(a){return !!a&&a.k==='code';}
  function fmkOn(c){return fmkIs(c.a)&&!c.lb;}
  function fmkNow(){var a=fmpCtx().a;return fmkIs(a)?a:null;}
  function fmkSig(c){
    var a=c.a;
    return [cbFoldOf(a.text)||cbShut(a)?1:0,cbExe(a)?1:0].join();}
  /* three lines of it in a set of colours */
  var FMK_LINES=[[['kw',9],['fn',12]],[['fg',8],['op',3],['st',13]],
    [['co',20]]];
  function fmkDraw(T){
    return function(into){
      into.className+=' fmk-pic';
      into.style.background=T.bg;into.style.borderColor=T.edge;
      FMK_LINES.forEach(function(l){
        var row=document.createElement('span');
        l.forEach(function(x){
          var w=document.createElement('i');
          w.style.width=x[1]+'px';w.style.background=T[x[0]]||T.fg;
          row.appendChild(w);});
        into.appendChild(row);
      });
    };
  }
  function fmkBuild(host,c){
    var K=fmpKit(host,c),a=c.a;
    K.tiles(CB_THEMES.map(function(t){
      return {id:t.id,name:t.name,draw:fmkDraw(t)};}),
      function(){var x=fmkNow();return x?cbTheme(x.cth).id:'';},
      function(v){
        cbKeep(CB_THEME_KEY,v);
        fmpObjs(fmkIs,function(x){cbThemeSet(x,v);},true);},
      'Colours of the code','fmo-three');
    K.list({label:'Language',fill:function(i){
      CB_LANGS.forEach(function(L){
        var o=document.createElement('option');
        o.value=L.id;o.textContent=L.name;i.appendChild(o);});
    },show:function(i){var x=fmkNow();i.value=cbLangOr(x&&x.lang).id;},
      set:cbLangSet});
    K.range({label:'Size',aria:'Size of the code',min:6,max:48,step:1,
      most:Math.round(sizePt(sizeMax())),unit:'pt',words:'points',digits:1,
      get:function(){var x=fmkNow();return x?ptShow(sizePt(cbSize(x))):0;},
      put:function(v,commit){
        fmpObjs(fmkIs,function(x){x.size=sizeClamp(ptSize(v));},commit);}});
    if(cbFoldOf(a.text)||cbShut(a)) K.check('Only its first line',
      function(){return cbShut(fmkNow());},function(on){
        fmpObjs(fmkIs,function(x){
          cbShutPut(x,on&&!!cbFoldOf(x.text));},true);},
      'The rest of the code waits behind a \u22ef');
    if(cbExe(a)) K.check('Hide its output',
      function(){var x=fmkNow();return !!x&&!!x.foldOut;},function(on){
        fmpObjs(fmkIs,function(x){
          if(on&&cbExe(x)) x.foldOut=1; else delete x.foldOut;},true);},
      'What the code prints waits behind a \u22ef');
    var b=K.btn(K.row(),'Give this look to other code',function(){
      cbThemeScope(b);},{icon:'scope'});
  }
