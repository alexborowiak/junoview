/* 26-several-selected.js: what a right-click offers when several things are
   selected. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- The right-click menu for several selected things ----
     Headed by what is selected ("3 text boxes"), it leads with what those
     things share: grouping them, their words, colours and lines, and how
     they stand to one another. A control is there when something selected
     has the part it changes, and it changes that part of every object that
     has one, as one undo step. Every press goes through the ribbon's own
     functions, so the two never differ.

     A control row is a name in a column of one width, then controls that
     fill the rest of the row. A press on one leaves the menu open for the
     next; the plain rows, Merge and Order close it, as in any menu. */
  var SEV_NAMES={text:['text box','text boxes'],equation:['equation',
    'equations'],shape:['shape','shapes'],icon:['icon','icons'],
    line:['line','lines'],arrow:['arrow','arrows'],
    draw:['drawing','drawings'],image:['picture','pictures'],
    figure:['notebook figure','notebook figures'],
    cell:['notebook cell','notebook cells'],
    flip:['flip book','flip books'],table:['table','tables'],
    chart:['chart','charts'],code:['code box','code boxes'],
    video:['video','videos'],audio:['audio clip','audio clips'],
    web:['web page','web pages'],camera:['camera','cameras'],
    html:['HTML box','HTML boxes']};
  function sevKind(a){
    if(isIconShape(a)) return 'icon';
    if(isShp(a)) return 'shape';
    if(a.k==='text') return a.maths?'equation':'text';
    if(a.k==='arrow') return a.nohead?'line':'arrow';
    if(a.k==='video') return a.audio?'audio':'video';
    if(a.k==='cell') return partOf(a)==='figure'?'figure':'cell';
    return a.k;
  }
  /* "3 text boxes", "2 shapes, 1 picture", and past two kinds "5 objects" */
  function sevSay(list){
    var n={},ks=[];
    list.forEach(function(a){
      var k=sevKind(a);
      if(!n[k]){n[k]=0;ks.push(k);}
      n[k]++;});
    if(ks.length>2) return list.length+' objects';
    return ks.map(function(k){
      return n[k]+' '+(SEV_NAMES[k]||['object','objects'])[n[k]===1?0:1];
    }).join(', ');
  }
  /* a notebook cell with words in it, which A- and A+ make bigger as a
     whole (it has no points) */
  function cellWords(a){
    var ci=a&&a.k==='cell'&&a.ref?resolveRef(a.ref):null;
    return !!ci&&ci.kind!=='figure'&&ci.kind!=='diagnostic';
  }
  /* which objects each control is about */
  var SEV_FITS={
    size:function(a){return wordsTake(a,'size');},
    step:function(a){return wordsTake(a,'size')||cellWords(a);},
    face:function(a){return wordsTake(a,'b');},
    align:function(a){return wordsTake(a,'align');},
    text:function(a){return inkOf(a)==='words';},
    fill:function(a){return takesFill(a);},
    edge:function(a){return isShp(a)&&!isIconShape(a);},
    line:function(a){return inkOf(a)==='line'&&!SEV_FITS.edge(a);},
    weight:function(a){return a.k!=='table'&&fmtFits('#fmt-swwrap',a);},
    dash:function(a){return fmtFits('#fmt-stylewrap',a);}
  };
  function sevOf(fits){
    var an=pres.slides[cur].annots||[];
    return selIdxs().map(function(i){return an[i];})
      .filter(function(a){return a&&fits(a);});
  }
  function sevSet(fits,fn){
    fmtApply(function(a){if(fits(a)) fn(a);});
  }
  /* the open menu, kept in step with the slide: showFmt calls sevSync after
     every change. A selection that is no longer the one it was opened on (an
     undo took an object away) closes it. */
  var sevMenu=null;
  /* what is selected, the picked cells of a table included */
  function sevSig(){
    var t=tblBlock();
    return selIdxs().join()+(t?'|'+[t.p.r0,t.p.c0,t.p.r1,t.p.c1]:'');
  }
  function sevSync(){
    var m=sevMenu; if(!m) return;
    if(!m.isConnected){sevMenu=null;return;}
    if(sevSig()!==m._sel){sevMenu=null;m.remove();return;}
    m._sync.forEach(function(f){f();});
  }
  /* the rows, into the menu `m`. `r` holds the menu's own row makers; the
     search's copy of the menu (`dry`) has the plain rows alone, since every
     control here is on the ribbon under the same name. */
  function sevTop(m,r,dry){
    var list=sevOf(function(){return true;});
    var inl=isLogbook()&&list.some(function(a){return a.wrap==='inline';});
    menuHead(m,sevSay(list)).setAttribute('data-sel','');
    m._sel=sevSig();m._sync=[];
    /* (a picture in line with a logbook's words is placed by them) */
    if(!inl) r.group();
    var units=arrangeRectCount();
    if(!inl&&units>1){
      [['o:row','Arrange in a row',arrangeRow,
        'Side by side, evenly spaced'],
       ['o:grid','Arrange in a grid',arrangeGrid,
        'Rows and columns, evenly spaced']].forEach(function(p){
        r.row(p[1],'',p[2],p[3])
          .insertAdjacentHTML('afterbegin',arIc(p[0])+' ');});
    }
    if(dry) return;
    var k=sevKit(m),run=k.run,btn=k.btn,tog=k.tog,num=k.num,steps=k.steps,
      colours=k.colours;
    if(sevOf(SEV_FITS.step).length){
      var t=run('Text',true);
      if(sevOf(SEV_FITS.size).length)
        num(t,'Text size, in points',selPts,function(pt){
          sevSet(SEV_FITS.size,function(a){a.size=sizeClamp(ptSize(pt));});});
      steps(t,[['A\u2212','Smaller text',function(){
        sevSet(SEV_FITS.step,function(a){fmtStepSize(a,-1);});}],
       ['A+','Bigger text',function(){
        sevSet(SEV_FITS.step,function(a){fmtStepSize(a,1);});}]]);
      if(sevOf(SEV_FITS.face).length)
        [['b','B','Bold'],['i','I','Italic'],['u','U','Underline']]
        .forEach(function(p){
          var b=btn(t,p[1],p[2],function(){
            var v=on()?0:1;
            sevSet(SEV_FITS.face,function(a){a[p[0]]=v;});},'cm-'+p[0]);
          var on=tog(b,SEV_FITS.face,function(a){return !!a[p[0]];});
        });
      if(sevOf(SEV_FITS.align).length)
        [['left','Left','alignleft'],['center','Centre','aligncentre'],
         ['right','Right','alignright']].forEach(function(p){
          tog(btn(t,bic(p[2])+' '+p[1],'Align the words '
            +(p[0]==='center'?'in the centre':p[0]),
            function(){paraApply('a:'+p[0]);}),
            SEV_FITS.align,function(a){return (a.align||'left')===p[0];});
        });
    }
    colours('Text colour',SEV_FITS.text,function(c){return textMut(c,'words');},
      function(a){return a.k==='cell'?a.txcol:a.color;},'text');
    colours(sevOf(isShp).length?'Fill':'Box colour',SEV_FITS.fill,fillMut,
      dgFillOf,'fill','none');
    colours('Border',SEV_FITS.edge,borderMut,
      function(a){return isShapeText(a)?a.bdc:a.color;},'border','none');
    colours('Line colour',SEV_FITS.line,function(c){return textMut(c,'line');},
      function(a){return a.color;},'text');
    if(sevOf(SEV_FITS.weight).length){
      var w=run('Thickness');
      num(w,'Line thickness, in points',function(){
        var ps=sevOf(SEV_FITS.weight).map(function(a){
          return swShow(swPt(a));});
        return {lo:Math.min.apply(0,ps),hi:Math.max.apply(0,ps)};},
        function(pt){sevSet(SEV_FITS.weight,function(a){
          shpLineSet(a,'sw',ptToSw(Math.max(0.25,Math.min(72,pt))));});});
      steps(w,[['\u2212','Half a point thinner',-1],
        ['+','Half a point thicker',1]].map(function(p){
        return [p[0],p[1],function(){sevSet(SEV_FITS.weight,function(a){
          shpLineSet(a,'sw',ptToSw(swStep(swPt(a),p[2])));});}];}));
    }
    if(sevOf(SEV_FITS.dash).length){
      var d=run('Line style');
      LINE_STYLES.slice(0,3).forEach(function(st){
        tog(btn(d,st.label,st.label+' line',function(){
          sevSet(SEV_FITS.dash,function(a){shpLineSet(a,'style',st.id);});}),
          SEV_FITS.dash,function(a){return lineStyle(a)===st.id;});
      });
    }
    if(units>0){
      /* one group, all of it selected, is one thing to line up: with the
         page */
      var al=run(units>1?'Line up':'To the '+alignTo(),true);
      [['left','Left'],['hcenter','Centre'],['right','Right'],['top','Top'],
       ['vmiddle','Middle'],['bottom','Bottom']].forEach(function(p){
        if(inl&&!/^(left|hcenter|right)$/.test(p[0])) return;
        btn(al,arIc(p[0])+' '+p[1],units>1?'Line up the '+ALIGN_SAY[p[0]]
          :ALIGN_ONE[p[0]]+alignTo(),function(){alignDo(p[0]);});});
    }
    if(!inl&&units>2){
      var gp=run('Equal gaps',true);
      [['d:h','Left to right'],['d:v','Top to bottom']].forEach(function(p){
        btn(gp,arIc(p[0])+' '+p[1],'The same gap between each, '
          +p[1].toLowerCase(),function(){alignDo(p[0]);});});
    }
    if(selRectCount(true)>1){
      var sz=run('Same size',true);
      [['w','Width','Match widths to the widest'],
       ['h','Height','Match heights to the tallest'],
       ['both','Width and height','Match width and height to the biggest']]
      .forEach(function(p){
        btn(sz,p[1],p[2],function(){sameSize(p[0]);});});
    }
    if(shbPicked().length>1){
      var mg=run('Merge',true);
      Object.keys(SHB_WORDS).forEach(function(op){
        var b=btn(mg,SHB_WORDS[op],SHB_TIPS[op],function(){
          m.remove();mergeShapes(op);});
        b.insertBefore(shbIcon(op),b.firstChild);});
    }
    if(!inl) r.order(run('Order',true));
    k.done();
  }
  /* Several cells picked in one table: what the keys do to them, and what a
     cell has of its own. The table's own rows come after. */
  function sevCells(m,row,b){
    var a=b.a,cs=tblCells(a,b.p);
    function it(x){return x===a;}
    function same(at){
      var v=at(a,cs[0][0],cs[0][1]);
      return cs.every(function(q){return at(a,q[0],q[1])===v;})?v:'';
    }
    function put(key){return function(c){return function(t){
      cs.forEach(function(q){
        tableCellSet(t,key,q[0],q[1],c==='none'?'':c);});};};}
    menuHead(m,cs.length+' cells').setAttribute('data-sel','');
    m._sel=sevSig();m._sync=[];
    var k=sevKit(m);
    k.colours('Text colour',it,put('inks'),
      function(){return same(tableInkAt);},'text','as the table');
    k.colours('Fill',it,put('fills'),
      function(){return same(tableFillAt);},'cells','none');
    k.done();
    row('Cut','Ctrl+X',function(){clipBtn('cut');},
      'The words of these cells','cut');
    row('Copy','Ctrl+C',function(){clipBtn('copy');},
      'The words of these cells, for a table or a spreadsheet','copy');
    row('Clear the words','Del',tblBlockClear,'The cells stay','exit');
    row('Merge cells','',function(){$('#fmt-tbl-merge').click();},
      'One cell with the words of all of them','table');
    var bo=row('Bold','Ctrl+B',tblBlockBold);
    bo.insertAdjacentHTML('afterbegin','<b class="cm-ic">B</b> ');
    bo.classList.toggle('on',tblBoldAll(a,cs));
  }
  /* The makers of the menu's controls, one row of the menu and a named run
     of controls in it: a run on its own has the whole row, two share it. */
  function sevKit(m){
    var last=null,left=0;
    function run(name,whole){
      if(whole||left<1){
        last=document.createElement('div');last.className='cm-set';
        last.style.gridColumn='1/-1';m.appendChild(last);
        left=whole?0:2;
      }
      if(left) left--;
      var h=document.createElement('span');h.className='cm-run';
      h.setAttribute('role','group');h.setAttribute('aria-label',name);
      var l=document.createElement('span');l.className='cm-name';
      l.textContent=name;h.appendChild(l);
      last.appendChild(h);
      return h;
    }
    function btn(h,html,title,fn,cls){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn cm-b'+(cls?' '+cls:'');
      b.innerHTML=html;b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      h.appendChild(b);
      return b;
    }
    /* pressed when every object it is about has it; a press gives it to all
       of them, or, when they all have it, takes it off all of them */
    function tog(b,fits,has){
      function on(){return sevOf(fits).every(has);}
      m._sync.push(function(){b.setAttribute('aria-pressed',String(on()));});
      return on;
    }
    /* a number with its unit. `set` takes a typed one. */
    function num(h,label,show,set){
      var i=document.createElement('input');
      i.type='number';i.step='any';i.min='0';i.className='cm-num';
      i.title=label;i.setAttribute('aria-label',label);
      function put(){var v=parseFloat(i.value);if(v>0) set(v);}
      i.addEventListener('change',put);
      i.addEventListener('keydown',function(e){
        e.stopPropagation();
        if(e.key==='Enter'){e.preventDefault();i.blur();i.focus();i.select();}
      });
      var u=document.createElement('span');u.className='cm-unit';
      u.textContent='pt';
      h.appendChild(i);h.appendChild(u);
      m._sync.push(function(){
        if(document.activeElement!==i||!i.value) ptFieldShow(i,show());});
    }
    function steps(h,p){
      p.forEach(function(x){holdRepeat(btn(h,x[0],x[1],x[2],'cm-step'));});
    }
    /* six of the deck's colours, none of them where that can be (`none` says
       what it is then), and More, which is the ribbon's own colour menu */
    function colours(name,fits,mut,now,mode,none){
      if(!sevOf(fits).length) return;
      var h=run(name),box=document.createElement('span');
      box.className='cm-sw';h.appendChild(box);
      (none?['none']:[]).concat(quickRow()).forEach(function(ref){
        var b=document.createElement('button'),no=ref==='none';
        b.type='button';b.className='qk-sw'+(no?' trans':'');
        if(!no) b.style.background=tokVal(ref);
        b.title=name+': '+(no?none:colorLabel(ref));
        b.setAttribute('aria-label',b.title);
        b.addEventListener('mouseenter',function(){pvShow(mut(ref),fits);});
        b.addEventListener('mouseleave',function(){pvEnd(false);});
        b.addEventListener('click',function(e){
          e.stopPropagation();pvEnd(true);
          pushRecentColor(ref);sevSet(fits,mut(ref));});
        box.appendChild(b);
        m._sync.push(function(){
          b.classList.toggle('on',pvSnap==null&&sevOf(fits).every(
            function(a){return (now(a)||'')===ref;}));});
      });
      btn(h,'More \u25be','Every colour, the picker and the eye dropper',
        function(){sevDoor(m,h,fits,mode);},'cm-door');
    }
    return {run:run,btn:btn,tog:tog,num:num,steps:steps,colours:colours,
      done:function(){
        if(last) last.classList.add('cm-last');
        sevMenu=m;}};
  }
  /* The ribbon's colour menu, where the pressed More is. It works on the
     whole selection and reads the primary, so the primary becomes an object
     that has the part. */
  function sevDoor(m,h,fits,mode){
    var an=pres.slides[cur].annots||[],
      b=h.lastChild.getBoundingClientRect(),
      on=selIdxs().filter(function(i){return an[i]&&fits(an[i]);});
    m.remove();
    if(mode==='cells'){tblFillMenu(menuSpot(b.left,b.bottom));return;}
    if(on.length&&on.indexOf(selAnnot)<0){
      selAnnot=on[0];
      paintSel(stage.querySelector('.annot-layer'));showFmt();
    }
    cpDoorFromBar(menuSpot(b.left,b.bottom),mode);
  }
  /* a point of the window a menu can hang from once what opened it has
     gone */
  var menuSpotEl=null;
  function menuSpot(x,y){
    if(!menuSpotEl){
      menuSpotEl=document.createElement('span');
      menuSpotEl.className='cm-spot';
      deckEl.appendChild(menuSpotEl);
    }
    menuSpotEl.style.left=x+'px';menuSpotEl.style.top=y+'px';
    return menuSpotEl;
  }
