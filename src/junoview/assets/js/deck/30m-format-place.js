/* 30m-format-place.js: the Format panel's size and place: how large an
   object is, where it stands, how it is turned, what is in front of it and
   whether it is locked. Part of the deck editor's single IIFE (see
   00-page.js); it does not parse on its own. */
  /* ---- The Format panel: size and place ----
     The numbers are the ribbon's (35), read and written by the same
     functions: millimetres of the page, drawn as they are typed and one
     undo step on leaving the box. */
  function fmzOn(c){return !!c.a&&!c.lb&&!c.el&&!lbFlowIs(c.a);}
  /* in line with a logbook's words, the words place it */
  function fmzInLine(a){return a.wrap==='inline'&&isLogbook();}
  function fmzSig(c){
    var a=c.a;
    return [a.k==='arrow'?1:0,autoTall(a)&&a.k!=='text'?1:0,
      fmzInLine(a)?1:0,canFlip(a)?1:0,selIdxs().length>2?1:0].join();}
  /* a number in a box of its own; get() is null where it cannot be set */
  function fmzNum(K,to,label,say,get,put){
    var l=K.add('label','fmz-num',to),n=K.add('span','fx-lab',l),
      i=K.add('input','fx-num',l);
    n.textContent=label;l.title=say;
    i.type='number';i.step='any';i.setAttribute('aria-label',say);
    K.add('span','fx-unit',l).textContent='mm';
    geoKeys(i);
    i.addEventListener('input',function(){
      var v=parseFloat(i.value);
      if(isFinite(v)){put(v);fmpStale();}});
    fxOnSync(l,function(){
      var v=get();
      i.disabled=v==null;
      if(document.activeElement!==i)
        i.value=v==null?'':String(Math.round(v*10)/10);
    });
  }
  function fmzSide(k){
    return function(){
      var a=sizeSubject(),across=k==='w'||k==='x';
      if(!a||lockedAll(a)||(pinned(a)&&(k==='x'||k==='y'))) return null;
      var r=sizeRect(a);
      return pctMm(k==='w'?r.r-r.l:k==='h'?r.b-r.t:k==='x'?r.l:r.t,across);
    };
  }
  function fmzAngle(){
    var a=sizeSubject(),l=a?null:lineSubject();
    if(l) l=lineDrawn(stage.querySelector('.annot-layer'),
      pres.slides[cur],l);
    var v=l?lineAngle(l):a?+a.rot||0:0;
    v=((v%360)+360)%360;
    return v>180?v-360:v;
  }
  function fmzBuild(host,c){
    var K=fmpKit(host,c),a=c.a,line=a.k==='arrow',inl=fmzInLine(a),r;
    /* (a title slide's own two lines are as big as their words, and there
       is nothing of theirs to lock, line up or put in front) */
    if(typeof c.i!=='number'){fmzTurn(K,false);return;}
    if(line) fmzNum(K,K.row('fmz-two'),'Length','Length in millimetres',
      function(){
        var l=lineSubject(),s=pres.slides[cur];
        return !l||pinned(l)||bothHeld(s,l)?null
          :lineLength(lineDrawn(stage.querySelector('.annot-layer'),s,l));},
      lenWrite);
    else {
      r=K.row('fmz-two');
      fmzNum(K,r,'Width','Width in millimetres',fmzSide('w'),
        function(v){sizePaneWrite('w',v);});
      if(!autoTall(a)||a.k==='text')
        fmzNum(K,r,'Height','Height in millimetres',fmzSide('h'),
          function(v){sizePaneWrite('h',v);});
      if(!inl){
        r=K.row('fmz-two');
        fmzNum(K,r,'Across','From the left edge, in millimetres',
          fmzSide('x'),function(v){sizePaneWrite('x',v);});
        fmzNum(K,r,'Down','From the top edge, in millimetres',
          fmzSide('y'),function(v){sizePaneWrite('y',v);});
      }
    }
    fmzTurn(K,line);
    if(!line&&!(a.k==='text'&&!a.fh)) K.check('Keep its proportions',
      function(){return arHeld(fmpCtx().a);},function(on){
        toggleAspectLock(on);fmpStale();},
      'A change of width changes the height with it');
    K.check('Lock it in place',function(){
      var x=fmpCtx().a;return !!x&&pinned(x);},function(on){
      setLockSel(on?'pos':'');fmpStale();},
      'It cannot be moved until this is off');
    if(canFlip(a)){
      r=K.row();
      K.btn(r,'Flip sideways',function(){flipSel('h');});
      K.btn(r,'Flip upside down',function(){flipSel('v');});
    }
    if(inl) return;
    var n=selIdxs().length;
    K.lab(n>1?'Line them up':'Line up on the '+alignTo());
    fmzDo(K,[['left','Left','Left edge'],['hcenter','Centre','Centre'],
      ['right','Right','Right edge'],['top','Top','Top edge'],
      ['vmiddle','Middle','Middle'],['bottom','Bottom','Bottom edge']]
      .concat(n>2?[['d:h','Even across','The same gap between them, across'],
        ['d:v','Even down','The same gap between them, down']]:[]),alignDo);
    K.lab('In front and behind');
    fmzDo(K,[['front','To the front'],['fwd','Forward'],
      ['back','To the back'],['bwd','Backward']],function(v){
      zReorder(v==='front'||v==='fwd',v==='fwd'||v==='bwd');},'fmz-two');
  }
  function fmzTurn(K,line){
    K.range({label:line?'Angle':'Turned',aria:'Angle',min:-180,max:180,step:1,
      digits:1,unit:'\u00b0',words:'degrees',get:fmzAngle,
      put:function(v,commit){rotWrite(v);if(commit) geoCommit();fmpStale();}});
  }
  /* buttons that each do one thing, in rows of equal widths */
  function fmzDo(K,list,run,cls){
    var g=K.add('div','fmz-do'+(cls?' '+cls:''));
    list.forEach(function(x){
      K.btn(g,x[1],function(){run(x[0]);fmpStale();},{title:x[2]||''});});
  }
