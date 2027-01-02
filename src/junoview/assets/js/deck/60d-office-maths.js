/* 60d-office-maths.js: an equation as Office's own maths.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- LaTeX written as Office maths ----
     MathJax reads the LaTeX, as it does on the slide, and hands back MathML
     (tex2mml): one parser, so a .pptx says what the slide says, whatever
     macro or package it was written with. That MathML is written as Office
     Math (m:oMath) here: fractions, scripts, roots, sums and integrals with
     what they are over, brackets that grow, matrices, case splits, aligned
     lines, accents, functions, colours, crossings-out and boxes. What has
     no counterpart (an error, an image) is null, and the equation goes out
     as a picture of itself.
     A run's own properties belong to the file, not the equation (a:rPr in
     a .pptx, w:rPr in a .docx), so they are written as a mark (bold,
     italic, a colour) and the writer puts its own in their place (omFill).
     The way back, Office Math to LaTeX, is 57u's dxuMath for a .docx and
     pptx_read.py's for a .pptx. */
  var OM_NS='http://schemas.openxmlformats.org/officeDocument/2006/math';
  var OM_NARY='\u2211\u220f\u2210\u222b\u222c\u222d\u222e\u222f\u2230'
    +'\u22c0\u22c1\u22c2\u22c3\u2a00\u2a01\u2a02\u2a04\u2a06\u2a0c';
  /* what ends the thing a sum or an integral is over */
  var OM_STOP='=<>\u2264\u2265\u2248\u2261\u223c\u2243\u221d\u2192\u2190\u21d2'
    +'\u21d0\u21d4\u2208\u2209\u2282\u2286\u2260\u226a\u226b+-\u2212\u00b1'
    +'\u2213,;';
  /* MathJax's accents over a letter, as the combining marks m:acc takes */
  var OM_ACC={'^':'\u0302','\u02c6':'\u0302','~':'\u0303','\u02dc':'\u0303',
    '\u02d9':'\u0307','\u00a8':'\u0308','\u2192':'\u20d7','\u2190':'\u20d6',
    '\u02c7':'\u030c','\u02d8':'\u0306','\u00b4':'\u0301','`':'\u0300',
    '\u02ca':'\u0301','\u02cb':'\u0300','\u02da':'\u030a','\u20db':'\u20db',
    '\u2194':'\u20e1'};
  var OM_BAR='\u00af\u203e\u2015\u2014_\u0332';
  /* how a run of maths is marked till its file's properties go in */
  function omMark(st){
    return '\u0001'+(st.b?1:0)+(st.i?1:0)+(st.n?1:0)
      +(st.col?'#'+st.col:'')+'\u0002';
  }
  /* the mark, as the file's own run properties: rp({b, i, n, col}) */
  function omFill(xml,rp){
    return String(xml).replace(/\u0001([01])([01])([01])(?:#([0-9A-F]{6}))?\u0002/g,
      function(all,b,i,n,c){
        return rp({b:b==='1',i:i==='1',n:n==='1',col:c||''});});
  }
  function omEsc(t){
    return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;')
      .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g,'');
  }
  /* a colour MathML names, as RRGGBB (a canvas knows every name), or '' */
  var omColMemo={};
  function omCol(v){
    v=String(v||'').trim();
    if(!v) return '';
    if(omColMemo[v]!==undefined) return omColMemo[v];
    var r=typeof rgbOf==='function'?rgbOf(v):null,o='';
    if(!r){
      var c=document.createElement('canvas').getContext('2d');
      c.fillStyle='#010203';c.fillStyle=v;
      var m=/^#([0-9a-f]{6})$/i.exec(c.fillStyle);
      if(m&&m[1]!=='010203') o=m[1].toUpperCase();
    } else o=[r[0],r[1],r[2]].map(function(x){
      return ('0'+Math.max(0,Math.min(255,Math.round(x))).toString(16)).slice(-2);
    }).join('').toUpperCase();
    return (omColMemo[v]=o);
  }
  function omTag(el){return String(el.localName||el.nodeName||'').toLowerCase();}
  function omEls(el){
    return [].slice.call(el.children||[]);}
  function omClass(el){return el.getAttribute('data-mjx-texclass')||'';}
  function omText(el){
    return String(el.textContent||'').replace(/\u00a0/g,' ');}
  /* ---- letters in a hand of their own: the letters themselves (what
     PowerPoint writes), since a reader that does not know m:scr still
     shows them */
  var OM_HOLES={'script':{B:'\u212c',E:'\u2130',F:'\u2131',H:'\u210b',I:'\u2110',
      L:'\u2112',M:'\u2133',R:'\u211b',e:'\u212f',g:'\u210a',o:'\u2134'},
    'fraktur':{C:'\u212d',H:'\u210c',I:'\u2111',R:'\u211c',Z:'\u2128'},
    'double-struck':{C:'\u2102',H:'\u210d',N:'\u2115',P:'\u2119',Q:'\u211a',
      R:'\u211d',Z:'\u2124'}};
  var OM_PLANE={'script':0x1d49c,'fraktur':0x1d504,'double-struck':0x1d538,
    'bold-script':0x1d4d0,'bold-fraktur':0x1d56c,'sans-serif':0x1d5a0,
    'bold-sans-serif':0x1d5d4,'monospace':0x1d670,
    /* the hands PowerPoint writes as letters */
    'bold':0x1d400,'italic':0x1d434,'bold-italic':0x1d468};
  function omLetters(t,v){
    var base=OM_PLANE[v],o='';
    if(!base) return t;
    for(var i=0;i<t.length;i++){
      var ch=t.charAt(i),c=ch.charCodeAt(0),k=-1;
      if(OM_HOLES[v]&&OM_HOLES[v][ch]){o+=OM_HOLES[v][ch];continue;}
      if(v==='italic'&&ch==='h'){o+='\u210e';continue;}
      if(c>=65&&c<=90) k=base+c-65;
      else if(c>=97&&c<=122) k=base+26+c-97;
      else if(v==='double-struck'&&c>=48&&c<=57) k=0x1d7d8+c-48;
      o+=k<0?ch:String.fromCodePoint(k);
    }
    return o;
  }
  /* ---- a run: {t, st}, joined with its neighbours of the same look ------- */
  function omRun(t,st){return {r:1,t:t,st:st};}
  function omJoin(parts){
    var o='',i=0;
    while(i<parts.length){
      var p=parts[i];
      if(!p.r){o+=p;i++;continue;}
      var t=p.t,j=i+1,key=omKey(p.st);
      while(j<parts.length&&parts[j].r&&omKey(parts[j].st)===key){t+=parts[j].t;j++;}
      if(t!=='') o+='<m:r>'+omRpr(p.st)+omMark(p.st)
        +'<m:t'+(/^\s|\s$/.test(t)?' xml:space="preserve"':'')+'>'
        +omEsc(t)+'</m:t></m:r>';
      i=j;
    }
    return o;
  }
  function omKey(s){return [s.b?1:0,s.i?1:0,s.n?1:0,s.sty||'',s.col||''].join('|');}
  function omRpr(s){
    var x=s.n?'<m:nor/>':(s.sty?'<m:sty m:val="'+s.sty+'"/>':'');
    return x?'<m:rPr>'+x+'</m:rPr>':'';
  }
  function omCtrl(cx){
    return '<m:ctrlPr>'+omMark({i:1,b:0,col:cx.col||''})+'</m:ctrlPr>';}
  function omPr(tag,inner,cx){
    return '<m:'+tag+'>'+(inner||'')+omCtrl(cx)+'</m:'+tag+'>';}
  function omArg(tag,inner){
    return '<m:'+tag+'>'+(inner||'')+'</m:'+tag+'>';}
  /* ---- the sequence ------------------------------------------------------ */
  /* a row's children, with the rows that only group flattened into it:
     [{n, cx, open, close}] */
  function omFlat(el,cx,cls){
    var out=[];
    omEls(el).forEach(function(c){
      var t=omTag(c),k=omClass(c);
      if(t==='mrow'||t==='mstyle'||t==='mpadded'||t==='semantics'
         ||t==='maction'){
        if(t==='mpadded'&&c.getAttribute('width')==='0'
           &&c.children.length===1&&omTag(c.children[0])==='mphantom') return;
        if(t==='semantics'||t==='maction'){
          if(c.children[0]) out=out.concat(omFlat({children:[c.children[0]]},cx,cls));
          return;
        }
        if(t==='mrow'&&k==='INNER'&&omFences(c)){out.push({n:c,cx:cx,d:1});return;}
        var cx2=cx;
        if(t==='mstyle'&&c.getAttribute('mathcolor')){
          cx2=Object.assign({},cx);cx2.col=omCol(c.getAttribute('mathcolor'))||cx.col;}
        var inner=omFlat(c,cx2,k==='OPEN'||k==='CLOSE'?k:cls);
        /* a lone bracket of a size of its own opens or shuts a group */
        out=out.concat(inner);
        return;
      }
      var e={n:c,cx:cx};
      if(t==='mo'){
        var kk=cls||k;
        if(kk==='OPEN') e.open=1; else if(kk==='CLOSE') e.close=1;
      }
      if(c.getAttribute('mathcolor')){
        e.cx=Object.assign({},cx);
        e.cx.col=omCol(c.getAttribute('mathcolor'))||cx.col;
      }
      out.push(e);
    });
    return out;
  }
  function omFences(row){
    var k=omEls(row);
    if(k.length<2) return false;
    var a=k[0],z=k[k.length-1];
    return omTag(a)==='mo'&&omClass(a)==='OPEN'&&omTag(z)==='mo'&&omClass(z)==='CLOSE';
  }
  function omIsInv(e){
    return omTag(e.n)==='mo'&&/^[\u2061-\u2064]$/.test(e.n.textContent);}
  /* a node through the rows that hold only it */
  function omBare(el){
    var g=0;
    while(el&&g++<12){
      var t=omTag(el),k=omEls(el);
      if((t==='mrow'||t==='mstyle'||t==='mpadded')&&k.length===1) el=k[0];
      else break;
    }
    return el;
  }
  function omScript(el){
    return /^(msub|msup|msubsup|munder|mover|munderover)$/.test(omTag(el));}
  function omBase(el){return omScript(el)?omBare(omEls(el)[0]):null;}
  function omNaryCh(el){
    var b=omScript(el)?omBase(el):omBare(el);
    if(!b||omTag(b)!=='mo') return '';
    var t=b.textContent;
    return t.length===1&&OM_NARY.indexOf(t)>=0?t:'';
  }
  function omEmpty(el){
    if(!el) return true;
    if(el.querySelector('mphantom')){
      el=el.cloneNode(true);
      [].forEach.call(el.querySelectorAll('mphantom'),function(x){x.remove();});
    }
    return !el.textContent.trim()&&!el.querySelector('mfrac,msqrt,mroot,mtable,mspace');
  }
  function omLimit(el){
    var t=omTag(el);
    if(t!=='munder'&&t!=='munderover'&&t!=='mover') return false;
    var b=omBase(el);
    return !!b&&omTag(b)==='mo'&&b.getAttribute('movablelimits')==='true'
      &&/^[A-Za-z\u2006 ]+$/.test(b.textContent);
  }
  /* the entries a bracket shuts over, from i (its opening one) */
  function omMatch(list,i){
    var d=0;
    for(var j=i;j<list.length;j++){
      if(list[j].open) d++;
      else if(list[j].close&&!--d) return j;
    }
    return -1;
  }
  function omParen(list,i){
    var d=0;
    for(var j=i;j<list.length;j++){
      var e=list[j];
      if(omTag(e.n)!=='mo') continue;
      var t=e.n.textContent;
      if(t==='('||t==='['||t==='{') d++;
      else if((t===')'||t===']'||t==='}')&&!--d) return j;
    }
    return -1;
  }
  /* how far what a function is of reaches: a bracketed group, or one thing */
  function omArgEnd(list,i){
    if(i>=list.length) return i;
    var e=list[i];
    if(e.open){var m=omMatch(list,i);if(m>0) return m+1;}
    if(omTag(e.n)==='mo'&&e.n.textContent==='('){
      var q=omParen(list,i);
      if(q>0) return q+1;
    }
    if(omTag(e.n)==='mo'&&!omNaryCh(e.n)) return i;
    /* sin 2x: a number and the letter after it are one thing */
    if(omTag(e.n)==='mn'&&list[i+1]&&omTag(list[i+1].n)==='mi') return i+2;
    return i+1;
  }
  /* ...and what a sum or an integral is of: up to the next = or + outside
     brackets */
  function omOperandEnd(list,i){
    var d=0,j=i;
    for(;j<list.length;j++){
      var e=list[j];
      if(e.open){d++;continue;}
      if(e.close){if(!d) break;d--;continue;}
      if(omTag(e.n)!=='mo') continue;
      var t=e.n.textContent;
      if(t==='('||t==='['){d++;continue;}
      if(t===')'||t===']'){if(!d) break;d--;continue;}
      if(!d&&j>i&&t.length===1&&OM_STOP.indexOf(t)>=0) break;
      if(!d&&j===i&&/^[=<>,;\u2264\u2265]$/.test(t)) break;
    }
    return j;
  }
  function omSeq(list){
    var parts=[],i=0;
    while(i<list.length){
      var e=list[i],el=e.n,cx=e.cx;
      if(omIsInv(e)){i++;continue;}
      /* brackets with an opening and a shutting one, \bigl( ... \bigr) */
      if(e.open){
        var m=omMatch(list,i);
        if(m>i){
          parts.push(omDelim(el.textContent,list[m].n.textContent,
            [omSeq(list.slice(i+1,m))],cx));
          i=m+1;continue;
        }
      }
      var nx=list[i+1];
      /* a sum, an integral */
      var ch=omNaryCh(el);
      if(ch){
        var end=omOperandEnd(list,i+1);
        parts.push(omNary(el,ch,omSeq(list.slice(i+1,end)),cx));
        i=end;continue;
      }
      /* a function and what it is of */
      var isF=nx&&omTag(nx.n)==='mo'&&nx.n.textContent==='\u2061';
      var lim=omLimit(el);
      if(isF||lim){
        var at=i+(isF?2:1),e2=omArgEnd(list,at);
        /* a thin space between the name and what it is of is the name's */
        while(!isF&&list[at]&&omTag(list[at].n)==='mspace') at++,e2=omArgEnd(list,at);
        if(e2>at){
          parts.push('<m:func>'+omPr('funcPr','',cx)
            +omArg('fName',omJoin(omNode(e)))
            +omArg('e',omSeq(list.slice(at,e2)))+'</m:func>');
          i=e2;continue;
        }
      }
      /* scripts on nothing: the ones after a chemical symbol are its own
         (\ce{H2O}), as are the ones after anything when nothing follows;
         else they are in front of what does, {}^{14}_{6}C */
      var bare=/^(msub|msup|msubsup)$/.test(omTag(el))&&omEmpty(omEls(el)[0]);
      var pv=bare&&i?list[i-1]:null;
      if(pv&&(omTag(pv.n)!=='mi'&&!pv.close||omIsInv(pv))) pv=null;
      if(bare&&parts.length&&pv&&(el.querySelector('mphantom')||!nx||omTag(nx.n)==='mo'
         ||pv.n.getAttribute('mathvariant')==='normal')){
        var last=parts.pop(),k0=omEls(el),t0=omTag(el);
        var base=last.r?omJoin([last]):last;
        parts.push(t0==='msub'?'<m:sSub>'+omPr('sSubPr','',cx)+omArg('e',base)
            +omArg('sub',omOf1(k0[1],cx))+'</m:sSub>'
          :t0==='msup'?'<m:sSup>'+omPr('sSupPr','',cx)+omArg('e',base)
            +omArg('sup',omOf1(k0[1],cx))+'</m:sSup>'
          :'<m:sSubSup>'+omPr('sSubSupPr','',cx)+omArg('e',base)
            +omArg('sub',omOf1(k0[1],cx))+omArg('sup',omOf1(k0[2],cx))+'</m:sSubSup>');
        i++;continue;
      }
      if(bare&&nx&&!omIsInv(nx)&&omTag(nx.n)!=='mo'){
        var kk=omEls(el),tt=omTag(el);
        parts.push('<m:sPre>'+omPr('sPrePr','',cx)
          +omArg('sub',tt==='msup'?'':omOf1(kk[1],cx))
          +omArg('sup',tt==='msub'?'':omOf1(tt==='msup'?kk[1]:kk[2],cx))
          +omArg('e',omSeq([nx]))+'</m:sPre>');
        i+=2;continue;
      }
      parts=parts.concat(omNode(e));
      i++;
    }
    return omJoin(parts);
  }
  /* the contents of one argument */
  function omOf1(el,cx){
    if(!el) return '';
    return omSeq(omFlat({children:[el]},cx));
  }
  function omKids(el,cx){return omSeq(omFlat(el,cx));}
  function omDelim(b,e,es,cx){
    function ch(tag,v,def){
      return v===def?'':'<m:'+tag+' m:val="'+omEsc(v)+'"/>';}
    return '<m:d>'+omPr('dPr',ch('begChr',b,'(')+(es.length>1&&es.sep
      ?'<m:sepChr m:val="'+omEsc(es.sep)+'"/>':'')+ch('endChr',e,')'),cx)
      +es.map(function(x){return omArg('e',x);}).join('')+'</m:d>';
  }
  function omNary(el,ch,body,cx){
    var t=omTag(el),k=omScript(el)?omEls(el):[],sub='',sup='';
    if(t==='msub'||t==='munder') sub=omOf1(k[1],cx);
    else if(t==='msup'||t==='mover') sup=omOf1(k[1],cx);
    else if(k.length>2){sub=omOf1(k[1],cx);sup=omOf1(k[2],cx);}
    var und=/^mu|^mo/.test(t)&&t!=='mo';
    return '<m:nary>'+omPr('naryPr',(ch==='\u222b'?'':'<m:chr m:val="'+ch+'"/>')
      +'<m:limLoc m:val="'+(und?'undOvr':'subSup')+'"/>'
      +(sub?'':'<m:subHide m:val="1"/>')+(sup?'':'<m:supHide m:val="1"/>'),cx)
      +omArg('sub',sub)+omArg('sup',sup)
      /* with nothing after it, a zero-width space: an empty slot is drawn
         as a dotted box */
      +omArg('e',body||omJoin([omRun('\u200b',{i:1,col:cx.col||''})]))+'</m:nary>';
  }
  function omIsAcc(el){
    /* the mark over a letter, or '' */
    var m=omBare(omEls(el)[1]);
    if(!m||omTag(m)!=='mo') return '';
    var t=m.textContent;
    return OM_ACC[t]||OM_BAR.indexOf(t)>=0&&t?t:'';
  }
  /* ---- one node ---------------------------------------------------------- */
  function omNode(e){
    var el=e.n,cx=e.cx,t=omTag(el),k=omEls(el);
    var st={i:1,b:cx.b?1:0,col:cx.col||''};
    switch(t){
      case 'mi':case 'mn':case 'mo':case 'ms':{
        var txt=omText(el).trim()||(t==='mo'?'':''),v=el.getAttribute('mathvariant')||'';
        if(!txt) return [];
        if(t==='mi'&&!v) v=Array.from(txt).length>1?'normal':'italic';
        if(t==='mo'&&/^[A-Za-z]{2,}/.test(txt)) v='normal';
        if(v==='normal'){st.i=0;st.sty='p';}
        else if(v==='bold'){
          st.b=1;st.i=0;st.sty='b';
          if(cx.letters) txt=omLetters(txt,'bold');
        }
        else if(v==='bold-italic'){
          st.b=1;st.sty='bi';
          if(cx.letters) txt=omLetters(txt,'bold-italic');
        }
        else if(OM_PLANE[v]&&v!=='italic'){
          txt=omLetters(txt,v);st.i=0;st.sty='p';}
        else if(v==='italic'&&cx.letters) txt=omLetters(txt,'italic');
        return [omRun(txt,st)];
      }
      case 'mtext':{
        var mt=omText(el),mv=el.getAttribute('mathvariant')||'';
        if(!mt) return [];
        return [omRun(mt,{n:1,i:/italic/.test(mv)?1:0,b:/bold/.test(mv)?1:0,col:st.col})];
      }
      case 'mspace':{
        var w=parseFloat(el.getAttribute('width'))||0;
        if(!/em$/.test(el.getAttribute('width')||'')||w<=0.02) return [];
        var sp='';
        while(w>=0.95){sp+='\u2003';w-=1;}
        if(w>=0.45){sp+='\u2002';w-=.5;}
        if(w>=0.24) sp+='\u2005'; else if(w>=0.2) sp+='\u205f';
        else if(w>=0.1) sp+='\u2009'; else if(w>0.02) sp+='\u200a';
        return [omRun(sp,{i:1,col:st.col})];
      }
      case 'mfrac':{
        var lt=el.getAttribute('linethickness'),bv=el.getAttribute('bevelled')==='true';
        var ty=(lt&&parseFloat(lt)===0)?'noBar':bv?'skw':'';
        return ['<m:f>'+omPr('fPr',ty?'<m:type m:val="'+ty+'"/>':'',cx)
          +omArg('num',omOf1(k[0],cx))+omArg('den',omOf1(k[1],cx))+'</m:f>'];
      }
      case 'msqrt':
        return ['<m:rad>'+omPr('radPr','<m:degHide m:val="1"/>',cx)+'<m:deg/>'
          +omArg('e',omKids(el,cx))+'</m:rad>'];
      case 'mroot':
        return ['<m:rad>'+omPr('radPr','',cx)+omArg('deg',omOf1(k[1],cx))
          +omArg('e',omOf1(k[0],cx))+'</m:rad>'];
      case 'msub':
        return ['<m:sSub>'+omPr('sSubPr','',cx)+omArg('e',omOf1(k[0],cx))
          +omArg('sub',omOf1(k[1],cx))+'</m:sSub>'];
      case 'msup':
        return ['<m:sSup>'+omPr('sSupPr','',cx)+omArg('e',omOf1(k[0],cx))
          +omArg('sup',omOf1(k[1],cx))+'</m:sSup>'];
      case 'msubsup':
        return ['<m:sSubSup>'+omPr('sSubSupPr','',cx)+omArg('e',omOf1(k[0],cx))
          +omArg('sub',omOf1(k[1],cx))+omArg('sup',omOf1(k[2],cx))+'</m:sSubSup>'];
      case 'mover':case 'munder':{
        var mk=omBare(k[1]),mc=mk&&omTag(mk)==='mo'?mk.textContent:'';
        if(mc&&OM_BAR.indexOf(mc)>=0)
          return ['<m:bar>'+omPr('barPr','<m:pos m:val="'
            +(t==='mover'?'top':'bot')+'"/>',cx)+omArg('e',omOf1(k[0],cx))+'</m:bar>'];
        if(mc==='\u23de'||mc==='\u23df'||mc==='\u23dc'||mc==='\u23dd')
          return ['<m:groupChr>'+omPr('groupChrPr','<m:chr m:val="'+mc+'"/><m:pos m:val="'
            +(t==='mover'?'top':'bot')+'"/><m:vertJc m:val="'
            +(t==='mover'?'bot':'top')+'"/>',cx)
            +omArg('e',omOf1(k[0],cx))+'</m:groupChr>'];
        if(t==='mover'&&OM_ACC[mc]&&!omEmpty(k[0]))
          return ['<m:acc>'+omPr('accPr',OM_ACC[mc]==='\u0302'?''
            :'<m:chr m:val="'+OM_ACC[mc]+'"/>',cx)+omArg('e',omOf1(k[0],cx))+'</m:acc>'];
        var tag=t==='mover'?'limUpp':'limLow';
        return ['<m:'+tag+'>'+omPr(tag+'Pr','',cx)+omArg('e',omOf1(k[0],cx))
          +omArg('lim',omOf1(k[1],cx))+'</m:'+tag+'>'];
      }
      case 'munderover':
        return ['<m:limUpp>'+omPr('limUppPr','',cx)+'<m:e><m:limLow>'
          +omPr('limLowPr','',cx)+omArg('e',omOf1(k[0],cx))+omArg('lim',omOf1(k[1],cx))
          +'</m:limLow></m:e>'+omArg('lim',omOf1(k[2],cx))+'</m:limUpp>'];
      case 'mmultiscripts':return [omPrescripts(el,cx)];
      case 'mphantom':
        return ['<m:phant>'+omPr('phantPr','<m:show m:val="0"/>',cx)
          +omArg('e',omKids(el,cx))+'</m:phant>'];
      case 'menclose':{
        var n=' '+(el.getAttribute('notation')||'')+' ',bp='';
        var has=function(w){return n.indexOf(' '+w+' ')>=0;};
        var box=has('box')||has('roundedbox');
        if(has('top')&&!box&&n.trim()==='top')
          return ['<m:bar>'+omPr('barPr','<m:pos m:val="top"/>',cx)
            +omArg('e',omKids(el,cx))+'</m:bar>'];
        if(!box) bp=['Top','Bot','Left','Right'].map(function(s){
          var w=s==='Bot'?'bottom':s.toLowerCase();
          return has(w)?'':'<m:hide'+s+' m:val="1"/>';}).join('');
        if(has('horizontalstrike')) bp+='<m:strikeH m:val="1"/>';
        if(has('verticalstrike')) bp+='<m:strikeV m:val="1"/>';
        if(has('updiagonalstrike')||has('updiagonalarrow')) bp+='<m:strikeBLTR m:val="1"/>';
        if(has('downdiagonalstrike')) bp+='<m:strikeTLBR m:val="1"/>';
        if(!box&&!/strike|top|bottom|left|right/.test(n)) return [omKids(el,cx)];
        return ['<m:borderBox>'+omPr('borderBoxPr',bp,cx)+omArg('e',omKids(el,cx))
          +'</m:borderBox>'];
      }
      case 'mtable':return [omTable(el,cx)];
      case 'mrow':case 'math':
        if(e.d) return [omFenced(el,cx)];
        return [omKids(el,cx)];
      case 'merror':case 'mglyph':case 'img':
        omBad=true;return [];
      case 'none':case 'mprescripts':case 'maligngroup':case 'malignmark':
      case 'annotation':case 'annotation-xml':
        return [];
      default:
        return [omKids(el,cx)];
    }
  }
  var omBad=false;
  function omPrescripts(el,cx){
    var k=omEls(el),b=k[0],pre=-1;
    k.forEach(function(x,i){if(omTag(x)==='mprescripts') pre=i;});
    var post=k.slice(1,pre<0?k.length:pre),pr=pre<0?[]:k.slice(pre+1);
    var o=omOf1(b,cx),s=function(x){return x&&omTag(x)!=='none'?omOf1(x,cx):'';};
    if(post.length){
      o='<m:sSubSup>'+omPr('sSubSupPr','',cx)+omArg('e',o)+omArg('sub',s(post[0]))
        +omArg('sup',s(post[1]))+'</m:sSubSup>';
    }
    if(pr.length) o='<m:sPre>'+omPr('sPrePr','',cx)+omArg('sub',s(pr[0]))
      +omArg('sup',s(pr[1]))+omArg('e',o)+'</m:sPre>';
    return o;
  }
  /* \left( ... \middle| ... \right): its brackets and what they part */
  function omFenced(row,cx){
    var k=omEls(row),b=k[0].textContent,z=k[k.length-1].textContent;
    var es=[],cur=[],sep='';
    for(var i=1;i<k.length-1;i++){
      var c=k[i],nx=k[i+1],nn=k[i+2];
      if(omTag(c)==='mrow'&&omClass(c)==='CLOSE'&&!c.children.length
         &&nx&&omTag(nx)==='mo'&&nn&&omTag(nn)==='mrow'&&omClass(nn)==='OPEN'){
        es.push(cur);cur=[];sep=nx.textContent;i+=2;continue;
      }
      cur.push(c);
    }
    es.push(cur);
    var xs=es.map(function(l){return omSeq(omFlat({children:l},cx));});
    xs.sep=sep;
    return omDelim(b,z,xs,cx);
  }
  /* aligned lines, case splits and matrices */
  function omTable(el,cx){
    var rows=omEls(el).filter(function(r){return /^m(labeled)?tr$/.test(omTag(r));});
    var al=(el.getAttribute('columnalign')||'').trim().split(/\s+/);
    var cols=0,cells=rows.map(function(r){
      var td=omEls(r),lab='';
      if(omTag(r)==='mlabeledtr'){lab=td[0]?td[0].textContent.trim():'';td=td.slice(1);}
      cols=Math.max(cols,td.length);
      return {td:td,lab:lab};
    });
    var lines=el.getAttribute('displaystyle')==='true'
      &&(al.length<2||al[0]==='right')||al[0]==='right'&&al[1]==='left';
    if(lines&&cols>1){
      var lab=cells.some(function(r){return r.lab;});
      return '<m:eqArr>'+omPr('eqArrPr',lab?'<m:maxDist m:val="1"/>':'',cx)+cells.map(function(r){
        var s='';
        for(var c=0;c<r.td.length;c++){
          if(c) s+=omJoin([omRun('&',{i:1,col:cx.col||''})]);
          s+=omKids(r.td[c],cx);
        }
        if(r.lab) s+=omJoin([omRun('#',{i:1,col:cx.col||''}),
          omRun(r.lab,{n:1,i:0,col:cx.col||''})]);
        return omArg('e',s);
      }).join('')+'</m:eqArr>';
    }
    if(cells.length===1&&cols===1)
      return omKids(cells[0].td[0],cx)+(cells[0].lab?omLab(cells[0].lab,cx):'');
    var jc=[];
    for(var c2=0;c2<cols;c2++){
      var a=al[Math.min(c2,al.length-1)]||'center';
      if(!/^(left|right|center)$/.test(a)) a='center';
      var last=jc[jc.length-1];
      if(last&&last[0]===a) last[1]++; else jc.push([a,1]);
    }
    return '<m:m>'+omPr('mPr','<m:plcHide m:val="1"/><m:mcs>'+jc.map(function(j){
      return '<m:mc><m:mcPr><m:count m:val="'+j[1]+'"/><m:mcJc m:val="'+j[0]
        +'"/></m:mcPr></m:mc>';}).join('')+'</m:mcs>',cx)
      +cells.map(function(r){
        var s='';
        for(var c=0;c<cols;c++) s+=omArg('e',(r.td[c]?omKids(r.td[c],cx):'')
          +(c===cols-1&&r.lab?omLab(r.lab,cx):''));
        return omArg('mr',s);
      }).join('')+'</m:m>';
  }
  function omLab(t,cx){
    return omJoin([omRun('\u2003\u2003'+t,{n:1,i:0,col:cx.col||''})]);}
  /* MathML as an m:oMath's contents, its runs' properties still marks; null
     when some of it has no counterpart. `letters`: the letters of a hand
     written as themselves, as PowerPoint writes them. */
  function omFromMml(mml,letters){
    var doc=null;
    try{doc=new DOMParser().parseFromString(String(mml),'application/xml');}
    catch(e){return null;}
    var root=doc&&doc.documentElement;
    if(!root||omTag(root)!=='math'||doc.getElementsByTagName('parsererror').length)
      return null;
    omBad=false;
    var x=omKids(root,{col:'',letters:!!letters});
    return omBad||!x?null:x;
  }
  /* ---- MathJax asked, once an equation ----------------------------------- */
  var omMmlMemo={};
  /* a LaTeX string's MathML, or null: a promise */
  function omMml(tex,display){
    var key=(display?'D':'i')+tex;
    if(omMmlMemo[key]!==undefined) return Promise.resolve(omMmlMemo[key]);
    return mathsRun(function(){
      return MathJax.tex2mmlPromise(tex,{display:!!display});
    }).then(function(m){
      m=String(m||'');
      if(/<merror\b/.test(m)) m=null;
      return (omMmlMemo[key]=m);
    },function(){return null;});
  }
  /* ...and one already asked for */
  function omKnown(tex,display){
    return omMmlMemo[(display?'D':'i')+tex]||null;}
  /* ---- The maths in some words ---- */
  /* the formulas of a text: [{at, end, tex, d}], d a display one, by the
     screen's own rule (15-annotations.js texFind): "$5 and $10" is money.
     `sure`: the box is an equation and all of it is maths. */
  function omFind(src,sure){
    return texFind(src,sure).map(function(f){
      return {at:f.at,end:f.end,tex:f.tex.trim(),d:f.d};});
  }
  /* what stands for a formula in a file that has no maths */
  function omPlain(tex){return texPlain(tex).replace(/\s+/g,' ').trim();}
  /* A paragraph's runs with each formula in them as a run of its own, {t,
     om, d, tex}, where `om` is its Office maths. A formula may run over a
     line break, as MathJax reads one, but not from one run of words into
     the next: a run is the words of one look, and MathJax on the slide
     reads no formula across a change of look (a bold letter inside
     $...$). It wears the look of its first run. One that has no Office
     maths is its characters, and `note.maths` counts them. */
  function omRuns(runs,sure,note){
    var all='',at=[];
    runs.forEach(function(r){
      at.push(all.length);
      all+=r.br?'\n':r.om?'￼':String(r.t||'');
    });
    var fs=omFind(all,sure).filter(function(f){
      if(sure) return true;   /* an equation box is maths all through */
      for(var i=1;i<runs.length;i++){
        var p=runs[i-1],q=runs[i];
        if(at[i]<=f.at||at[i]>=f.end||p.br||q.br||p.om||q.om) continue;
        return false;
      }
      return true;
    });
    if(!fs.length) return {runs:runs,n:0,d:0};
    var out=[],n=0,disp=0;
    function piece(a,b){
      runs.forEach(function(r,i){
        var s=at[i],e=s+(r.br||r.om?1:String(r.t||'').length);
        if(e<=a||s>=b) return;
        if(r.br||r.om){out.push(r);return;}
        var t=r.t.slice(Math.max(0,a-s),Math.min(r.t.length,b-s));
        if(t) out.push(Object.assign({},r,{t:t}));
      });
    }
    var from=0;
    fs.forEach(function(f){
      piece(from,f.at);
      var r0=null;
      runs.forEach(function(r,i){if(!r.br&&!r.om&&at[i]<=f.at) r0=r;});
      var mml=omKnown(f.tex,f.d),x=mml?omFromMml(mml):null;
      var run=Object.assign({},r0||{},{t:omPlain(f.tex),tex:f.tex});
      if(x){run.om=x;run.d=f.d?1:0;n++;if(f.d) disp++;}
      else if(note) note.maths++;
      out.push(run);
      from=f.end;
    });
    piece(from,all.length);
    return {runs:out,n:n,d:disp};
  }
  /* the paragraphs of a box, each formula Office maths: a display one is a
     paragraph of its own, as the slide draws it, unless the box comes in a
     paragraph a click (its clicks are counted by paragraph) */
  function omParas(paras,sure,note,keep){
    var n=0,out=[];
    paras.forEach(function(p){
      var g=omRuns(p.runs||[],sure,note);
      n+=g.n;
      if(!g.d||keep||g.runs.length===1){
        if(g.n) p=Object.assign({},p,{runs:g.runs});
        if(g.d&&g.runs.length===1) p.eq=1;
        out.push(p);
        return;
      }
      var cur=[],first=true;
      function flush(){
        while(cur.length&&(cur[0].br||!String(cur[0].t).trim())) cur.shift();
        while(cur.length&&(cur[cur.length-1].br||!String(cur[cur.length-1].t).trim())) cur.pop();
        if(!cur.length) return;
        out.push(Object.assign({},p,{runs:cur},first?{}:{bullet:false,num:false}));
        cur=[];first=false;
      }
      g.runs.forEach(function(r){
        if(r.om&&r.d){
          flush();
          out.push(Object.assign({},p,{runs:[r],eq:1,bullet:false,num:false}));
          first=false;
        } else cur.push(r);
      });
      flush();
    });
    return {paras:out,n:n};
  }
  /* ---- Before a file is written ---- */
  /* the text boxes with maths in them, by slide: [{s, si, i, k, a}], and
     every formula of them and of the titles */
  function omWanted(){
    var boxes=[],forms={};
    function take(t,sure){
      omFind(t,sure).forEach(function(f){forms[(f.d?'D':'i')+f.tex]=f;});}
    /* a logbook's running text, section by section */
    if(typeof isLogbook==='function'&&isLogbook())
      [pres.flow].concat(Object.keys(pres.flows||{}).map(function(k){
        return pres.flows[k];})).forEach(function(fl){
        if(!fl||String((fl.text||'')+(fl.html||'')).indexOf('$')<0) return;
        parasFrom(fl,fl.text||'',fl.html||'').forEach(function(p){
          take(figSubst(paraPlain(p.h),null),false);});
      });
    (pres.slides||[]).forEach(function(s,si){
      if(!s) return;
      if(s.layout==='title') ['t','s'].forEach(function(w){
        take(pptxTitleWords(s,w),false);});
      (s.annots||[]).forEach(function(a,i){
        /* one that turns into others (47f) is each of them, as pptxItems
           has it: `k` which */
        if(a&&a.k!=='chart'&&chsOf(a).length)
          for(var n=0;n<=chsClicks(a);n++)
            box(stpAt(a,chsAfterClick(a,n)),i,chsAfterClick(a,n));
        else box(a,i,null);
      });
      function box(a,i,k){
        if(!a||a.hide||a.priv||a.k!=='text'||a.ph||a.bib||!hasMaths(a)) return;
        var any=false;
        textPages(a).forEach(function(pg){
          /* as the run walk finds it: the words, not their markup */
          var t=pg.h?paraPlain(pg.h.replace(/<\/p>/gi,'\n')):pg.t;
          t=figSubst(t,a);
          if(omFind(t,!!a.maths).length) any=true;
          take(t,!!a.maths);
        });
        if(any) boxes.push({s:s,si:si,i:i,k:k,a:a});
      }
    });
    return {boxes:boxes,forms:Object.keys(forms).map(function(k){return forms[k];})};
  }
  /* an export's `orig`: every formula asked of MathJax (while it is there, or
     comes soon: PPTX_MATHS_WAIT), and each box with one measured and drawn
     as a picture, for a reader with no Office maths. Nothing here keeps a
     file from being written: what is not there goes as before. */
  function omOriginals(out,jobs){
    var w=omWanted(),pics=!(typeof isLogbook==='function'&&isLogbook());
    if(!w.forms.length) return;
    var M=window.jvMath;
    jobs.push(Promise.resolve(M?M.arrive(PPTX_MATHS_WAIT):!!(window.MathJax
      &&MathJax.tex2mmlPromise)).then(function(ok){
      if(!ok) return;
      return Promise.all(w.forms.map(function(f){return omMml(f.tex,f.d);}))
        .then(function(){
          return pics?spWithin(omPictures(w.boxes,out),20000,null):null;});
    }).catch(function(){}));
  }
  function omBoxKey(si,i,k){return 'jvom:'+si+':'+i+(k==null?'':':'+k);}
  /* where a box is and how tall, as the slide draws it, in percent of the
     slide (omBoxKey: 'jvom:slide:object', and its step), each of its
     paragraphs', how large its maths is beside its words, and a picture of
     it */
  function omPictures(list,out){
    var by={},order=[];
    list.forEach(function(b){
      var g=b.si+(b.k==null?'':':');   /* steps are drawn on their own */
      if(!by[g]){by[g]=[];order.push(g);}
      by[g].push(b);
    });
    function one(k){
      if(k>=order.length) return null;
      var mine=by[order[k]],si=mine[0].si,s=pres.slides[si],root=null,
        steps=mine[0].k!=null;
      if(steps) s=stpSheet(s,mine.map(function(b){return b.a;}));
      /* its styles once it is set: MathJax has a rule for a symbol only once
         it has drawn one, and a later step's may be on no slide yet */
      return spBuild([{s:s,i:si,f:null}]).then(function(B){
        root=B.root;
        return spCssText().then(function(css){return each(B,css);});
      }).then(function(){spDrop(root);return one(k+1);},
        function(){spDrop(root);return one(k+1);});
      function each(B,css){
        var pg=B.pages[0],L=pg&&pg.querySelector('.annot-layer');
        if(!L) return null;
        var lw=L.offsetWidth||1,lh=L.offsetHeight||1;
        return mine.reduce(function(p,b,j){
          return p.then(function(){
            var el=L.querySelector('.an-item[data-idx="'+(steps?j:b.i)+'"]');
            if(!el) return null;
            var tf=el.style.transform;
            el.style.transform='none';
            var r=el.getBoundingClientRect(),lr=L.getBoundingClientRect(),
              pr=pg.getBoundingClientRect(),mx=el.querySelector('mjx-container');
            var o={x:(r.left-lr.left)/lr.width*100,y:(r.top-lr.top)/lr.height*100,
              w:r.width/lr.width*100,h:r.height/lr.height*100,ps:[],
              k:mx?(parseFloat(mx.style.fontSize)||100)/100:1};
            $$('.an-tx>p',el).forEach(function(q){
              var qr=q.getBoundingClientRect();
              var mq=q.querySelector('mjx-container[display="true"] mjx-math'),
                mr=mq?mq.getBoundingClientRect():null;
              /* its top, its height, and how much of that is not the line a
                 .pptx sets: room round a formula, a taller line of words */
              var qc=getComputedStyle(q),r1=parseFloat(qc.lineHeight)/(parseFloat(qc.fontSize)||1);
              o.ps.push([(qr.top-lr.top)/lr.height*100,qr.height/lr.height*100,
                (mr?Math.max(0,qr.height-mr.height)
                  :r1>0?qr.height*(1-1.2/r1):0)/lr.height*100]);
            });
            out[omBoxKey(si,b.i,b.k)]=o;
            return spDraw(pg,css,{only:el,k:3,clear:true,
              crop:{x:r.left-pr.left,y:r.top-pr.top,w:Math.max(1,r.width),
                h:Math.max(1,r.height)}}).then(function(d){
              o.png=d.cv.toDataURL('image/png');
            },function(){}).then(function(){el.style.transform=tf;});
          });
        },Promise.resolve());
      }
    }
    return Promise.resolve(one(0));
  }
  /* one box of words on its way into a .pptx: its paragraphs with their
     formulas, its number, its picture (`key`: omBoxKey). `raw` and `html`
     its words with their LaTeX. False when nothing in it is maths that can
     be told. */
  function omPptxBox(ti,a,s,raw,html,note,items,key){
    var at=(note.orig&&note.orig[key])||null;
    if(a.arc||a.bib) return false;
    var paras=a.md?pptxParasFromHtml(html,false)
      :pptxParas(parasFrom(a,raw,html),a.pspace);
    if(!paras||!paras.length) return false;
    var was=note.maths,whole=refEqWhole(a)&&!a.md;
    var g=omParas(paras,!!a.maths,note,!!(a.anim&&a.anim.by==='para'));
    var no=(a.lbl||a.eqn)?refEqNo(a):'',left=!!(pres.eqno&&pres.eqno.s==='l');
    /* an equation that has no Office maths is a picture of itself */
    if(!g.n){
      if(whole&&at&&at.png&&note.maths>was){
        note.maths=was;
        items.push({t:'image',x:at.x,y:at.y,w:at.w,h:at.h,rot:a.rot,op:a.op,
          src:at.png,name:a.name||'Equation',alt:a.alt||omAlt(a)});
        return true;
      }
      note.maths=was;
      return false;
    }
    ti.paras=g.paras;ti.bullets=false;
    ti.omk=at?Math.max(0.5,Math.min(2,at.k*0.95)):1.04;
    ti.descr=a.alt||omAlt(a);
    if(at&&at.png) ti.mpic=at.png;
    var sole=whole&&g.paras.length===1&&g.paras[0].eq;
    if(sole&&at){
      /* the formula in the middle of where the slide draws its box */
      ti.x=at.x;ti.y=at.y;ti.w=at.w;ti.h=at.h;ti.va='m';ti.fit='fixed';
    }
    if(at) ti.mbox={x:at.x,y:at.y,w:at.w,h:at.h};
    /* an equation box's formula is at the side the box says */
    if(whole&&(a.align==='left'||a.align==='right'))
      g.paras.forEach(function(p){if(p.eq) p.runs[0].jc=a.align;});
    function beside(no2,y,h){
      items.push({t:'text',x:ti.x,y:y,w:ti.w,h:h,rot:a.rot,op:a.op,text:no2,
        sizePct:ti.sizePct,color:ti.color,font:ti.font,align:left?'left':'right',
        va:'m',fit:'fixed',name:'Equation number',eqno:1});
    }
    if(no&&whole){
      if(sole&&!left) g.paras[0].runs[0].no=no;
      else if(at) beside(no,at.y,at.h);
      else g.paras[g.paras.length-1].runs.push({t:'   '+no});
    } else if(!whole&&!a.md){
      /* as much room between the paragraphs as the slide gives */
      if(at&&at.ps.length===g.paras.length) g.paras.forEach(function(p,q){
        /* after the paragraph before: PowerPoint gives a paragraph that is
           a formula no room before it */
        var me=at.ps[q],nx=at.ps[q+1];
        p.aftPct=nx?Math.max(0,nx[0]-me[0]-me[1]+me[2]/2+nx[2]/2):0;
      });
      /* each formula's own number, in the order they are drawn */
      var nos=refEqNos(a,0)||{},src=parasFrom(a,raw,html),k=0;
      var list=[];
      src.forEach(function(p,pi){
        var c=omFind(paraPlain(p.h),false).filter(function(f){return f.d;}).length;
        for(var q=0;q<c;q++) list.push([q?'':nos[pi]||'',pi]);
      });
      g.paras.forEach(function(p){
        if(!p.eq) return;
        var e=list[k++];
        if(!e) return;
        var pr=at&&at.ps[e[1]];
        if(!e[0]) return;
        if(!left) p.runs[0].no=e[0];
        else if(pr) beside(e[0],pr[0],pr[1]);
        else p.runs.push({t:'   '+e[0]});
      });
    }
    return true;
  }
  /* ---- A word file's -------------------------------------------------------
     one formula as Word's own maths, its run properties Word's: `f` the look
     of the words it is in, `base` their size in points, `no` its number (at
     the right margin, as one typed after a # is), `lbl` its label (a content
     control's tag, which Word does not show). '' when it has none. */
  function omDocx(tex,d,f,base,no,lbl){
    var t2=figSubst(tex,null),mml=omKnown(t2,d),x=mml?omFromMml(mml):null;
    if(!x) return '';
    function rp(s){
      return '<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>'
        +(s.b||f.b?'<w:b/>':'')+(s.i?'<w:i/>':'')
        +(s.col||f.color?'<w:color w:val="'+(s.col||f.color)+'"/>':'')
        +(f.em&&Math.abs(f.em-1)>0.01?'<w:sz w:val="'
          +Math.max(2,Math.round(base*f.em*2))+'"/>':'')+'</w:rPr>';
    }
    x=omFill(x,rp);
    if(no) x='<m:eqArr><m:eqArrPr><m:maxDist m:val="1"/><m:ctrlPr>'+rp({i:1})
      +'</m:ctrlPr></m:eqArrPr><m:e>'+x+'<m:r>'+rp({i:1})+'<m:t>#</m:t></m:r><m:r>'
      +'<m:rPr><m:nor/></m:rPr>'+rp({})+'<m:t>'+omEsc(no)+'</m:t></m:r></m:e></m:eqArr>';
    x='<m:oMath xmlns:m="'+OM_NS+'">'+x+'</m:oMath>';
    if(d) x='<m:oMathPara xmlns:m="'+OM_NS+'"><m:oMathParaPr><m:jc m:val="center"/>'
      +'</m:oMathParaPr>'+x+'</m:oMathPara>';
    var ls=d?refEqLines(tex).map(function(L){return L.name;}).join(' '):'';
    var tag=ls?'junoview.lines '+ls:d&&lbl?'junoview.label '+lbl:'';
    if(tag) x='<w:sdt><w:sdtPr><w:alias w:val="Equation label"/><w:tag w:val="'
      +omEsc(tag)+'"/></w:sdtPr><w:sdtContent>'+x+'</w:sdtContent></w:sdt>';
    return x;
  }
  /* what a screen reader says of an equation: its LaTeX, its dollars off */
  function omAlt(a){
    return String(a.text||'').replace(new RegExp(LABEL_RE.source,'g'),'')
      .replace(/\$\$?/g,'').replace(/\s+/g,' ').trim();
  }
  /* for the tests */
  function omBoot(){
    APP.omOf=function(tex,display,letters){
      return omMml(tex,display).then(function(m){return m?omFromMml(m,letters):null;});
    };
    APP.omFrom=function(mml){return omFromMml(mml);};
    APP.omFind=function(t,sure){return omFind(t,sure);};
  }
