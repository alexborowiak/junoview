/* 30n-format-table.js: the Format panel's table: its look and its lines,
   its words and the room round them, the cells picked in it, and what each
   column holds. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- The Format panel: a table ---- */
  function fmnIs(a){return !!a&&a.k==='table';}
  function fmnOn(c){return fmnIs(c.a)&&!c.lb;}
  function fmnNow(){var a=fmpCtx().a;return fmnIs(a)?a:null;}
  function fmnSig(c){
    var a=c.a;
    return JSON.stringify([a.band,a.first,a.color,tableLines(a),!!a.ins,
      !!a.cols,fmpShut('table+cols')?0:[tablePaneCol,a.rows,a.thead,a.ctype,
        a.calc,a.rules,a.groups]]);}
  /* every table selected. A cell being typed in is written down first: the
     table is drawn again under it. */
  function fmnDo(fn,commit){
    fmnLeave();
    fmpObjs(fmnIs,fn,commit);
  }
  function fmnLeave(){
    var ae=document.activeElement;
    if(ae&&ae.isContentEditable&&ae.closest('.an-table')) ae.blur();
  }
  /* a field of a table, which has none where it is as it comes */
  function fmnPut(k,v){
    return function(a){
      if(!fmnIs(a)) return;
      if(v||v===0) a[k]=v; else delete a[k];};
  }
  function fmnSwitch(K,k,words,title){
    K.check(words,function(){var a=fmnNow();return !!a&&!!a[k];},
      function(on){fmnDo(fmnPut(k,on?1:''),true);},title);}
  function fmnBuild(host,c){
    var K=fmpKit(host,c),a=c.a;
    K.tiles(TBL_STYLES.map(function(x){
      return {id:x[0],name:x[1],title:x[2],draw:function(into){
        into.className+=' fmn-pic';into.appendChild(tblStyleCard(a,x[0]));}};
    }),function(){var x=fmnNow();return x&&x.tstyle||'';},
      function(v){fmnDo(fmnPut('tstyle',v),true);},'Table style','fmo-three');
    fmnSwitch(K,'thead','Header row','The first row is the headings');
    fmnSwitch(K,'band','Banded rows','Shade every other row');
    fmnSwitch(K,'first','First column','The first column bold and tinted');
    fmnLineRows(K,a);
    fmnWordRows(K);
    fmnRoomRows(K,a);
    K.more('table+cols','Columns',function(K){
      var b=K.add('div','tablepane fmn-cols');
      tableColCard(b,a);
    },function(){
      var x=fmnNow(),n=x?(tableRows(x)[0]||[]).length:0;
      return n?String(n):'';});
  }
  /* ---- Its lines ---- */
  var FMN_LINES=[['all','All',''],['h','Across','Between the rows'],
    ['v','Down','Between the columns'],['box','Around','Only round the table'],
    ['ends','Journal','The top, under the headings, and the bottom'],
    ['none','None','']];
  function fmnLinesSet(v){
    return function(a){
      if(v==='none'){a.grid=0;return;}
      a.grid=1;
      if(v==='all') delete a.lines; else a.lines=v;};
  }
  /* three rows by three, with a word in each cell */
  function fmnGrid(kind){
    var W=60,H=30,s=svgBox('ln-prev','-1 -1 62 32',62,32),r,c;
    function line(x1,y1,x2,y2,w){
      var l=SVG_('line');
      [['x1',x1],['y1',y1],['x2',x2],['y2',y2],['stroke','currentColor'],
        ['stroke-width',w*1.2]].forEach(function(p){
        l.setAttribute(p[0],String(p[1]));});
      s.appendChild(l);
    }
    for(r=0;r<3;r++) for(c=0;c<3;c++){
      var l=tableSides(kind,{r:r,c:c,r2:r,c2:c},{nr:3,nc:3,hd:0,ft:-1,rule:1}),
        x=c*W/3,y=r*H/3,w=SVG_('rect');
      if(l[0]) line(x,y,x+W/3,y,l[0]);
      if(l[1]) line(x+W/3,y,x+W/3,y+H/3,l[1]);
      if(l[2]) line(x,y+H/3,x+W/3,y+H/3,l[2]);
      if(l[3]) line(x,y,x,y+H/3,l[3]);
      [['x',x+4],['y',y+4],['width',r?8:11],['height',2],
        ['fill','currentColor'],['opacity',r?'.35':'.7']].forEach(function(p){
        w.setAttribute(p[0],String(p[1]));});
      s.appendChild(w);
    }
    return s;
  }
  function fmnLineRows(K,a){
    K.lab('Lines');
    K.tiles(FMN_LINES.map(function(x){
      return {id:x[0],name:x[1],title:x[2],draw:function(into){
        fmoPic(into,fmnGrid(x[0]));}};}),
      function(){return tableLines(fmnNow());},
      function(v){fmnDo(fmnLinesSet(v),true);},'Lines','fmo-three fmn-lines');
    if(a.grid===0) return;
    K.colour({label:'Colour',head:'Colour of the lines',
      from:tableLine(a)||tblGround(a).ink,auto:'As its words',
      none:'Clear',noneTitle:'As its words',
      get:function(){var x=fmnNow();return x&&x.line||'';},
      mut:function(v){return fmnPut('line',v);}});
    K.range({label:'Thickness',aria:'Thickness of the lines',min:0.25,
      max:Math.max(4,Math.round(8*tfxPagePt())),most:100,step:0.25,digits:2,
      unit:'pt',words:'points',show:swShow,
      get:function(){return swOf(fmnNow())*tfxPagePt();},
      put:function(v,commit){
        fmnDo(fmnPut('sw',Math.round(v/tfxPagePt()*1000)/1000),commit);}});
  }
  /* ---- Its words ---- */
  function fmnSize(a){return sizePt(a&&a.size||2.2);}
  function fmnWordRows(K){
    K.lab('Words');
    K.list({label:'Font',fill:fmwFontList,show:fmwFontList,set:function(v){
      pushRecentFont(v);fmnDo(fmnPut('font',v==='sans'?'':v),true);}});
    K.range({label:'Size',aria:'Size of the words',min:6,max:60,step:1,
      most:Math.round(sizePt(sizeMax())),unit:'pt',words:'points',digits:1,
      get:function(){return ptShow(fmnSize(fmnNow()));},
      put:function(v,commit){
        fmnDo(fmnPut('size',sizeClamp(ptSize(v))),commit);}});
    K.colour({label:'Colour',head:'Colour of the words',
      from:tblGround(fmnNow()).ink,auto:'As the theme',none:'As the theme',
      get:function(){var x=fmnNow();return x&&x.color||'';},
      mut:function(v){return fmnPut('color',v);}});
    K.seg([['','By column','Numbers to the right and words to the left'],
      ['left','Left'],['center','Centre'],['right','Right']],
      function(){var x=fmnNow();return x&&x.align||'';},
      function(v){fmnDo(fmnPut('align',v),true);},'Line up the words');
    K.seg([['','Top'],['m','Middle'],['b','Bottom']],
      function(){var x=fmnNow();return x&&TBL_VA[x.va]?x.va:'';},
      function(v){fmnDo(fmnPut('va',v),true);},'Where they sit in a cell');
  }
  /* ---- The room in its cells ----
     [left, top, right, bottom], percent of the page's height as a text
     box's is. A table that says nothing has deck.css's, in em. */
  function fmnIns(a){
    if(Array.isArray(a.ins)&&a.ins.length===4) return a.ins;
    var em=+a.size||2.2;
    return [em*0.45,em*0.28,em*0.45,em*0.28];
  }
  function fmnRoom(K,label,aria,i){
    K.range({label:label,aria:aria,min:0,max:24,most:200,step:0.5,digits:1,
      unit:'pt',words:'points',
      get:function(){var x=fmnNow();return x?sizePt(fmnIns(x)[i]):0;},
      put:function(v,commit){
        var p=Math.round(ptSize(v)*1000)/1000;
        fmnDo(function(a){
          a.ins=fmnIns(a).slice();a.ins[i]=a.ins[i+2]=p;},commit);}});
  }
  function fmnRoomRows(K,a){
    K.lab('Room in the cells');
    fmnRoom(K,'Sides','Room at the sides of each cell',0);
    fmnRoom(K,'Above','Room above and below the words in each cell',1);
    K.range({label:'Lines',aria:'Line spacing',min:0.8,max:2.5,most:5,
      step:0.05,unit:'\u00d7',digits:2,tip:'Line spacing in a cell',
      get:function(){var x=fmnNow();return x&&x.lh||1.25;},
      put:function(v,commit){
        fmnDo(fmnPut('lh',Math.round(v*100)/100),commit);}});
    K.colour({label:'Ground',head:'Behind the table',none:'None',
      get:function(){
        var x=fmnNow();return x&&x.bg!==0&&x.bgc||'';},
      mut:function(v){return function(x){
        if(!fmnIs(x)) return;
        delete x.bg;
        if(v) x.bgc=v; else delete x.bgc;};}});
    if(!a.ins&&!a.cols) return;
    var r=K.row();
    if(a.ins) K.btn(r,'Room as it comes',function(){
      fmnDo(fmnPut('ins',''),true);},{icon:'reset'});
    if(a.cols) K.btn(r,'Columns as wide as each other',function(){
      fmnDo(fmnPut('cols',''),true);});
  }
  /* ---- The Format panel: the cells picked in a table ----
     One clicked, or several with Shift (tblPick, 21). */
  function fmnPick(c){return fmnOn(c)?tblPick(c.a):null;}
  function fmnCellOn(c){return !!fmnPick(c);}
  /* several of them, or the one being typed in: a cell only clicked as its
     table was selected is no reason to be first */
  function fmnCellLit(){return !!tblBlock();}
  function fmnCellName(c){
    var p=fmnPick(c);return p&&!p.one?p.n+' cells':'Cell';}
  function fmnCellSig(c){
    var p=fmnPick(c);
    return p?[p.r0,p.c0,p.r1,p.c1,tableMergeAt(c.a,p.r0,p.c0)?1:0].join():'';}
  function fmnFirst(k){
    var a=fmnNow(),p=a&&tblPick(a),q=p&&tblCells(a,p)[0],
      l=q&&Array.isArray(a[k])&&a[k][q[0]];
    return Array.isArray(l)&&l[q[1]]||'';
  }
  /* what a colour does to those cells, for the picker to try */
  function fmnCellMut(k){
    return function(v){
      var at=fmnNow(),p=at&&tblPick(at);
      return function(a){
        if(a===at&&p) tblCells(a,p).forEach(function(q){
          tableCellSet(a,k,q[0],q[1],v);});};
    };
  }
  function fmnCellBuild(host,c){
    var K=fmpKit(host,c),p=fmnPick(c),r;
    K.colour({label:'Fill',head:'Fill of the cell',none:'No fill',
      auto:'As the table',get:function(){
        var v=fmnFirst('fills');
        return /^fp:/.test(v)?fpFlat(fpCell(fmnNow(),v)):v;},
      mut:fmnCellMut('fills')});
    K.colour({label:'Words',head:'Colour of its words',none:'As the table',
      auto:'As the table',from:tblGround(c.a).ink,
      get:function(){return fmnFirst('inks');},mut:fmnCellMut('inks')});
    r=K.row();
    K.btn(r,'Bold',function(){
      var a=fmnNow(),q=a&&tblPick(a); if(!q) return;
      var cells=tblCells(a,q),on=!tblBoldAll(a,cells);
      tblApply(function(t){if(t===a) tblBoldSet(t,cells,on);});
      fmpStale();fxSyncAll();
    },{on:function(){
      var a=fmnNow(),q=a&&tblPick(a);
      return !!q&&tblBoldAll(a,tblCells(a,q));}});
    var fb=K.btn(r,'Picture or pattern',function(){tblFillMenu(fb);});
    r=K.add('div','fmz-do fmz-two');
    [['#fmt-tbl-rowplus','Add row'],['#fmt-tbl-colplus','Add column'],
      ['#fmt-tbl-rowminus','Remove row'],['#fmt-tbl-colminus','Remove column']]
      .forEach(function(x){
        K.btn(r,x[1],function(){$(x[0]).click();fmpStale();});});
    r=K.row();
    if(!p.one) K.btn(r,'Merge cells',function(){
      $('#fmt-tbl-merge').click();fmpStale();});
    else {
      var sb=K.btn(r,'Split the cell',function(){tblSplitMenu(sb);});
    }
  }
