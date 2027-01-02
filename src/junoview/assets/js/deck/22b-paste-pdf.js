/* 22b-paste-pdf.js: words pasted from a PDF, their lines joined into
   paragraphs. Part of the deck editor's single IIFE (see 00-page.js); it
   does not parse on its own. */
  /* ---- Lines from a PDF ----
     Words copied from a PDF arrive with a line break at the end of every
     line of the page: a paragraph copied out of a paper is pasted as a
     dozen short paragraphs, the word at each line's end split in two by
     its hyphen. A paste that looks like the lines of a page is joined
     back into its paragraphs before it goes in, and a toast says so, with
     a button that pastes the lines as they came.
     What looks like a page: three lines or more, most of them long, most
     of them running on into the next (the next begins in lower case, or
     the line ends without a full stop). A list, an address, a poem and
     code do not look like that and are pasted as they always were.
     Joining: a blank line, a bullet or a number begins a paragraph, and so
     does the line after a short one that ends its sentence. A word broken
     at a line's end is put back together, unless the same paste writes it
     with its hyphen somewhere else (well-known stays well-known). The
     letters a PDF glues into one are parted again. */
  var PDF_GLUED=[['ﬀ','ff'],['ﬁ','fi'],['ﬂ','fl'],
    ['ﬃ','ffi'],['ﬄ','ffl']];
  var PDF_BULLET=/^(?:[-*•–·▪◦‣]|\(?[0-9]{1,3}[.)]|\(?[A-Za-z][.)])\s+/;
  var PDF_ENDS=/[.!?]["'”’)\]]*$/;
  /* a line of code: it ends in a semicolon or a brace, begins with a word
     of a language, compares or assigns, is a comment, or is a call */
  var PDF_CODE=new RegExp('[;\\x7b\\x7d]\\s*$|^\\s*(?:var|let|const|def|for|'
    +'if|while|return|import|from|function|class|print)\\b.*[(=:]|[=!<>]=|=>'
    +'|^\\s*(?:#|//)\\s|\\w\\(.*\\)\\s*$');
  /* {paras, lines}: the paragraphs the lines of `txt` make and how many
     lines there were, or null when they are not the lines of a page */
  function pdfJoin(txt){
    /* a soft hyphen at a line's end is where the page broke a word */
    var t=String(txt||'').replace(/\r\n?/g,'\n')
      .replace(/\xad[ \t]*\n[ \t]*/g,'').replace(/\xad/g,'');
    PDF_GLUED.forEach(function(g){t=t.split(g[0]).join(g[1]);});
    var lines=t.split('\n').map(function(l){return l.replace(/\s+$/,'');});
    var body=lines.filter(function(l){return l.trim();});
    if(body.length<3) return null;
    /* the measure: how long a full line of this page is */
    var lens=body.map(function(l){return l.trim().length;})
      .sort(function(a,b){return a-b;});
    var full=lens[Math.floor(lens.length*0.8)];
    if(full<40) return null;
    var pairs=0,run=0,i;
    for(i=0;i<lines.length-1;i++){
      var a=lines[i].trim(),b=lines[i+1].trim();
      if(!a||!b) continue;
      pairs++;
      if(a.length>=full*0.7&&!PDF_BULLET.test(b)
         &&(/^[a-zà-ÿ]/.test(b)||!PDF_ENDS.test(a))) run++;
    }
    if(run<2||run<pairs*0.5) return null;
    /* lines of code are long and run on too, but are no page */
    var code=body.filter(function(l){return PDF_CODE.test(l);}).length;
    if(code>=body.length*0.3) return null;
    /* the words this paste writes with a hyphen inside a line */
    var hyphened={};
    (t.match(/[A-Za-zÀ-ÿ]+-[A-Za-zÀ-ÿ]+/g)||[]).forEach(function(w){
      hyphened[w.toLowerCase()]=1;});
    var out=[],cur='',ended=false;
    function flush(){
      cur=cur.replace(/[ \t\xa0]{2,}/g,' ').trim();
      if(cur) out.push(cur);
      cur='';
    }
    lines.forEach(function(raw){
      var l=raw.trim();
      if(!l){flush();ended=false;return;}
      if(cur&&(PDF_BULLET.test(l)||ended)) flush();
      var cut=/([A-Za-zÀ-ÿ]+)-$/.exec(cur),first=/^[a-zà-ÿ]+/.exec(l);
      if(!cur) cur=l;
      else if(cut&&first&&!hyphened[(cut[1]+'-'+first[0]).toLowerCase()])
        cur=cur.slice(0,-1)+l;
      else if(cut&&first) cur+=l;
      else cur+=' '+l;
      /* a short line that ends its sentence ends its paragraph */
      ended=PDF_ENDS.test(l)&&l.length<full*0.7;
    });
    flush();
    if(out.length>=body.length) return null;
    return {paras:out,lines:body.length};
  }
  function pdfJoinSaid(pj){
    var n=pj.paras.length;
    return 'Pasted as '+n+(n===1?' paragraph':' paragraphs')+': the '
      +pj.lines+' lines of the page were joined';
  }
  /* said once the joined paragraphs are in, with the way back: the same
     paste undone and made again line by line, while it is still the last
     thing done to the words */
  function pdfJoinTell(el,pj,raw){
    var j=el.__jvJ,top=j&&j.st.length?j.st[j.st.length-1]:null;
    toastUndo(pdfJoinSaid(pj),'Keep the '+pj.lines
      +' lines',function(){
        var now=el.__jvJ;
        if(!el.isContentEditable||!now||!top
           ||now.st[now.st.length-1]!==top){
          toast('The words have changed since they were pasted',4000);
          return;
        }
        edHistory(el,true);
        paraPaste(el,raw);
        if(el.__jvSoon) el.__jvSoon();
      },12000);
    /* the press keeps the caret in the words */
    var b=$('#deck-toast .toast-act');
    if(b) b.addEventListener('mousedown',function(e){e.preventDefault();});
  }
