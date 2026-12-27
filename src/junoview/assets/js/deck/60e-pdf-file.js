/* 60e-pdf-file.js: a PDF file written here, with no print window.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A PDF file, written here ----
     PDF / print goes through the browser's print window, which keeps the
     words as words and lays out handouts and notes pages. PDF file writes
     the .pdf itself, at once: every page is drawn as a picture by 60b (the
     pages every export is drawn from, each build shown) at 200 or 300 dots
     to the inch, kept as a JPEG, and put on a page of its own size. The
     file's title is the presentation's name, and the speaker notes are not
     on the pages. The links are, each an area over its place in the
     picture. The writer is the least a PDF needs: a catalogue, the pages,
     a picture and one line of drawing for each, the table of where each
     object starts, and the trailer. */
  var PDF_KEY='jv-pdf-file';
  var PDF_Q=0.92;            /* JPEG quality: words stay sharp at 200 dpi */
  /* ---- the writer -------------------------------------------------------
     pdfBytes(pages, info): `pages` are [{w, h, iw, ih, jpg, links}], a
     page's size in points (72 to the inch), its picture, `iw` by `ih`
     pixels, as JPEG bytes, and what pdfLinks found on it. `info` is
     {title, date}, the date a Date or none. The whole file, as a
     Uint8Array. */
  function pdfNum(v){return String(Math.round(v*100)/100);}
  /* words as a PDF string in UTF-16, which holds any character */
  function pdfHex16(t){
    var s='<FEFF';
    t=String(t||'');
    for(var i=0;i<t.length;i++)
      s+=('000'+t.charCodeAt(i).toString(16).toUpperCase()).slice(-4);
    return s+'>';
  }
  function pdfDate(d){
    function two(n){return (n<10?'0':'')+n;}
    return '(D:'+d.getUTCFullYear()+two(d.getUTCMonth()+1)+two(d.getUTCDate())
      +two(d.getUTCHours())+two(d.getUTCMinutes())+two(d.getUTCSeconds())+'Z)';
  }
  /* a page's links: an area of the page (measured from its foot) that opens
     an address or goes to another page */
  function pdfAnnots(p,pages){
    var out=(p.links||[]).map(function(l){
      var to=pages[l.page];
      return '<< /Type /Annot /Subtype /Link /Rect ['+[l.x,p.h-l.y-l.h,
        l.x+l.w,p.h-l.y].map(pdfNum).join(' ')+'] /Border [0 0 0] '
        +(to?'/Dest ['+(4+3*l.page)+' 0 R /XYZ 0 '+pdfNum(to.h)+' null]'
          :'/A << /S /URI /URI ('+l.uri.replace(/[\\()]/g,'\\$&')+') >>')
        +' >>';
    });
    return out.length?' /Annots ['+out.join('\n')+']':'';
  }
  function pdfBytes(pages,info){
    info=info||{};
    var parts=[],at=0,offs=[],n=pages.length,kids=[];
    function put(x){
      if(typeof x==='string'){
        var u=new Uint8Array(x.length);
        for(var i=0;i<x.length;i++) u[i]=x.charCodeAt(i)&255;
        x=u;
      }
      parts.push(x);at+=x.length;
    }
    function obj(k,body,stream){
      offs[k]=at;
      put(k+' 0 obj\n'+body);
      if(stream){put('\nstream\n');put(stream);put('\nendstream');}
      put('\nendobj\n');
    }
    for(var i=0;i<n;i++) kids.push((4+3*i)+' 0 R');
    /* the second line's high bytes say the file is binary */
    put('%PDF-1.4\n%\u00e2\u00e3\u00cf\u00d3\n');
    obj(1,'<< /Type /Catalog /Pages 2 0 R'
      +' /ViewerPreferences << /DisplayDocTitle true >> >>');
    obj(2,'<< /Type /Pages /Kids ['+kids.join(' ')+'] /Count '+n+' >>');
    obj(3,'<< /Title '+pdfHex16(info.title)+' /Producer (Junoview)'
      +(info.date?' /CreationDate '+pdfDate(info.date):'')+' >>');
    pages.forEach(function(p,j){
      var o=4+3*j,w=pdfNum(p.w),h=pdfNum(p.h);
      var draw='q '+w+' 0 0 '+h+' 0 0 cm /Im0 Do Q';
      obj(o,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+w+' '+h+']'
        +' /Resources << /XObject << /Im0 '+(o+1)+' 0 R >>'
        +' /ProcSet [/PDF /ImageC] >> /Contents '+(o+2)+' 0 R'
        +pdfAnnots(p,pages)+' >>');
      obj(o+1,'<< /Type /XObject /Subtype /Image /Width '+p.iw+' /Height '+p.ih
        +' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode'
        +' /Length '+p.jpg.length+' >>',p.jpg);
      obj(o+2,'<< /Length '+draw.length+' >>',draw);
    });
    var size=4+3*n,xref=at,x='xref\n0 '+size+'\n0000000000 65535 f \n';
    /* each line of the table is twenty bytes */
    for(var k=1;k<size;k++) x+=('0000000000'+offs[k]).slice(-10)+' 00000 n \n';
    put(x+'trailer\n<< /Size '+size+' /Root 1 0 R /Info 3 0 R >>\nstartxref\n'
      +xref+'\n%%EOF\n');
    var out=new Uint8Array(at),to=0;
    parts.forEach(function(u){out.set(u,to);to+=u.length;});
    return out;
  }
  /* ---- a long export says how far it has got ---------------------------
     In the editor's message, with Cancel beside the words. The button is
     made once and only the words beside it change, so a press is never
     lost to the message being drawn again under it. */
  function xpSay(msg,onCancel){
    var t=$('#deck-toast');
    if(!t){toast(msg);return;}
    var b=t.querySelector('.xp-stop');
    if(!b||t.hidden){
      toastActs(msg,[['Cancel',onCancel]],600000);
      b=t.querySelector('.toast-act');
      if(b) b.classList.add('xp-stop');
      return;
    }
    if(t.firstChild&&t.firstChild.nodeType===3) t.firstChild.nodeValue=msg+' ';
    clearTimeout(toastTimer);
    toastTimer=setTimeout(function(){t.hidden=true;},600000);
  }
  /* the page answers between one page drawn and the next. A message, not
     a timer: in a tab that is not on screen a timer is a second */
  function xpBreath(){
    return new Promise(function(r){
      var mc=new MessageChannel();
      mc.port1.onmessage=function(){r();};mc.port2.postMessage(0);
    });
  }
  /* ---- the export ------------------------------------------------------ */
  function pdfCfg(){
    var c=null;
    try{c=JSON.parse(localStorage.getItem(PDF_KEY)||'null');}catch(e){}
    return {dpi:(c&&+c.dpi===300)?300:200};
  }
  /* a page's size in points: its paper's, as buildPrintRoot sizes the
     sheet, and a 16:9 slide's 1280 by 720 pixels as 960 by 540 */
  function pdfPagePt(s,el){
    var p=isStarboard()?sbExportPage():pageOf(s);
    if(p&&p.id!=='16x9'&&p.mm) return [p.mm[0]/25.4*72,p.mm[1]/25.4*72];
    return [el.offsetWidth*0.75,el.offsetHeight*0.75];
  }
  /* Where the links of a page are, in points from its top left corner: an
     area for each line of a link's words, or for its whole object. Each has
     `uri`, an address, or `page`, which of `pages` it goes to. */
  function pdfLinks(el,pages,pt){
    var at=el.getBoundingClientRect(),out=[],
      kx=pt[0]/at.width,ky=pt[1]/at.height;
    $$('a[href]',el).forEach(function(a){
      var h=a.getAttribute('href'),to={};
      if(h.charAt(0)==='#'){
        pages.forEach(function(p,i){if(p.id&&'#'+p.id===h) to.page=i;});
        if(to.page==null) return;
      } else {
        if(!/^(https?|mailto|tel):/i.test(h)) return;
        try{to.uri=new URL(h).href;}catch(e){return;}
      }
      [].forEach.call(a.getClientRects(),function(r){
        var x=Math.max(r.left,at.left),y=Math.max(r.top,at.top),
          w=Math.min(r.right,at.right)-x,b=Math.min(r.bottom,at.bottom)-y;
        if(w>1&&b>1) out.push(Object.assign({x:(x-at.left)*kx,
          y:(y-at.top)*ky,w:w*kx,h:b*ky},to));
      });
    });
    return out;
  }
  function pdfJpeg(cv){
    return new Promise(function(res,rej){
      cv.toBlob(function(b){
        if(b) res(b); else rej(new Error('the page is too large to draw'));
      },'image/jpeg',PDF_Q);
    }).then(function(b){return b.arrayBuffer();})
      .then(function(ab){return new Uint8Array(ab);});
  }
  /* the pages of `ents` as a PDF file, downloaded. `o`: dpi */
  function pdfFileSave(ents,o){
    if(!spStart()) return Promise.resolve(null);
    var unit=isStarboard()?'board':spWord();
    if(!ents.length){
      spNone();
      return Promise.resolve(null);
    }
    spBusy=true;
    /* spBusy keeps it the one export drawing pages; `run` is its Cancel */
    var run={stop:false},n=ents.length,k=(o&&o.dpi||200)/96,css=null;
    function cancel(){run.stop=true;}
    function say(i){
      if(!run.stop) xpSay(n>1?'Making the PDF: '+unit+' '+i+' of '+n
        :'Making the PDF',cancel);
    }
    say(1);
    return spBuild(ents,'all',1).then(asNow(function(b){
      var pages=[],i=0,next=asNow(function(){
        if(run.stop) return null;
        if(i>=b.pages.length) return pages;
        var e=ents[i],el=b.pages[i];i++;
        say(i);
        var pt=pdfPagePt(e.s,el),links=pdfLinks(el,b.pages,pt);
        /* a JPEG has no see-through: what a page leaves clear is paper */
        return spDraw(el,css,{k:k,fill:'#ffffff'}).then(function(d){
          return pdfJpeg(d.cv).then(function(u){
            pages.push({w:pt[0],h:pt[1],iw:d.cv.width,ih:d.cv.height,jpg:u,
              links:links});
            d.cv.width=d.cv.height=0;   /* its memory back now */
          });
        }).then(xpBreath).then(next);
      });
      return spCssText().then(function(t){css=t;return next();})
        .then(function(r){spDrop(b.root);return {pages:r,note:b.note};},
          function(err){spDrop(b.root);throw err;});
    })).then(asNow(function(r){
      spBusy=false;
      if(!r.pages){toast('PDF cancelled');return null;}
      var bytes=pdfBytes(r.pages,{title:pres.name||'',date:new Date()});
      var name=spBase()+'.pdf',blob=new Blob([bytes],{type:'application/pdf'});
      if(!(o&&o.keep)) pptxDownload(blob,name);
      toast('Saved '+name+spNote(r.note),spNote(r.note)?10000:5000);
      return {name:name,blob:blob,note:r.note,pages:r.pages.length};
    })).catch(function(err){
      spBusy=false;
      if(window.console&&console.error)
        console.error('Junoview: the PDF could not be made',err);
      toast('The PDF could not be made: '+((err&&err.message)||err),8000);
      return null;
    });
  }
  /* which pages, and how sharp */
  function pdfFileAsk(){
    if(!spStart()) return;
    var board=isStarboard(),w=spWord(),c=pdfCfg();
    var W=w.charAt(0).toUpperCase()+w.slice(1);
    askText({title:'PDF file',
      what:'A .pdf file, made now, with no print window. Each '
        +(board?'board':w)+' is a picture in it, so its words cannot be '
        +'selected; PDF / print keeps them as words.',
      rows:(board?[]:[{k:'range',label:W+'s (all, or e.g. 2-6, 9)',
        value:'all'}]).concat([{k:'dpi',label:'Sharpness',type:'select',
        value:String(c.dpi),options:[['200','Sharp (200 dpi)'],
          ['300','Sharper (300 dpi), a larger file']]}]),
      ok:'Save PDF',okIc:'download'},function(v){
      if(!v) return;
      var dpi=+v.dpi===300?300:200;
      try{localStorage.setItem(PDF_KEY,JSON.stringify({dpi:dpi}));}catch(e){}
      var rg=board?null:exportRangeParse(v.range);
      if(rg===false){toast(W+'s are numbers and ranges, like 2-6, 9',6000);
        return;}
      pdfFileSave(board?spHere(0):spEnts(rg),{dpi:dpi});
    });
  }
  function pdfFileBoot(){
    menuAction('#mi-pdffile',function(){pdfFileAsk();});
  }
  /* test hook: the file a save would write, not downloaded */
  window.SemDeckPdfFile=function(o){
    o=o||{};
    return pdfFileSave(isStarboard()?spHere(0):spEnts(o.range||null),
      {dpi:o.dpi||200,keep:true});
  };
