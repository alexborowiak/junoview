/* 57u-logbook-docx-draw.js: what Word draws, opened in a logbook.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A Word file's drawings, equations and page ----
     Read in the page itself, as 57s does:
       - A floating picture (wp:anchor) lands where Word put it: across
         from its paragraph's page, at Word's offset or alignment from the
         page, the margins or the paragraph, with Word's wrapping (Square
         on both sides, one side or the larger, Tight and Through as
         Square, Top and bottom, Behind and In front of text). Its page is
         only known once the words are laid out, so the import keeps where
         it is anchored (lbDxPend) and lbDxPlace puts it there after each
         section's first layout (lbDocxSettleAll).
       - A shape or text box drawn in Word (wps:wsp) becomes the editor's
         own: a rectangle, an ellipse and the other preset outlines as a
         shape with its fill and line, a straight line or connector as a
         line, a text box as a text box with its words, fill and wrap.
       - A chart becomes a native chart from the numbers Word keeps with it
         (57j3-logbook-charts.js).
       - An equation (Office Math, m:oMath) becomes LaTeX between $ signs
         ($$ for one on its own line), which the logbook typesets:
         fractions, scripts, roots, delimiters, sums and integrals,
         functions, accents, bars, matrices and equation arrays, and the
         Greek letters and operators by name.
       - A US Letter page comes in as Letter; any other size as the nearest
         of A4 and Letter, said in the question.
     Still listed as left out: a group of shapes, SmartArt, old-style VML
     drawings, a picture in a format a browser cannot show. */
  var DXU_WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing';
  var DXU_A='http://schemas.openxmlformats.org/drawingml/2006/main';
  var DXU_WPS='http://schemas.microsoft.com/office/word/2010/wordprocessingShape';
  var DXU_C='http://schemas.openxmlformats.org/drawingml/2006/chart';
  var DXU_M='http://schemas.openxmlformats.org/officeDocument/2006/math';
  /* the floating things of the file just read, by object id: their
     paragraph and Word's place for them, for lbDxPlace */
  var lbDxPend=null;
  function dxuNs(el,ns,name){
    return el?Array.prototype.slice.call(el.getElementsByTagNameNS(ns,name)):[];
  }
  function dxuKid(el,ns,name){
    if(!el) return null;
    for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(c.localName===name&&(!ns||c.namespaceURI===ns)) return c;
    return null;
  }
  function dxuKids(el,name){
    var o=[];
    if(el) for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(!name||c.localName===name) o.push(c);
    return o;
  }
  /* the page a Word file's size names: A4 or Letter, either way round */
  var DXU_PAGES=[['a4',210,297],['lt',215.9,279.4]];
  function dxuPage(wmm,hmm){
    var land=wmm>hmm,s=Math.min(wmm,hmm),l=Math.max(wmm,hmm),best=null,bd=Infinity;
    DXU_PAGES.forEach(function(p){
      var d=Math.abs(s-p[1])+Math.abs(l-p[2]);
      if(d<bd){bd=d;best=p;}
    });
    return {id:best[0]+(land?'l':'p'),off:bd>8,
      w:land?best[2]:best[1],h:land?best[1]:best[2],
      label:(best[0]==='lt'?'Letter':'A4')+(land?' landscape':' portrait')};
  }
  /* a colour Word names (srgbClr, or a scheme colour it cannot resolve
     here, which is left to the editor's own) */
  function dxuColour(el){
    var c=el&&dxuNs(el,DXU_A,'srgbClr')[0];
    var v=c?String(c.getAttribute('val')||''):'';
    return /^[0-9a-f]{6}$/i.test(v)?'#'+v.toLowerCase():'';
  }
  /* ---- where a floating thing is: Word's anchor, read ------------------- */
  /* frames in mm: [start, end] of what an offset or alignment is from */
  function dxuFrame(rel,horiz,cx){
    var m=cx.lbm||{t:25.4,r:25.4,b:25.4,l:25.4};
    if(horiz){
      if(rel==='page') return [0,cx.pw];
      if(rel==='leftMargin'||rel==='insideMargin') return [0,m.l];
      if(rel==='rightMargin'||rel==='outsideMargin') return [cx.pw-m.r,cx.pw];
      return [m.l,cx.pw-m.r];          /* margin, column, character */
    }
    if(rel==='page') return [0,cx.ph];
    if(rel==='topMargin'||rel==='insideMargin') return [0,m.t];
    if(rel==='bottomMargin'||rel==='outsideMargin') return [cx.ph-m.b,cx.ph];
    return [m.t,cx.ph-m.b];            /* margin (paragraph and line: later) */
  }
  function dxuPos(anchor,horiz,size,cx){
    var p=dxuKid(anchor,DXU_WP,horiz?'positionH':'positionV');
    var rel=p?String(p.getAttribute('relativeFrom')||''):'';
    var off=dxuKid(p,DXU_WP,'posOffset'),al=dxuKid(p,DXU_WP,'align');
    var o={rel:rel,off:off?(+off.textContent||0)/DX_EMU_MM:null,
      al:al?String(al.textContent||''):''};
    /* paragraph and line are known only once the words are laid out */
    o.para=!horiz&&(rel==='paragraph'||rel==='line');
    var f=dxuFrame(rel,horiz,cx);
    if(o.para) f=[0,cx.ph];
    var at;
    if(o.off!=null) at=f[0]+o.off;
    else if(o.al==='right'||o.al==='bottom'||o.al==='outside') at=f[1]-size;
    else if(o.al==='center') at=(f[0]+f[1]-size)/2;
    else at=f[0];
    o.mm=at;
    return o;
  }
  /* Word's wrapping, as a logbook's (a.wrap, a.wside) */
  function dxuWrap(anchor){
    var w={wrap:'square'};
    var sq=dxuKid(anchor,DXU_WP,'wrapSquare')||dxuKid(anchor,DXU_WP,'wrapTight')
      ||dxuKid(anchor,DXU_WP,'wrapThrough');
    if(sq){
      var t=String(sq.getAttribute('wrapText')||'bothSides');
      if(t==='left') w.wside='l';
      else if(t==='right') w.wside='r';
      else if(t==='largest') w.wside='big';
      return w;
    }
    if(dxuKid(anchor,DXU_WP,'wrapTopAndBottom')) return {wrap:'tb'};
    if(dxuKid(anchor,DXU_WP,'wrapNone'))
      return {wrap:anchor.getAttribute('behindDoc')==='1'?'behind':'front'};
    return w;
  }
  /* a floating thing's box and wrap, on its section's first page for
     now, and where its paragraph will put it (lbDxPend) */
  function dxuPlace(a,anchor,wmm,hmm,cx){
    var H=dxuPos(anchor,true,wmm,cx),V=dxuPos(anchor,false,hmm,cx);
    var x=Math.max(0,Math.min(cx.pw-Math.min(wmm,cx.pw),H.mm));
    var y=V.para?((cx.lbm&&cx.lbm.t)||25.4)+(V.off||0):V.mm;
    y=Math.max(0,Math.min(cx.ph-Math.min(hmm,cx.ph),y));
    a.x=Math.round(x/cx.pw*100*1000)/1000;
    a.y=Math.round(y/cx.ph*100*1000)/1000;
    var w=dxuWrap(anchor);
    a.wrap=w.wrap;
    if(w.wside) a.wside=w.wside;
    /* until it is on its page it moves no words: the page it belongs on
       is found from where its paragraph falls, and a picture already
       wrapping words on the first page would have pushed that paragraph
       down (lbDxPlace gives the wrap back) */
    if(cx.pend){
      cx.pend.push({oid:a.oid,sec:cx.sec(),pi:cx.pi(),v:V,hmm:hmm,
        wrap:w.wrap,wside:w.wside||''});
      a.wrap='front';delete a.wside;
    }
    return a;
  }
  /* ---- a shape or text box Word drew ------------------------------------ */
  /* Word's shapes are PowerPoint's presets, and so are the editor's
     (13-shapes.js), with the values their handles were left at */
  function dxuAdj(geom){
    var out={};
    (geom?dxuNs(geom,DXU_A,'gd'):[]).forEach(function(g){
      var m=/^val (-?\d+)$/.exec(String(g.getAttribute('fmla')||''));
      if(m) out[String(g.getAttribute('name')||'')]=+m[1];});
    return out;
  }
  /* a line's width in the editor's units (720 is a page's height) */
  function dxuSw(ln,cx){
    var w=ln?+ln.getAttribute('w')||0:0;
    var pt=w?w/12700:0.75;
    return Math.max(0.5,Math.round(pt/(cx.ph/25.4*72)*SW_REF_H*10)/10);
  }
  function dxuShape(wsp,anchor,wmm,hmm,cx){
    var sp=dxuKid(wsp,DXU_WPS,'spPr');
    var geom=sp&&dxuNs(sp,DXU_A,'prstGeom')[0];
    var prst=geom?String(geom.getAttribute('prst')||'rect'):'rect';
    var ln=sp&&dxuKid(sp,DXU_A,'ln');
    var noLine=!!(ln&&dxuKid(ln,DXU_A,'noFill'));
    var fillEl=sp&&dxuKid(sp,DXU_A,'solidFill');
    var noFill=!!(sp&&dxuKid(sp,DXU_A,'noFill'));
    var lineCol=ln?dxuColour(dxuKid(ln,DXU_A,'solidFill')):'';
    /* the style's colours when the shape names none (Word's default
       blue shape) */
    var style=dxuKid(wsp,DXU_WPS,'style');
    var fillDef=style?dxuColour(dxuKid(style,DXU_A,'fillRef')):'';
    var lineDef=style?dxuColour(dxuKid(style,DXU_A,'lnRef')):'';
    var oid='d'+Date.now().toString(36)+(cx.n());
    /* a straight line or connector is a line */
    if(/^(line|straightConnector1|bentConnector\d|curvedConnector\d)$/.test(prst)){
      var xf=sp&&dxuKid(sp,DXU_A,'xfrm');
      var fh=xf&&xf.getAttribute('flipH')==='1',fv=xf&&xf.getAttribute('flipV')==='1';
      var box={oid:oid};
      if(anchor) dxuPlace(box,anchor,wmm,hmm,cx);
      else{box.x=((cx.lbm&&cx.lbm.l)||25.4)/cx.pw*100;box.y=((cx.lbm&&cx.lbm.t)||25.4)/cx.ph*100;}
      var w=wmm/cx.pw*100,h=hmm/cx.ph*100;
      var x1=fh?box.x+w:box.x,x2=fh?box.x:box.x+w;
      var y1=fv?box.y+h:box.y,y2=fv?box.y:box.y+h;
      var tail=ln&&dxuKid(ln,DXU_A,'tailEnd'),head=ln&&dxuKid(ln,DXU_A,'headEnd');
      var HD={triangle:'triangle',stealth:'stealth',arrow:'open',diamond:'diamond',oval:'oval'};
      var a1={k:'arrow',x1:x1,y1:y1,x2:x2,y2:y2,oid:oid,
        color:lineCol||lineDef||'#000000',sw:dxuSw(ln,cx),
        head:HD[tail&&tail.getAttribute('type')]||'none',
        tail:HD[head&&head.getAttribute('type')]||'none',hsz:'md'};
      if(/^curved/.test(prst)) a1.curve=1;
      return a1;
    }
    var a={oid:oid,w:Math.round(wmm/cx.pw*100*1000)/1000,
      h:Math.round(hmm/cx.ph*100*1000)/1000};
    if(anchor) dxuPlace(a,anchor,wmm,hmm,cx);
    else{
      a.x=((cx.lbm&&cx.lbm.l)||25.4)/cx.pw*100;
      a.y=((cx.lbm&&cx.lbm.t)||25.4)/cx.ph*100;
      a.wrap='front';
      if(cx.pend) cx.pend.push({oid:oid,sec:cx.sec(),pi:cx.pi(),
        v:{para:true,off:0},hmm:hmm,wrap:'square',wside:''});
    }
    var fill=noFill?'':(dxuColour(fillEl)||fillDef);
    /* a text box: its words, its fill */
    var tb=dxuKid(wsp,DXU_WPS,'txbx');
    var tc=tb&&dxuNs(tb,DX_W,'txbxContent')[0];
    if(tc){
      var ps=[];
      dxuKids(tc,'p').forEach(function(p){
        cx.paragraph(p).forEach(function(q){if(!q.obj) ps.push(q);});
      });
      var words=parasText(ps);
      if(words.trim()||(prst==='rect'&&!fill)){
        a.k='text';
        a.text=words;
        if(!parasPlain(ps)) a.html=parasHtml(ps);
        a.size=Math.round(cx.base/(cx.ph/25.4*72)*100*1000)/1000;
        /* words in a shape are the shape's own */
        var sid=prst!=='rect'&&!!words.trim()&&shpFromPrst(prst);
        if(sid){
          a.shape=sid;a.fh=a.h;delete a.h;
          a.bg=0;a.va='m';a.align='center';
          if(fill){a.fill=1;a.fillc=fill;}
          if(noLine) a.bdc='none';
          else {a.bdc=lineCol||lineDef||'#000000';a.bw=dxuSw(ln,cx);}
          var ad=shpAdjNorm(sid,dxuAdj(geom));
          if(ad) a.adj=ad;
        } else if(fill) a.bgc=fill;
        cx.nObj++;
        return a;
      }
    }
    a.k='rect';
    a.shape=shpFromPrst(prst)||'rect';
    if(!shpFromPrst(prst)) cx.lose('shape drawn as a rectangle ('+prst+')');
    var adj=shpAdjNorm(a.shape,dxuAdj(geom));
    if(adj) a.adj=adj;
    a.color=noLine?'':(lineCol||lineDef||'#000000');
    a.sw=noLine?0.5:dxuSw(ln,cx);
    if(fill){a.fill=1;a.fillc=fill;}
    if(noLine) a.color=fill||'#000000';
    cx.nObj++;
    return a;
  }
  /* ---- a chart, from the numbers Word keeps with it --------------------- */
  function dxuCache(el){
    var c=el&&(dxuNs(el,DXU_C,'strCache')[0]||dxuNs(el,DXU_C,'numCache')[0]
      ||dxuNs(el,DXU_C,'strLit')[0]||dxuNs(el,DXU_C,'numLit')[0]);
    if(!c) return [];
    var pc=dxuKid(c,DXU_C,'ptCount');
    var n=pc?(+pc.getAttribute('val')||0):0;
    var out=[];
    dxuKids(c,'pt').forEach(function(pt){
      var i=+pt.getAttribute('idx')||0,v=dxuKid(pt,DXU_C,'v');
      out[i]=v?v.textContent:'';
    });
    for(var i=0;i<Math.max(n,out.length);i++) if(out[i]==null) out[i]='';
    return out;
  }
  /* ---- Office Math as LaTeX ------------------------------------------- */
  var DXU_SYM={'α':'\\alpha','β':'\\beta','γ':'\\gamma','δ':'\\delta',
    'ε':'\\epsilon','ϵ':'\\epsilon','ζ':'\\zeta','η':'\\eta','θ':'\\theta',
    'ϑ':'\\vartheta','ι':'\\iota','κ':'\\kappa','λ':'\\lambda','μ':'\\mu',
    'ν':'\\nu','ξ':'\\xi','π':'\\pi','ρ':'\\rho','σ':'\\sigma','ς':'\\varsigma',
    'τ':'\\tau','υ':'\\upsilon','φ':'\\phi','ϕ':'\\phi','χ':'\\chi','ψ':'\\psi',
    'ω':'\\omega','Γ':'\\Gamma','Δ':'\\Delta','Θ':'\\Theta','Λ':'\\Lambda',
    'Ξ':'\\Xi','Π':'\\Pi','Σ':'\\Sigma','Υ':'\\Upsilon','Φ':'\\Phi','Ψ':'\\Psi',
    'Ω':'\\Omega','×':'\\times','÷':'\\div','±':'\\pm','∓':'\\mp','≤':'\\leq',
    '≥':'\\geq','≠':'\\neq','≈':'\\approx','≡':'\\equiv','∼':'\\sim',
    '≃':'\\simeq','∝':'\\propto','∞':'\\infty','∂':'\\partial','∇':'\\nabla',
    '→':'\\to','←':'\\leftarrow','↔':'\\leftrightarrow','⇒':'\\Rightarrow',
    '⇐':'\\Leftarrow','⇔':'\\Leftrightarrow','∈':'\\in','∉':'\\notin',
    '∋':'\\ni','⊂':'\\subset','⊃':'\\supset','⊆':'\\subseteq','⊇':'\\supseteq',
    '∪':'\\cup','∩':'\\cap','∅':'\\emptyset','∀':'\\forall','∃':'\\exists',
    '¬':'\\neg','∧':'\\wedge','∨':'\\vee','·':'\\cdot','⋅':'\\cdot','∘':'\\circ',
    '…':'\\ldots','⋯':'\\cdots','⋮':'\\vdots','⋱':'\\ddots','′':"'",'″':"''",
    '°':'^{\\circ}','ℏ':'\\hbar','ℓ':'\\ell','∠':'\\angle','⊥':'\\perp',
    '∥':'\\parallel','⊗':'\\otimes','⊕':'\\oplus','√':'\\surd','−':'-',
    '∗':'*','⟨':'\\langle','⟩':'\\rangle','‖':'\\|','ℝ':'\\mathbb{R}',
    'ℕ':'\\mathbb{N}','ℤ':'\\mathbb{Z}','ℚ':'\\mathbb{Q}','ℂ':'\\mathbb{C}'};
  var DXU_NARY={'∑':'\\sum','∏':'\\prod','∐':'\\coprod','∫':'\\int','∬':'\\iint',
    '∭':'\\iiint','∮':'\\oint','⋃':'\\bigcup','⋂':'\\bigcap','⋁':'\\bigvee',
    '⋀':'\\bigwedge'};
  var DXU_ACC={'\u0302':'\\hat','\u0303':'\\tilde','\u0307':'\\dot','\u0308':'\\ddot',
    '\u20d7':'\\vec','\u0304':'\\bar','\u0305':'\\bar','\u0301':'\\acute',
    '\u0300':'\\grave','\u030c':'\\check','\u0306':'\\breve'};
  var DXU_FN={sin:1,cos:1,tan:1,cot:1,sec:1,csc:1,sinh:1,cosh:1,tanh:1,
    arcsin:1,arccos:1,arctan:1,log:1,ln:1,exp:1,lim:1,max:1,min:1,sup:1,
    inf:1,det:1,dim:1,ker:1,deg:1,gcd:1,arg:1,lg:1};
  /* The letters PowerPoint writes its maths in (and Word some): 𝑥 is an
     italic x, 𝐯 a bold v, ℒ a script L. One letter as {c, v}: the letter
     itself, and the command its hand is (an italic one is TeX's own). */
  var DXU_HANDS=[[0x1d400,52,'mathbf'],[0x1d434,52,''],[0x1d468,52,'boldsymbol'],
    [0x1d49c,52,'mathcal'],[0x1d4d0,52,'mathcal'],[0x1d504,52,'mathfrak'],
    [0x1d538,52,'mathbb'],[0x1d56c,52,'mathfrak'],[0x1d5a0,52,'mathsf'],
    [0x1d5d4,52,'mathsf'],[0x1d608,52,'mathsf'],[0x1d63c,52,'mathsf'],
    [0x1d670,52,'mathtt'],[0x1d6a8,58,'boldsymbol'],[0x1d6e2,58,''],
    [0x1d71c,58,'boldsymbol'],[0x1d756,58,'boldsymbol'],[0x1d790,58,'boldsymbol'],
    [0x1d7ce,10,'mathbf'],[0x1d7d8,10,'mathbb'],[0x1d7e2,10,'mathsf'],
    [0x1d7ec,10,'mathsf'],[0x1d7f6,10,'mathtt']];
  var DXU_HOLES={'ℂ':'mathbb','ℍ':'mathbb','ℕ':'mathbb','ℙ':'mathbb','ℚ':'mathbb',
    'ℝ':'mathbb','ℤ':'mathbb','ℬ':'mathcal','ℰ':'mathcal','ℱ':'mathcal',
    'ℋ':'mathcal','ℐ':'mathcal','ℒ':'mathcal','ℳ':'mathcal','ℛ':'mathcal',
    'ℯ':'mathcal','ℊ':'mathcal','ℴ':'mathcal','ℭ':'mathfrak','ℌ':'mathfrak',
    'ℑ':'mathfrak','ℜ':'mathfrak','ℨ':'mathfrak','ℎ':''};
  function dxuLetter(ch){
    var cp=ch.codePointAt(0);
    if(DXU_HOLES[ch]!==undefined) return {c:ch.normalize('NFKC'),v:DXU_HOLES[ch]};
    if(cp<0x1d400||cp>0x1d7ff) return {c:ch,v:null};
    for(var i=0;i<DXU_HANDS.length;i++){
      var h=DXU_HANDS[i];
      if(cp>=h[0]&&cp<h[0]+h[1]) return {c:ch.normalize('NFKC'),v:h[2]};
    }
    return {c:ch.normalize('NFKC'),v:''};
  }
  /* the spaces Office writes in a formula, as TeX's */
  var DXU_SPACE={'\u2003':'\\quad ','\u2002':'\\enspace ','\u2005':'\\;',
    '\u205f':'\\:','\u2004':'\\;','\u2009':'\\,','\u200a':'\\,','\u2006':'\\,',
    '\u00a0':'\\ '};
  /* `hand`: the hand every letter of these words is in ('mathbf', 'mathrm'),
     unless a letter says its own. `amp`: a & here lines rows up. */
  function dxuTexText(s,hand,amp){
    var o='',run='',rv='';
    function flush(){
      if(!run) return;
      o+=rv?'\\'+rv+'{'+run+'}':run;
      run='';
    }
    Array.from(String(s)).forEach(function(ch,k,all){
      var L=dxuLetter(ch),t=DXU_SYM[L.c]||DXU_SYM[ch],nx=all[k+1]||'';
      if(L.v!==null&&DXU_SYM[ch]&&!L.v) t=DXU_SYM[ch];
      var letter=/[A-Za-z0-9]/.test(L.c),v=L.v!==null?L.v:(hand&&letter?hand:'');
      if(letter||(L.v&&t)){
        if(v!==rv){flush();rv=v;}
        run+=t&&!letter?t+' ':L.c;
        return;
      }
      flush();rv='';
      if(/[\u200b\u2061-\u2064\ufeff]/.test(ch)) return;
      if(DXU_SPACE[ch]) o+=DXU_SPACE[ch];
      else if(t) o+=t+(/[a-zA-Z]$/.test(t)&&/[A-Za-z\ud835]/.test(nx)?' ':'');
      else if(ch==='&'&&amp) o+=' & ';
      else if('{}#%&_$'.indexOf(ch)>=0) o+='\\'+ch;
      else if(ch==='\\') o+='\\backslash ';
      else if(ch==='^') o+='\\hat{}';
      else if(ch==='~') o+='\\sim ';
      else o+=ch;
    });
    flush();
    return o;
  }
  function dxuChr(pr,name,def){
    var c=pr&&dxuKid(pr,DXU_M,name);
    if(!c) return def;
    var v=c.getAttributeNS(DXU_M,'val');
    if(v==null) v=c.getAttribute('m:val');
    return v==null?def:v;
  }
  function dxuDelim(ch,left){
    if(ch==='') return '.';
    var M={'(':'(',')':')','[':'[',']':']','{':'\\{','}':'\\}','|':'|',
      '‖':'\\|','⟨':'\\langle','⟩':'\\rangle','⌊':'\\lfloor','⌋':'\\rfloor',
      '⌈':'\\lceil','⌉':'\\rceil'};
    return M[ch]||(left?'(':')');
  }
  /* what is being read: the colour its words are in, and whether a & lines
     rows up (inside an equation array) */
  var dxuAt={col:'',amp:0};
  function dxuColOf(r){
    /* a run's own colour, Word's or PowerPoint's, as RRGGBB */
    var c=r.getElementsByTagNameNS(DXU_A,'srgbClr')[0];
    if(c) return String(c.getAttribute('val')||'').toUpperCase();
    c=r.getElementsByTagNameNS(DXU_WP2,'color')[0];
    var v=c?String(c.getAttributeNS(DXU_WP2,'val')||''):'';
    return /^[0-9a-f]{6}$/i.test(v)?v.toUpperCase():'';
  }
  var DXU_WP2='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  var DXU_OVER={'\u23de':'\\overbrace','\u23df':'\\underbrace'};
  function dxuMath(el){
    if(!el) return '';
    var ln=el.localName,K=function(n){return dxuKid(el,DXU_M,n);};
    function all(n){return dxuMath(n);}
    function kids(n){
      var o='';
      if(n) dxuKids(n).forEach(function(c){
        var x=dxuMath(c);
        /* a command's name and the letter after it stay two things */
        if(/\\[A-Za-z]+$/.test(o)&&/^[A-Za-z]/.test(x)) o+=' ';
        o+=x;
      });
      return o;
    }
    function g(s){return '{'+s+'}';}
    function yes(v){return v==='1'||v==='on'||v==='true';}
    /* what a script is on: one letter or one symbol needs no braces */
    function on(s){
      s=String(s).trim();
      return /^(?:[A-Za-z0-9]|\\[A-Za-z]+|\\math[a-z]+\{[A-Za-z0-9]\})$/.test(s)?s:g(s);
    }
    /* rows lined up, and their numbers (dxuNumber) */
    function rows(es){
      var was=dxuAt.amp;dxuAt.amp=1;
      var out=es.map(function(e){return dxuMath(e);});
      dxuAt.amp=was;
      return out;
    }
    switch(ln){
      case 'oMathPara':
        return dxuKids(el,'oMath').map(dxuMath).join(' \\\\ ');
      case 'oMath':case 'e':case 'num':case 'den':case 'sub':case 'sup':
      case 'deg':case 'lim':case 'fName':
        return kids(el);
      case 'box':return kids(K('e'));
      case 'phant':{
        var sh=dxuChr(K('phantPr'),'show','1');
        return sh==='0'||sh==='off'?'\\phantom'+g(all(K('e'))):kids(K('e'));
      }
      case 'borderBox':{
        var bp=K('borderBoxPr'),body=all(K('e'));
        var hid=['Top','Bot','Left','Right'].filter(function(s){
          return yes(dxuChr(bp,'hide'+s,'0'));}).length;
        if(yes(dxuChr(bp,'strikeBLTR','0'))) body='\\cancel'+g(body);
        if(yes(dxuChr(bp,'strikeTLBR','0'))) body='\\bcancel'+g(body);
        return hid>=4?body:'\\boxed'+g(body);
      }
      case 'r':{
        var t='';
        dxuKids(el).forEach(function(c){
          if(c.localName==='t') t+=c.textContent;});
        var rp=K('rPr'),col=dxuColOf(el),x;
        if(!t.replace(/[\u200b\u2061-\u2064]/g,'')) return '';
        var sty=rp?dxuChr(rp,'sty',''):'',scr=rp?dxuChr(rp,'scr',''):'';
        var hand={'double-struck':'mathbb',script:'mathcal',fraktur:'mathfrak',
          'sans-serif':'mathsf',monospace:'mathtt'}[scr]
          ||(sty==='b'?'mathbf':sty==='bi'?'boldsymbol':sty==='p'?'mathrm':'');
        if(rp&&dxuKid(rp,DXU_M,'nor'))
          x='\\text{'+t.replace(/[{}\\]/g,'').replace(/([%#&_$])/g,'\\$1')+'}';
        else if(/^[A-Za-z]{2,}$/.test(t)&&DXU_FN[t]) x='\\'+t+' ';
        else if(hand==='mathrm'&&/^[A-Za-z]{2,}$/.test(t)) x='\\operatorname{'+t+'}';
        else x=dxuTexText(t,hand==='mathrm'&&!/[A-Za-z]/.test(t)?'':hand,dxuAt.amp);
        if(col&&dxuAt.col&&col!==dxuAt.col&&x!=='&')
          x='\\textcolor{#'+col+'}{'+x+'}';
        return x;
      }
      case 'f':{
        var ty=dxuChr(K('fPr'),'type','bar');
        var n2=all(K('num')),d=all(K('den'));
        if(ty==='lin'||ty==='skw') return n2+'/'+d;
        if(ty==='noBar') return '\\genfrac{}{}{0pt}{}'+g(n2)+g(d);
        return '\\frac'+g(n2)+g(d);
      }
      case 'sSup':{
        var sb0=all(K('e')),sp0=all(K('sup'));
        /* f' is a prime, not a raised one */
        if(/^'+$/.test(sp0)) return (/^[A-Za-z]$/.test(sb0)?sb0:g(sb0))+sp0;
        return on(sb0)+'^'+g(sp0);
      }
      case 'sSub': return on(all(K('e')))+'_'+g(all(K('sub')));
      case 'sSubSup': return on(all(K('e')))+'_'+g(all(K('sub')))+'^'+g(all(K('sup')));
      case 'sPre': return '{}_'+g(all(K('sub')))+'^'+g(all(K('sup')))+g(all(K('e')));
      case 'rad':{
        var hide=dxuChr(K('radPr'),'degHide','0');
        var dg=all(K('deg'));
        return (yes(hide)||!dg)?'\\sqrt'+g(all(K('e')))
          :'\\sqrt['+dg+']'+g(all(K('e')));
      }
      case 'd':{
        var dp=K('dPr');
        var b=dxuChr(dp,'begChr','('),en=dxuChr(dp,'endChr',')'),sep=dxuChr(dp,'sepChr','|');
        var de=dxuKids(el,'e');
        /* a { over rows with nothing after them is a case split */
        var one=de.length===1?dxuKids(de[0]):[];
        if(b==='{'&&en===''&&one.length===1&&/^(m|eqArr)$/.test(one[0].localName)){
          var cs=one[0].localName==='m'
            ?dxuKids(one[0],'mr').map(function(r){
              return dxuKids(r,'e').map(dxuMath).join(' & ');})
            :rows(dxuKids(one[0],'e'));
          return '\\begin{cases}'+cs.join(' \\\\ ')+'\\end{cases}';
        }
        /* a binomial: a fraction with no bar in brackets */
        if(b==='('&&en===')'&&one.length===1&&one[0].localName==='f'
           &&dxuChr(dxuKid(one[0],DXU_M,'fPr'),'type','bar')==='noBar')
          return '\\binom'+g(all(dxuKid(one[0],DXU_M,'num')))
            +g(all(dxuKid(one[0],DXU_M,'den')));
        if(one.length===1&&one[0].localName==='m'){
          var mx={'(':['pmatrix',')'],'[':['bmatrix',']'],'|':['vmatrix','|'],
            '‖':['Vmatrix','‖']}[b];
          if(mx&&mx[1]===en) return dxuMatrix(one[0],mx[0]);
        }
        var es=de.map(dxuMath);
        return '\\left'+dxuDelim(b,true)+' '+es.join(' \\middle'+(sep==='|'?'|'
          :sep==='‖'?'\\|':dxuDelim(sep,false))+' ')+' \\right'+dxuDelim(en,false);
      }
      case 'nary':{
        var np=K('naryPr');
        var ch=dxuChr(np,'chr','∫');
        var op=DXU_NARY[ch]||dxuTexText(ch);
        var sb=all(K('sub')),sp2=all(K('sup'));
        var ll=dxuChr(np,'limLoc','');
        var s=op+(ll==='undOvr'&&/int/.test(op)?'\\limits':'');
        if(sb&&!yes(dxuChr(np,'subHide','0'))) s+='_'+g(sb);
        if(sp2&&!yes(dxuChr(np,'supHide','0'))) s+='^'+g(sp2);
        var ne=all(K('e'));
        return s+(ne?' '+ne:'');
      }
      case 'func':{
        var fn=kids(K('fName')).trim();
        var bare=fn.replace(/^\\/,'').replace(/\s+$/,'');
        var head=DXU_FN[bare]?'\\'+bare:(/^\\[a-z]+/.test(fn)?fn:'\\operatorname{'+fn+'}');
        return head+' '+g(all(K('e')));
      }
      case 'acc':{
        var ac=dxuChr(K('accPr'),'chr','\u0302'),ae=all(K('e'));
        var am=DXU_ACC[ac]||'\\hat';
        if(/^\\(hat|tilde)$/.test(am)&&ae.replace(/\\[a-z]+|[{}\s]/g,'').length>1)
          am='\\wide'+am.slice(1);
        return am+g(ae);
      }
      case 'bar':
        return (dxuChr(K('barPr'),'pos','bot')==='top'?'\\overline':'\\underline')
          +g(all(K('e')));
      case 'groupChr':{
        var gc=dxuChr(K('groupChrPr'),'chr','\u23df'),ge=all(K('e'));
        if(DXU_OVER[gc]) return DXU_OVER[gc]+g(ge);
        var top=dxuChr(K('groupChrPr'),'pos','bot')==='top';
        return (top?'\\overset':'\\underset')+g(dxuTexText(gc))+g(ge);
      }
      case 'limLow':{
        var base=all(K('e')),lo=all(K('lim'));
        if(/^\\(lim|max|min|sup|inf|det|gcd)$/.test(base.trim())) return base.trim()+'_'+g(lo);
        if(/^\\underbrace/.test(base)) return base+'_'+g(lo);
        if(/^\\operatorname\{/.test(base)) return base.replace('\\operatorname','\\operatorname*')+'_'+g(lo);
        return '\\underset'+g(lo)+g(base);
      }
      case 'limUpp':{
        var ub=all(K('e')),up=all(K('lim'));
        return /^\\overbrace/.test(ub)?ub+'^'+g(up):'\\overset'+g(up)+g(ub);
      }
      case 'eqArr':{
        var es2=rows(dxuKids(el,'e'));
        if(es2.length===1&&es2[0].indexOf(' & ')<0) return es2[0];
        return '\\begin{'+(es2.some(function(x){return x.indexOf(' & ')>=0;})
          ?'aligned':'gathered')+'}'+es2.join(' \\\\ ')+'\\end{'
          +(es2.some(function(x){return x.indexOf(' & ')>=0;})?'aligned':'gathered')+'}';
      }
      case 'm':return dxuMatrix(el,'matrix');
      default:
        /* a property, a control's look: nothing to say */
        if(/Pr$/.test(ln)) return '';
        return kids(el);
    }
  }
  function dxuMatrix(el,env){
    return '\\begin{'+env+'}'+dxuKids(el,'mr').map(function(r){
      return dxuKids(r,'e').map(dxuMath).join(' & ');}).join(' \\\\ ')
      +'\\end{'+env+'}';
  }
  /* A numbered equation, as Word and PowerPoint keep one typed after a #:
     an equation array told to spread out (maxDist), each numbered row its
     formula, a # and its number. {no: the number, rows: [{e, no}]}, or
     null. The numbers are taken out of the array (a copy): they are
     counted here. */
  function dxuNumber(el){
    var m=el.localName==='oMathPara'?dxuKid(el,DXU_M,'oMath'):el;
    var ks=m?dxuKids(m).filter(function(c){return !/Pr$/.test(c.localName);}):[];
    var arr=ks.length===1&&ks[0].localName==='eqArr'?ks[0]:null;
    if(!arr||!/^(1|on|true)$/.test(dxuChr(dxuKid(arr,DXU_M,'eqArrPr'),'maxDist','0')))
      return null;
    var any=false,rs=dxuKids(arr,'e').map(function(e){
      var c=e.cloneNode(true),cut=-1,no='',ch=[].slice.call(c.children);
      ch.forEach(function(x,i){
        if(cut>=0){no+=x.textContent;return;}
        if(x.localName!=='r') return;
        var t=x.textContent,h=t.indexOf('#');
        if(h<0) return;
        cut=i;no=t.slice(h+1);
        var tx=dxuKids(x,'t');
        if(t.slice(0,h)) tx.forEach(function(y,q){y.textContent=q?'':t.slice(0,h);});
        else cut=i-0.5;
      });
      ch.forEach(function(x,i){if(cut!==-1&&i>cut) c.removeChild(x);});
      if(cut!==-1) any=true;
      /* m:d's brackets are its own, not words: a number in one is the number */
      return {e:c,no:cut!==-1?(no.replace(/[()[\]\s]/g,'')||'?'):''};
    });
    return any?{rows:rs,no:rs[0].no}:null;
  }
  /* an equation's place in the words: inline between $, a display one
     between $$. `num`, when given, is told whether the equation is numbered
     (num.eqn); one of several numbered rows has a label on each. */
  function dxuEquation(el,num){
    var was=dxuAt,first=el.getElementsByTagNameNS(DXU_M,'r')[0];
    dxuAt={col:first?dxuColOf(first):'',amp:0};
    var tex='',disp=el.localName==='oMathPara',n=dxuNumber(el);
    try{
      if(n&&n.rows.length>1){
        dxuAt.amp=1;
        var names=(num&&num.lines)||[];
        tex='\\begin{align}'+n.rows.map(function(r){
          return dxuMath(r.e).trim()+(r.no?' \\label{'+(names.shift()||('eq:'
            +r.no.replace(/[^A-Za-z0-9.-]/g,'')))+'}':' \\nonumber');
        }).join(' \\\\ ')+'\\end{align}';
      } else if(n){
        tex=dxuMath(n.rows[0].e);
        if(num) num.eqn=1;
      } else tex=dxuMath(el);
    }finally{dxuAt=was;}
    tex=tex.replace(/\s+/g,' ').trim();
    if(!tex) return '';
    return disp||n?'$$'+tex+'$$':'$'+tex+'$';
  }
  /* a content control's contents; one of ours says an equation's label on
     its tag (omDocx) */
  function dxuLabelled(c,st){
    var tg=dxiKid(dxiKid(c,'sdtPr')||c,'tag'),tv=tg?String(dxiA(tg,'val')||''):'';
    if(tv.indexOf('junoview.label ')===0&&PARA_LBL.test(tv.slice(15)))
      st.lbl=tv.slice(15);
    if(tv.indexOf('junoview.lines ')===0)
      st.eqLines=tv.slice(15).split(' ').filter(function(n){return REF_NAME.test(n);});
    return dxiKid(c,'sdtContent');
  }
  /* ...from its XML, as a .pptx hands one over */
  function dxuFromXml(xml,num){
    var doc=null;
    try{doc=new DOMParser().parseFromString(String(xml),'application/xml');}
    catch(e){return '';}
    var r=doc&&doc.documentElement;
    if(!r||!/^oMath(Para)?$/.test(r.localName)||r.namespaceURI!==DXU_M) return '';
    return dxuEquation(r,num);
  }
  /* ---- after the words are laid out: each floating thing on its page ---- */
  function lbDxPlace(key){
    if(!lbDxPend||lbDxPend.of!==pres.name) return false;
    var mine=lbDxPend.items.filter(function(e){return e.key===key;});
    if(!mine.length) return false;
    var d2=lbLive(),c=d2&&d2._lb,tx=d2&&d2.querySelector('.lb-tx');
    if(!c||!tx) return false;
    var ps=paraEls(tx),top=tx.getBoundingClientRect().top,run=lbRunOf(key);
    var moved=false;
    mine.forEach(function(e){
      var p=ps[Math.min(e.pi,ps.length-1)];
      if(!p) return;
      var L=lbLines(p,top,c.k);
      var pg=Math.max(0,Math.min(run.n-1,Math.floor(L.m/c.pitch)));
      /* the slide it sits on now, and the one its paragraph is on */
      var from=-1,ai=-1;
      for(var j=0;j<run.n&&from<0;j++){
        var an=pres.slides[run.at+j].annots||[];
        for(var q=0;q<an.length;q++) if(an[q]&&an[q].oid===e.oid){from=run.at+j;ai=q;break;}
      }
      if(from<0) return;
      var a=pres.slides[from].annots[ai];
      var was=JSON.stringify([from,a.y,a.y1,a.wrap,a.wside]);
      if(e.v&&e.v.para){
        /* from the paragraph's top on its page, in mm */
        var pgH=pageOf(pres.slides[from]).mm[1];
        var yIn=(c.by+(L.t-pg*c.pitch))/c.H*pgH;
        var y=yIn+(e.v.off||0);
        if(e.v.al==='bottom') y=yIn-(e.hmm||0);
        y=Math.max(0,Math.min(pgH-(e.hmm||0),y));
        var yp=Math.round(y/pgH*100*1000)/1000;
        if(a.k==='arrow'){
          /* a line moves by its ends */
          var dy=yp-Math.min(a.y1,a.y2);
          a.y1+=dy;a.y2+=dy;
        } else a.y=yp;
      }
      /* its wrapping, now it is where it belongs */
      if(a.k!=='arrow'&&e.wrap){
        a.wrap=e.wrap;
        if(e.wside) a.wside=e.wside; else delete a.wside;
      }
      var to=run.at+pg;
      if(to!==from){
        pres.slides[from].annots.splice(ai,1);
        pres.slides[to].annots.push(a);
      }
      var now=JSON.stringify([to,a.y,a.y1,a.wrap,a.wside]);
      if(now!==was&&(to!==from||Math.abs((a.y||a.y1||0)-(JSON.parse(was)[1]
         ||JSON.parse(was)[2]||0))>0.15||now.split(',').slice(3).join()
         !==was.split(',').slice(3).join())) moved=true;
    });
    return moved;
  }
  /* the section's floating things are where they stay */
  function lbDxDone(key){
    if(lbDxPend) lbDxPend.items=lbDxPend.items.filter(function(e){
      return e.key!==key;});
  }
