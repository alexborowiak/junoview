/* 57j4-word-effects.js: a logbook's text effects and Word's.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Text effects in a Word file ----
     Words' own effects (data-tfx, 20b) are written as Word's: the outline,
     shadow, glow and gradient as its 2010 ones (w14:textOutline,
     w14:shadow, w14:glow, w14:textFill, which Text Effects in its Font
     group sets), character spacing as w:spacing, in twentieths of a point
     at the size of the words, capitals as w:smallCaps and w:caps, and a
     kind of underline as w:u. A program that has no such effects reads past
     them (mc:Ignorable), and words with a gradient are its first colour
     there. Read back, a file's own effects are too: on the words, or in the
     character style the words wear. A colour the theme has is the theme's,
     and a text fill of one colour is the words' colour where the run says
     none.
     In w14 an alpha is how much shows through, the other way about from a
     drawing's. Sizes: a .docx has points, and the editor's are 1/720 of
     the page's height (`unit`, points each). */
  var DX_W14='http://schemas.microsoft.com/office/word/2010/wordml';
  function dxFxUnit(){return pagePt(pageOf())/SW_REF_H;}
  function dxFxCol(c,a){
    return '<w14:srgbClr w14:val="'+(dxHex(c)||'000000')+'">'
      +(a<1?'<w14:alpha w14:val="'+Math.round((1-a)*100000)+'"/>':'')
      +'</w14:srgbClr>';
  }
  /* a run's: the spacing (before its size, where Word's order has it) and
     the effects (last in its properties). `pt` its words' size. */
  function dxFxSpacing(f,pt){
    return f&&f.chs?'<w:spacing w:val="'+Math.round(f.chs*pt*20)+'"/>':'';
  }
  function dxFxCaps(f){
    return f&&f.tcs?f.tcs==='small'?'<w:smallCaps/>':'<w:caps/>':'';
  }
  /* an underline's kinds as Word names them, and Word's as ours: its dots
     and dashes of every sort are one of ours each */
  var DX_UL={single:'single',double:'double',thick:'thick',dotted:'dotted',
    dashed:'dash',wavy:'wave'};
  var DXI_UL=[[/^(single|words)$/,'single'],[/^double$/,'double'],
    [/^thick$/,'thick'],[/^dotted/,'dotted'],[/^dash|^dotD/,'dashed'],
    [/^wav/,'wavy']];
  function dxiUl(v){
    var q=DXI_UL.filter(function(u){return u[0].test(v||'');})[0];
    return q?q[1]:'';
  }
  /* the line under the words: a kind of its own, or the plain one (`u`) */
  function dxFxLine(f,u){
    var l=f&&f.tul,c=l&&l.c?dxHex(l.c):'';
    return l?'<w:u w:val="'+DX_UL[l.k]+'"'+(c?' w:color="'+c+'"':'')+'/>'
      :u?'<w:u w:val="single"/>':'';
  }
  /* the colour of words with a gradient where a program has none */
  function dxFxInk(f){return f&&f.tgr?dxHex(f.tgr.s[0][1]):'';}
  function dxFxRun(f){
    if(!f) return '';
    var u=dxFxUnit()*12700,x='';
    function emu(v){return Math.round(v*u);}
    if(f.tgl&&f.tgl.b>0&&f.tgl.a>0)
      x+='<w14:glow w14:rad="'+emu(f.tgl.b)+'">'+dxFxCol(f.tgl.c,f.tgl.a)
        +'</w14:glow>';
    if(f.tsh&&f.tsh.a>0)
      x+='<w14:shadow w14:blurRad="'+emu(f.tsh.b)+'" w14:dist="'+emu(f.tsh.d)
        +'" w14:dir="'+Math.round(f.tsh.ang*60000)+'" w14:sx="100000" '
        +'w14:sy="100000" w14:kx="0" w14:ky="0" w14:algn="tl">'
        +dxFxCol(f.tsh.c||'#000000',f.tsh.a)+'</w14:shadow>';
    if(f.tol&&f.tol.w>0)
      x+='<w14:textOutline w14:w="'+Math.max(1,emu(f.tol.w))
        +'" w14:cap="flat" w14:cmpd="sng" w14:algn="ctr"><w14:solidFill>'
        +dxFxCol(f.tol.c,1)+'</w14:solidFill><w14:prstDash w14:val="solid"/>'
        +'<w14:round/></w14:textOutline>';
    if(f.tgr)
      x+='<w14:textFill><w14:gradFill><w14:gsLst>'+f.tgr.s.map(function(q){
        return '<w14:gs w14:pos="'+Math.round(q[0]*1000)+'">'
          +dxFxCol(q[1],1)+'</w14:gs>';}).join('')+'</w14:gsLst><w14:lin w14:ang="'
        +Math.round(f.tgr.a*60000)+'" w14:scaled="0"/></w14:gradFill></w14:textFill>';
    return x;
  }
  /* ---- in ------------------------------------------------------------------ */
  function dxiFxKid(el,name){
    if(!el) return null;
    for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(c.namespaceURI===DX_W14&&c.localName===name) return c;
    return null;
  }
  function dxiFxA(el,name){
    if(!el) return null;
    var v=el.getAttributeNS(DX_W14,name);
    if(v==null||v==='') v=el.getAttribute('w14:'+name);
    return (v==null||v==='')?null:v;
  }
  /* the theme's colours, by the names a run says */
  var DXI_FX_SCH={bg1:'lt1',tx1:'dk1',bg2:'lt2',tx2:'dk2',phClr:'accent1'};
  function dxiFxTheme(z){
    var out={},th=dxiXml(z,'word/theme/theme1.xml'),
      sc=th&&th.getElementsByTagNameNS(DXU_A,'clrScheme')[0];
    for(var c=sc?sc.firstElementChild:null;c;c=c.nextElementSibling){
      var k=c.firstElementChild,
        v=k?(k.localName==='sysClr'?k.getAttribute('lastClr'):k.getAttribute('val')):'';
      if(/^[0-9a-f]{6}$/i.test(v||'')) out[c.localName]='#'+v.toLowerCase();
    }
    return out;
  }
  /* a colour: {c: '#rrggbb', a: how solid}, or null */
  function dxiFxCol(el,theme){
    var k=dxiFxKid(el,'srgbClr')||dxiFxKid(el,'schemeClr');
    if(!k) return null;
    var v=String(dxiFxA(k,'val')||''),c='';
    if(k.localName==='srgbClr'){
      if(/^[0-9a-f]{6}$/i.test(v)) c='#'+v.toLowerCase();
    } else c=theme[DXI_FX_SCH[v]||v]||'';
    if(!c) return null;
    /* lighter or darker, as Word's gallery says one */
    function num(n){var q=dxiFxKid(k,n);return q?(+dxiFxA(q,'val')||0)/100000:null;}
    c=dxuShade(c,num);
    var al=num('alpha');
    return {c:c,a:al==null?1:Math.max(0,Math.min(1,1-al))};
  }
  /* what a run's properties say: {chs, tol, tsh, tgl, tgr} and, of a fill of
     one colour, the words' colour. `pt` the words' size, `unit` points to
     1/720 of the page */
  function dxiFxOf(pr,theme,pt,unit){
    var o={},k,c,v;
    if(!pr) return o;
    function len(el,n){return Math.round((+dxiFxA(el,n)||0)/12700/unit*100)/100;}
    var sp=dxiKid(pr,'spacing');
    v=sp?+dxiA(sp,'val'):0;
    if(v&&pt>0&&Math.abs(v/20/pt)>=0.004) o.chs=Math.round(v/20/pt*1000)/1000;
    k=dxiFxKid(pr,'textOutline');
    if(k&&!dxiFxKid(k,'noFill')){
      c=dxiFxCol(dxiFxKid(k,'solidFill'),theme);
      v=len(k,'w');
      if(c&&v>0) o.tol={w:v,c:c.c};
    }
    k=dxiFxKid(pr,'shadow');
    if(k&&(c=dxiFxCol(k,theme))){
      o.tsh={ang:Math.round((+dxiFxA(k,'dir')||0)/6000)/10,d:len(k,'dist'),
        b:len(k,'blurRad'),a:Math.round(c.a*100)/100};
      if(!/^#0{6}$/.test(c.c)) o.tsh.c=c.c;
    }
    k=dxiFxKid(pr,'glow');
    if(k&&(c=dxiFxCol(k,theme))&&(v=len(k,'rad'))>0)
      o.tgl={b:v,a:Math.round(c.a*100)/100,c:c.c};
    /* a fill of the words: a gradient along a line, or the colour of one,
       or the first of any other gradient's */
    k=dxiFxKid(pr,'textFill');
    c='';
    if(k){
      var gf=dxiFxKid(k,'gradFill'),lin=dxiFxKid(gf,'lin'),s=[],
        g=dxiFxKid(gf,'gsLst'),q=g?g.firstElementChild:null;
      for(;q;q=q.nextElementSibling){
        v=q.localName==='gs'?dxiFxCol(q,theme):null;
        if(v) s.push([(+dxiFxA(q,'pos')||0)/1000,v.c]);
      }
      if(lin&&s.length>1) o.tgr={a:(+dxiFxA(lin,'ang')||0)/60000,
        s:tfxStops(s)};
      else c=(dxiFxCol(dxiFxKid(k,'solidFill'),theme)||{}).c
        ||(s.length?s[0][1]:'');
    }
    o=tfxOf(o);
    if(c) o.fill=c;
    return o;
  }
  /* a run's own, over its character style's */
  function dxiFxRun(pr,sty,env,pt){
    var out={},list=[],id=pr?dxiA(dxiKid(pr,'rStyle'),'val'):'',g=0;
    for(;id&&g<6&&sty.m[id];g++){list.unshift(sty.m[id].rpr);id=sty.m[id].based;}
    list.push(pr);
    list.forEach(function(q){
      var o=dxiFxOf(q,env.theme,pt,env.unit);
      Object.keys(o).forEach(function(k){out[k]=o[k];});});
    return out;
  }
