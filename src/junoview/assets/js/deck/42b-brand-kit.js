/* 42b-brand-kit.js: a brand kit, what it holds, and giving it to a
   presentation. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. The screen that makes one: 42c-brand-kits.js. */
  /* ---- A brand kit ----
     A kit is a colour theme, a style set, named brand colours, typefaces
     with what stands in for them, and logos, together under one name. A
     presentation it is given to keeps it (`pres.kit`): the file opens the
     same where the kit has never been, and a change to the kit reaches the
     presentations using it.

     It is made of existing parts. Its colours are the deck's own
     (tokens.c): the ten that have a job, and colours of its own by name
     (`kit-red`), which every colour menu already shows beside them. Its
     text styles are the deck's (pres.styles, pres.types), as a style set's
     are. Its fonts are families typed by name, with what stands in for each
     (fontCss). A picture of it on a slide says which of the kit's it is
     (`kp`).

     Given to a deck, it replaces the deck's palette and type, as a theme
     and a set do. Given again, as a newer version, only what the kit
     changed since the version the deck has is changed: a colour or a style
     the deck has changed for itself since is the deck's own, as a box's own
     colour is. */
  var KIT_ROLES=['page','ink','heading','surface','line','accent','warm','lift',
    'calm','quiet'];
  /* (every function here that normPres calls runs while the script is still
     being read: none may use a var of any fragment) */
  function kitStr(v,n){
    return String(v==null?'':v).replace(/[<>\u0000-\u001f]/g,'').slice(0,n).trim();
  }
  function kitFontOk(v){return /^[A-Za-z0-9][A-Za-z0-9 _.'-]{0,59}$/.test(String(v||''));}
  function kitColoursNorm(raw){
    var seen={},out=[];
    (Array.isArray(raw)?raw:[]).slice(0,60).forEach(function(c){
      if(!c||typeof c!=='object') return;
      var k=String(c.k||''),v=String(c.c||'').toLowerCase();
      if(!/^#[0-9a-f]{6}$/.test(v)||seen[k]) return;
      if(!/^(page|ink|heading|surface|line|accent|warm|lift|calm|quiet|kit-[a-z0-9-]{1,40})$/
        .test(k)) return;
      seen[k]=1;
      out.push({k:k,name:kitStr(c.name,40),c:v});
    });
    return out;
  }
  function kitFontsNorm(raw){
    var seen={},out=[];
    (Array.isArray(raw)?raw:[]).slice(0,20).forEach(function(f){
      if(!f||typeof f!=='object'||!kitFontOk(f.name)) return;
      var r=/^(title|body)$/.test(f.r)&&!seen[f.r]?f.r:'';
      if(r) seen[r]=1;
      var o={r:r,name:String(f.name).trim()};
      var fb=(Array.isArray(f.fb)?f.fb:[]).filter(kitFontOk).slice(0,6)
        .map(function(x){return String(x).trim();});
      if(fb.length) o.fb=fb;
      out.push(o);
    });
    return out;
  }
  /* a style's own fields, as pres.styles has them; `font` may be a role of
     the kit's, '*title' or '*body' */
  function kitStylesNorm(raw){
    var out={};
    if(!raw||typeof raw!=='object'||Array.isArray(raw)) return out;
    Object.keys(raw).slice(0,80).forEach(function(id){
      var s=raw[id],o={};
      if(!/^[A-Za-z0-9_-]{1,40}$/.test(id)||!s||typeof s!=='object') return;
      ['size','b','i','u','strike','lh','pspace','paft','ind','op','head','bw',
        'chs','rad','soft'].forEach(function(k){
        if(typeof s[k]==='number'&&isFinite(s[k])) o[k]=s[k];
        else if(s[k]===true) o[k]=1;});
      ['color','bg','bdc','bds','align','font'].forEach(function(k){
        if(typeof s[k]==='string'&&s[k]&&s[k].length<80) o[k]=s[k];});
      ['shadow','glow','refl','tol','tsh','tgl','tgr','tul','tcs'].forEach(function(k){
        if(s[k]&&(typeof s[k]==='object'||typeof s[k]==='string'))
          o[k]=JSON.parse(JSON.stringify(s[k]));});
      if(typeof s.label==='string'&&s.label) o.label=kitStr(s.label,60);
      if(Object.keys(o).length) out[id]=o;
    });
    return out;
  }
  function kitNorm(k){
    if(!k||typeof k!=='object'||Array.isArray(k)) return null;
    if(!/^[A-Za-z0-9_-]{1,40}$/.test(String(k.id||''))) return null;
    var o={id:String(k.id),name:kitStr(k.name,60)||'Brand kit',
      v:(+k.v>=1&&isFinite(+k.v))?Math.floor(+k.v):1,
      colours:kitColoursNorm(k.colours)};
    if(typeof k.rad==='number'&&isFinite(k.rad)&&k.rad>=0&&k.rad<=40) o.rad=k.rad;
    var f=kitFontsNorm(k.fonts);
    if(f.length) o.fonts=f;
    var st=kitStylesNorm(k.styles);
    if(Object.keys(st).length) o.styles=st;
    var ty=(Array.isArray(k.types)?k.types:[]).filter(function(t){
      return t&&typeof t==='object'&&/^[A-Za-z0-9_-]{1,40}$/.test(String(t.id||''));
    }).slice(0,60).map(function(t){return JSON.parse(JSON.stringify(t));});
    if(ty.length) o.types=ty;
    var ids={},pc=[];
    (Array.isArray(k.pics)?k.pics:[]).slice(0,80).forEach(function(p){
      if(!p||!/^[A-Za-z0-9_-]{1,40}$/.test(String(p.id||''))||ids[p.id]) return;
      if(!/^data:image\/(png|jpe?g|gif|webp|svg\+xml|bmp|avif)[;,]/i.test(String(p.src||'')))
        return;
      ids[p.id]=1;
      var q={id:String(p.id),name:kitStr(p.name,60)||'Picture',src:String(p.src)};
      ['w','h'].forEach(function(x){
        if(typeof p[x]==='number'&&p[x]>0&&isFinite(p[x])) q[x]=Math.round(p[x]);});
      if(p.logo) q.logo=1;
      pc.push(q);
    });
    if(pc.length) o.pics=pc;
    if(k.np) o.np=1;         /* the deck's own page colour stays */
    return o;
  }
  /* two kits the same but for which version of it they are */
  function kitSame(a,b){
    function bare(k){
      var o=kitNorm(k);
      if(o){delete o.v;delete o.np;}
      return JSON.stringify(o);
    }
    return bare(a)===bare(b);
  }
  function kitNewId(){
    return 'bk'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);}
  function kitFontOf(kit,role){
    return ((kit&&kit.fonts)||[]).filter(function(f){return f.r===role;})[0]||null;}
  /* a family as boxes store it: one of the app's own by its id */
  function kitFontVal(name){
    var hit=FONTS.filter(function(f){
      return f.id===name||f.label.toLowerCase()===String(name).toLowerCase();
    })[0];
    return hit?hit.id:String(name||'');
  }
  function kitFontCss(f){
    var v=kitFontVal(f.name);
    var base=kitBuilt(v)||('"'+String(v).replace(/"/g,'')+'"');
    var fb=(f.fb||[]).map(function(x){
      var w=kitFontVal(x);
      return kitBuilt(w)||('"'+String(w).replace(/"/g,'')+'"');});
    return [base].concat(fb,/serif|mono|cursive|system-ui/.test(base+fb.join(','))
      ?[]:['sans-serif']).join(',');
  }
  /* What the kit of the deck on screen calls things: its families'
     stand-ins and its colours' names, put where the canvas, the menus and
     the writers already look. Runs with the registry's own sync
     (syncCustomTypes), so on every way a presentation comes on screen. */
  var kitSynced={f:[],c:[],key:''};
  /* one of the app's own families, as CSS */
  function kitBuilt(v){
    var hit=FONTS.filter(function(f){return f.id===v;})[0];
    return hit?hit.css:'';
  }
  function kitSync(){
    kitSynced.f.forEach(function(v){
      if(kitBuilt(v)) FONTMAP[v]=kitBuilt(v); else delete FONTMAP[v];});
    kitSynced.c.forEach(function(k){delete TOKEN_LABELS[k];});
    var wasKey=kitSynced.key,kit=pres&&pres.kit;
    kitSynced={f:[],c:[],
      key:((kit&&kit.fonts)||[]).map(function(f){return f.name;}).join('|')};
    ((kit&&kit.fonts)||[]).forEach(function(f){
      var v=kitFontVal(f.name);
      /* (one of the app's own has its own stand-ins; the kit's come after) */
      if(kitBuilt(v)&&!f.fb) return;
      FONTMAP[v]=kitFontCss(f);kitSynced.f.push(v);
    });
    ((kit&&kit.colours)||[]).forEach(function(c){
      if(/^kit-/.test(c.k)&&!TOKEN_LABELS[c.k]){
        TOKEN_LABELS[c.k]=c.name||c.c;kitSynced.c.push(c.k);}
    });
    /* (one that came with something pasted is called by its own key) */
    Object.keys((pres&&pres.tokens&&pres.tokens.c)||{}).forEach(function(k){
      if(!/^kit-./.test(k)||TOKEN_LABELS[k]) return;
      TOKEN_LABELS[k]=kitStr(k.slice(4,5).toUpperCase()
        +k.slice(5).replace(/-/g,' '),40);
      kitSynced.c.push(k);
    });
    /* (the font list is built again only when its families are others) */
    if(kitSynced.key!==wasKey) fontListRebuild();
    if(typeof kitBtnSync==='function') kitBtnSync();
  }

  /* A colour of a kit's own goes where what wears it goes. Pasted, or a
     slide moved, into a presentation without the kit, the name would mean
     nothing there and be drawn in the app's own accent. The colour comes
     too, as one of the extra colours of `d`; one it has already by the name
     is its own. */
  function kitCarryColours(c,d,objs){
    if(!c||!d) return;
    var txt='';
    Object.keys(c).forEach(function(k){
      if(!/^kit-/.test(k)||(d.tokens&&d.tokens.c&&d.tokens.c[k])) return;
      txt=txt||JSON.stringify(objs||'');
      if(txt.indexOf('"@'+k+'"')<0&&txt.indexOf('"@'+k+'~')<0) return;
      d.tokens=d.tokens||{};d.tokens.c=d.tokens.c||{};
      d.tokens.c[k]=c[k];
    });
    if(txt&&d===pres){kitSync();renderTokenSwatches();}
  }

  /* ---- A kit from a presentation ------------------------------------------ */
  function kitStyleOf(id){
    var d=styleDef(id); if(!d) return null;
    var o={};
    if(d.size) o.size=d.size;
    STYLE_FIELDS.forEach(function(k){if(d[k]!==undefined&&d[k]!=='') o[k]=deep(d[k]);});
    return o;
  }
  function kitFrom(p,name){
    var keep=pres,kit;
    pres=p;
    try{
      syncCustomTypes();
      var t=tokens(),cols=[],st={},base=Object.keys(t.c);
      KIT_ROLES.forEach(function(k){
        if(t.c[k]) cols.push({k:k,name:TOKEN_LABELS[k]||k,c:kitHex(t.c[k])});});
      base.forEach(function(k){
        if(KIT_ROLES.indexOf(k)>=0) return;
        cols.push({k:/^kit-/.test(k)?k:'kit-'+kitSlug(k),
          name:TOKEN_LABELS[k]||k,c:kitHex(t.c[k])});});
      styleOrder().forEach(function(id){
        if(parentOf(id)) return;
        var o=kitStyleOf(id); if(o) st[id]=o;});
      var fonts=[];
      [['title','h1','title'],['body','body','small']].forEach(function(r){
        var f=(styleDef(r[1])||{}).font||(styleDef(r[2])||{}).font;
        var old=kitFontOf(p.kit,r[0]);
        fonts.push(old?deep(old):{r:r[0],name:fontLabel(f||'sans')});
      });
      /* a style in the headings' or the words' face follows the kit's */
      Object.keys(st).forEach(function(id){
        var head=/^(title|subtitle|h[1-4])$/.test(id),
          role=head?'title':'body',mine=fonts[head?0:1];
        if(!st[id].font||kitFontVal(mine.name)===kitFontVal(st[id].font))
          st[id].font='*'+role;
      });
      kit={id:kitNewId(),name:name||p.name||'Brand kit',v:1,colours:cols,
        fonts:fonts,styles:st,types:deep(p.types||[]).filter(function(x){
          return x&&!x.of;}),pics:deep((p.kit&&p.kit.pics)||[])};
      if(p.tokens&&p.tokens.rad!=null) kit.rad=t.rad;
    } finally {pres=keep;syncCustomTypes();}
    return kitNorm(kit);
  }
  function kitHex(v){
    var c=parseColor(tokVal(v));
    if(!c) return '#808080';
    return '#'+[c.r,c.g,c.b].map(function(n){
      return ('0'+Math.max(0,Math.min(255,Math.round(n))).toString(16)).slice(-2);
    }).join('');
  }
  function kitSlug(s){
    var t=String(s||'').toLowerCase().replace(/[^a-z0-9]+/g,'-')
      .replace(/^-+|-+$/g,'').slice(0,30);
    return t||'colour';
  }
  /* a kit from nothing: a plain palette and the app's own type */
  function kitBlank(name){
    return kitFrom({name:name,slides:[emptySlide()],
      tokens:{c:{page:'#ffffff',accent:'#1f5fa8'}}},name);
  }

  /* ---- Giving it to a presentation ---- */
  /* the styles a kit says, its font roles as families */
  function kitStyles(kit){
    var out={};
    Object.keys(kit.styles||{}).forEach(function(id){
      var s=deep(kit.styles[id]);
      if(s.font==='*title'||s.font==='*body'){
        var f=kitFontOf(kit,s.font.slice(1)),v=f?kitFontVal(f.name):'';
        if(v&&v!=='sans') s.font=v; else delete s.font;
      } else if(s.font){
        s.font=kitFontVal(s.font);
        if(s.font==='sans') delete s.font;
      }
      out[id]=s;
    });
    return out;
  }
  function kitTokens(kit){
    var c={};
    (kit.colours||[]).forEach(function(x){c[x.k]=x.c;});
    return c;
  }
  /* give `kit` to the deck `pres` is, with no drawing and no step of undo:
     `o.keepPage`, the deck's page colour stays. A deck that has the kit
     already takes what has changed in it. The number of boxes re-styled. */
  function kitInto(kit,o){
    o=o||{};
    kit=kitNorm(kit);
    if(!kit) return 0;
    var old=(pres.kit&&pres.kit.id===kit.id)?pres.kit:null,keep=new Map();
    /* what a box said for itself: given the first time, its colours, as a
       colour theme leaves them -- its type is the kit's, as a style set's is
       -- and, the kit changed since, all of it */
    (pres.slides||[]).forEach(function(sl){(sl.annots||[]).forEach(function(a){
      var own=styleOwnFields(a);
      if(own&&!old) Object.keys(own).forEach(function(f){
        if(!/^(color|bg|bgc|bdc|txcol|bgcol|bgop|fill|fillc)$/.test(f))
          delete own[f];});
      if(own&&Object.keys(own).length) keep.set(a,own);});});
    var tk=pres.tokens?deep(pres.tokens):{},was=tk.c||{},c={},
      oc=old?kitTokens(old):null,nc=kitTokens(kit);
    var np=old?!!old.np:!!o.keepPage;
    /* the palette: the kit's, the deck's extras of its own, and a colour the
       kit no longer has while something wears it */
    Object.keys(was).forEach(function(k){
      var mine=!!(TOKENS_DEFAULT.c[k]);
      if(/^kit-/.test(k)){
        if(mgHas(nc,k)) return;
        var u=tokUses(k);
        if(u.boxes||u.slides||u.other) c[k]=was[k];
      } else if(!mine) c[k]=was[k];
      /* changed here since the kit was given */
      else if(oc&&(oc[k]||'')!==String(was[k]).toLowerCase()) c[k]=was[k];
    });
    Object.keys(nc).forEach(function(k){
      if(k==='page'&&np){if(was.page) c.page=was.page;return;}
      if(oc&&was[k]&&mgHas(oc,k)&&String(was[k]).toLowerCase()!==oc[k]){
        c[k]=was[k];return;}            /* the deck's own since */
      c[k]=nc[k];
    });
    tk.c=c;
    if(kit.rad!=null&&(!old||tk.rad==null||tk.rad===old.rad)) tk.rad=kit.rad;
    pres.tokens=tk;
    /* types of its own, then the styles */
    (kit.types||[]).forEach(function(t){
      if(BUILTIN_STYLE_IDS.indexOf(t.id)>=0) return;
      if(!Array.isArray(pres.types)) pres.types=[];
      var i=-1;
      pres.types.forEach(function(x,n){if(x&&x.id===t.id) i=n;});
      if(i<0) pres.types.push(deep(t)); else if(old) pres.types[i]=deep(t);
    });
    pres.kit=deep(kit);
    if(np) pres.kit.np=1; else delete pres.kit.np;
    syncCustomTypes();
    var st=kitStyles(kit),os=old?kitStyles(old):null,reg=deckStyles();
    Object.keys(st).forEach(function(id){
      if(!STYLE_DEFAULTS[id]) return;
      var rec=reg[id]||{},next={},label=rec.label||STYLE_DEFAULTS[id].label;
      ['size'].concat(STYLE_FIELDS).forEach(function(p){
        var v=st[id][p],ov=os&&os[id]?os[id][p]:undefined;
        if(os&&os[id]&&rec[p]!==undefined&&!mgSame(rec[p]||0,ov||0)){
          next[p]=rec[p];return;}       /* the deck's own since */
        /* 0 for what the kit does not say, as a style set writes it */
        next[p]=v===undefined?0:deep(v);
      });
      /* on a poster the page keeps its scale */
      if(pres.scale&&pres.scale[id]>0) next.size=pres.scale[id];
      else if(!next.size) delete next.size;
      if(label) next.label=label;
      reg[id]=next;
    });
    /* its pictures on the slides, where they are still the kit's */
    var pics={},pw={};
    (kit.pics||[]).forEach(function(p){pics[p.id]=p;});
    ((old&&old.pics)||[]).forEach(function(p){pw[p.id]=p;});
    (pres.slides||[]).forEach(function(sl){(sl.annots||[]).forEach(function(a){
      if(!a||a.k!=='image'||!a.kp||!pics[a.kp]||!pw[a.kp]) return;
      if(a.src===pw[a.kp].src&&a.src!==pics[a.kp].src){
        a.src=pics[a.kp].src;delete a.okey;}});});
    var n=0;
    (pres.slides||[]).forEach(function(sl){(sl.annots||[]).forEach(function(a){
      if(!a||a.k!=='text'||!a.style) return;
      if(keep.has(a)) restampStyle(a,keep.get(a)); else applyStyleTo(a,a.style);
      n++;
    });});
    return n;
  }
  /* ...to the one on screen, as one step of Ctrl+Z */
  function kitGive(kit,o){
    flushTextEdits();
    histSettle();
    var had=pres.kit&&pres.kit.id===kit.id,n;
    /* boxes with no style are named for what they look like first (the Style
       sets dialog's own choice), or nothing would move */
    var named=0;
    if(!had&&o&&o.name){
      var boxes=stdBoxes().filter(function(p){
        return !(p.a.style&&STYLE_DEFAULTS[p.a.style]);});
      stdName(stdBands(boxes)).forEach(function(b){
        b.boxes.forEach(function(p){p.a.style=b.suggest;named++;});});
    }
    n=kitInto(kit,o);
    markDirty();
    if(typeof applyPageBg==='function') applyPageBg();
    refresh();
    if(typeof txStripSync==='function') txStripSync(true);
    return {n:n,named:named};
  }
  /* ...and to one that is not on screen, in its draft or its saved copy */
  function kitGiveClosed(kit,name){
    var hit=closedDeckEdit(name,function(d){
      if(!d||!d.kit||d.kit.id!==kit.id) return false;
      var keep=pres;pres=d;
      try{kitInto(kit,{});}
      finally{pres=keep;syncCustomTypes();}
      return true;
    });
    if(hit&&typeof folderOweDeck==='function') folderOweDeck(name);
    return hit;
  }
