/* 57s2-word-styles.js: what a Word file's styles, lists and symbols say,
   for its import. Part of the deck editor's single IIFE (see 00-page.js);
   it does not parse on its own. */
  /* ---- What a Word file's styles say ---------------------------------------
     A paragraph has a setting of its own, or its style's, or that of the
     style this one is based on, or the document's. Its words have theirs,
     their character style's or their paragraph's. The reader of a Word file
     (57s-logbook-docx-in.js) asks here; `sty` is the file's styles. */
  /* a setting of a paragraph with the style `sid`: the first of the
     attributes `at` that the element `n` gives */
  function dxiPprA(ppr,sid,sty,n,at){
    var v=null;
    function say(p){
      var e=dxiKid(p,n);
      if(e) at.some(function(a){v=dxiA(e,a);return v!=null;});
      return v!=null;
    }
    if(say(ppr)) return v;
    for(var g=0;sid&&g<9&&sty.m[sid];g++){
      if(say(sty.m[sid].ppr)) return v;
      sid=sty.m[sid].based;
    }
    say(sty.ppr);
    return v;
  }
  /* is a switch on: <w:b/>, but not <w:b w:val="0"/> */
  function dxiYes(e){
    return !!e&&!/^(0|false|none|off)$/.test(dxiA(e,'val')||'');
  }
  /* styles that say how a link or a note's mark looks: ours look so here */
  var DXI_OURS=/^(followed ?)?hyperlink$|^(footnote|endnote|annotation) reference$/;
  /* paragraphs that wear a style of ours, besides those of DXI_ST */
  var DXI_WORN=/^(caption|(footnote|endnote|annotation) text)$/;
  /* How a run looks: `pr` its own settings, `psid` its paragraph's style
     ('' where that is not to show; `worn`: also one ours is worn for).
     Bold and the like in a character style turn over what the paragraph's
     style has, as Word has them do. */
  function dxiLook(pr,psid,sty,worn){
    var cid=pr?dxiA(dxiKid(pr,'rStyle'),'val')||'':'';
    if(cid&&sty.m[cid]&&DXI_OURS.test(sty.m[cid].name)) cid='';
    if(!worn&&psid&&sty.m[psid]&&DXI_WORN.test(sty.m[psid].name)) psid='';
    function by(sid,n){
      for(var g=0,e;sid&&g<9&&sty.m[sid];g++){
        e=dxiKid(sty.m[sid].rpr,n);
        if(e) return e;
        sid=sty.m[sid].based;
      }
      return null;
    }
    function on(n){
      var own=dxiKid(pr,n);
      return own?dxiYes(own):dxiYes(by(cid,n))!==dxiYes(by(psid,n));
    }
    function val(n,a){
      return dxiA(dxiKid(pr,n)||by(cid,n)||by(psid,n),a||'val')||'';
    }
    var u=dxiUl(val('u')),uc=val('u','color'),va=val('vertAlign'),
      col=val('color'),shd=val('shd','fill');
    return {b:on('b'),i:on('i'),u:u,
      uc:u&&/^[0-9a-f]{6}$/i.test(uc)?uc.toLowerCase():'',
      s:on('strike')||on('dstrike'),hide:on('vanish'),
      caps:on('caps')?'all':on('smallCaps')?'small':'',
      va:va==='superscript'?'sup':va==='subscript'?'sub':'',
      color:/^[0-9a-f]{6}$/i.test(col)?col.toLowerCase():'',
      size:(+val('sz')||0)/2,
      shd:/^[0-9a-f]{6}$/i.test(shd)?shd.toLowerCase():''};
  }
  /* ---- its lists ----
     A paragraph's place in one: {nid, lvl}, or null. A style names the
     list, and the list says which of its levels is the style's. */
  function dxiListAt(ppr,sid,sty,num){
    var np=dxiKid(ppr,'numPr'),nid=dxiA(dxiKid(np,'numId'),'val'),
      lvl=dxiA(dxiKid(np,'ilvl'),'val'),own=nid!=null,from='',s=sid;
    for(var g=0;s&&g<9&&sty.m[s]&&nid==null;g++){
      var sp=dxiKid(sty.m[s].ppr,'numPr');
      nid=dxiA(dxiKid(sp,'numId'),'val');
      if(lvl==null) lvl=dxiA(dxiKid(sp,'ilvl'),'val');
      if(nid!=null) from=s;
      s=sty.m[s].based;
    }
    var n=num.nums[nid],lv=n&&num.abs[n.abs];
    if(!lv||nid==='0') return null;
    if(!own&&dxiKid(np,'ilvl')==null) lv.forEach(function(l,i){
      if(l.ps&&(l.ps===sid||l.ps===from)) lvl=i;});
    lvl=+lvl||0;
    /* (Word's own List Bullet 2 is a list of one level, further in) */
    var deep=/^list (?:bullet|number) ([2-5])$/.exec(
      ((sty.m[from]||{}).name)||'');
    return lv[lvl]?{nid:nid,n:n,lvl:lvl,lv:lv[lvl],all:lv,
      deep:deep&&!lvl?+deep[1]-1:lvl}:null;
  }
  /* The number a heading has in its list ("2.1", "Chapter 3", "B"), counted
     on `counts`: '' for a level that shows none. */
  function dxiHeadNo(at,counts){
    var c=counts[at.n.abs]=counts[at.n.abs]||[],L=at.lvl,k;
    function first(i){
      return at.n.over[i]&&at.n.over[i]>0?at.n.over[i]
        :at.all[i]?at.all[i].start:1;
    }
    for(k=0;k<L;k++) if(c[k]==null) c[k]=first(k);
    c[L]=c[L]==null?first(L):c[L]+1;
    c.length=L+1;
    if(at.lv.fmt==='none'||at.lv.fmt==='bullet') return '';
    return at.lv.txt.replace(/%([1-9])/g,function(all,d){
      var l=at.all[d-1],v=c[d-1];
      if(!l||v==null) return '';
      var f=at.lv.legal?'decimal':l.fmt;
      return f==='upperRoman'?vgRoman(v).toUpperCase()
        :f==='lowerRoman'?vgRoman(v)
        :f==='upperLetter'?vgAlpha(v).toUpperCase()
        :f==='lowerLetter'?vgAlpha(v)
        :f==='decimalZero'&&v<10?'0'+v:String(v);
    }).trim();
  }
  /* ---- its symbols ----
     Letters of the Symbol font are Greek and maths, those of Wingdings are
     arrows and ticks: the characters of that name, for a font every
     device has. */
  var DXI_SYM=['!∀#∃%&∋()∗+,−./0123456789:;<=>?'
    +'≅ΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ[∴]⊥_'
    +'‾αβχδεφγηιϕκλμνοπθρστυϖωξψζ{|}∼',
    '€ϒ′≤⁄∞ƒ♣♦♥♠↔←↑→↓°±″≥×∝∂•÷≠≡≈…|—↵'
    +'ℵℑℜ℘⊗⊕∅∩∪⊃⊇⊄⊂⊆∈∉∠∇®©™∏√⋅¬∧∨⇔⇐⇑⇒⇓'
    +'◊〈®©™∑⎛⎜⎝⎡⎢⎣⎧⎨⎩⎪ 〉∫⌠⎮⌡⎞⎟⎠⎤⎥⎦⎫⎬⎭'];
  var DXI_WING={0x21:'✏',0x22:'✂',0x28:'☎',0x2a:'✉',0x36:0x231b,0x37:'⌨',
    0x41:'✌',0x43:0x1f44d,0x44:0x1f44e,0x45:'☜',0x46:'☞',0x47:'☝',0x48:'☟',
    0x4a:'☺',0x4b:0x1f610,0x4c:'☹',0x4e:'☠',0x51:'✈',0x52:'☼',0x53:0x1f4a7,
    0x54:'❄',0x6c:'●',0x6e:'■',0x6f:'□',0x71:'❑',0x72:'❒',0x75:'◆',
    0x76:'❖',0x9f:'•',0xa7:'▪',0xa8:'◻',0xab:'★',0xd8:'➢',0xdf:'←',
    0xe0:'→',0xe1:'↑',0xe2:'↓',0xe3:'↖',0xe4:'↗',0xe5:'↙',0xe6:'↘',
    0xe7:'⬅',0xe8:'➔',0xe9:'⬆',0xea:'⬇',0xef:'⇦',0xf0:'⇨',0xf1:'⇧',
    0xf2:'⇩',0xf3:'⇔',0xfb:'✗',0xfc:'✓',0xfd:'☒',0xfe:'☑'};
  /* from 0x80: numbers in a ring, and in a disc */
  var DXI_RING='⓪①②③④⑤⑥⑦⑧⑨⑩⓿❶❷❸❹❺❻❼❽❾❿';
  /* the character at the place `c` of such a font, '' where none is known;
     null for a font that is not one */
  function dxiSym(font,c){
    var f=/^\s*(symbol|wingdings)\s*$/i.exec(font||''),w;
    if(!f) return null;
    if(c>=0xf000&&c<=0xf0ff) c-=0xf000;
    if(c===0x20) return ' ';
    if(/^w/i.test(f[1])){
      w=DXI_WING[c];
      return typeof w==='number'?String.fromCodePoint(w)
        :w||(c<0x80?'':DXI_RING.charAt(c-0x80));
    }
    return (c>=0xa0?DXI_SYM[1].charAt(c-0xa0):DXI_SYM[0].charAt(c-0x21))||'';
  }
  /* words in such a font, a letter it has no name for as it was */
  function dxiSymWords(font,t){
    return dxiSym(font,0x20)==null?t:String(t).replace(/[\s\S]/g,function(x){
      return dxiSym(font,x.charCodeAt(0))||x;});
  }
