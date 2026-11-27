/* 57j2-word-lines.js: a logbook's line spacing, in Word's terms.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A line as tall in Word as here ----
     A line here is a multiple of the type's size (the running text 1.3 of
     it, a heading its own), and a paragraph's own spacing a multiple of
     1.2 of it. Word's "multiple" is of the font's single line, which is
     what its designer said: 1.22 of the size for Calibri, 1.15 for Times
     New Roman, 1.3 for IBM Plex Sans. So 1.3 written as 1.3 would be 22%
     taller in Calibri. What is written is the multiple that makes the line
     the height it has here, and what is read is turned back by the same
     number. A font's is the table's (the fonts the lists name, as Word 16
     draws them), or measured; a file that names no font is in Word's own,
     Times New Roman. */
  var DX_SINGLE={'calibri':1.2207,'georgia':1.1362,'consolas':1.1709,
    'arial':1.1499,'helvetica':1.1499,'verdana':1.2153,'tahoma':1.207,
    'trebuchet ms':1.1611,'times new roman':1.1499,'cambria':1.1724,
    'garamond':1.125,'segoe print':1.7651,'segoe ui':1.3301,
    'courier new':1.1328,'century gothic':1.2261,'comic sans ms':1.3936,
    'palatino linotype':1.3491,'book antiqua':1.2427,'aptos':1.2207,
    'ibm plex sans':1.3,'ibm plex serif':1.3,'ibm plex mono':1.3};
  var dxSingleMemo={};
  /* is a font on this machine? (its words are another width than each
     fallback's) */
  function dxHasFont(nm){
    var q='"'+String(nm).replace(/["\\]/g,'')+'"';
    try{
      var c=document.createElement('canvas').getContext('2d');
      var wide=function(x){c.font='72px '+x;
        return c.measureText('mmmiiilllWQ@#1').width;};
      return ['monospace','serif','sans-serif'].some(function(g){
        return Math.abs(wide(q+','+g)-wide(g))>0.5;});
    }catch(e){return false;}
  }
  function dxSingle(font){
    var nm=String(font||'Times New Roman'),f=nm.toLowerCase();
    if(DX_SINGLE[f]) return DX_SINGLE[f];
    if(dxSingleMemo[f]) return dxSingleMemo[f];
    var v=0,q='"'+nm.replace(/["\\]/g,'')+'"';
    try{
      if(dxHasFont(nm)){
        var s=document.createElement('div');
        s.textContent='Hxg';
        s.style.cssText='position:absolute;left:-9999px;top:0;margin:0;padding:0;'
          +'border:0;white-space:nowrap;visibility:hidden';
        s.style.font='500px '+q;
        s.style.lineHeight='normal';
        document.body.appendChild(s);
        v=s.getBoundingClientRect().height/500;
        s.remove();
      }
    }catch(e){v=0;}
    return (dxSingleMemo[f]=(v>0.6&&v<3)?Math.round(v*10000)/10000:1.2);
  }
  /* what a line of each paragraph style is here, of its size (deck.css);
     every other is the running text's */
  var LB_ST_LH={title:1.15,subtitle:1.25,h1:1.2,h2:1.25,h3:1.3,pre:1.45};
  /* a line of `lh` of the size, as Word's number for it in `font` */
  function dxLineN(lh,font){return Math.max(12,Math.round(240*lh/dxSingle(font)));}
  function dxLine(lh,font){
    return ' w:line="'+dxLineN(lh,font)+'" w:lineRule="auto"';
  }
  /* Word's own numbers for its own menu: the same numbers here */
  var DXI_ROUND={240:1,276:1.15,360:1.5,480:2,600:2.5,720:3};
  /* a paragraph's own spacing (never one of those numbers by accident) */
  function dxParaLine(lh,font){
    var n=dxLineN(paraLh(lh)*1.2,font);
    if(DXI_ROUND[n]&&DXI_ROUND[n]!==paraLh(lh)) n++;
    return ' w:line="'+n+'" w:lineRule="auto"';
  }
  function dxStyleFont(st,body){
    var own=pres&&pres.tstyles&&pres.tstyles[st];
    if(own&&own.font) return fontPpt(own.font);
    return st==='pre'?'Consolas':body;
  }
  /* the font most of a paragraph's words are in, of the runs written */
  function dxMainFont(xml,def){
    var n={},all=0,best=def,m,
      re=/<w:r>(?:<w:rPr>([\s\S]*?)<\/w:rPr>)?([\s\S]*?)<\/w:r>/g;
    while((m=re.exec(String(xml||'')))){
      var f=/<w:rFonts w:ascii="([^"]*)"/.exec(m[1]||''),
        t=String(m[2]).replace(/<[^>]*>/g,'').length;
      f=f?f[1]:def;
      n[f]=(n[f]||0)+t;all+=t;
    }
    Object.keys(n).forEach(function(f){if(n[f]*2>all) best=f;});
    return best;
  }
  /* ---- and read --------------------------------------------------------- */
  function dxiFontOf(rpr,theme){
    var rf=rpr&&dxiKid(rpr,'rFonts');
    if(!rf) return '';
    var th=dxiA(rf,'asciiTheme')||dxiA(rf,'hAnsiTheme');
    if(th) return theme[/^major/.test(th)?'major':'minor']||'';
    return dxiA(rf,'ascii')||dxiA(rf,'hAnsi')||'';
  }
  /* the fonts a Word file says: its own, and each paragraph style's */
  function dxiFonts(z){
    var out={base:'',st:{},theme:{}},th=dxiXml(z,'word/theme/theme1.xml'),
      doc=dxiXml(z,'word/styles.xml');
    if(th) ['major','minor'].forEach(function(k){
      var f=th.getElementsByTagNameNS(
        'http://schemas.openxmlformats.org/drawingml/2006/main',k+'Font')[0];
      var l=f&&f.getElementsByTagNameNS(
        'http://schemas.openxmlformats.org/drawingml/2006/main','latin')[0];
      if(l) out.theme[k]=l.getAttribute('typeface')||'';
    });
    if(!doc) return out;
    var rd=doc.getElementsByTagNameNS(DXI_W,'rPrDefault')[0];
    out.base=dxiFontOf(rd&&dxiKid(rd,'rPr'),out.theme);
    dxiKids(doc.documentElement,'style').forEach(function(s){
      var id=dxiA(s,'styleId');
      if(!id||dxiA(s,'type')!=='paragraph') return;
      out.st[id]={f:dxiFontOf(dxiKid(s,'rPr'),out.theme),
        on:dxiA(dxiKid(s,'basedOn'),'val')||''};
      if(dxiA(s,'default')==='1') out.def=id;
    });
    return out;
  }
  /* a paragraph's own line spacing (0: it says none) */
  function dxiLine(ppr,pe,fonts){
    var sp=dxiKid(ppr,'spacing'),ln=sp?dxiA(sp,'line'):null,
      lr=sp?dxiA(sp,'lineRule'):'';
    if(ln==null||(lr&&lr!=='auto')||!(+ln>120)) return 0;
    if(DXI_ROUND[+ln]) return DXI_ROUND[+ln];
    if(+ln===259) return 0;        /* Word's own, said again */
    var font='',id=dxiA(dxiKid(ppr,'pStyle'),'val')||fonts.def||'';
    for(var g=0;!font&&id&&g<9&&fonts.st[id];g++){
      font=fonts.st[id].f;id=fonts.st[id].on;}
    font=font||fonts.base;
    /* ...or the one most of its words are in */
    var n={},all=0,best=font;
    Array.prototype.forEach.call(pe.getElementsByTagNameNS(DXI_W,'r'),function(r){
      var t=0;
      dxiKids(r,'t').forEach(function(x){t+=x.textContent.length;});
      var f=dxiFontOf(dxiKid(r,'rPr'),fonts.theme)||font;
      n[f]=(n[f]||0)+t;all+=t;
    });
    Object.keys(n).forEach(function(f){if(n[f]*2>all) best=f;});
    return paraLh(+ln/240*dxSingle(best)/1.2);
  }
  /* ---- A Word file's ordinary paragraph ----
     Its font, size, line spacing and the room after it, as the style every
     paragraph starts from says, and the document under it: the logbook's
     running text has those. What another style says is each paragraph's
     own, where it is something else. */
  function dxiNormal(sty,fonts,base){
    function said(sid,attr){
      for(var g=0;sid&&g<9&&sty.m[sid];g++){
        var sp=dxiKid(sty.m[sid].ppr,'spacing'),v=sp?dxiA(sp,attr):null;
        if(v!=null) return {v:v,sp:sp,ppr:sty.m[sid].ppr};
        sid=sty.m[sid].based;
      }
      sp=dxiKid(sty.ppr,'spacing');v=sp?dxiA(sp,attr):null;
      return v!=null?{v:v,sp:sp,ppr:sty.ppr}:null;
    }
    function styleFont(sid){
      for(var g=0;sid&&g<9&&sty.m[sid];g++){
        var f=dxiFontOf(sty.m[sid].rpr,fonts.theme);
        if(f) return f;
        sid=sty.m[sid].based;
      }
      return '';
    }
    var low=function(x){return String(x||'').trim().toLowerCase();};
    var font=styleFont(sty.def)||fonts.base||'',
      /* the font a logbook has without being told */
      own=low(String(getComputedStyle(document.documentElement)
        .getPropertyValue('--sans')||'').split(',')[0].replace(/["']/g,'')),
      line=said(sty.def,'line'),after=said(sty.def,'after'),
      any=Object.keys(sty.m).length>0;
    function key(x){return x?x.v+'/'+(dxiA(x.sp,'lineRule')||'auto'):'';}
    function usable(f){
      return !!f&&/^[A-Za-z0-9 _.'-]{1,60}$/.test(f)
        &&!/^(symbol|wingdings|webdings|zapfdingbats|cambria math)/i.test(f);
    }
    return {
      /* a run's font, as ours; '' where it is the running text's */
      fontId:function(f){
        return usable(f)&&low(f)!==low(font)?pptFontId(f):'';},
      charFont:function(id){return id&&sty.m[id]?styleFont(id):'';},
      paraFont:function(sid){return sid===sty.def?'':styleFont(sid);},
      /* the size, in points, a style's words are (0: the file's) */
      paraSize:function(sid){
        for(var g=0;sid&&g<9&&sty.m[sid];g++){
          var z=+dxiA(dxiKid(sty.m[sid].rpr,'sz'),'val');
          if(z>0) return z/2;
          sid=sty.m[sid].based;
        }
        return 0;
      },
      /* what a paragraph's style says that an ordinary one's does not */
      style:function(at,sid,ppr,pe){
        if(sid===sty.def||!sty.m[sid]) return;
        var sp=dxiKid(ppr,'spacing'),ln=said(sid,'line'),n;
        if((!sp||dxiA(sp,'line')==null)&&ln&&key(ln)!==key(line)){
          n=dxiLine(ln.ppr,pe,fonts);
          if(n) at.lh=n;
        }
        [['before','sb'],['after','sa']].forEach(function(e){
          if(at[e[1]]!=null) return;
          var x=said(sid,e[0]),d=said(sty.def,e[0]);
          if((x?x.v:'0')!==(d?d.v:'0')) at[e[1]]=Math.round(+(x?x.v:0)/2)/10;
        });
      },
      /* the running text itself; `hmm` the page's height */
      box:function(a,hmm){
        var id=usable(font)&&low(font)!==own?pptFontId(font):'',
          size=base/(hmm/25.4*72)*100,one=dxSingle(font),lh=one,r;
        if(id) a.font=id;
        if(base>=5&&base<=48&&Math.abs(size-LB_SIZE)>0.012)
          a.size=Math.round(size*1000)/1000;
        if(!any) return;
        r=line?dxiA(line.sp,'lineRule'):'';
        if(line&&(!r||r==='auto')) lh=+line.v/240*one;
        else if(line) lh=r==='exact'?+line.v/20/base
          :Math.max(one,+line.v/20/base);
        if(lh>=0.8&&lh<=4&&Math.abs(lh-LB_LH)>0.012)
          a.lh=Math.round(lh*1000)/1000;
        r=(after?+after.v:0)/20/base;
        if(r>=0&&r<=6&&Math.abs(r-LB_PAFT)>0.02) a.paft=Math.round(r*1000)/1000;
      }
    };
  }
