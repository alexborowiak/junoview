/* 52-layout-builder.js: making a slide layout of your own.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */

  /* ---- Layouts of your own ----
     The built-in LAYOUTS catalogue is a fixed table in the source, and
     "Save this slide's layout" records an arrangement (the boxes of an
     existing slide, kept without their words). Neither lets you design a
     shape before the slide exists.

     The builder is a board, some slots and a name. What comes out is an
     entry in exactly the shape LAYOUTS uses, kept on the deck as
     `pres.layouts`, and from there it is a layout in every sense: it
     appears in the New slide strip and in Change layout, applyLayout
     stamps it, and the picker draws its thumbnail with the same layIcon the
     built-ins use. There is no second code path. */
  /* A slot carries its role, so a layout you design produces real Titles
     and Headings rather than boxes that merely look like them. 'Title' here
     is the slide's top-level heading, so it is h1: 'title' is reserved for
     the deck's own title slide. */
  /* [id, name, the slot, its icon]. A slot with x and y has a home of its
     own (a footer along the foot, the number in the corner); the rest
     stack under what is there. */
  var LB_SLOTS=[
    ['title','Title',{k:'text',w:88,h:12,text:'Title',size:5,b:1,
      style:'h1'},'text'],
    ['head','Heading',{k:'text',w:80,h:9,text:'Heading',size:3.8,b:1,
      style:'h2'},'text'],
    ['body','Body text',{k:'text',w:80,h:30,text:'Body text',size:3.9,
      style:'body'},'text'],
    ['caption','Caption',{k:'text',w:44,h:6,text:'Caption',size:2.4,
      style:'caption'},'caption'],
    ['cell','Figure panel',{k:'cell',w:44,h:50},'cellcard'],
    ['picture','Picture',{k:'cell',want:'picture',w:44,h:50},'image'],
    ['table','Table',{k:'cell',want:'table',w:60,h:34},'table'],
    ['chart','Chart',{k:'cell',want:'chart',w:48,h:44},'plots'],
    ['logo','Logo',{k:'cell',want:'logo',x:86,y:3,w:10,h:12},'star'],
    ['bg','Background',{k:'cell',want:'bg',x:0,y:0,w:100,h:100},'fill'],
    ['footer','Footer',{k:'text',role:'footer',x:6,y:92,w:60,h:5,
      text:'Footer',size:1.8,style:'small'},'footer'],
    ['num','Slide number',{k:'text',role:'num',x:82,y:92,w:12,h:5,
      text:'{n}',size:1.8,style:'small',align:'right'},'numbers']
  ];
  /* what a slot on the board is called */
  function lbKindLabel(it){
    var w=slotWantOf(it);
    if(w){var hit=null;
      LB_SLOTS.forEach(function(p){if(p[2].want===w) hit=p[1];});
      return hit||'Picture';}
    if(it.k==='cell') return 'Figure panel';
    if(it.role==='num') return 'Slide number';
    if(it.role==='footer') return 'Footer';
    return it.text||'Text';
  }
  /* ---- Snapping on the board ----
     An edge or a middle of the slot being moved comes to the page's edges,
     its 5% margins, its middle, and every other slot's edges and middles,
     within 1.2% of the page, and a line shows where it came to. Holding Alt
     moves freely. */
  var LB_SNAP=1.2,lbGuides=[];
  function lbSnapLines(skip){
    var xs=[0,5,50,95,100],ys=[0,5,50,95,100];
    lbItems.forEach(function(o,k){
      if(k===skip) return;
      var h=o.h||10;
      xs.push(o.x,o.x+o.w/2,o.x+o.w);ys.push(o.y,o.y+h/2,o.y+h);
    });
    return {xs:xs,ys:ys};
  }
  /* the nudge that brings the nearest of `edges` onto a line, or null */
  function lbSnapBy(edges,lines){
    var best=null;
    edges.forEach(function(e){lines.forEach(function(c){
      var d=c-e;
      if(Math.abs(d)<=LB_SNAP&&(!best||Math.abs(d)<Math.abs(best.d)))
        best={d:d,at:c};});});
    return best;
  }
  var lbItems=[],lbSel=-1,lbName='',lbEdit='',lbMast='';
  function myLayouts(){
    if(!Array.isArray(pres.layouts)) pres.layouts=[];
    return pres.layouts;
  }
  function mintLayoutId(){
    var n=1,ids={};
    myLayouts().forEach(function(l){if(l&&l.id) ids[l.id]=1;});
    while(ids['my'+n]||layoutById('my'+n)) n++;
    return 'my'+n;
  }
  /* A layout kept: a new one added, or one of yours changed and its changes
     taken to every slide laid out with it (layoutFlow). Returns the slides
     it reached, counted. */
  function lbSaveLayout(editId,label,items,mast){
    items=deep(items||[]);
    var list=myLayouts(),hit=null;
    if(editId) list.forEach(function(l){if(l.id===editId) hit=l;});
    /* every slot its own id, kept across edits -- and never one a slot
       taken off in this edit had, or its boxes would be the new slot's */
    var used={},k=1;
    items.forEach(function(it){if(it.id) used[it.id]=1;});
    ((hit&&hit.items)||[]).forEach(function(it){if(it&&it.id) used[it.id]=1;});
    items.forEach(function(it){
      if(it.id) return;
      while(used['s'+k]) k++;
      it.id='s'+k;used[it.id]=1;
    });
    var flowed=0;
    if(hit){
      var oldItems=deep(hit.items||[]),oldMast=hit.mast||'';
      /* a layout saved before slots had ids: by place */
      oldItems.forEach(function(it,j){if(!it.id) it.id='i'+j;});
      histSettle();
      hit.label=label;hit.items=items;
      if(mast) hit.mast=mast; else delete hit.mast;
      flowed=layoutFlow(hit,oldItems,oldMast);
    } else {
      var nl={id:mintLayoutId(),label:label,items:items};
      if(mast) nl.mast=mast;
      list.push(nl);
    }
    markDirty();
    if(flowed) refresh();
    /* the pickers cache what they built, so make them build again */
    lbInvalidate();
    renderLayoutPicker();
    renderControls();
    return flowed;
  }
  window.SemDeckLayoutSave=lbSaveLayout;   /* test hook */
  function lbClose(){
    var ov=$('#lay-make'); if(ov) overlayHide(ov);
  }
  /* the board: one absolutely-positioned proxy per slot, in page
     percent, dragged and resized the way the design screen's ghost is */
  function lbBoard(host){
    var pg=pageOf();
    var board=document.createElement('div');
    board.className='lb-board';
    board.style.aspectRatio=(pg.aw||16)+' / '+(pg.ah||9);
    lbItems.forEach(function(it,i){
      var el=document.createElement('div');
      var wt=slotWantOf(it);
      el.className='lb-slot lb-'+(it.k==='cell'?'cell':'text')
        +(wt?' lb-want-'+wt:'')+(it.role?' lb-role-'+it.role:'')
        +(i===lbSel?' on':'');
      el.style.left=it.x+'%';el.style.top=it.y+'%';
      el.style.width=it.w+'%';el.style.height=(it.h||10)+'%';
      var lab=document.createElement('span');
      lab.className='lb-lab';
      lab.textContent=lbKindLabel(it);
      el.appendChild(lab);
      var grip=document.createElement('span');
      grip.className='lb-grip';grip.title='Drag to resize';
      el.appendChild(grip);
      function at(ev){
        /* The live board. Every move redraws the board (lbRender), so the
           one this slot was drawn on is gone by the second move, measured
           0x0, and a dragged slot would leap to the far edge. */
        var live=$('#lay-make .lb-board')||board;
        var r=live.getBoundingClientRect();
        return {x:(ev.clientX-r.left)/r.width*100,
                y:(ev.clientY-r.top)/r.height*100,r:r};
      }
      function drag(ev,mode){
        ev.preventDefault();ev.stopPropagation();
        lbSel=i;
        var st=at(ev),ox=it.x,oy=it.y,ow=it.w,oh=it.h||10;
        function mv(e2){
          var p=at(e2);
          var L=e2.altKey?null:lbSnapLines(i),gx=null,gy=null,sx,sy;
          if(mode==='move'){
            it.x=Math.max(0,Math.min(100-ow,
              Math.round((ox+p.x-st.x)*10)/10));
            it.y=Math.max(0,Math.min(100-oh,
              Math.round((oy+p.y-st.y)*10)/10));
            if(L){
              sx=lbSnapBy([it.x,it.x+ow/2,it.x+ow],L.xs);
              sy=lbSnapBy([it.y,it.y+oh/2,it.y+oh],L.ys);
              if(sx){it.x=Math.round(Math.max(0,Math.min(100-ow,it.x+sx.d))*10)/10;gx=sx.at;}
              if(sy){it.y=Math.round(Math.max(0,Math.min(100-oh,it.y+sy.d))*10)/10;gy=sy.at;}
            }
          } else {
            it.w=Math.max(5,Math.min(100-it.x,
              Math.round((ow+p.x-st.x)*10)/10));
            it.h=Math.max(4,Math.min(100-it.y,
              Math.round((oh+p.y-st.y)*10)/10));
            if(L){
              sx=lbSnapBy([it.x+it.w],L.xs);sy=lbSnapBy([it.y+it.h],L.ys);
              if(sx&&it.w+sx.d>=5){it.w=Math.round((it.w+sx.d)*10)/10;gx=sx.at;}
              if(sy&&it.h+sy.d>=4){it.h=Math.round((it.h+sy.d)*10)/10;gy=sy.at;}
            }
          }
          lbGuides=[];
          if(gx!=null) lbGuides.push({x:gx});
          if(gy!=null) lbGuides.push({y:gy});
          lbRender();
        }
        function up(){
          document.removeEventListener('pointermove',mv);
          document.removeEventListener('pointerup',up);
          if(lbGuides.length){lbGuides=[];lbRender();}
        }
        document.addEventListener('pointermove',mv);
        document.addEventListener('pointerup',up);
      }
      el.addEventListener('pointerdown',function(e){drag(e,'move');});
      grip.addEventListener('pointerdown',function(e){drag(e,'size');});
      board.appendChild(el);
    });
    /* where a snap came to */
    lbGuides.forEach(function(g){
      var ln=document.createElement('div');
      ln.className='lb-guide '+(g.x!=null?'lb-gx':'lb-gy');
      if(g.x!=null) ln.style.left=g.x+'%'; else ln.style.top=g.y+'%';
      board.appendChild(ln);
    });
    host.appendChild(board);
  }
  function lbRender(){
    var ov=$('#lay-make'); if(!ov) return;
    var body=ov.querySelector('#lay-make-body'); if(!body) return;
    var keep=body.scrollTop;
    body.innerHTML='';

    var add=document.createElement('div');add.className='lb-bar';
    var al=document.createElement('span');
    al.className='cell-lab';al.textContent='Add a box';
    add.appendChild(al);
    LB_SLOTS.forEach(function(pr){
      var b=document.createElement('button');
      b.className='dbtn dg-b';
      /* the icons are literal bic() calls for the icon contract test */
      var ic={text:bic('text'),caption:bic('caption'),cellcard:bic('cellcard'),
        image:bic('image'),table:bic('table'),plots:bic('plots'),
        star:bic('star'),fill:bic('fill'),footer:bic('footer'),
        numbers:bic('numbers')}[pr[3]]||bic('text');
      b.innerHTML=ic+' '+esc(pr[1]);
      b.title='Add a box for '+pr[1].toLowerCase();
      b.addEventListener('click',function(){
        var base=pr[2],y=6;
        lbItems.forEach(function(it){
          if(it.role||it.want==='bg'||it.want==='logo') return;
          y=Math.max(y,(it.y||0)+(it.h||10)+3);});
        var it={k:base.k,x:base.x!=null?base.x:6,
          y:base.y!=null?base.y:Math.min(88,y),w:base.w,h:base.h};
        if(base.want) it.want=base.want;
        /* stacked under the rest, it stays on the page: as tall as the
           room left (a tenth of the page at least), and up off the foot
           when there is no room at all */
        var floor=lbItems.some(function(o){return !!o.role;})?90:97;
        if(base.y==null&&it.y+it.h>floor){
          it.h=Math.max(10,floor-it.y);
          if(it.y+it.h>floor) it.y=Math.max(3,floor-it.h);
        }
        if(base.k!=='cell'){
          it.text=base.text;it.size=base.size;
          if(base.b) it.b=1;
          if(base.align) it.align=base.align;
          if(base.role) it.role=base.role;
          /* and what it is, or the palette names roles the layout it builds
             does not carry */
          if(base.style) it.style=base.style;
        }
        /* a background goes behind everything */
        if(base.want==='bg'){lbItems.unshift(it);lbSel=0;}
        else{lbItems.push(it);lbSel=lbItems.length-1;}
        lbRender();
      });
      add.appendChild(b);
    });
    var del=document.createElement('button');
    del.className='dbtn dg-b dbtn-warn';
    del.innerHTML=bic('exit')+' Remove box';
    del.disabled=lbSel<0;
    del.title='Take the highlighted box off the layout';
    del.addEventListener('click',function(){
      if(lbSel<0) return;
      lbItems.splice(lbSel,1);lbSel=-1;lbRender();
    });
    add.appendChild(del);
    body.appendChild(add);

    lbBoard(body);

    /* the numbers, for the same reason the design screen has them:
       dragging is rough and typing is how two layouts agree */
    if(lbSel>=0&&lbItems[lbSel]){
      var it2=lbItems[lbSel];
      var nums=document.createElement('div');nums.className='dg-nums';
      [['x','X'],['y','Y'],['w','Width'],['h','Height']]
        .forEach(function(pr){
        var cell=document.createElement('label');cell.className='dg-num';
        var lb=document.createElement('span');lb.textContent=pr[1];
        cell.appendChild(lb);
        var inp=document.createElement('input');
        inp.type='number';inp.step='0.5';inp.min='0';inp.max='100';
        inp.value=(it2[pr[0]]!=null?it2[pr[0]]:10);
        inp.addEventListener('keydown',function(e){
          e.stopPropagation();
          if(e.key==='Enter') inp.blur();
        });
        inp.addEventListener('change',function(){
          var v=parseFloat(inp.value);
          if(isFinite(v)) it2[pr[0]]=Math.round(v*10)/10;
          lbRender();
        });
        cell.appendChild(inp);
        var pc=document.createElement('span');
        pc.className='dg-numpc';pc.textContent='%';
        cell.appendChild(pc);
        nums.appendChild(cell);
      });
      body.appendChild(nums);
    }

    var foot=document.createElement('div');foot.className='lb-foot';
    var nm=document.createElement('input');
    nm.className='lb-name';nm.type='text';nm.value=lbName;
    nm.placeholder='Call this layout';
    nm.title='The name it shows under its tile';
    nm.addEventListener('keydown',function(e){e.stopPropagation();});
    nm.addEventListener('input',function(){lbName=nm.value;});
    foot.appendChild(nm);
    /* a layout belongs to a master: the slides made from it wear it, and
       changing it here changes theirs */
    var ms=(pres&&pres.masters)||{},mk=Object.keys(ms);
    if(mk.length){
      var ml=document.createElement('label');ml.className='lb-mast';
      ml.appendChild(document.createTextNode('Master '));
      var sel=document.createElement('select');sel.className='pz-sel';
      sel.id='lb-mast';
      sel.title='The slide master that slides made from this layout use';
      [['','None']].concat(mk.map(function(id){
        return [id,ms[id].name||'Master '+id];})).forEach(function(x){
        var o=document.createElement('option');o.value=x[0];
        o.textContent=x[1];o.selected=x[0]===lbMast;sel.appendChild(o);
      });
      sel.addEventListener('change',function(){lbMast=sel.value;});
      ml.appendChild(sel);foot.appendChild(ml);
    }
    var save=document.createElement('button');
    save.className='dbtn primary';
    save.innerHTML=bic('copy')+' '+(lbEdit?'Save changes':'Save this layout');
    save.disabled=!lbItems.length;
    save.title=lbItems.length
      ?'Keep it. It joins the New slide gallery and Change layout.'
      :'Add at least one box first';
    save.addEventListener('click',function(){
      if(!lbItems.length) return;
      var label=(lbName||'').trim()||'My layout';
      var flowed=lbSaveLayout(lbEdit,label,lbItems,lbMast);
      lbClose();
      toast(flowed?'\u201c'+label+'\u201d saved \u2014 '+flowed+' slide'
        +(flowed===1?' laid out this way follows':'s laid out this way follow')
        +' it. Ctrl+Z puts '+(flowed===1?'it':'them')+' back'
        :'\u201c'+label+'\u201d saved to New slide',flowed?8000:undefined);
    });
    foot.appendChild(save);
    body.appendChild(foot);

    if(myLayouts().length){
      var mine=document.createElement('div');mine.className='lb-mine';
      var h=document.createElement('div');
      h.className='hd-lab';h.textContent='layouts you have made';
      mine.appendChild(h);
      myLayouts().forEach(function(l){
        var row=document.createElement('div');row.className='lb-row';
        var t=document.createElement('span');
        t.className='lb-rowt';
        t.textContent=l.label+', '+(l.items||[]).length+' slot'
          +((l.items||[]).length===1?'':'s');
        row.appendChild(t);
        var ed=document.createElement('button');
        ed.className='dbtn dg-b';ed.textContent='Edit';
        ed.title='Open this layout on the board';
        ed.addEventListener('click',function(){
          lbEdit=l.id;lbName=l.label;lbItems=deep(l.items||[]);
          lbMast=l.mast||'';
          lbSel=-1;lbRender();
        });
        row.appendChild(ed);
        var rm=document.createElement('button');
        rm.className='dbtn dg-b dbtn-warn';rm.textContent='Delete';
        rm.title='Slides already laid out this way keep their boxes';
        rm.addEventListener('click',function(){
          var at=myLayouts().indexOf(l);
          if(at>=0) myLayouts().splice(at,1);
          if(lbEdit===l.id){lbEdit='';lbName='';lbItems=[];lbSel=-1;
            lbMast='';}
          /* If New slide was set to it, it is set to the default again. The
             strip re-lights from the key, so a key naming a deleted layout
             would light nothing and New slide would make a blank slide. */
          if(lsGet(newLayKey())===l.id) lsSet(newLayKey(),newLayDefault());
          markDirty();lbInvalidate();renderLayoutPicker();
          renderControls();lbRender();
        });
        row.appendChild(rm);
        mine.appendChild(row);
      });
      body.appendChild(mine);
    }
    body.scrollTop=keep;
  }
  /* the three pickers cache the family they drew; a new layout has to
     make them draw again */
  function lbInvalidate(){
    ['#layout-row','#layout-menu-grid','#layout-strip'].forEach(
      function(sel){
        var row=$(sel); if(row) delete row.dataset.built;
      });
  }
  function lbOpen(){
    var ov=$('#lay-make'),btn=$('#hm-lay-new');
    if(!ov) return;
    if(!lbEdit&&!lbItems.length){
      /* a layout that starts empty is a blank page you have to furnish;
         starting from a title is the shape almost every slide has */
      lbItems=[{k:'text',x:6,y:6,w:88,h:12,text:'Title',size:5,b:1,
        style:'h1'}];   /* typed, like LB_SLOTS' own Title */
      lbName='';lbSel=0;lbMast='';
    }
    lbRender();
    overlayShow(btn,ov);
  }
  /* an empty slot for a table or a chart makes one in its place, keeping
     its slot and anything it was given (an entrance, an exit) */
  /* `kind` is what the panel's menu asked for (words, a table, a chart);
     without it, the slot's own kind */
  function slotMake(i,kind){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!a||a.k!=='cell'||a.ref) return;
    var n,want=kind||a.want;
    if(want==='text'){
      n=textBorn({x:a.x,y:a.y});
      n.w=a.w;
      ['slot','anim','out','focus','paths','lid','oid','zk'].forEach(function(k){
        if(a[k]!=null) n[k]=a[k];});
      s.annots[i]=n;
      markDirty();
      var tl=stage.querySelector('.annot-layer');
      if(tl){renderAnnots(tl,s);selectAnnot(tl,i);focusText(tl,i);}
      return;
    }
    if(want==='table'){
      n={k:'table',x:a.x,y:a.y,w:a.w,h:a.h,size:bornSize('small',2.2),
        thead:1,grid:1,sw:1,
        rows:[['','',''],['','',''],['','','']]};
    } else if(want==='chart'){
      var d=deep(CHART_SAMPLE);
      n={k:'chart',ct:'bar',x:a.x,y:a.y,w:a.w,h:a.h,cats:d.cats,
        series:d.series};
    } else return;
    ['slot','anim','out','focus','paths','lid','oid','zk'].forEach(function(k){
      if(a[k]!=null) n[k]=a[k];});
    s.annots[i]=n;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,i);}
    toast((n.k==='table'?'A table':'A chart')+' in the panel. '
      +(n.k==='table'?'Type in its cells':'Its numbers are in the Chart pane')
      +'; Ctrl+Z empties the panel again');
  }
  function layoutBuilderBoot(){
    var b=$('#hm-lay-new');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();lbOpen();});
    var c=$('#lay-make-close');
    if(c) c.addEventListener('click',lbClose);
    var n=$('#lay-make-new');
    if(n) n.addEventListener('click',function(){
      lbEdit='';lbName='';lbSel=0;
      lbItems=[{k:'text',x:6,y:6,w:88,h:12,text:'Title',size:5,b:1,
        style:'h1'}];   /* typed, like LB_SLOTS' own Title */
      lbRender();
    });
  }
