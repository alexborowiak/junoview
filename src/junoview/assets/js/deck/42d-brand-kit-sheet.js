/* 42d-brand-kit-sheet.js: the screen a brand kit is made and changed on.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. Where kits are kept: 42c-brand-kits.js. */
  /* ---- The screen ----------------------------------------------------------
     The kits down the left, the one picked on the right: its name and where
     it is kept, its colours, fonts, text styles, logos and pictures, with a
     page drawn in it beside them. Every change is to a copy until Save, which
     makes it the kit's next version and asks about the open presentations
     using it. */
  var kitNow=null;
  var KIT_STYLE_ROWS=[['title','Title'],['subtitle','Subtitle'],['h1','Heading 1'],
    ['h2','Heading 2'],['h3','Heading 3'],['body','Body'],['small','Small'],
    ['caption','Caption']];
  function kitEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  function kitBtn(icon,label,title,fn,cls){
    var b=kitEl('button','dbtn'+(cls?' '+cls:''));
    b.type='button';
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(label));
    if(title) b.title=title;
    b.addEventListener('click',function(e){e.stopPropagation();fn(e);});
    return b;
  }
  function kitClose(){
    var st=kitNow;
    kitNow=null;
    if(st&&st.ov) st.ov.remove();
    window.removeEventListener('keydown',kitKeys,true);
    kitBtnSync();
  }
  /* leaving with changes not saved asks */
  function kitLeave(go){
    if(!kitNow||!kitChanged()){go();return;}
    askYes({title:'Save the changes to “'+kitNow.work.name+'”?',
      ok:'Save',alt:'Do not save',cancel:'Go on changing it'},function(y){
      if(y===true) kitSave(go); else if(y==='alt') go();
    });
  }
  function kitKeys(e){
    if(!kitNow) return;
    var dlg=$('#ask-dlg');
    if(dlg&&!dlg.hidden) return;
    var cp=$('#color-pop');
    if(cp&&!cp.hidden) return;
    if(e.key==='Escape'){
      e.preventDefault();e.stopImmediatePropagation();
      kitLeave(kitClose);return;
    }
    /* nothing typed here reaches the slide behind; a field has its own keys */
    var t=e.target;
    if(t&&/^(INPUT|SELECT|TEXTAREA|BUTTON)$/.test(t.tagName)){
      if(e.key!=='Tab'&&e.key!=='Enter') e.stopPropagation();
      return;
    }
    if(e.key!=='Tab') e.stopImmediatePropagation();
  }
  function kitOpen(o){
    o=o||{};
    if(isLogbook()||presKind(pres)==='notes'){
      toast('A brand kit is given to presentations, posters and boards',5000);
      return;
    }
    kitClose();
    flushTextEdits();
    var ov=kitEl('div','deck-history deck-kit');
    ov.id='deck-kit';
    ov.setAttribute('role','dialog');ov.setAttribute('aria-label','Brand kits');
    ov.innerHTML='<div class="dh-head"><span class="dh-t">Brand kits</span>'
      +'<span class="deck-spring"></span>'
      +'<button class="dbtn" id="kit-close">'+bic('exit')+' Close</button></div>'
      +'<div class="kit-main"><div class="kit-rail" id="kit-rail"></div>'
      +'<div class="kit-body" id="kit-body"></div></div>'
      +'<div class="mg-foot kit-foot" id="kit-foot"></div>';
    document.body.appendChild(ov);
    kitNow={ov:ov,id:'',work:null,was:'',fresh:false};
    ov.querySelector('#kit-close').addEventListener('click',function(){
      kitLeave(kitClose);});
    window.addEventListener('keydown',kitKeys,true);
    var st=kitNow;
    kitLoad(function(){
      if(kitNow!==st) return;
      var l=kitList(),id=o.id||(pres.kit&&pres.kit.id)||(l[0]&&l[0].kit.id)||'';
      kitPick(id);
    });
    setTimeout(function(){var c=$('#kit-close');if(c) c.focus();},0);
  }
  /* every kit, read once until one is kept, taken or given (a project's are
     read out of its record, which a key typed here need not wait for) */
  function kitList(){
    return kitNow.all||(kitNow.all=kitAll());}
  function kitListed(id){
    return kitList().filter(function(e){return e.kit.id===id;})[0]||null;}
  function kitPick(id){
    var st=kitNow,e;
    st.all=null;st.to=null;
    e=id?kitListed(id):null;
    st.id=e?id:'';
    st.work=e?deep(e.kit):null;
    st.was=st.work?JSON.stringify(st.work):'';
    st.fresh=false;
    kitDraw();
  }
  /* a kit not kept anywhere yet, opened to be changed */
  function kitMake(kit){
    var st=kitNow;
    st.id=kit.id;st.work=kit;st.was='';st.fresh=true;
    st.to={mine:!kitProj(),proj:!!kitProj()};
    kitDraw();
    var n=st.ov.querySelector('#kit-name');
    if(n){n.focus();n.select();}
  }
  function kitChanged(){
    var st=kitNow;
    if(!st||!st.work) return false;
    return st.fresh||!!st.to||JSON.stringify(kitNorm(st.work))!==JSON.stringify(
      kitNorm(JSON.parse(st.was)));
  }
  function kitTouch(redraw){
    if(redraw) kitBody();
    kitRail();kitPreview();kitFoot();
  }
  function kitDraw(){
    kitNow.all=null;
    kitRail();kitBody();kitPreview();kitFoot();
  }

  /* ---- the kits, down the left -------------------------------------------- */
  function kitRail(){
    var st=kitNow,rail=$('#kit-rail');
    rail.textContent='';
    rail.appendChild(kitBtn('plus','New brand kit','A kit with a plain palette '
      +'and the app’s own type, to change',function(){
        kitLeave(function(){kitMake(kitBlank('Brand kit'));});}));
    rail.appendChild(kitBtn('styles','From this presentation','Its colours, '
      +'fonts and text styles as they are now',function(){
        kitLeave(function(){kitMake(kitFrom(pres,pres.name));});}));
    rail.appendChild(kitBtn('upload','Import a kit','A .junoview-kit file from '
      +'another computer',function(){
        kitLeave(function(){kitImport(function(k){
          if(!kitNow||!k) return;
          kitPick(k.id);kitAskUpdate(k,function(){kitDraw();});});});}));
    var list=kitList();
    if(st.fresh) list=[{kit:st.work,fresh:1}].concat(list.filter(function(e){
      return e.kit.id!==st.work.id;}));
    if(!list.length) rail.appendChild(kitEl('div','selpane-empty',
      'No brand kits yet.'));
    list.forEach(function(e){
      /* (the one open as it is being changed) */
      var k=e.kit.id===st.id&&st.work?st.work:e.kit,
        b=kitEl('button','kit-card'+(k.id===st.id?' on':''));
      b.type='button';b.dataset.kit=k.id;
      b.setAttribute('aria-pressed',String(k.id===st.id));
      b.appendChild(kitEl('span','kit-cardn',k.name));
      var sw=kitEl('span','kit-chips');
      k.colours.slice(0,9).forEach(function(c){
        var s=kitEl('span','kit-chip');s.style.background=c.c;sw.appendChild(s);});
      b.appendChild(sw);
      b.appendChild(kitEl('span','kit-where',e.fresh?'Not saved yet'
        :[e.mine?'this browser':'',e.proj?'this project':'',
          e.here?'this presentation':''].filter(Boolean).join(', ')
            .replace(/^./,function(x){return x.toUpperCase();})));
      b.addEventListener('click',function(){
        if(k.id===st.id) return;
        kitLeave(function(){kitPick(k.id);});});
      rail.appendChild(b);
    });
  }

  /* ---- the kit, on the right ------------------------------------------------ */
  function kitSect(host,title,note){
    var s=kitEl('div','kit-sect');
    var h=kitEl('div','kit-h',title);
    s.appendChild(h);
    if(note) h.appendChild(qBtn(note,title));
    host.appendChild(s);
    return s;
  }
  function kitInput(val,label,fn,cls){
    var i=kitEl('input','kit-in'+(cls?' '+cls:''));
    i.type='text';i.value=val||'';i.setAttribute('aria-label',label);
    i.addEventListener('input',function(){fn(i.value);});
    return i;
  }
  function kitSelect(opts,val,label,fn){
    var s=kitEl('select','aa-sel kit-sel');
    s.setAttribute('aria-label',label);
    opts.forEach(function(o){
      var x=document.createElement('option');
      x.value=o[0];x.textContent=o[1];s.appendChild(x);});
    s.value=val;
    s.addEventListener('change',function(){fn(s.value);});
    return s;
  }
  function kitBody(){
    var st=kitNow,host=$('#kit-body'),k=st.work;
    var y=host.scrollTop;
    host.textContent='';
    if(!k){
      host.appendChild(kitEl('div','selpane-empty','A brand kit is named '
        +'colours, fonts with what stands in for each, text styles, logos and '
        +'pictures. Give one to a presentation, and a change to the kit can '
        +'reach every presentation using it.'));
      return;
    }
    var cols=kitEl('div','kit-cols'),left=kitEl('div','kit-left'),
      right=kitEl('div','kit-right');
    cols.appendChild(left);cols.appendChild(right);host.appendChild(cols);
    kitNameSect(left,k);
    kitColourSect(left,k);
    kitFontSect(left,k);
    kitStyleSect(left,k);
    kitPicSect(left,k);
    var pv=kitEl('div','kit-pv');pv.id='kit-pv';
    right.appendChild(pv);
    host.scrollTop=y;
  }
  function kitNameSect(left,k){
    var st=kitNow,s=kitSect(left,'Name'),row=kitEl('div','kit-row');
    var n=kitInput(k.name,'The kit’s name',function(v){
      k.name=kitStr(v,60);kitRail();kitFoot();},'kit-name');
    n.id='kit-name';
    row.appendChild(n);
    s.appendChild(row);
    /* where it is kept */
    var e=kitListed(k.id)||{},bn=kitProj(),w=kitEl('div','kit-row');
    function tick(label,key,on,title){
      var l=kitEl('label','dh-every kit-tick'),c=document.createElement('input');
      c.type='checkbox';c.checked=on;c.dataset.to=key;
      c.addEventListener('change',function(){
        st.to=st.to||{mine:!!e.mine,proj:!!e.proj};
        st.to[key]=c.checked;kitFoot();});
      l.appendChild(c);l.appendChild(document.createTextNode(' '+label));
      l.title=title;w.appendChild(l);
    }
    var to=st.to||{mine:!!e.mine,proj:!!e.proj};
    tick('Keep in this browser','mine',!!to.mine,
      'Offered in every presentation opened in this browser');
    if(bn) tick('Keep in the project “'+bn+'”','proj',!!to.proj,
      'A file of the project, in its brand kits folder');
    s.appendChild(w);
    if(bn&&!st.fresh){
      var b=projRec(bn),l2=kitEl('label','dh-every kit-tick'),
        c2=document.createElement('input');
      c2.type='checkbox';c2.id='kit-start';c2.checked=!!b&&b.kit===k.id;
      c2.addEventListener('change',function(){
        kitProjStart(bn,c2.checked?k.id:'');
        toast(c2.checked?'New presentations in “'+bn+'” start with “'+k.name+'”'
          :'New presentations in “'+bn+'” start without a brand kit',5000);});
      l2.appendChild(c2);
      l2.appendChild(document.createTextNode(
        ' New presentations in this project start with this kit'));
      s.appendChild(l2);
    }
  }
  /* what a colour is for: the ten that have a job, or a colour of its own */
  function kitRoleOpts(k,c){
    var used={};
    k.colours.forEach(function(x){if(x!==c) used[x.k]=1;});
    return [['','An extra colour']].concat(KIT_ROLES.filter(function(r){
      return !used[r];}).map(function(r){return [r,TOKEN_LABELS[r]||r];}));
  }
  function kitColourKey(k,name){
    var base='kit-'+kitSlug(name),key=base,n=2;
    while(k.colours.some(function(x){return x.k===key;})) key=base+'-'+(n++);
    return key;
  }
  function kitColourSect(left,k){
    var s=kitSect(left,'Colours','A colour with a use is one of the colours '
      +'every slide is built from. An extra colour is in every colour menu '
      +'under its own name.');
    var g=kitEl('div','kit-colours');
    k.colours.forEach(function(c){
      var r=kitEl('div','kit-row kit-crow');
      var w=kitEl('input','ff-in');
      w.type='color';w.value=c.c;w.setAttribute('aria-label',c.name+' colour');
      ['input','change'].forEach(function(ev){
        w.addEventListener(ev,function(){c.c=w.value;kitTouch();});});
      r.appendChild(w);
      r.appendChild(kitInput(c.name,'Colour name',function(v){
        c.name=kitStr(v,40);kitTouch();}));
      r.appendChild(kitSelect(kitRoleOpts(k,c),/^kit-/.test(c.k)?'':c.k,
        'What '+c.name+' is used for',function(v){
          var was=c.k;
          c.k=v||kitColourKey(k,c.name);
          /* the styles in it go on being in it */
          Object.keys(k.styles||{}).forEach(function(id){
            ['color','bg','bdc'].forEach(function(p){
              if(k.styles[id][p]==='@'+was) k.styles[id][p]='@'+c.k;});});
          kitTouch(true);}));
      r.appendChild(kitBtn('minus','Remove','Take this colour out of the kit',
        function(){k.colours=k.colours.filter(function(x){return x!==c;});
          kitTouch(true);},'kit-x'));
      g.appendChild(r);
    });
    s.appendChild(g);
    s.appendChild(kitBtn('plus','Add a colour','A colour of the brand, by name',
      function(){
        k.colours.push({k:kitColourKey(k,'Colour'),name:'Colour',c:'#808080'});
        kitTouch(true);
        var ins=kitNow.ov.querySelectorAll('.kit-crow .kit-in');
        var last=ins[ins.length-1];
        if(last){last.focus();last.select();}
      }));
  }
  function kitFontSect(left,k){
    var s=kitSect(left,'Fonts','A font is named as it is named on the '
      +'computer. Where the font is not installed, the first of the fonts '
      +'named after it that is installed stands in.');
    k.fonts=k.fonts||[];
    if(!$('#kit-fonts')){
      var dl=kitEl('datalist');dl.id='kit-fonts';
      FONTS.forEach(function(f){
        var o=document.createElement('option');o.value=f.label;dl.appendChild(o);});
      kitNow.ov.appendChild(dl);
    }
    k.fonts.forEach(function(f){
      var r=kitEl('div','kit-row kit-frow');
      r.appendChild(kitEl('span','kit-lab',f.r==='title'?'Headings'
        :f.r==='body'?'Words':'Another'));
      var spec=kitEl('span','kit-spec','Ag');
      function show(){spec.style.fontFamily=kitFontOk(f.name)?kitFontCss(f):'';}
      var nm=kitInput(f.name,(f.r==='title'?'Headings':'Words')+' font',
        function(v){f.name=String(v).trim();show();kitTouch();});
      nm.setAttribute('list','kit-fonts');
      r.appendChild(nm);
      r.appendChild(kitEl('span','kit-lab2','or'));
      r.appendChild(kitInput((f.fb||[]).join(', '),'Fonts that stand in for it',
        function(v){
          f.fb=String(v).split(',').map(function(x){return x.trim();})
            .filter(kitFontOk);
          show();kitTouch();},'kit-fb')).placeholder='Calibri, Arial';
      show();
      r.appendChild(spec);
      if(!f.r) r.appendChild(kitBtn('minus','Remove','Take this font out of the '
        +'kit',function(){k.fonts=k.fonts.filter(function(x){return x!==f;});
          kitTouch(true);},'kit-x'));
      s.appendChild(r);
    });
    s.appendChild(kitBtn('plus','Add a font','Offered at the top of the font '
      +'list in presentations using the kit',function(){
        k.fonts.push({r:'',name:'Georgia'});kitTouch(true);}));
  }
  function kitColourOpts(k,v){
    var o=[['','Automatic']].concat(k.colours.map(function(c){
      return ['@'+c.k,c.name||c.c];}));
    if(v&&!o.some(function(x){return x[0]===v;})) o.push([v,v]);
    return o;
  }
  function kitStyleSect(left,k){
    var s=kitSect(left,'Text styles');
    k.styles=k.styles||{};
    KIT_STYLE_ROWS.concat((k.types||[]).map(function(t){
      return [t.id,t.label||t.id];})).forEach(function(p){
      var d=k.styles[p[0]]||(k.styles[p[0]]={});
      var r=kitEl('div','kit-row kit-srow');
      r.dataset.st=p[0];
      r.appendChild(kitEl('span','kit-lab',d.label||p[1]));
      var pt=kitEl('input','kit-num');
      pt.type='number';pt.min='4';pt.max='200';pt.step='1';
      pt.value=d.size?String(Math.round(d.size/100*540*10)/10):'';
      pt.setAttribute('aria-label',p[1]+' size in points');
      pt.addEventListener('input',function(){
        var v=parseFloat(pt.value);
        if(v>0) d.size=Math.round(v/540*100*1000)/1000; else delete d.size;
        kitTouch();});
      r.appendChild(pt);
      r.appendChild(kitEl('span','kit-lab2','pt'));
      [['b','Bold'],['i','Italic']].forEach(function(q){
        var b=kitEl('button','dbtn kit-tog',q[1]);
        b.type='button';b.setAttribute('aria-pressed',String(!!d[q[0]]));
        b.addEventListener('click',function(){
          if(d[q[0]]) delete d[q[0]]; else d[q[0]]=1;
          b.setAttribute('aria-pressed',String(!!d[q[0]]));kitTouch();});
        r.appendChild(b);
      });
      r.appendChild(kitSelect(kitColourOpts(k,d.color),d.color||'',
        p[1]+' colour',function(v){
          if(v) d.color=v; else delete d.color;kitTouch();}));
      var fo=[['','App’s own'],['*title','Headings font'],['*body','Words font']]
        .concat((k.fonts||[]).filter(function(f){return !f.r;}).map(function(f){
          return [kitFontVal(f.name),f.name];}));
      if(d.font&&!fo.some(function(x){return x[0]===d.font;}))
        fo.push([d.font,FONTLAB[d.font]||d.font]);
      r.appendChild(kitSelect(fo,d.font||'',p[1]+' font',function(v){
        if(v) d.font=v; else delete d.font;kitTouch();}));
      s.appendChild(r);
    });
  }
  function kitAddPics(list,k){
    k.pics=k.pics||[];
    var n=0;
    return Promise.all(list.map(function(x){
      return new Promise(function(res){
        var im=new Image();
        im.onload=function(){
          var src=x.src;
          try{src=shrinkImage(im,x.src,1200);}catch(e){}
          if(k.pics.some(function(p){return p.src===src;})){res();return;}
          k.pics.push({id:'kp'+Date.now().toString(36)
              +Math.random().toString(36).slice(2,6),
            name:kitStr(x.name,60)||'Picture',src:src,w:im.naturalWidth||0,
            h:im.naturalHeight||0,logo:/logo|mark|badge|crest/i.test(x.name||'')
              ?1:0});
          n++;res();
        };
        im.onerror=function(){res();};
        im.src=x.src;
      });
    })).then(function(){return n;});
  }
  function kitPicSect(left,k){
    var s=kitSect(left,'Logos and pictures','In Insert, Image in presentations '
      +'using the kit. A picture changed in the kit changes on the slides it '
      +'is on.'),g=kitEl('div','kit-pics-g');
    (k.pics||[]).forEach(function(p){
      var c=kitEl('div','kit-piccard'),im=document.createElement('img');
      im.src=p.src;im.alt='';
      c.appendChild(im);
      c.appendChild(kitInput(p.name,'Picture name',function(v){
        p.name=kitStr(v,60);kitTouch();}));
      var l=kitEl('label','dh-every'),cb=document.createElement('input');
      cb.type='checkbox';cb.checked=!!p.logo;
      cb.addEventListener('change',function(){
        if(cb.checked) p.logo=1; else delete p.logo;kitTouch();});
      l.appendChild(cb);l.appendChild(document.createTextNode(' A logo'));
      c.appendChild(l);
      var row=kitEl('div','kit-row');
      row.appendChild(kitBtn('swap','Replace','Another picture in its place: the '
        +'slides it is on follow',function(){
          kitPickFiles(false,function(list){
            if(!list.length) return;
            var t={pics:[]};
            kitAddPics(list.slice(0,1),t).then(function(){
              if(!t.pics.length) return;
              p.src=t.pics[0].src;p.w=t.pics[0].w;p.h=t.pics[0].h;
              kitTouch(true);});});}));
      row.appendChild(kitBtn('minus','Remove','Take this picture out of the kit',
        function(){k.pics=k.pics.filter(function(x){return x!==p;});
          kitTouch(true);}));
      c.appendChild(row);
      g.appendChild(c);
    });
    s.appendChild(g);
    var r=kitEl('div','kit-row');
    r.appendChild(kitBtn('image','Add pictures','Picture files from this '
      +'computer',function(){kitPickFiles(true,function(list){
        kitAddPics(list,k).then(function(){kitTouch(true);});});}));
    var here=picAddedRows().filter(function(x){return x.k==='inside'
      &&/^data:image\//.test(x.src||'');});
    if(here.length) r.appendChild(kitBtn('film','From this presentation',
      'The pictures on its slides, to pick from',function(){
        kitPicsFrom(here,k);}));
    s.appendChild(r);
  }
  function kitPickFiles(many,fn){
    var inp=document.createElement('input');
    inp.type='file';inp.accept='image/*';inp.multiple=!!many;
    inp.id='kit-picfile';
    inp.addEventListener('change',function(){
      Promise.all([].slice.call(inp.files||[]).map(function(f){
        return readAsDataURL(f).then(function(src){
          return {src:src,name:f.name.replace(/\.[a-z0-9]+$/i,'')};});
      })).then(fn,function(){toast('That picture could not be read',5000);});
    });
    inp.click();
  }
  function kitPicsFrom(rows,k){
    var on={};
    askText({title:'Pictures on the slides',ok:'Add to the kit',yes:true,
      more:function(h){
        var g=kitEl('div','kit-picgrid');
        rows.forEach(function(x,i){
          var b=kitEl('button','kit-pic');
          b.type='button';b.setAttribute('aria-pressed','false');
          var im=document.createElement('img');im.src=x.src;im.alt='';
          b.appendChild(im);
          b.appendChild(kitEl('span','',x.fname||'Picture '+(i+1)));
          b.addEventListener('click',function(){
            on[i]=!on[i];b.setAttribute('aria-pressed',String(!!on[i]));});
          g.appendChild(b);
        });
        h.appendChild(g);
      }},function(v){
      if(v===null||!kitNow) return;
      kitAddPics(rows.filter(function(x,i){return on[i];}).map(function(x){
        return {src:x.src,name:x.fname||'Picture'};}),k).then(function(){
        if(kitNow) kitTouch(true);});
    });
  }

  /* ---- a page drawn in it ----------------------------------------------------- */
  function kitPreview(){
    var st=kitNow,host=$('#kit-pv');
    if(!host) return;
    host.textContent='';
    var k=kitNorm(st.work);
    if(!k) return;
    var pal=kitTokens(k),sty=kitStyles(k);
    function col(v,d){
      if(!v) return d;
      if(v.charAt(0)==='@') return pal[v.slice(1)]||tokDefaults()[v.slice(1)]||d;
      return v;
    }
    var page=pal.page||TOKENS_DEFAULT.c.page,light=pageIsLight(page),
      ink=pal.ink||(light?TOKENS_LIGHT.ink:TOKENS_DEFAULT.c.ink),
      head=pal.heading||(light?TOKENS_LIGHT.heading:TOKENS_DEFAULT.c.heading);
    var p=kitEl('div','kit-page');p.style.background=page;
    function line(id,words){
      var d=sty[id]||{},l=kitEl('div','',words);
      l.style.fontSize=Math.max(8,Math.min(30,(d.size||4)*3.1))+'px';
      l.style.fontWeight=d.b?'700':'400';
      if(d.i) l.style.fontStyle='italic';
      var f=(k.styles&&k.styles[id]&&k.styles[id].font)||'',
        ff=f.charAt(0)==='*'?kitFontOf(k,f.slice(1)):null;
      if(ff) l.style.fontFamily=kitFontCss(ff);
      else if(d.font) l.style.fontFamily=fontCss(d.font);
      l.style.color=col(d.color,id==='title'||/^h\d/.test(id)?head:ink);
      p.appendChild(l);
    }
    line('title','Title of the talk');
    line('subtitle','Who and where');
    line('h1','A heading');
    line('body','Body text that runs on a little, as it would on a slide.');
    var bx=kitEl('div','kit-pbox','A box');
    bx.style.background=pal.surface||'';bx.style.borderColor=pal.line||'';
    bx.style.color=ink;
    if(k.rad!=null) bx.style.borderRadius=k.rad+'px';
    p.appendChild(bx);
    line('caption','A caption');
    var sw=kitEl('div','kit-chips');
    k.colours.forEach(function(c){
      var x=kitEl('span','kit-chip');x.style.background=c.c;x.title=c.name;
      sw.appendChild(x);});
    p.appendChild(sw);
    var lg=(k.pics||[]).filter(function(x){return x.logo;})[0];
    if(lg){
      var im=document.createElement('img');im.className='kit-plogo';
      im.src=lg.src;im.alt='';p.appendChild(im);
    }
    host.appendChild(p);
  }

  /* ---- what is done with it ---------------------------------------------------- */
  function kitFoot(){
    var st=kitNow,f=$('#kit-foot'),k=st.work;
    f.textContent='';
    if(!k){f.hidden=true;return;}
    f.hidden=false;
    var e=kitListed(k.id)||{},ch=kitChanged(),
      mine=pres.kit&&pres.kit.id===k.id;
    if(!st.fresh){
      f.appendChild(kitBtn('download','Export','The kit as one file, to import on '
        +'another computer',function(){kitExport(kitNorm(k));}));
      if(e.mine||e.proj) f.appendChild(kitBtn('trash','Delete','Forget the kit '
        +'here. A presentation using it keeps its look and its copy of the kit',
        kitAskDelete));
      if(mine) f.appendChild(kitBtn('unlink','Stop using the kit','This '
        +'presentation keeps its look, and is not offered the kit’s changes',
        kitStop));
    }
    f.appendChild(kitEl('span','deck-spring'));
    if(!mine){
      var l=kitEl('label','dh-every'),cb=document.createElement('input');
      cb.type='checkbox';cb.id='kit-bg';cb.checked=themeTakesPage();
      cb.addEventListener('change',function(){setThemeTakesPage(cb.checked);});
      l.appendChild(cb);
      l.appendChild(document.createTextNode(' Change the slide background too'));
      f.appendChild(l);
      var n=stdBoxes().filter(function(p){
        return !(p.a.style&&STYLE_DEFAULTS[p.a.style]);}).length;
      if(n){
        var l2=kitEl('label','dh-every'),c2=document.createElement('input');
        c2.type='checkbox';c2.id='kit-name-boxes';c2.checked=true;
        l2.appendChild(c2);
        l2.appendChild(document.createTextNode(' Style '+n+' text box'
          +(n===1?'':'es')+' that '+(n===1?'has':'have')+' no style'));
        f.appendChild(l2);
      }
    }
    var sv=kitBtn('tick','Save','Keep the changes as the kit’s next version',
      function(){kitSave(function(){});});
    sv.id='kit-save';sv.disabled=!ch;
    f.appendChild(sv);
    var older=mine&&!kitSame(pres.kit,k);
    if(!mine||older){
      var g=kitBtn('styles',mine?'Update this presentation'
        :'Give to this presentation',mine?'Take what has changed in the kit':'Its '
        +'colours, fonts and text styles become this presentation’s',kitGo,
        'primary');
      g.id='kit-give';
      f.appendChild(g);
    } else f.appendChild(kitEl('span','mg-say','This presentation uses this kit'));
  }
  function kitSave(then){
    var st=kitNow,k=kitNorm(st.work);
    if(!k) return;
    if(!String(st.work.name||'').trim()) k.name='Brand kit';
    var e=kitById(k.id);
    if(e&&!st.fresh&&!kitSame(e.kit,k)) k.v=e.kit.v+1;
    kitStore(k,st.to||(st.fresh?{mine:true}:null),function(ok){
      if(!kitNow||!ok) return;
      st.fresh=false;
      kitPick(k.id);
      kitAskUpdate(k,function(n){
        if(n) toast('“'+k.name+'” updated in '+n+' open presentation'
          +(n===1?'':'s'),6000);
        if(kitNow) kitDraw();
        if(then) then();
      });
    });
  }
  function kitGo(){
    var st=kitNow;
    function give(){
      var e=kitById(st.id),k=e?e.kit:kitNorm(st.work);
      if(!k) return;
      if(typeof winRefuse==='function'&&winRefuse()) return;
      var nb=$('#kit-name-boxes');
      var r=kitGive(k,{keepPage:!themeTakesPage(),name:!!(nb&&nb.checked)});
      kitDraw();
      toast('“'+k.name+'” given to this presentation'
        +(r.n?': '+r.n+' text box'+(r.n===1?'':'es')+' in its styles':'')
        +(r.named?', '+r.named+' styled for the first time':'')
        +'. Ctrl+Z takes the kit off again',7000);
    }
    if(kitChanged()) kitSave(give); else give();
  }
  function kitStop(){
    if(!pres.kit) return;
    histSettle();
    delete pres.kit;
    kitSync();
    markDirty();refresh();
    kitDraw();
    toast('This presentation no longer uses a brand kit. Its look stays',5000);
  }
  function kitAskDelete(){
    var st=kitNow,k=st.work;
    askYes({title:'Delete “'+k.name+'”?',
      what:'It goes from this browser'+(kitProj()?' and this project':'')
        +'. Presentations using it keep their look, and their copy of the kit.',
      ok:'Delete the kit',cancel:'Keep the kit',danger:true},function(y){
      if(y!==true) return;
      kitDelete(k.id,function(){
        if(!kitNow) return;
        var l=kitAll();
        kitPick(l[0]?l[0].kit.id:'');
      });
    });
  }
  function kitBoot(){
    var b=$('#dsg-kit');
    if(b) b.addEventListener('click',function(e){e.stopPropagation();kitOpen();});
    /* test hook */
    window.SemDeckKit={open:kitOpen,norm:kitNorm,give:function(k,o){
      return kitGive(kitNorm(k),o||{});},from:function(n){return kitFrom(pres,n);},
      load:function(){return new Promise(function(res){kitLoad(function(){
        res(kitMine.map(function(k){return deep(k);}));});});},
      store:function(k,to){return new Promise(function(res){
        kitLoad(function(){kitStore(kitNorm(k),to||{mine:true},res);});});},
      take:function(t){return new Promise(function(res){kitTakeText(t,res);});},
      text:kitText,users:kitUsers};
  }
