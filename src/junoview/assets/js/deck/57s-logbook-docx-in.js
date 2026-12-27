/* 57s-logbook-docx-in.js: a Word file opened as a logbook.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Opening a Word file ----
     Read here, in the page, so it works the same in the app, the web build
     and a rendered export: the .docx is a zip (read by its central
     directory, its parts inflated by the browser's own DecompressionStream)
     of XML parts read with DOMParser. It becomes a new logbook:
       - paragraphs with Word's styles (Title, Subtitle, Heading 1-3 and
         deeper, Quote, the contents' TOC levels, Bibliography), alignment,
         spacing and line spacing, page breaks, bullets and numbers at their
         levels (from numbering.xml), and the words' bold, italic,
         underline, strikethrough, super/subscript, colour, size, highlight
         and links;
       - a section break (next page) is a section;
       - tables are tables in the text, widths and header rows kept;
       - pictures come in line with their paragraph, a floating one too, at
         its paragraph;
       - footnotes, endnotes, comments on words (with their author, date and replies),
         tracked insertions and deletions, and whether changes are tracked;
       - the header and footer, Word's PAGE and NUMPAGES fields as {n} and
         {N}, Different first page; the margins and orientation.
     A floating picture, a shape or text box, a chart and an equation come
     in too (57u), and a Letter page as Letter. What has no place here (a
     group of shapes, SmartArt, an old VML drawing, a picture in a format a
     browser cannot show) is listed in the same question a .pptx import
     asks before anything changes, and the .docx itself is never
     changed. */
  var DXI_W=DX_W;
  function dxiInflate(data){
    if(typeof DecompressionStream!=='function')
      return Promise.reject(new Error('this browser cannot unpack a .docx'));
    var ds=new DecompressionStream('deflate-raw');
    var st=new Blob([data]).stream().pipeThrough(ds);
    return new Response(st).arrayBuffer().then(function(b){return new Uint8Array(b);});
  }
  /* the zip's parts, by name: {name: Uint8Array} */
  function dxiUnzip(buf){
    var u8=new Uint8Array(buf),dv=new DataView(buf),e=-1;
    for(var i=u8.length-22;i>=Math.max(0,u8.length-65557);i--)
      if(dv.getUint32(i,true)===0x06054b50){e=i;break;}
    if(e<0) return Promise.reject(new Error('that is not a Word file'));
    var n=dv.getUint16(e+10,true),p=dv.getUint32(e+16,true),out={},jobs=[];
    var dec=new TextDecoder();
    for(var k=0;k<n;k++){
      if(dv.getUint32(p,true)!==0x02014b50) break;
      var method=dv.getUint16(p+10,true),csize=dv.getUint32(p+20,true);
      var nl=dv.getUint16(p+28,true),xl=dv.getUint16(p+30,true),cl=dv.getUint16(p+32,true);
      var lho=dv.getUint32(p+42,true);
      var name=dec.decode(u8.subarray(p+46,p+46+nl));
      p+=46+nl+xl+cl;
      var start=lho+30+dv.getUint16(lho+26,true)+dv.getUint16(lho+28,true);
      var data=u8.subarray(start,start+csize);
      (function(nm,md,d){
        if(md===0) out[nm]=d.slice();
        else if(md===8) jobs.push(dxiInflate(d).then(function(x){out[nm]=x;}));
      })(name,method,data);
    }
    return Promise.all(jobs).then(function(){return out;});
  }
  function dxiXml(z,name){
    var b=z[name];
    if(!b) return null;
    var d=new DOMParser().parseFromString(new TextDecoder().decode(b),'application/xml');
    return d.getElementsByTagName('parsererror').length?null:d;
  }
  function dxiKids(el,name){
    var out=[];
    if(!el) return out;
    for(var c=el.firstChild;c;c=c.nextSibling)
      if(c.nodeType===1&&(!name||c.localName===name)) out.push(c);
    return out;
  }
  function dxiKid(el,name){return dxiKids(el,name)[0]||null;}
  function dxiA(el,name){
    if(!el) return null;
    var v=el.getAttributeNS(DXI_W,name);
    if(v==null||v==='') v=el.getAttribute('w:'+name);
    return (v==null||v==='')?null:v;
  }
  /* a paragraph's own mark put in or deleted with changes tracked (or
     moved, which is both), as the paragraph after it keeps that (its rc: i
     or d, when, and who) */
  function dxiParaMark(el){
    var r=dxiKid(dxiKid(el,'pPr'),'rPr'),
      put=dxiKid(r,'ins')||dxiKid(r,'moveTo'),
      x=put||dxiKid(r,'del')||dxiKid(r,'moveFrom');
    if(!x) return '';
    var who=String(dxiA(x,'author')||'').replace(/[^\w .'-]/g,'').slice(0,40);
    if(who==='Junoview') who='';
    return (put?'i':'d')+(Date.parse(dxiA(x,'date')||'')||Date.now())
      +(who?':'+who:'');
  }
  function dxiOn(pr,name){
    var e=dxiKid(pr,name);
    if(!e) return false;
    var v=dxiA(e,'val');
    return !(v==='0'||v==='false'||v==='none');
  }
  function dxiRels(doc){
    var m={};
    if(!doc) return m;
    Array.prototype.forEach.call(doc.getElementsByTagName('Relationship'),function(r){
      m[r.getAttribute('Id')]={t:r.getAttribute('Target')||'',
        ext:r.getAttribute('TargetMode')==='External',type:r.getAttribute('Type')||''};
    });
    return m;
  }
  function dxiB64(u8){
    var s='',CH=0x8000;
    for(var i=0;i<u8.length;i+=CH) s+=String.fromCharCode.apply(null,u8.subarray(i,i+CH));
    return btoa(s);
  }
  /* an on/off property that says: true, false, or not said (null) */
  function dxiSays(pr,name){
    return dxiKid(pr,name)?dxiOn(pr,name):null;
  }
  var DXI_BRK=['keepNext','keepLines','widowControl','pageBreakBefore',
    'contextualSpacing'];
  function dxiBrk(pr){
    var o={};
    DXI_BRK.forEach(function(n){o[n]=dxiSays(pr,n);});
    return o;
  }
  /* ...by a paragraph, its style, the styles it is based on, and the
     document (Word's order); `sid` the style's id */
  function dxiBrkOf(ppr,sid,sty,n){
    var v=ppr?dxiSays(ppr,n):null;
    for(var g=0;v==null&&sid&&g<8;g++){
      var s=sty.m[sid];
      if(!s) break;
      v=s.brk[n];sid=s.based;
    }
    if(v==null&&sty.brk) v=sty.brk[n];
    return v;
  }
  /* the styles: id -> {name, basedOn} */
  function dxiStyles(doc){
    var m={},base=11,def='';
    if(!doc) return {m:m,base:base};
    Array.prototype.forEach.call(doc.getElementsByTagNameNS(DXI_W,'style'),function(s){
      var id=dxiA(s,'styleId');
      if(!id) return;
      m[id]={name:String(dxiA(dxiKid(s,'name'),'val')||id).toLowerCase(),
        based:dxiA(dxiKid(s,'basedOn'),'val'),brk:dxiBrk(dxiKid(s,'pPr')),
        ppr:dxiKid(s,'pPr'),rpr:dxiKid(s,'rPr')};
      if(dxiA(s,'type')==='paragraph'&&dxiA(s,'default')==='1') def=id;
    });
    var pd=doc.getElementsByTagNameNS(DXI_W,'pPrDefault')[0],
      brk=dxiBrk(pd&&dxiKid(pd,'pPr'));
    var dd=doc.getElementsByTagNameNS(DXI_W,'rPrDefault')[0];
    var sz=dd&&dd.getElementsByTagNameNS(DXI_W,'sz')[0];
    if(sz&&+dxiA(sz,'val')) base=+dxiA(sz,'val')/2;
    /* the ordinary paragraph's own size, over the document's */
    for(var ds=def,dg=0;ds&&m[ds]&&dg<8;ds=m[ds].based,dg++){
      var dz=m[ds].rpr&&+dxiA(dxiKid(m[ds].rpr,'sz'),'val');
      if(dz){base=dz/2;break;}
    }
    var lg=dd&&dd.getElementsByTagNameNS(DXI_W,'lang')[0];
    return {m:m,base:base,def:def,brk:brk,lang:lg?dxiA(lg,'val'):'',
      ppr:pd&&dxiKid(pd,'pPr')};
  }
  /* a Word style as a logbook paragraph's own (title, h1 ...) */
  var DXI_ST={'title':'title','subtitle':'subtitle','heading 1':'h1',
    'heading 2':'h2','heading 3':'h3','heading 4':'h3','heading 5':'h3',
    'heading 6':'h3','quote':'quote','intense quote':'quote',
    /* what Word, LibreOffice and pandoc call a line of code */
    'code block':'pre','code':'pre','source code':'pre','sourcecode':'pre',
    'html preformatted':'pre','preformatted text':'pre','plain text':'pre',
    'macro text':'pre',
    'toc heading':'toch','toc 1':'toc1','toc 2':'toc2','toc 3':'toc3',
    'bibliography heading':'bibh','bibliography':'bib',
    'table of figures':'lof'};
  function dxiSt(id,sty){
    for(var g=0;id&&g<8;g++){
      var s=sty.m[id];
      if(!s) break;
      if(DXI_ST[s.name]) return DXI_ST[s.name];
      id=s.based;
    }
    return '';
  }
  /* numbering: numId -> {abstract, starts} ; abstract -> [fmt by level] */
  function dxiNumbering(doc){
    var abs={},nums={};
    if(!doc) return {abs:abs,nums:nums};
    Array.prototype.forEach.call(doc.getElementsByTagNameNS(DXI_W,'abstractNum'),function(a){
      var id=dxiA(a,'abstractNumId'),lv=[];
      dxiKids(a,'lvl').forEach(function(l){
        var from=dxiA(dxiKid(l,'start'),'val');
        lv[+dxiA(l,'ilvl')||0]={fmt:dxiA(dxiKid(l,'numFmt'),'val')||'bullet',
          txt:dxiA(dxiKid(l,'lvlText'),'val')||'',
          start:from==null?1:+from||0,
          /* the paragraph style it is for */
          ps:dxiA(dxiKid(l,'pStyle'),'val')||'',
          legal:dxiYes(dxiKid(l,'isLgl'))};
      });
      abs[id]=lv;
    });
    Array.prototype.forEach.call(doc.getElementsByTagNameNS(DXI_W,'num'),function(n){
      var id=dxiA(n,'numId'),o={abs:dxiA(dxiKid(n,'abstractNumId'),'val'),over:{}};
      dxiKids(n,'lvlOverride').forEach(function(ov){
        var so=dxiKid(ov,'startOverride');
        if(so) o.over[+dxiA(ov,'ilvl')||0]=+dxiA(so,'val')||1;
      });
      nums[id]=o;
    });
    return {abs:abs,nums:nums};
  }
  /* a bullet as Word writes it: the character, or its place in Symbol or
     Wingdings */
  var DXI_MARK=[['circle',/^[o\u25e6\u25cb]$/],
    ['square',new RegExp('^[\u25aa\u25a0\u25a1\u25fb\u25fc\u2751\u2752'
      +'\uf06e\uf06f\uf071\uf072\uf0a7\uf0a8\u00a7]$')],
    ['dash',/^[-\u2010-\u2014\u2212]$/],
    ['arrow',new RegExp('^[\u25b8\u25b6\u25ba\u2192\u2794\u27a2'
      +'\uf0d8\uf0e0\uf0e8\u00d8]$')],
    ['check',/^[\u2713\u2714\u2611\uf0fc\uf0fe\u00fc]$/]];
  function dxiListKind(lv){
    var k=DXI_LIST[lv.fmt]||'bullet';
    if(k==='number'&&/\)$/.test(lv.txt)) return 'paren';
    if(k==='bullet') DXI_MARK.forEach(function(m){if(m[1].test(lv.txt)) k=m[0];});
    return k;
  }
  var DXI_LIST={decimal:'number',lowerLetter:'alpha',upperLetter:'alpha-upper',
    lowerRoman:'roman',upperRoman:'roman-upper',bullet:'bullet'};
  /* Word's page number formats, as ours */
  var DXI_PNF={lowerRoman:'i',upperRoman:'I',lowerLetter:'a',upperLetter:'A'};
  /* the plain words of an element (a footnote, a comment, a header) */
  function dxiText(el){
    var out=[];
    dxiKids(el,'p').forEach(function(p){
      var t='';
      Array.prototype.forEach.call(p.getElementsByTagNameNS(DXI_W,'*'),function(x){
        if(x.localName==='t') t+=x.textContent;
        else if(x.localName==='tab') t+=' ';
      });
      out.push(t.trim());
    });
    return out.filter(Boolean).join(' ');
  }
  /* The reading, part by part, into a logbook */
  function dxiBuild(z,name){
    var lost={},pics=0;
    function lose(what){lost[what]=(lost[what]||0)+1;}
    var doc=dxiXml(z,'word/document.xml');
    if(!doc) throw new Error('that file has no Word document in it');
    var rels=dxiRels(dxiXml(z,'word/_rels/document.xml.rels'));
    var sty=dxiStyles(dxiXml(z,'word/styles.xml'));
    var num=dxiNumbering(dxiXml(z,'word/numbering.xml'));
    var base=sty.base||11,lfonts=dxiFonts(z);
    var norm=dxiNormal(sty,lfonts,base);
    var fxEnv={theme:dxiFxTheme(z),unit:1};   /* its unit: the page's */
    var notes={};
    var fd=dxiXml(z,'word/footnotes.xml');
    if(fd) Array.prototype.forEach.call(fd.getElementsByTagNameNS(DXI_W,'footnote'),function(f){
      var id=dxiA(f,'id');
      if(+id>0) notes[id]=dxiText(f);
    });
    /* its endnotes: `enOf` the id one gets here, `ens` those marked, in
       order */
    var ends={},ens=[],enId='e'+Date.now().toString(36)+'w';
    var ed=dxiXml(z,'word/endnotes.xml');
    if(ed) Array.prototype.forEach.call(ed.getElementsByTagNameNS(DXI_W,'endnote'),function(f){
      var id=dxiA(f,'id');
      if(+id>0) ends[id]=dxiText(f);
    });
    function enMark(id){
      return '<sup data-en="'+esc(id).replace(/"/g,'')+'">\u200b</sup>';}
    var cmts={};
    var cd=dxiXml(z,'word/comments.xml');
    if(cd) Array.prototype.forEach.call(cd.getElementsByTagNameNS(DXI_W,'comment'),function(c){
      cmts[dxiA(c,'id')]={by:dxiA(c,'author')||'',t:Date.parse(dxiA(c,'date')||'')||Date.now(),
        paras:dxiKids(c,'p').map(function(p){
          var t='';
          Array.prototype.forEach.call(p.getElementsByTagNameNS(DXI_W,'t'),function(x){t+=x.textContent;});
          return t.trim();}).filter(Boolean)};
    });
    var stt=dxiXml(z,'word/settings.xml');
    var tracked=!!(stt&&stt.getElementsByTagNameNS(DXI_W,'trackRevisions').length);
    var body=doc.getElementsByTagNameNS(DXI_W,'body')[0];
    var finalSect=dxiKid(body,'sectPr'),allSect=[];
    /* every section's, in order. A section's own says how it starts, so
       whether the next one starts on a new page is the next one's to say */
    Array.prototype.forEach.call(body.getElementsByTagNameNS(DXI_W,'sectPr'),
      function(s){if(s.parentNode.localName!=='sectPrChange') allSect.push(s);});
    function runsOn(spr){
      var nx=allSect[allSect.indexOf(spr)+1];
      return !!nx&&/^(continuous|nextColumn)$/.test(dxiA(dxiKid(nx,'type'),'val')||'');
    }
    /* the page: size, margins, orientation (the last section's, Word's) */
    var pgSz=dxiKid(finalSect,'pgSz'),pgMar=dxiKid(finalSect,'pgMar');
    var wmm=pgSz?(+dxiA(pgSz,'w'))/56.6929:210,hmm=pgSz?(+dxiA(pgSz,'h'))/56.6929:297;
    /* A4 or Letter, either way round; another size as the nearer */
    var pgp=dxuPage(wmm,hmm);
    if(pgp.off)
      lose('page of '+Math.round(wmm)+' × '+Math.round(hmm)+' mm (it comes in as '
        +pgp.label+')');
    function margins(mar){
      if(!mar) return null;
      var m={};
      [['top','t'],['right','r'],['bottom','b'],['left','l']].forEach(function(e){
        var v=+dxiA(mar,e[0]);
        m[e[1]]=Math.round((isFinite(v)?Math.abs(v)/56.6929:25.4)*100)/100;
      });
      return m;
    }
    var lbm=margins(pgMar);
    var pw=pgp.w,ph=pgp.h;
    fxEnv.unit=ph/25.4*72/SW_REF_H;
    /* what we build */
    var secs=[{ps:[],imgs:[],cms:[]}],fnStore={},cmMap={},oidN=0;
    /* what 57u needs to read a drawing, and the floating things' anchors,
       for after the words are laid out */
    var pend=[];
    var cxd={z:z,rels:rels,books:z.__books,pw:pw,ph:ph,lbm:lbm,base:base,lose:lose,pend:pend,
      theme:dxiFxTheme(z),lines:dxuThemeLines(z),norm:norm,
      rooms:function(ps){
        dxiRooms(ps,function(p){return styOf.get(p);},norm,base);},
      nObj:0,n:function(){return oidN++;},sec:function(){return secs.length-1;},
      pi:function(){return cur().ps.length;},
      paragraph:function(p,ink){
        inkOf=ink||'';
        try{return paragraph(p);}finally{inkOf='';}
      }};
    var inkOf='';   /* the ink of the shape whose words are being read */
    /* The page the section being read is on: its own where it says one.
       `spn` is its sectPr's place in allSect. */
    var home={id:pgp.id,w:pw,h:ph,m:lbm},spn=0;
    function onPage(q){
      cxd.pw=pw=q.w;cxd.ph=ph=q.h;cxd.lbm=lbm=q.m;
      cur().pg=q;
    }
    function pageOfSect(){
      var sz=dxiKid(allSect[spn],'pgSz'),q=sz?dxuPage((+dxiA(sz,'w'))/56.6929,
        (+dxiA(sz,'h'))/56.6929):null;
      return {id:q?q.id:home.id,w:q?q.w:home.w,h:q?q.h:home.h,
        m:margins(dxiKid(allSect[spn],'pgMar'))||home.m};
    }
    /* bookmarks, and what links go to */
    var bmEnv={open:[],seen:{},map:{},hid:{},want:{}},bmIds={},bmPend='';
    function bmMark(el){
      var id=dxiA(el,'id')||'';
      if(el.localName==='bookmarkStart') bmIds[id]=dxiA(el,'name')||'';
      var n=String(bmIds[id]||'').replace(/[<>&"\u0002]/g,'');
      return n&&n!=='_GoBack'?'\u0002B'+(el.localName==='bookmarkStart'?'+':'-')+n
        +'\u0002':'';
    }
    function cur(){return secs[secs.length-1];}
    /* a link's first tag: to an address, or to a place in the file */
    function linkTag(url,anc){
      if(url) return '<a href="'+esc(url)+'">';
      if(!anc) return '';
      bmEnv.want[anc]=1;
      return '<a data-wa="'+esc(anc)+'">';
    }
    /* a link made with a field: HYPERLINK "address" \\l "place" */
    function linkField(code){
      var m=/^\s*HYPERLINK\b(.*)$/i.exec(code||''),l,u;
      if(!m) return '';
      l=/\\l\s+(?:"([^"]*)"|(\S+))/i.exec(m[1]);
      u=/^\s*(?:"([^"]*)"|([^\s\\"]\S*))/.exec(m[1]);
      u=u?(u[1]||u[2]||''):'';
      l=l?(l[1]||l[2]||''):'';
      return linkTag(u&&l?u+'#'+l:u,u?'':l);
    }
    /* runs to HTML: `st` the paragraph's state (its pictures, a page break
       met in it) */
    function runs(el,st){
      var h='';
      dxiKids(el).forEach(function(c){
        var ln=c.localName;
        if(ln==='r') h+=run(c,st);
        else if(ln==='hyperlink'){
          var rid=c.getAttributeNS(DX_R,'id')||c.getAttribute('r:id');
          var tgt=rid&&rels[rid]&&rels[rid].ext?rels[rid].t:'';
          var inner=runs(c,st);
          var lk=linkTag(tgt,dxiA(c,'anchor')||'');
          h+=lk?lk+inner+'</a>':inner;
        }
        else if(ln==='bookmarkStart'||ln==='bookmarkEnd') h+=bmMark(c);
        /* (words moved are deleted from one place and put in another) */
        else if(/^(ins|del|moveTo|moveFrom)$/.test(ln)){
          var who=String(dxiA(c,'author')||'').replace(/[^\w .'-]/g,'').slice(0,40);
          if(who==='Junoview') who='';   /* ours, with no name given */
          var t=Date.parse(dxiA(c,'date')||'')||Date.now(),
            tg=ln==='ins'||ln==='moveTo'?'ins':'del';
          h+='<'+tg+(who?' data-a="'+esc(who)+'"':'')+' data-t="'+t+'">'
            +runs(c,st)+'</'+tg+'>';
        }
        else if(ln==='commentRangeStart'){
          var cid=dxiA(c,'id');
          if(cmts[cid]){
            var mk='m'+Date.now().toString(36)+'x'+cid;
            cmMap[cid]=mk;
            h+='<span data-cm="'+mk+'">';
            st.open=(st.open||0)+1;
            st.cms.push(cid);
          }
        }
        else if(ln==='commentRangeEnd'){
          if(cmMap[dxiA(c,'id')]&&st.open){h+='</span>';st.open--;}
        }
        else if(ln==='smartTag'||ln==='customXml'||ln==='fldSimple'||ln==='sdt'
                ||ln==='sdtContent'||ln==='bdo'||ln==='dir'){
          var sl=ln==='fldSimple'?linkField(dxiA(c,'instr')):'';
          var hhC=ln==='sdt'&&hohDocxIs(c);
          h+=sl+(hhC?'<span data-hh="1">':'')
            +runs(ln==='sdt'?dxuLabelled(c,st):c,st)
            +(hhC?'</span>':'')+(sl?'</a>':'');
        }
        /* an equation as LaTeX the logbook typesets */
        else if(ln==='oMath'||ln==='oMathPara'){
          var eqq={lines:st.eqLines},eq=dxuEquation(c,eqq);
          st.eqLines=null;
          if(eq&&eqq.eqn) st.eqn=1;   /* and its number */
          if(eq) h+=esc(eq); else lose('equation');
        }
      });
      return h;
    }
    function run(r,st){
      var pr=dxiKid(r,'rPr'),o='',cl='',done='';
      function wrap(a,b){o+=a;cl=b+cl;}
      /* a tag of a link's: between the words' own, not inside them */
      function mark(t){done+=(h?o+h+cl:'')+t;h='';}
      /* a picture: `first` for one before all the paragraph's words */
      function pic(a){
        /* (one in a text box is that box's: dxuShape) */
        if(cxd.held){cxd.held.push(a);return;}
        if(!st.said&&!h.replace(/<br>/g,'').trim()) a.__first=1;
        st.pics.push(a);
      }
      /* its own font, its character style's, its paragraph's */
      var fw=dxiFontOf(pr,lfonts.theme)
        ||norm.charFont(pr?dxiA(dxiKid(pr,'rStyle'),'val'):'')||st.pf||'',
        face=fw,look=dxiLook(pr,st.look,sty);
      fw=norm.fontId(fw);
      if(fw) wrap('<span data-font="'+esc(fw)+'">','</span>');
      /* its text effects, at the size of its words */
      var fxSz=(pr&&+dxiA(dxiKid(pr,'sz'),'val')/2)||st.pz||base,
        fxR=dxiFxRun(pr,sty,fxEnv,fxSz),fxFill=fxR.fill,fxAt;
      delete fxR.fill;
      fxAt=tfxAttr(fxR);
      if(fxAt) wrap('<span data-tfx="'+esc(fxAt).replace(/"/g,'&quot;')+'">',
        '</span>');
      if(look.b) wrap('<b>','</b>');
      if(look.i) wrap('<i>','</i>');
      if(look.u) wrap('<u>','</u>');
      if(look.s) wrap('<s>','</s>');
      if(look.va) wrap('<'+look.va+'>','</'+look.va+'>');
      var css='';
      if(look.color&&(inkOf?look.color!==inkOf
          :look.color!=='000000'&&look.color!==norm.color))
        css+='color:#'+look.color+';';
      else if(fxFill) css+='color:'+fxFill+';';
      /* (against the size its style has: words as big as their heading
         are the heading's) */
      if(look.size&&Math.abs(look.size-(st.sz||base))>0.4)
        css+='font-size:'+(Math.round(look.size/(st.sz||base)*1000)/1000)+'em;';
      if(css) wrap('<span style="'+css+'">','</span>');
      if(pr||look.shd){
        var hl=dxiA(dxiKid(pr,'highlight'),'val');
        var HL={yellow:'#fff59d',green:'#c8e6c9',cyan:'#b2ebf2',magenta:'#f8bbd0',
          blue:'#bbdefb',red:'#ffcdd2',lightGray:'#e0e0e0',darkYellow:'#fff176',
          darkGreen:'#81c784',darkCyan:'#4dd0e1',darkMagenta:'#ce93d8',
          darkBlue:'#90caf9',darkRed:'#ef9a9a',darkGray:'#bdbdbd'};
        hl=HL[hl]||'';
        /* a highlight in any other colour is the words' shading */
        if(!hl&&look.shd&&look.shd!=='ffffff') hl='#'+look.shd;
        if(hl) wrap('<span data-hl="1" style="background-color:'+hl+'">','</span>');
      }
      var h='';
      dxiKids(r).forEach(function(c){
        var ln=c.localName;
        /* a field: its code read, its result shown -- but a citation of
           ours (ADDIN JUNOVIEW.CITE) comes back as the citation itself */
        if(ln==='fldChar'){
          var ft=dxiA(c,'fldCharType');
          /* (a field can be inside another's result: the page number of a
             line of a contents list that is a link) */
          if(ft==='begin') st.flds.push(st.fld={code:'',res:false});
          else if(ft==='separate'&&st.fld){
            st.fld.res=true;
            var lt=linkField(st.fld.code);
            if(lt){st.fld.a=1;mark(lt);}
            /* an endnote's mark, or its note's number (JUNOVIEW.EN) */
            var ce=/ADDIN JUNOVIEW\.EN\s+(\w+)\s*$/.exec(st.fld.code);
            if(ce){mark(enMark(ce[1]));st.fld.skip=true;}
            /* and a reference of ours (JUNOVIEW.REF) as the token, a label
               (JUNOVIEW.LABEL) onto its paragraph */
            var cm2=/ADDIN JUNOVIEW\.(CITE|REF|LABEL)\s+(.+?)\s*$/.exec(st.fld.code);
            if(cm2&&cm2[1]==='LABEL'){st.lbl=cm2[2];st.fld.skip=true;}
            else if(cm2){h+=esc(cm2[2]);st.fld.skip=true;}
          }
          else if(ft==='end'){
            var cm3=st.fld&&!st.fld.res
              ?/ADDIN JUNOVIEW\.LABEL\s+(.+?)\s*$/.exec(st.fld.code):null;
            if(cm3) st.lbl=cm3[1];
            if(st.fld&&st.fld.a) mark('</a>');
            st.flds.pop();
            st.fld=st.flds[st.flds.length-1]||null;
          }
          return;
        }
        if(ln==='instrText'||ln==='delInstrText'){if(st.fld) st.fld.code+=c.textContent;return;}
        if(st.flds.some(function(f){return !f.res||f.skip;})) return;
        /* words Word hides are not on its page, nor on ours */
        if(look.hide&&/^(t|delText|tab|ptab|sym|cr)$/.test(ln)){
          if(!st.hid) lose('hidden passage');
          st.hid=1;
          return;
        }
        if(ln==='t'||ln==='delText'){
          var ws=dxiSymWords(face,c.textContent);
          h+=esc(look.caps?ws.toLocaleUpperCase():ws);
          st.hid=0;
          if(ws.trim()) st.said=1;
        }
        else if(ln==='sym'){
          var sf=dxiA(c,'font')||'',sc=parseInt(dxiA(c,'char')||'',16)||0,
            sw=dxiSym(sf,sc);
          if(sw==null&&(sc<0xe000||sc>0xf8ff)) sw=String.fromCharCode(sc);
          if(sw) h+=esc(sw); else lose('symbol of the font '+sf);
        }
        else if(ln==='tab'||ln==='ptab') h+='\t';
        else if(ln==='br'){
          var bt=dxiA(c,'type');
          if(bt==='page'){h+='\u0001PB\u0001';}
          else if(bt!=='column') h+='<br>';
        }
        else if(ln==='cr') h+='<br>';
        else if(ln==='noBreakHyphen') h+='-';
        else if(ln==='softHyphen') h+='\u00ad';
        else if(ln==='footnoteReference'){
          var id=dxiA(c,'id'),fid='n'+Date.now().toString(36)+'f'+id;
          fnStore[fid]={t:notes[id]||''};
          h+='<sup data-fn="'+fid+'">​</sup>';
        }
        else if(ln==='drawing'||ln==='pict'||ln==='object'){
          [].concat(picture(c)||[]).forEach(pic);
        }
        /* Word writes a shape or text box twice: the drawing it means
           (Choice) and an old VML one for older readers (Fallback). Use
           the drawing, or the old one when there is no other. */
        else if(ln==='AlternateContent'){
          var ch=dxiKid(c,'Choice'),fb=dxiKid(c,'Fallback');
          var dr=(ch&&(dxiKid(ch,'drawing')||dxiKid(ch,'pict')))
            ||(fb&&(dxiKid(fb,'drawing')||dxiKid(fb,'pict')));
          if(dr){
            [].concat(picture(dr,fb&&dxiKid(fb,'drawing'))||[])
              .forEach(function(a){if(!a.grp) hohDocxGet(dr,a);pic(a);});
          }
        }
        else if(ln==='endnoteReference'){
          var eid=dxiA(c,'id');
          if(ens.indexOf(eid)<0) ens.push(eid);
          mark(enMark(enId+eid));
        }
      });
      return done+(h?(o+h+cl):'');
    }
    /* `alt`: the drawing beside it, for one this cannot read (a newer
       chart's ordinary one, or its picture) */
    function picture(el,alt){
      var gd=el.getElementsByTagNameNS('http://schemas.openxmlformats.org/drawingml/2006/main','graphicData')[0];
      var uri=gd?String(gd.getAttribute('uri')||''):'';
      /* a floating one is anchored, and lands where Word put it */
      var anchor=el.getElementsByTagNameNS(DXU_WP,'anchor')[0]||null;
      var ex0=el.getElementsByTagNameNS(DXU_WP,'extent')[0];
      var wmm0=ex0?(+ex0.getAttribute('cx')||0)/DX_EMU_MM:80;
      var hmm0=ex0?(+ex0.getAttribute('cy')||0)/DX_EMU_MM:60;
      if(/wordprocessing(Group|Canvas)$/.test(uri)) return grouped(gd,anchor,wmm0,hmm0);
      if(!dxuNs(el,DXU_A,'blip').length||/wordprocessingShape/.test(uri)){
        var made=null;
        if(/chart/.test(uri)){
          made=dxuChart(gd,wmm0,hmm0,cxd);
          if(!made&&alt&&alt!==el) return picture(alt);
          if(made){
            made.oid='d'+Date.now().toString(36)+(oidN++);
            if(anchor||cxd.at) dxuPlace(made,anchor,wmm0,hmm0,cxd);
            else{made.wrap='inline';
              made.x=((lbm&&lbm.l)||25.4)/pw*100;made.y=((lbm&&lbm.t)||25.4)/ph*100;}
          } else lose('chart');
        }
        else if(/wordprocessingShape/.test(uri)){
          var wsp=gd.getElementsByTagNameNS(DXU_WPS,'wsp')[0];
          made=wsp?dxuShape(wsp,anchor,wmm0,hmm0,cxd):null;
          if(cxd.more) return together([].concat(made||[]),!anchor);
          if(!made) lose('shape or text box');
        }
        else if(/diagram/.test(uri)) lose('SmartArt diagram');
        else if(el.localName==='pict'||el.localName==='object') lose('old-style drawing');
        else lose('drawing');
        if(made&&made.wrap!=='inline') made.__float=1;
        return made;
      }
      var docPr=dxuNs(el,DXU_WP,'docPr')[0];
      return image(el,anchor,wmm0,hmm0,docPr);
    }
    /* things that move together: our own group, unless they are a picture
       and its caption. What a text box of theirs held is with them. One
       that was in line with the words (`inl`) has its line's place. */
    function together(got,inl){
      got=got.concat(cxd.more||[]);
      cxd.more=null;
      if(got.length===2) dxiTie(got[got[0].__cpt?1:0],got[got[0].__cpt?0:1],ph);
      var id='g'+Date.now().toString(36)+(oidN++),
        two=got.length===2&&got[0].cap&&got[0].cap===got[1].capOf;
      got.forEach(function(a){
        a.__float=1;
        if(inl) a.__inl=1;
        if(got.length>1&&!two) a.grp=id;
      });
      return got;
    }
    /* each thing of a group, or of a drawing canvas */
    function grouped(gd,anchor,wmm,hmm){
      var got=[],was=cxd.at,al=cxd.al;
      dxuGroup(gd.firstElementChild,wmm,hmm).forEach(function(g){
        cxd.at={x:g.x,y:g.y,w:wmm,h:hmm,al:al};
        var n=g.el.localName,a=null;
        if(n==='wsp') a=dxuShape(g.el,anchor,g.w,g.h,cxd);
        else if(n==='pic') a=image(g.el,anchor,g.w,g.h,
          g.el.getElementsByTagNameNS('*','cNvPr')[0]);
        else{
          var ch=dxuNs(g.el,DXU_A,'graphicData')[0];
          a=ch&&dxuChart(ch,g.w,g.h,cxd);
          if(a){
            a.oid='d'+Date.now().toString(36)+(oidN++);
            dxuPlace(a,anchor,g.w,g.h,cxd);
          } else lose('chart');
        }
        got=got.concat(a||[],cxd.more||[]);
        cxd.more=null;
      });
      cxd.at=was;
      if(!got.length) lose('group of shapes');
      return together(got,!anchor);
    }
    /* the picture's own bytes and kind, or null */
    function media(el){
      var blip=dxuNs(el,DXU_A,'blip')[0];
      var rid=blip&&(blip.getAttributeNS(DX_R,'embed')||blip.getAttribute('r:embed'));
      var rel=rid&&rels[rid];
      if(!rel){lose('picture');return null;}
      var path='word/'+rel.t.replace(/^\.\//,'').replace(/^\/word\//,'');
      if(rel.t.charAt(0)==='/') path=rel.t.slice(1);
      var bytes=z[path],ext=(path.split('.').pop()||'').toLowerCase();
      var MIME={png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',
        bmp:'image/bmp',webp:'image/webp',svg:'image/svg+xml'};
      if(!bytes||!MIME[ext]){lose('picture in .'+ext+' (a format a browser cannot show)');return null;}
      return {bytes:bytes,mime:MIME[ext]};
    }
    cxd.media=media;
    /* the picture `el` holds, `wmm2` by `hmm2`; `docPr` has its words */
    function image(el,anchor,wmm2,hmm2,docPr){
      var got=media(el);
      if(!got) return null;
      var maxw=pw-((lbm&&lbm.l)||25.4)-((lbm&&lbm.r)||25.4);
      if(wmm2>maxw&&!cxd.at){hmm2*=maxw/wmm2;wmm2=maxw;}
      pics++;
      var im={k:'image',src:'',
        x:((lbm&&lbm.l)||25.4)/pw*100,y:((lbm&&lbm.t)||25.4)/ph*100,
        w:Math.round(wmm2/pw*100*1000)/1000,h:Math.round(hmm2/ph*100*1000)/1000,
        wrap:'inline',oid:'d'+Date.now().toString(36)+(oidN++),
        alt:docPr?String(docPr.getAttribute('descr')||''):''};
      /* a floating picture where Word put it, wrapped as Word did */
      if(anchor||cxd.at){dxuPlace(im,anchor,wmm2,hmm2,cxd);im.__float=1;}
      im.src='data:'+got.mime+';base64,'+dxiB64(dxuPicture(im,el,got.bytes,cxd));
      return im;
    }
    /* one Word paragraph: its words, and the paragraphs it becomes */
    var capped=null,   /* the letter of the paragraph to come */
      hdNo={};         /* the numbers its headings have come to */
    function paragraph(pe){
      var ppr=dxiKid(pe,'pPr'),at={};
      var sid=(ppr&&dxiA(dxiKid(ppr,'pStyle'),'val'))||sty.def;
      var dcap=ppr?lbDcFromXml(ppr,pe):null;
      if(dcap&&dcap.t){capped=dcap;return [];}
      if(ppr){
        var st=dxiSt(dxiA(dxiKid(ppr,'pStyle'),'val'),sty);
        if(st) at.st=st;
        var ln=dxiLine(ppr,pe,lfonts);
        if(ln) at.lh=ln;
      }
      var jc=dxiPprA(ppr,sid,sty,'jc',['val']);
      if(jc==='center') at.al='c';
      else if(jc==='right'||jc==='end') at.al='r';
      else if(jc==='both'||jc==='distribute') at.al='j';
      /* (the first page is begun already) */
      if(dxiBrkOf(ppr,sid,sty,'pageBreakBefore')&&(secs.length>1||cur().ps.length))
        at.pb=1;
      var la=dxiListAt(ppr,sid,sty,num),hno='';
      if(la&&/^h[123]$/.test(at.st||'')&&la.lv.fmt!=='bullet')
        hno=dxiHeadNo(la,hdNo);
      else if(la&&la.lv.fmt!=='none'){
        at.list=dxiListKind(la.lv);
        /* the kind at the first level: the levels turn it (paraBaseKind) */
        if(typeof paraBaseKind==='function') at.list=paraBaseKind(at.list,la.deep);
        at.lvl=Math.min(8,la.deep);
        if(la.n.over[la.lvl]>1) at.start=la.n.over[la.lvl];
        /* the list it is of. Numbered lists made from one definition go on
           counting through the document, unless one of them says where it
           starts */
        at.ln=la.n.over[la.lvl]?'w'+la.nid:'a'+la.n.abs;
      }
      if(!at.list&&!at.st){
        var left=+dxiPprA(ppr,sid,sty,'ind',['left','start'])||0;
        if(left>300) at.lvl=Math.min(8,Math.round(left/(base*20*1.5)));
      }
      /* what its style says about its lines and its font, where that is
         not what an ordinary paragraph of the file has (a heading, a
         quotation and the like wear the logbook's own) */
      if(!at.st) norm.style(at,sid,ppr,pe);
      /* where a page may end in it (a heading is kept anyway) */
      if(!LB_KEEP_ST.test(at.st||'')){
        if(dxiBrkOf(ppr,sid,sty,'keepNext')) at.kn=1;
        if(at.st!=='pre'&&dxiBrkOf(ppr,sid,sty,'keepLines')) at.kl=1;
      }
      if(dxiBrkOf(ppr,sid,sty,'widowControl')===false) at.nw=1;
      if(dxiOn(ppr,'suppressLineNumbers')) at.nl=1;
      var state={pics:[],cms:[],open:0,flds:[],fld:null,look:at.st?'':sid,
        pf:at.st?'':norm.paraFont(sid),pz:norm.paraSize(sid),
        sz:at.st?norm.styleSize(sid,at.st,base):base};
      cxd.al=at.al||'';
      var html=runs(pe,state);
      while(state.open>0){html+='</span>';state.open--;}
      state.flds.forEach(function(f){if(f.a) html+='</a>';});
      if(bmPend){html=bmPend+html;bmPend='';}
      if(capped){html=esc(capped.t)+html;at.dc=capped.dc;capped=null;}
      var out=[];
      if(state.lbl) at.lbl=state.lbl;
      if(state.eqn) at.eqn=1;
      String(html).split('\u0001PB\u0001').forEach(function(part,i){
        var a2={};for(var k in at) a2[k]=at[k];
        if(i>0){a2.pb=1;delete a2.lbl;delete a2.dc;delete a2.eqn;}
        if(i>0||part||!state.pics.length||!out.length) out.push(paraNew(a2,part));
      });
      /* a paragraph that only held pictures is their lines; words and a
         picture are the words, then the picture's line */
      var wordless=out.length===1&&!paraPlain(out[0].h)
        .replace(/​|\u0002[^\u0002]*\u0002/g,'').trim()
        &&!/data-(?:fn|en)=/.test(out[0].h);
      /* a floating thing sits on its page, not on a line of its own; a
         paragraph that held only one stays, as Word keeps it */
      var inl=state.pics.filter(function(im){return !im.__float;});
      if(wordless&&state.pics.length&&(inl.length===state.pics.length
         ||state.pics.every(function(im){return im.__inl;}))) out=[];
      var lead=[],tail=[];
      state.pics.forEach(function(im){
        var fl=im.__float,first=im.__first;
        delete im.__float;delete im.__first;delete im.__inl;
        cur().imgs.push(im);
        if(!fl) (first?lead:tail).push(paraNew({obj:im.oid,
          al:at.al==='c'||at.al==='r'?at.al:''},'​'));
      });
      if(out[0]){
        /* a heading's number in its list is words before it, as it goes
           out (57j): lbHeadNoOff makes the numbers ours where all are
           alike */
        if(hno&&!wordless) out[0].h=esc(hno)+'\u2002'+out[0].h;
        /* a caption, and an endnote's words of ours: read once all are in */
        var snm=(sty.m[sid]||{}).name;
        if(snm==='caption') out[0].cpt=Object.assign(dxiLook(null,sid,sty,1),
          {base:base,ph:ph,font:norm.face(sid)});
        if(snm==='endnote text') out[0].ent=1;
        if(lead.length){
          out[0].h=out[0].h.replace(/^(?:<br>)+/,'');
          delete out[0].pb;
        }
      }
      out=lead.concat(out,tail);
      if(at.pb&&out[0]&&out[0].obj) out[0].pb=1;
      state.cms.forEach(function(cid){cur().cms.push({cid:cid,
        q:''});});
      /* the room Word has round it, and none between the lines of a
         picture and of the words it was in one paragraph with */
      out.forEach(function(p,k){
        var w=norm.room(ppr,sid,at.st),n=out.length-tail.length;
        w.tight=dxiBrkOf(ppr,sid,sty,'contextualSpacing');
        if(w.b!=null&&k&&(k<=lead.length||k>=n)) w.b=0;
        if(w.a!=null&&k<out.length-1&&(k<lead.length||k>=n-1))
          w.a=p.obj?0.3*base:0;
        styOf.set(p,w);
      });
      return out;
    }
    var styOf=new Map();
    function table(tb){
      var m=lbm||{l:25.4,r:25.4};
      return lbTblDxIn(tb,{z:z,id:'t'+Date.now().toString(36)+(oidN++),
        paragraph:paragraph,lose:lose,memo:cxd,
        room:function(q){return styOf.get(q);},
        pw:pw,ph:ph,w:pw-m.l-m.r,pt:base,
        obj:function(id){return cur().imgs.filter(function(a){
          return a.oid===id;})[0];},
        cell:function(a,at){
          pend.push({oid:a.oid,sec:cxd.sec(),pi:cxd.pi()+at.row,at:at,
            wrap:'front'});}});
    }
    var markBy='';   /* the change on the mark of the paragraph before */
    function walk(container){
      dxiKids(container).forEach(function(el){
        var ln=el.localName;
        if(ln==='tbl') markBy='';
        if(ln==='p'){
          var got=paragraph(el);
          if(got[0]&&markBy&&cur().ps.length&&!cur().ps[cur().ps.length-1].tbl)
            got[0].rc=markBy;
          got.forEach(function(p){cur().ps.push(p);});
          if(got.length) markBy=dxiParaMark(el);
          var spr=dxiKid(dxiKid(el,'pPr'),'sectPr');
          if(spr){
            /* its page numbers are its own: the first's, where one runs on
               from another on the same page */
            cur().pr=cur().pr||spr;
            colsOf(spr);spn++;
            if(runsOn(spr)) return;   /* columns' change, not a new page */
            secs.push({ps:[],imgs:[],cms:[]});
            onPage(pageOfSect());
          }
        }
        else if(ln==='tbl') table(el).forEach(function(p){cur().ps.push(p);});
        else if(ln==='sdt') walk(dxiKid(el,'sdtContent'));
        else if(ln==='customXml') walk(el);
        else if(ln==='bookmarkStart'||ln==='bookmarkEnd') bmPend+=bmMark(el);
      });
    }
    /* its columns: those of all of it, or none where they change on the way */
    function colsOf(spr){
      var n=Math.min(3,+dxiA(dxiKid(spr,'cols'),'num')||1),s=cur();
      s.cols=s.cols&&s.cols!==n?1:n;
    }
    onPage(pageOfSect());
    walk(body);
    cur().pr=cur().pr||finalSect;
    colsOf(finalSect);
    pw=home.w;ph=home.h;lbm=home.m;
    /* the paragraph a floating thing goes by, as they are numbered now */
    var was=secs.slice(),numOf=new Map();
    secs.forEach(function(s){s.ps.forEach(function(p,i){numOf.set(p,i);});});
    secs=secs.filter(function(s,i){return s.ps.length||i===0;});
    secs.forEach(function(s){lbBmFromMarks(s.ps,bmEnv);});
    lbBmLinksIn(secs,bmEnv);
    /* Word's endnotes at the end, under their heading, as they are here */
    if(ens.length){
      var endPs=secs[secs.length-1].ps;
      endPs.push(paraNew({st:'enh'},'Notes'));
      ens.forEach(function(id){
        endPs.push(paraNew({st:'en'},enMark(enId+id)+'\u00a0'
          +esc(ends[id]||'')));});
    }
    secs.forEach(function(s){
      dxiCaptions(s,function(p){return styOf.get(p);},ph);
      cxd.rooms(s.ps);
      dxiLists(s.ps);});
    dxiListLinks(secs);
    /* the header and footer: the last section's, and one it does not say
       is the one of the section before, as Word reads it. `type` is
       'default' (every page's, or the odd pages'), 'even', or 'first': the
       document's first page's, which its first section says */
    var eo=!!(stt&&dxiOn(stt.documentElement,'evenAndOddHeaders'));
    function furn(kind,type){
      var ref=null;
      (type==='first'?allSect.slice(0,1):allSect.slice().reverse()).some(function(sp){
        dxiKids(sp,kind+'Reference').forEach(function(r){
          if((dxiA(r,'type')||'default')===type) ref=r;});
        return !!ref;
      });
      if(!ref) return null;
      var rid=ref.getAttributeNS(DX_R,'id')||ref.getAttribute('r:id');
      var rel=rels[rid];
      if(!rel) return null;
      var d=dxiXml(z,'word/'+rel.t.replace(/^\//,'').replace(/^word\//,''));
      if(!d) return null;
      var root=d.documentElement,text='',al='';
      dxiKids(root,'p').some(function(p){
        var t='',inF=0,code='',pp=dxiKid(p,'pPr'),
          pa=dxiA(dxiKid(pp,'framePr'),'xAlign')||dxiPprA(pp,
            dxiA(dxiKid(pp,'pStyle'),'val')||sty.def,sty,'jc',['val']);
        Array.prototype.forEach.call(p.getElementsByTagNameNS(DXI_W,'*'),function(x){
          var l=x.localName;
          if(l==='fldSimple'){
            var ins=String(dxiA(x,'instr')||'');
            t+=/NUMPAGES/.test(ins)?'{N}':/PAGE/.test(ins)?'{n}':'';
            x.__skip=1;
          } else if(l==='fldChar'){
            var ft=dxiA(x,'fldCharType');
            if(ft==='begin'){inF=1;code='';}
            else if(ft==='separate'){
              t+=/NUMPAGES/.test(code)?'{N}':/PAGE/.test(code)?'{n}':'';inF=2;}
            else if(ft==='end') inF=0;
          } else if(l==='instrText'){code+=x.textContent;}
          else if(l==='t'&&!inF&&!(x.parentNode&&x.parentNode.parentNode
                  &&x.parentNode.parentNode.__skip)) t+=x.textContent;
          else if(l==='tab'&&!inF) t+='  ';
        });
        /* its words past the middle tab stop, or the one at the right */
        var tb=/^(?: {2}){1,2}(?=\S)/.exec(t);
        if(tb&&!/^(center|right|end)$/.test(pa))
          pa=tb[0].length>2?'right':'center';
        if(!t.trim()) return false;   /* an empty line says nothing of it */
        al=pa||al;
        text+=(text?' ':'')+t.trim();
        return false;
      });
      text=text.replace(/\s+/g,' ').trim();
      if(!text) return null;
      var o={text:text,size:1.15};
      if(al==='center') o.align='center'; else if(al==='right'||al==='end') o.align='right';
      return o;
    }
    /* the logbook */
    /* Auto, as a new logbook is: the app's theme, white on paper */
    var pr={name:name,kind:'logbook',page:pgp.id,slides:[]};
    if(lbm) pr.lbm=lbm;
    var hd=furn('header','default'),ft=furn('footer','default');
    /* the even pages' */
    if(eo){
      pr.lbeo=1;
      [['header',hd,1],['footer',ft]].forEach(function(e){
        var ev=furn(e[0],'even');
        if(!ev) return;
        var o=e[1]||{text:'',size:ev.size};
        o.even={text:ev.text};
        if(ev.align) o.even.align=ev.align;
        if(e[2]) hd=o; else ft=o;
      });
    }
    /* the document's first page is its first section's, and has words of
       its own, none, or (Word's switch is for both) the same */
    if(allSect[0]&&dxiOn(allSect[0],'titlePg'))
      [['header',hd,1],['footer',ft]].forEach(function(e){
        var fw=furn(e[0],'first'),o=e[1];
        if(fw&&o&&fw.text===o.text&&(fw.align||'')===(o.align||'')) return;
        if(!fw&&!o) return;
        if(!o) o={text:'',size:fw.size};
        o.skipFirst=1;
        if(fw){
          o.first={text:fw.text};
          if(fw.align) o.first.align=fw.align;
        }
        if(e[2]) hd=o; else ft=o;
      });
    if(hd) pr.head=hd;
    if(ft) pr.foot=ft;
    /* a Word file with no page numbers at all is given them, as it was */
    else if(!eo) pr.foot={text:'{n}',size:1.15,align:'center'};
    if(tracked) pr.lbtrack=1;
    var lnum=lbLnDxIn(allSect);
    if(lnum) pr.lbln=lnum;
    /* its words hyphenated, in the language it says */
    if(stt&&dxiOn(stt.documentElement,'autoHyphenation')){
      pr.lbhy=1;
      pr.lblang=lbLangFit(sty.lang||'');
    }
    /* the sources the citations name, when this editor wrote the file */
    if(z['junoview/bib.json']){
      try{
        var bib=JSON.parse(new TextDecoder().decode(z['junoview/bib.json']));
        if(bib&&typeof bib==='object'&&!Array.isArray(bib)) pr.bib=bib;
      }catch(e){}
    }
    if(Object.keys(fnStore).length) pr.lbfn=fnStore;
    if(lbHeadNoOff(secs)) pr.lbhn=1;
    var g=lbMarginsFor(pr,pw,ph);
    var keyOf=[];
    secs.forEach(function(s,i){
      var id=i?('s'+Date.now().toString(36)+'d'+i):'';
      keyOf[i]=id;
      var ps=s.ps.length?s.ps:[paraNew({},'')];
      /* a \label typed in the Word file names its heading or equation, as
         one typed here does */
      if(typeof refLiftParas==='function') refLiftParas(ps);
      var flow={k:'text',text:parasText(ps)};
      if(!parasPlain(ps)) flow.html=parasHtml(ps);
      if(id){
        pr.flows=pr.flows||{};pr.flows[id]=flow;
        pr.sections=pr.sections||{};
        var nm='';
        ps.some(function(p){if(LB_HEADS[p.st]){nm=paraPlain(p.h).replace(/​/g,'').trim();}return !!nm;});
        pr.sections[id]={name:(nm||('Section '+(i+1))).slice(0,80)};
      } else pr.flow=flow;
      var sl={layout:'blank',panes:[],annots:[{k:'text',flow:1,x:g.x,y:g.y,w:g.w,h:0,fh:g.h,
        size:LB_SIZE,bg:0,lock:'pos',text:'',lh:LB_LH,paft:LB_PAFT,name:'Running text'}]
        .concat(s.imgs)};
      norm.box(sl.annots[0],ph);
      if(id) sl.sec=id;
      /* the numbers its pages show */
      var pnt=dxiKid(s.pr,'pgNumType'),pf=DXI_PNF[dxiA(pnt,'fmt')]||'',
        pst=dxiA(pnt,'start');
      pst=(pst!=null&&+pst>=0&&+pst<=9999)?Math.floor(+pst):null;
      if(pst===1&&!i) pst=null;
      if(pf||pst!=null) lbPnPut(pr,id,pf,pst);
      /* its own paper, margins, columns and first page (57h7) */
      var q=s.pg||home,own={};
      if(q.id!==home.id){own.pg=q.id;sl.page=q.id;}
      if(q.m&&home.m&&!lbSpSame(q.m,home.m)) own.m=q.m;
      if(s.cols>1) own.cols=s.cols;
      if(i&&s.pr&&dxiOn(s.pr,'titlePg')) own.fp=1;
      if(Object.keys(own).length){pr.lbsp=pr.lbsp||{};pr.lbsp[id]=own;}
      /* the comments on this section's words, on its first page */
      s.cms.forEach(function(e){
        var c=cmts[e.cid];
        if(!c||!cmMap[e.cid]) return;
        var q='';
        var m=new RegExp('<span data-cm="'+cmMap[e.cid]+'">([\\s\\S]*?)</span>').exec(flow.html||'');
        if(m) q=paraPlain(m[1]).replace(/\s+/g,' ').trim().slice(0,80);
        var cm={id:'c'+Date.now().toString(36)+e.cid,text:c.paras[0]||'(no words)',
          t:c.t,cm:cmMap[e.cid],q:q||'words'};
        /* resolved, as it goes out (57j) */
        if(/^\[Resolved\] /.test(cm.text)){cm.text=cm.text.slice(11);cm.done=1;}
        /* on words since deleted, as it goes out (57j) */
        m=/^on “([^”]*)”, since removed: ([\s\S]*)$/.exec(cm.text);
        if(m){cm.q=m[1];cm.text=m[2];}
        if(c.by&&c.by!=='Junoview') cm.by=c.by.slice(0,60);
        if(c.paras.length>1) cm.re=c.paras.slice(1).map(function(t){return {text:t,t:c.t};});
        sl.comments=(sl.comments||[]).concat([cm]);
      });
      pr.slides.push(sl);
    });
    dxiFloatCaps(was,pend,pw,ph);
    /* each floating thing's section by its id, and its paragraph by where
       it has come to (a caption's went with its picture) */
    pend.forEach(function(e){
      var s=was[e.sec],at=-1;
      e.key=keyOf[secs.indexOf(s)]||'';
      if(s) s.ps.some(function(p,i){
        var n=numOf.get(p);
        if(n!=null&&n>e.pi) return true;
        if(n!=null) at=i;
        return false;
      });
      e.pi=Math.max(0,at);
    });
    return {pr:pr,lost:Object.keys(lost).map(function(k){
      return lost[k]+' '+k+(lost[k]===1||/\(/.test(k)?'':'s');}),pics:pics,
      secs:secs.length,pend:pend};
  }
  /* `h` with the first `n` letters of its words taken off */
  function dxiCut(h,n){
    var t=document.createElement('template');t.innerHTML=h;
    var w=document.createTreeWalker(t.content,NodeFilter.SHOW_TEXT),x;
    while(n>0&&(x=w.nextNode())){
      var k=Math.min(n,x.nodeValue.length);
      x.nodeValue=x.nodeValue.slice(k);n-=k;
    }
    return t.innerHTML;
  }
  /* A caption's own words follow "Table 2." or "Figure 2:", which is a
     number here, counted and not typed. One over a table is the table's
     caption; one under a picture in line is tied to the picture. */
  var DXI_CAP=/^\s*[^\s\d]+\s+[\dIVXivx]+(?:[.\u2013-]\d+)*(?:\s*[.:)|\u2013\u2014-])?\s*/;
  function dxiCaptions(s,of,ph){
    var ps=s.ps;
    for(var i=0;i<ps.length;i++){
      var p=ps[i],nx=ps[i+1],pv=ps[i-1],m;
      if(!p.cpt) continue;
      m=DXI_CAP.exec(paraPlain(p.h));
      if(!m){delete p.cpt;continue;}
      if(nx&&nx.tbl){
        var tc=document.createElement('template');
        tc.innerHTML=dxiCut(p.h,m[0].length);
        dxiEms(tc.content,1/DX_ST_SZ.tcap);
        ps[i]=paraNew({st:'tcap',lbl:p.lbl,al:p.al},tc.innerHTML);
        continue;
      }
      var im=pv&&pv.obj&&s.imgs.filter(function(o){return o.oid===pv.obj;})[0],
        cap=im&&dxiCaption(im,p);
      delete p.cpt;
      if(!cap) continue;
      /* (the room under it is under its picture's line now) */
      Object.assign(of(pv),{sid:'',cap:1,a:Math.max(0,
        (of(p).a||0)-boxIns(cap)[3]/100*ph/25.4*72)});
      s.imgs.push(cap);
      ps.splice(i,1);i--;
    }
  }
  /* The sizes of the words in `root`, `k` times what they say; one that
     comes to their paragraph's own says nothing. */
  function dxiEms(root,k){
    $$('[style*="font-size"]',root).forEach(function(x){
      var v=Math.round(parseFloat(x.style.fontSize)*k*1000)/1000;
      if(!(v>0)) return;
      if(Math.abs(v-1)>0.035){x.style.fontSize=v+'em';return;}
      x.style.fontSize='';
      if(x.getAttribute('style')||x.attributes.length>1) return;
      while(x.firstChild) x.parentNode.insertBefore(x.firstChild,x);
      x.remove();
    });
  }
  /* A text box `b` with nothing in it but a caption (__cpt) is the caption
     of the picture `im`, where it stands and in its own look. */
  function dxiTie(im,b,ph){
    var p=b&&b.__cpt,cap;
    if(!p||!im||im.__cpt||!(isFigure(im)||im.k==='chart')) return false;
    cap=dxiCaption(im,p);
    if(!cap) return false;
    ['x','y','w','bg'].forEach(function(k){delete cap[k];});
    delete b.html;delete b.__cpt;
    Object.assign(b,cap);
    if(p.lh) b.lh=Math.round(p.lh*1200)/1000;
    /* the space over and under its one paragraph is the box's */
    [[1,p.sb],[3,p.sa]].forEach(function(q){
      if(q[1]&&b.ins) b.ins[q[0]]=Math.round((b.ins[q[0]]
        +q[1]*25.4/72/ph*100)*1000)/1000;});
    return true;
  }
  /* Word keeps the caption of a floating picture in a text box of its own,
     by the same paragraph. It is the caption of the picture right over it,
     or right under it, as wide as it is or nearly. */
  function dxiFloatCaps(secs,pend,pw,ph){
    var of={};
    pend.forEach(function(e){of[e.oid]=e;});
    function box(a,e){
      var v=e.v||{},t=(v.para?v.off||0:v.mm||0)+(e.dy||0),
        h=a.h!=null?a.h/100*ph:e.hmm||0;
      return {l:a.x/100*pw,r:(a.x+a.w)/100*pw,t:t,b:t+h};
    }
    secs.forEach(function(s){
      s.imgs.forEach(function(b){
        var e=b.__cpt&&of[b.oid],q,best=null,near=12;
        if(e&&e.v){
          q=box(b,e);
          s.imgs.forEach(function(o){
            var f=of[o.oid],r;
            if(o===b||o.cap||!f||!f.v||f.pi!==e.pi||!f.v.para!==!e.v.para
              ||!(isFigure(o)||o.k==='chart')) return;
            r=box(o,f);
            var side=Math.min(q.r,r.r)-Math.max(q.l,r.l),
              off=Math.min(Math.abs(q.t-r.b),Math.abs(r.t-q.b)+2);
            if(side<0.6*Math.min(q.r-q.l,r.r-r.l)||off>=near) return;
            near=off;best=o;
          });
          /* the words go round the two of them as one */
          if(best&&dxiTie(best,b,ph)&&(of[best.oid].wrap===e.wrap||!e.wrap
              ||e.wrap==='front')){
            e.wrap='';e.wside='';delete b.wrap;delete b.wside;
          }
        }
        delete b.__cpt;
      });
    });
  }
  /* the paragraph `p` as the caption tied to the picture `im`; null where
     it does not read as one, or holds what a caption cannot */
  function dxiCaption(im,p){
    var m=DXI_CAP.exec(paraPlain(p.h));
    if(!m||im.cap||/data-(?:cm|fn|en)=|\u0002/.test(p.h)) return null;
    var cap={k:'text',x:im.x,y:im.y+im.h+1,w:im.w,size:1.2,style:'caption',
        i:1,color:'@quiet',bg:0},
      h=dxiCapLook(cap,dxiCut(p.h,m[0].length),p.cpt);
    cap.text='Figure {fig}. '+paraPlain(h);
    if(/</.test(h)) cap.html='Figure {fig}. '+h;
    if(p.al==='r') cap.align='right'; else if(p.al==='c') cap.align='center';
    im.cap=cap.capOf=figId();
    if(p.lbl) im.lbl=p.lbl;
    return cap;
  }
  /* What a caption looks like: its style's look (`c`), and what all of its
     words have, which are its box's own. Its words, with what is left. */
  function dxiCapLook(cap,h,c){
    if(!c||!c.base) return h;
    var t=document.createElement('template'),pt=c.size||c.base,e,css,m,
      quiet='#'+String(onPaper(function(){return dxHex('@quiet');})||'').toLowerCase();
    cap.i=c.i?1:0;if(c.b) cap.b=1;
    if(c.font) cap.font=c.font;
    cap.color=c.color&&c.color!=='000000'?'#'+c.color:'';
    t.innerHTML=h;
    while((e=t.content.firstChild)&&e.nodeType===1&&!e.nextSibling
        &&/^(B|I|U|S|SPAN)$/.test(e.tagName)&&e.attributes.length<2){
      css=e.getAttribute('style')||'';
      if(e.attributes.length&&!css&&!e.getAttribute('data-font')) break;
      if(/background/.test(css)) break;
      if(e.tagName!=='SPAN') cap[e.tagName==='S'?'strike':e.tagName.toLowerCase()]=1;
      if(e.getAttribute('data-font')) cap.font=e.getAttribute('data-font');
      if((m=/(?:^|;)\s*color:\s*(#[0-9a-f]{6})/i.exec(css))) cap.color=m[1].toLowerCase();
      if((m=/font-size:\s*([\d.]+)em/.exec(css))) pt=+m[1]*c.base;
      while(e.firstChild) t.content.insertBefore(e.firstChild,e);
      e.remove();
    }
    if(cap.color===quiet) cap.color='@quiet';
    if(!cap.color) delete cap.color;
    /* (the ems left are of an ordinary paragraph's size) */
    dxiEms(t.content,c.base/pt);
    pt=pt/(c.ph/25.4*72)*100;
    cap.size=Math.abs(pt-1.2)<0.03?1.2:Math.round(pt*1000)/1000;
    return t.innerHTML;
  }
  /* what a list's heading heads, by what is under it: the contents, the
     figures, the tables, the endnotes. Word has one style for them all. */
  function dxiLists(ps){
    for(var i=ps.length-1;i>=0;i--){
      var p=ps[i],nx=ps[i+1]||{},w=paraPlain(p.h).replace(/\u200b/g,'');
      if(p.st==='lof'&&(/^\s*table\b/i.test(w)||nx.st==='lot')) p.st='lot';
      if(p.ent&&/^\s*<sup data-en=/.test(p.h)) p=ps[i]=paraNew({st:'en'},p.h);
      delete p.ent;
      if(p.st!=='toch') continue;
      if(nx.st==='lof'||nx.st==='lot') p.st=nx.st+'h';
      else if(nx.st==='en') p.st='enh';
      else if(/^abbreviations$/i.test(w.trim())) p.st='abbh';
    }
  }
  /* A line of the contents, or of a list of figures or tables, that Word
     gave no link goes to the heading or caption it names. The link is what
     draws its row of dots. */
  function dxiListLinks(secs){
    var to=[],taken={};
    function words(h){
      return paraPlain(h).replace(/[\s\u200b]+/g,' ').trim();}
    function add(k,o,h){to.push({k:k,o:o,w:words(h)});}
    secs.forEach(function(s){
      s.ps.forEach(function(p){
        refNames(p.lbl).forEach(function(n){taken[n]=1;});
        if(/^h[123]$/.test(p.st||'')) add('toc',p,p.h);
        else if(p.st==='tcap') add('lot',p,p.h);
      });
      s.imgs.forEach(function(o){
        refNames(o.lbl).forEach(function(n){taken[n]=1;});
        var c=o.cap&&s.imgs.filter(function(x){return x.capOf===o.cap;})[0];
        if(c) add('lof',o,String(c.html||esc(c.text))
          .replace(/^Figure \{fig\}\. /,''));
      });
    });
    secs.forEach(function(s){s.ps.forEach(function(p){
      var k=/^(toc)[123]$|^(lof|lot)$/.exec(p.st||''),m,t,n;
      if(!k||/<a\b/.test(p.h)) return;
      m=/^([\s\S]*\S)\s*\t\s*([^\t]*)$/.exec(paraPlain(p.h));
      if(!m) return;
      k=k[1]||k[2];
      n=words(esc(k==='toc'?m[1]:m[1].replace(DXI_CAP,'')));
      t=to.filter(function(x){return x.k===k&&x.w===n;})[0];
      if(t&&!t.o.lbl){
        t.o.lbl=refUnique(refSlug({toc:'sec:',lof:'fig:',lot:'tab:'}[k],[n]),
          taken);
        taken[t.o.lbl]=1;
      }
      p.h='<a data-to="h:'+(t?refNames(t.o.lbl)[0]:'sec:gone')+'">'
        +esc(m[1].trim())+'</a>'+esc(m[2].trim());
    });});
  }
  /* The number a numbered heading goes out with is words before it (57j).
     Where every heading has the one it would be given, the words go and
     the headings are numbered (pres.lbhn), so they count on from here. */
  function lbHeadNoOff(secs){
    var hc=[0,0,0],hs=[];
    var all=secs.every(function(s){return s.ps.every(function(p){
      if(!/^h[123]$/.test(p.st||'')||p.obj) return true;
      var no=refHeadNo(hc,p.st)+'\u2002';
      hs.push([p,no.length]);
      /* (Word's own may have a dot after: "2.1.") */
      var dot=no.slice(0,-1)+'.\u2002',h=String(p.h||'');
      if(h.slice(0,dot.length)===dot) hs[hs.length-1][1]=dot.length;
      return h.slice(0,no.length)===no||h.slice(0,dot.length)===dot;
    });});
    if(!all||!hs.length) return false;
    hs.forEach(function(x){x[0].h=x[0].h.slice(x[1]);});
    return true;
  }
  /* the margins' box, for a logbook not yet on screen */
  function lbMarginsFor(pr,pw,ph){
    var m=pr.lbm||{t:25.4,r:25.4,b:25.4,l:25.4};
    return {x:m.l/pw*100,y:m.t/ph*100,w:Math.max(5,(pw-m.l-m.r)/pw*100),
      h:Math.max(5,(ph-m.t-m.b)/ph*100)};
  }
  /* Open a word file: read it, say what will not come, open it */
  function lbDocxImport(file){
    if(!file) return false;
    var name=String(file.name||'document.docx').replace(/\.docx$/i,'')||'document';
    toast('Reading '+(file.name||'the Word file')+'…');
    file.arrayBuffer().then(dxiUnzip).then(dxcBooks).then(function(z){
      var got=dxiBuild(z,name);
      return pptxConfirmImport(name+'.docx',got.lost,true).then(function(go){
        if(!go) return null;
        return pptxSettleImages(got.pr).then(function(){return got;});
      });
    }).then(function(got){
      if(!got) return null;
      return Promise.resolve(importDeckTextAsk(JSON.stringify({presentations:[got.pr]})))
        .then(function(n){
          if(!n) return;
          if(typeof bindFile==='function') bindFile(pres.name,null);
          if(typeof canPickFile!=='undefined'&&canPickFile&&typeof setTarget==='function')
            setTarget('file');
          /* the floating things, put on their pages once laid out */
          lbDxPend=got.pend&&got.pend.length?{of:pres.name,items:got.pend}:null;
          setTimeout(lbDocxSettleAll,80);
          toast('Opened '+(file.name||'the Word file')+' as a logbook'
            +(got.secs>1?' in '+got.secs+' sections':'')
            +(got.lost.length?' — '+got.lost.join(', ')+' left out':''),7000);
        });
    }).catch(function(e){
      toast('Could not open '+(file.name||'that file')+': '+((e&&e.message)||e),7000);
    });
    return true;
  }
  /* each section laid out once, so its pages are as many as its words
     need and its pictures sit on their lines; then back to the start */
  function lbDocxSettleAll(){
    if(!isLogbook()) return;
    var first=lbSecList()[0];
    lbSecList().forEach(function(r){
      if(lbEnterSection(r.id)){
        var d2=lbLive();
        if(d2) lbSettle(d2,false);
        /* a floating thing onto its paragraph's page, and the words laid
           out again round it, repeated while one placed higher up moves the
           paragraphs of the ones below it (Word's anchors follow their
           paragraphs) */
        for(var round=0;d2&&round<6&&lbDxPlace(r.id);round++){
          lbRerender();
          d2=lbLive();
          if(d2) lbSettle(d2,false);
        }
        lbDxDone(r.id);
      }
    });
    if(first) lbEnterSection(first.id);
    markDirty(true);
  }
  function openDocxFile(){
    if(window.showOpenFilePicker){
      var accept={};
      accept['application/vnd.openxmlformats-officedocument.wordprocessingml.document']=['.docx'];
      window.showOpenFilePicker({types:[{description:'Word document',accept:accept}],
        multiple:false}).then(function(hs){
        var h=hs&&hs[0];
        if(h) return h.getFile().then(lbDocxImport);
      }).catch(function(){});
      return;
    }
    var fi=document.getElementById('docxfile');
    if(fi) fi.click();
  }
  function lbDocxInBoot(){
    var fi=document.getElementById('docxfile');
    if(fi) fi.addEventListener('change',function(){
      var f=this.files&&this.files[0];
      this.value='';
      if(f) lbDocxImport(f);
    });
    var mi=$('#mi-docxin');
    if(mi) mi.addEventListener('click',function(){
      var m=mi.closest('.dc-menu');if(m&&typeof overlayHide==='function') overlayHide(m);
      openDocxFile();
    });
    window.SemApp.deckImportDocx=lbDocxImport;
    window.SemApp.deckOpenDocx=openDocxFile;
  }
