/* 53d-html-box.js: a box of HTML on a slide, drawn as the HTML renders.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- HTML box ----
     An object of kind `html`. `html` is its source as typed and the only
     copy stored; `js` 1 asks for its scripts to run; `net` 1 asks for it
     to load from https addresses. It is drawn as the browser renders the
     HTML, in an iframe, everywhere a slide is drawn (editor, show,
     presenter view, print, scrolling page, standalone export), and as a
     picture of the same HTML in a thumbnail and a .pptx.

     Sealed off from the deck. The frame's document is a srcdoc and its
     sandbox never includes allow-same-origin, so what runs in it has an
     opaque origin: the deck's window and document, localStorage,
     IndexedDB and cookies are all refused to it. It allows scripts at
     most, and nothing else a sandbox can grant (test_web_page_on_a_slide.py
     refuses the top-navigation grant anywhere in the page). The one frame
     this page reads, laid out off the page to find a page's background
     and ink (hbPageOf), is the other way round: allow-same-origin and
     nothing else, so no script runs in it. Live share draws a box
     someone else made through this same function, so their HTML is
     inside the same seal, and a link that may change only words cannot
     change what an HTML box holds (server/live.py, WORD_FIELDS).

     The viewer decides, not the deck. `js` and `net` travel inside the
     deck file, so they only say what the author asked for. Scripts run
     and the network is reached only where this browser has allowed that
     box's HTML: ticking Run scripts (or Load from the internet) on the
     box allows it here, as does the button on a box whose switches came
     from elsewhere. Grants are kept in this browser, per switch, as a
     SHA-256 of the HTML and never in the deck, so a deck someone hands
     you, a Live share guest's change, an import or a restored version
     runs nothing until you allow it, and an allowed box whose HTML is
     changed by anyone but you, here, is held again.

     The keyboard stays the presentation's. A box's scripts cannot move
     the keyboard into it, a box that takes it anyway gives it back before
     the next key, and only a box the presenter clicked may hold it or
     hand the show a key (hbKeyGuard).

     What is not sealed. A Content-Security-Policy is the first thing in
     every box's document and allows only what is written in the HTML
     (inline styles, data: pictures and fonts). With Load from the
     internet off, a box cannot fetch, load a picture or act as a
     tracking picture, and resource hints (preconnect, DNS prefetch) are
     removed from its HTML before it is drawn. With scripts on, that is
     no longer guaranteed: no policy can stop a script from sending its
     own frame to a web address, and the request has gone out before the
     frame's csp attribute refuses the answer. A box that does this is
     caught at its next load, drawn again from its own HTML with its
     scripts stopped (hbStray). WebRTC is removed from its window and
     frames put inside it are removed. A box whose scripts run should
     still be HTML you trust, which is why the viewer turns them on.

     The first half of this file is pure (the policy, the sandbox, the
     document a box is drawn from, its words, the hash), and
     tests/test_html_box.py runs it as it ships, in a JS engine. The box
     on the slide, its editor and its pictures are the second half. */

  /* ---- What the frame is allowed ----
     The box's size, in the deck's own units (percent of the page), and
     the page height its HTML is laid out against (HB_REF_H = 720, so a
     16px word is 2.2% of the page wherever the slide is drawn). */
  var HB_W=50,HB_H=40,HB_REF_H=720;
  /* The `a` the sandbox, the policy and the document are made from is
     what RUNS here (hbRun), not what the deck asks for. */
  /* the sandbox: scripts, or nothing at all -- never allow-same-origin */
  function hbSandbox(a){return (a&&a.js)?'allow-scripts':'';}
  function hbCsp(a){
    var js=!!(a&&a.js),net=(a&&a.net)?' https:':'';
    return ["default-src 'none'",
      'img-src data: blob:'+net,
      'media-src data: blob:'+net,
      'font-src data:'+net,
      "style-src 'unsafe-inline' data:"+net,
      'script-src '+(js?"'unsafe-inline' 'unsafe-eval' blob:"+net:"'none'"),
      'connect-src '+((js&&net)?'https:':"'none'"),
      "frame-src 'none'","form-action 'none'","base-uri 'none'"].join('; ');
  }
  /* SHA-256 of the HTML as UTF-8: what this browser allowed is kept as
     this, not as the HTML (a box may be half a megabyte), and not as a
     weaker hash a deck could be written to match */
  var HB_SHA_K=null;
  function hbShaK(){
    if(HB_SHA_K) return HB_SHA_K;
    var k=[],n=2,c,d,p,x;
    for(c=0;c<64;n++){
      for(p=true,d=2;d*d<=n;d++) if(n%d===0){p=false;break;}
      if(p){x=Math.pow(n,1/3);k[c++]=((x-Math.floor(x))*4294967296)|0;}
    }
    return (HB_SHA_K=k);
  }
  function hbUtf8(s){
    if(typeof TextEncoder!=='undefined') return new TextEncoder().encode(s);
    var t=unescape(encodeURIComponent(s)),b=new Uint8Array(t.length);
    for(var i=0;i<t.length;i++) b[i]=t.charCodeAt(i);
    return b;
  }
  function hbSha256(s){
    var b=hbUtf8(String(s==null?'':s)),n=b.length,K=hbShaK();
    var H=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,
      0x9b05688c,0x1f83d9ab,0x5be0cd19];
    var L=((n+9+63)>>6)<<6,m=new Uint8Array(L),w=new Int32Array(64),i,o;
    m.set(b);m[n]=0x80;
    var hi=Math.floor(n/536870912),lo=(n*8)>>>0;
    m[L-8]=hi>>>24;m[L-7]=hi>>>16&255;m[L-6]=hi>>>8&255;m[L-5]=hi&255;
    m[L-4]=lo>>>24;m[L-3]=lo>>>16&255;m[L-2]=lo>>>8&255;m[L-1]=lo&255;
    for(o=0;o<L;o+=64){
      for(i=0;i<16;i++) w[i]=m[o+i*4]<<24|m[o+i*4+1]<<16|m[o+i*4+2]<<8
        |m[o+i*4+3];
      for(i=16;i<64;i++){
        var x=w[i-15],y=w[i-2];
        w[i]=(w[i-16]+((x>>>7|x<<25)^(x>>>18|x<<14)^(x>>>3))+w[i-7]
          +((y>>>17|y<<15)^(y>>>19|y<<13)^(y>>>10)))|0;
      }
      var A=H[0],B=H[1],C=H[2],D=H[3],E=H[4],F=H[5],G=H[6],Hh=H[7];
      for(i=0;i<64;i++){
        var t1=(Hh+((E>>>6|E<<26)^(E>>>11|E<<21)^(E>>>25|E<<7))
          +((E&F)^(~E&G))+K[i]+w[i])|0;
        var t2=(((A>>>2|A<<30)^(A>>>13|A<<19)^(A>>>22|A<<10))
          +((A&B)^(A&C)^(B&C)))|0;
        Hh=G;G=F;F=E;E=(D+t1)|0;D=C;C=B;B=A;A=(t1+t2)|0;
      }
      H[0]=(H[0]+A)|0;H[1]=(H[1]+B)|0;H[2]=(H[2]+C)|0;H[3]=(H[3]+D)|0;
      H[4]=(H[4]+E)|0;H[5]=(H[5]+F)|0;H[6]=(H[6]+G)|0;H[7]=(H[7]+Hh)|0;
    }
    return H.map(function(v){
      return ('0000000'+(v>>>0).toString(16)).slice(-8);}).join('');
  }
  /* the key this browser keeps for one switch of one box's HTML */
  function hbGrantKey(kind,src){
    return kind+':'+hbSha256(kind+'\n'+String(src==null?'':src));
  }
  /* What runs, from what the box asks for and what this browser allowed
     (`has(kind, html)`): a switch the box asks for that nobody here
     allowed is HELD -- drawn as if off, and said so in the editor */
  function hbRun(a,has){
    var src=String((a&&a.html)||''),js=0,net=0;
    if(a&&a.js&&has('js',src)) js=1;
    if(a&&a.net&&has('net',src)) net=1;
    return {js:js,net:net,heldJs:!!(a&&a.js)&&!js,
      heldNet:!!(a&&a.net)&&!net};
  }
  /* The deck's ink and face, written into the box's document so words
     with no colour of their own read on the slide they sit on. They come
     from the deck's tokens, which a deck from someone else carries, so
     each is held to the characters a colour or a font list is made of
     before it goes into a stylesheet. */
  var HB_COLOUR=/^(?:#[0-9a-f]{3,8}|(?:rgb|hsl)a?\([\d\s.,%\/]+\)|[a-z]+)$/i;
  var HB_FACE=/^[\w\s,"'-]+$/;
  function hbSafe(v,re,dflt){
    v=String(v==null?'':v).trim();
    return (v&&re.test(v))?v:dflt;
  }
  /* the keys a box whose scripts run hands back to the show when they
     were pressed on nothing in the box that types or is pressed: the
     arrows, Page Up and Down, Home, End, Space and Esc */
  var HB_KEYS=/^(ArrowRight|ArrowLeft|PageDown|PageUp|Home|End| |Escape)$/;
  /* The page's background. In the box's frame, as in any web page, a
     background the body has and the html element does not belongs to the
     whole page (CSS's canvas background) and fills the frame. In a
     picture of the box (a thumbnail, a .pptx picture) the html element is
     an ordinary element, so the body's background would only cover the
     body's own lines. hbPage reads, in a laid-out window of the box's
     document, what the picture's root takes (`bg`): the body's background
     when the html element has none of its own, else '' (the html
     element's own background fills the picture already, and the body
     keeps its own). hbRoot writes that on a picture's root, with the
     height that takes the root to the picture's edges, and removes the
     body's own background so it is painted once. Both are carried as
     text into the helper, so a box whose scripts run is pictured by the
     same rule, in its own frame, as its scripts left it (hbSnap).
     `own` says the page paints a background of its own, on the html
     element or the body. Such a box is a web page, so its words are drawn
     in the browser's own ink (black); the deck's ink is for a
     see-through box, whose words sit on the slide (hbDoc). */
  function hbPage(W){
    var D=W.document,h=D&&D.documentElement,b=D&&D.body;
    function bare(c){
      return c.getPropertyValue('background-image')==='none'
        &&/^transparent$|^rgba\(.*,\s*0\)$|\/\s*0\)$/.test(
          c.getPropertyValue('background-color'));
    }
    if(!h) return {bg:'',own:false};
    var H=W.getComputedStyle(h),B=b?W.getComputedStyle(b):null;
    if(!bare(H)) return {bg:'',own:true};
    if(!B||bare(B)) return {bg:'',own:false};
    return {own:true,bg:['color','image','repeat','position-x','position-y',
      'size','origin','clip','attachment'].map(function(p){
      return 'background-'+p+':'+B.getPropertyValue('background-'+p)
        +'!important;';}).join('')};
  }
  function hbRoot(h,bg){
    h.setAttribute('style',(h.getAttribute('style')||'')+';height:100%;'
      +(bg||''));
    var b=bg?h.querySelector('body'):null;
    if(b) b.setAttribute('style',(b.getAttribute('style')||'')
      +';background:none!important;');
  }
  /* What scripts are given, first, before a line of the box's own and
     inside the box's own seal:
     - WebRTC is removed from its window (a peer connection reaches the
       network and no policy closes it), and a frame put inside the box
       is removed before it loads, since it would be a document without
       this helper;
     - focus(), window.focus(), select(), a dialog or popover opened, a
       form's validation and a label clicked by a script do nothing until
       the presenter clicks the box (hbKeyGuard says "wake"), so scripts
       cannot take the keyboard from a text box being typed in, or from
       the show;
     - a key pressed in the box goes on to the show (HB_KEYS);
     - it says hello with a word only the deck and this helper know, so a
       frame sent to another page is told apart from one that only
       reloaded (hbWatch), and the helper's own script element is removed
       so the box's scripts cannot read the word;
     - a page that paints its own background, as its scripts left it,
       takes the browser's ink: the deck's ink is the style element just
       before this helper (hbDoc), and it is removed (hbPage). This is
       checked once the HTML is read, a tick after load (once the page's
       own load handlers have run; this listener is the page's first, so
       window.onload has not painted when it is called), whenever a
       script changes the style or class attribute of the html element or
       the body, and before the page is pictured;
     - a picture of the box as it is now, after its scripts drew, is
       handed back when the .pptx export asks for one, its root given the
       page's background (hbPage, hbRoot), with the words it shows as the
       picture's alt text.
     The deck only reads what it posts. */
  function hbHelper(nonce){
    return ['(function(){var P=parent,W=window,D=document,N=',
      JSON.stringify(String(nonce||'')),';',
      'var PG=',String(hbPage),',RT=',String(hbRoot),
      ',INK=D.currentScript&&D.currentScript.previousElementSibling;',
      'var MO=null,AT={attributes:true,attributeFilter:["style","class"]};',
      'function ink(){try{if(INK&&INK.tagName==="STYLE"&&INK.parentNode',
      '&&PG(W).own){INK.parentNode.removeChild(INK);if(MO)MO.disconnect();}',
      '}catch(x){}}',
      'try{MO=new MutationObserver(ink);MO.observe(D.documentElement,AT);',
      '}catch(x){}',
      'D.addEventListener("DOMContentLoaded",function(){ink();',
      'try{if(MO&&D.body&&INK&&INK.parentNode)MO.observe(D.body,AT);}',
      'catch(x){}});',
      'W.addEventListener("load",function(){setTimeout(ink,0);});',
      '["RTCPeerConnection","webkitRTCPeerConnection","RTCDataChannel",',
      '"RTCIceTransport","RTCDtlsTransport","RTCSctpTransport",',
      '"RTCRtpSender","RTCRtpReceiver","RTCRtpTransceiver"]',
      '.forEach(function(k){try{delete W[k];}catch(x){}',
      'try{if(W[k])W[k]=undefined;}catch(x){}});',
      'var FR=/^(IFRAME|FRAME|FRAMESET|OBJECT|EMBED|PORTAL|FENCEDFRAME)$/;',
      'function cut(n){if(!n||n.nodeType!==1)return;',
      'if(FR.test(n.tagName)){n.remove();return;}',
      'var q=n.querySelectorAll("iframe,frame,frameset,object,embed,',
      'portal,fencedframe");for(var i=0;i<q.length;i++)q[i].remove();}',
      'new MutationObserver(function(rs){for(var i=0;i<rs.length;i++)',
      'for(var j=0;j<rs[i].addedNodes.length;j++)cut(rs[i].addedNodes[j]);',
      '}).observe(D.documentElement,{childList:true,subtree:true});',
      'var hold=[],held=0;[["HTMLElement","focus"],["SVGElement","focus"],',
      '["MathMLElement","focus"],["HTMLInputElement","select"],',
      '["HTMLTextAreaElement","select"],["HTMLDialogElement","showModal"],',
      '["HTMLDialogElement","show"],["HTMLElement","showPopover"],',
      '["HTMLElement","togglePopover"],["HTMLFormElement","reportValidity"],',
      '["HTMLFormElement","requestSubmit"],',
      '["HTMLInputElement","reportValidity"],',
      '["HTMLSelectElement","reportValidity"],',
      '["HTMLTextAreaElement","reportValidity"],',
      '["HTMLButtonElement","reportValidity"]]',
      '.forEach(function(k){var p=W[k[0]]&&W[k[0]].prototype;',
      'if(p&&typeof p[k[1]]==="function")hold.push([p,k[1],p[k[1]]]);});',
      'hold.push([W,"focus",W.focus]);',
      'function still(on){held=on;hold.forEach(function(h){',
      'try{h[0][h[1]]=on?function(){}:h[2];}catch(x){}});}',
      'still(1);',
      /* a label's click focuses its control: not one a script made */
      'addEventListener("click",function(e){var t=e.target;',
      'if(held&&!e.isTrusted&&t&&t.closest&&t.closest("label"))',
      'e.preventDefault();},true);',
      'addEventListener("message",function(e){',
      'var d=e.data;if(e.source!==P||!d)return;',
      'if(d.jvHtmlWake)still(0);if(d.jvHtmlSleep)still(1);',
      'if(d.jvHtmlSnap)snap(d.jvHtmlSnap);});',
      'addEventListener("keydown",function(e){',
      'var t=e.target||{},n=String(t.tagName||"").toUpperCase();',
      'if(e.defaultPrevented||t.isContentEditable',
      '||/^(INPUT|TEXTAREA|SELECT|BUTTON)$/.test(n))return;',
      'if(',String(HB_KEYS),'.test(e.key))',
      'P.postMessage({jvHtmlKey:e.key},"*");});',
      'function snap(id){ink();',
      'var c=D.documentElement.cloneNode(true),',
      'live=D.querySelectorAll("canvas"),',
      'dead=c.querySelectorAll("canvas"),i,im;',
      'for(i=0;i<live.length&&i<dead.length;i++){try{',
      'im=D.createElement("img");im.src=live[i].toDataURL();',
      'im.setAttribute("style",live[i].getAttribute("style")||"");',
      'im.width=live[i].clientWidth||live[i].width;',
      'im.height=live[i].clientHeight||live[i].height;',
      'if(live[i].className)im.className=live[i].className;',
      'dead[i].parentNode.replaceChild(im,dead[i]);}catch(x){}}',
      'var q=c.querySelectorAll("scr"+"ipt");',
      'for(i=q.length-1;i>=0;i--)q[i].parentNode.removeChild(q[i]);',
      'try{RT(c,PG(W).bg);}catch(x){}',
      'P.postMessage({jvHtmlSnapOf:id,',
      'html:new XMLSerializer().serializeToString(c),',
      'text:String((D.body&&D.body.innerText)||"")},"*");}',
      'P.postMessage({jvHtmlHello:N},"*");',
      'try{D.currentScript.remove();}catch(x){}',
      '}());'].join('');
  }
  /* The document a box is drawn from. `a` is what runs (hbRun). In
     order:
     - the policy first, before a word of the source, so nothing in the
       source is read without it; with the internet off, no name is looked
       up ahead of a link, and links open in a new window, which the
       sandbox refuses;
     - the deck's face, and its ink unless the page paints its own
       background (look.own, hbPage: the browser's ink then). The source's
       own styles override both. The ink is a style element of its own,
       just before the helper, which removes it in a box whose scripts
       run;
     - no margin round the page, because the box's edge is where it
       starts, and nothing scrolls: a slide is a picture of a fixed size,
       and what does not fit means the box should be bigger (a source that
       wants a scroll bar says html{overflow:auto}).
     The source goes in the body whole: a full document of its own, with
     <head> and <style>, is read by the browser into this one. Its fills
     print: the print root's "print the ink" rule is the deck document's,
     and a frame is a document of its own. */
  function hbDoc(src,a,look,nonce){
    look=look||{};
    var js=!!(a&&a.js),face=hbSafe(look.font,HB_FACE,'sans-serif');
    /* a box whose scripts run always carries it: its helper decides */
    var ink=(look.own&&!js)?'':'<style>html{color:'
      +hbSafe(look.ink,HB_COLOUR,'#111')+';}</style>';
    return '<!doctype html><html><head><meta charset="utf-8">'
      +'<meta http-equiv="Content-Security-Policy" content="'+hbCsp(a)+'">'
      +((a&&a.net)?''
        :'<meta http-equiv="x-dns-prefetch-control" content="off">')
      +'<meta name="referrer" content="no-referrer">'
      +'<base target="_blank">'
      +'<style>html{font-family:'+face+';overflow:hidden;'
      +'-webkit-print-color-adjust:exact;print-color-adjust:exact;}'
      +'body{margin:0;}</style>'
      +ink
      +(js?'<scr'+'ipt>'+hbHelper(nonce)+'</scr'+'ipt>':'')
      +'</head><body>'+String(src==null?'':src)+'</body></html>';
  }
  /* the words a reader sees in it: for its name in the Layers pane, for
     Find, for the picture's alt text in a .pptx */
  function hbWords(src){
    return String(src||'')
      .replace(/<!-[-][\s\S]*?(?:-->|$)/g,' ')
      .replace(/<(scr[i]pt|style|template)\b[\s\S]*?(?:<\/\1\s*>|$)/gi,' ')
      .replace(/<[^>]*>?/g,' ')
      .replace(/&nbsp;/gi,' ').replace(/&lt;/gi,'<').replace(/&gt;/gi,'>')
      .replace(/&quot;/gi,'"').replace(/&#39;/g,"'").replace(/&amp;/gi,'&')
      .replace(/\s+/g,' ').trim();
  }
  /* The .pptx item: the picture of the box, when one could be made, at
     the box's place. When none could, the source goes in a text box that
     says what it is, never nothing. The picture's alt text is the words
     it shows: `words`, what a box whose scripts ran showed when it was
     pictured (hbSnap), else the source's words. */
  function hbPptxItem(a,box,png,words){
    var w=box.w||a.w||HB_W,h=box.h||a.h||HB_H,name=a.name||'HTML box';
    var said=typeof words==='string'?words:hbWords(a.html);
    if(png) return {t:'image',x:box.x,y:box.y,w:w,h:h,rot:a.rot,op:a.op,
      src:png,name:name,alt:a.alt||said.slice(0,250),dec:a.dec};
    return {t:'text',x:box.x,y:box.y,w:w,h:h,rot:a.rot,op:a.op,
      name:name+' (HTML source)',
      text:'HTML box — Junoview draws this HTML as a web page. '
        +'The HTML source:\n'+String(a.html||'').replace(/\r/g,''),
      sizePct:1.3,color:'#1f2328',align:'left',bgc:'#f6f8fa',
      bdc:'#d0d7de',font:'Consolas',bullets:false,fit:''};
  }

  /* ---- What this browser allowed ----
     The grant keys (hbGrantKey) of the switches this browser's user
     turned on, newest last, a few hundred at most. Read once and kept;
     another tab's grant arrives by the storage event. A box whose scripts
     were caught sending its frame to another page (hbStray) is stopped
     for this visit, whatever was allowed. */
  var HB_OK_KEY='jv-html-allowed',HB_OK_MAX=400,hbOkList=null,HB_STOPPED={};
  var hbShaMemo=[];
  function hbKeyOf(kind,src){
    src=String(src==null?'':src);
    for(var i=0;i<hbShaMemo.length;i++){
      var m=hbShaMemo[i];
      if(m[0]===kind&&m[1]===src) return m[2];
    }
    var k=hbGrantKey(kind,src);
    hbShaMemo.unshift([kind,src,k]);
    if(hbShaMemo.length>48) hbShaMemo.length=48;
    return k;
  }
  function hbOkRead(){
    if(hbOkList) return hbOkList;
    var v=null;
    try{v=JSON.parse(localStorage.getItem(HB_OK_KEY)||'[]');}catch(e){}
    hbOkList=Array.isArray(v)?v.filter(function(x){
      return typeof x==='string';}):[];
    return hbOkList;
  }
  function hbOkHas(k){return !HB_STOPPED[k]&&hbOkRead().indexOf(k)>=0;}
  function hbOkAdd(k){
    var L=hbOkRead(),at=L.indexOf(k);
    delete HB_STOPPED[k];
    if(at>=0) L.splice(at,1);
    L.push(k);
    if(L.length>HB_OK_MAX) L.splice(0,L.length-HB_OK_MAX);
    try{localStorage.setItem(HB_OK_KEY,JSON.stringify(L));}catch(e){}
  }
  /* what runs here, for this box: hbRun over this browser's grants */
  function hbRunHere(a){
    return hbRun(a,function(kind,src){return hbOkHas(hbKeyOf(kind,src));});
  }
  /* allow the switches this box has on, for its HTML as it is now */
  function hbAllow(a,kinds){
    var src=String((a&&a.html)||'');
    (kinds||['js','net']).forEach(function(kind){
      if(a&&a[kind]) hbOkAdd(hbKeyOf(kind,src));});
  }
  /* "Run scripts in this presentation's HTML boxes": every HTML box in
     the presentation whose switches are held is allowed here, as it is
     now -- a deck from someone else is trusted or not as a whole */
  function hbAllowDeck(){
    var nJs=0,nNet=0;
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a||a.k!=='html'||!(a.js||a.net)) return;
        var r=hbRunHere(a);
        if(r.heldJs) nJs++;
        if(r.heldNet) nNet++;
        if(r.heldJs||r.heldNet) hbAllow(a);
      });
    });
    renderSlide();
    if(typeof renderFilm==='function') try{renderFilm();}catch(e){}
    function boxes(n){return n+' HTML box'+(n===1?'':'es');}
    var said=[];
    if(nJs) said.push('scripts in '+boxes(nJs));
    if(nNet) said.push('internet loading in '+boxes(nNet));
    if(said.length) toast('Allowed in this browser, in this presentation: '
      +said.join(' and '));
  }

  /* ---- The box on the slide ----
     Drawn by renderAnnots (20-notes-and-tables.js) like every other kind.
     The frame is laid out at the box's size on a page HB_REF_H tall and
     scaled to the slide it is on, so its HTML looks the same in the
     editor, the show, the presenter's 960-wide previews and a print. */
  function hbRefSize(a){
    var pg=pageOf(),asp=pg.mm[0]/pg.mm[1];
    return {w:Math.max(1,(a.w||HB_W)/100*HB_REF_H*asp),
      h:Math.max(1,(a.h||HB_H)/100*HB_REF_H)};
  }
  /* the deck's faces as a font list the box's document can use: its
     own variables are the deck page's, not the frame's */
  var HB_FACES={sans:"system-ui,'Segoe UI',Roboto,'Helvetica Neue',Arial,"
      +'sans-serif',serif:"Georgia,'Times New Roman',serif",
    mono:"'Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',"
      +'monospace'};
  function hbLook(s){
    var L=(typeof slideLook==='function')?slideLook(s):{};
    var f=(typeof fontCss==='function'&&L.font)?fontCss(L.font):'';
    f=String(f||'var(--sans)').replace(/var\(--(sans|serif|mono)\)/g,
      function(m,k){return HB_FACES[k];});
    return {ink:L.ink||'',font:f};
  }
  function hbNonce(){
    var b='';
    try{
      var u=new Uint32Array(4);crypto.getRandomValues(u);
      for(var i=0;i<4;i++) b+=u[i].toString(36);
    }catch(e){b=String(Math.random()).slice(2)+Date.now().toString(36);}
    return b;
  }
  /* Resource hints are removed. With the internet off the policy stops
     every fetch, but not a preconnect or a DNS prefetch, which open a
     connection or ask a name server before anything is fetched. These, a
     prefetch, prerender or preload, speculation rules and a meta refresh
     are removed from the HTML before it is drawn; a source with none of
     them is drawn exactly as typed. (A box whose scripts run could write
     one back in: see "What is not sealed" in the header.) */
  var HB_HINTS=/^(preconnect|dns-prefetch|prefetch|prerender|preload|modulepreload)$/i;
  function hbSrcdoc(a,run,look,nonce){
    var src=String(a.html||''),doc=hbDoc(src,run,look,nonce);
    if(run.net||!/<link\b|speculationrules|http-equiv/i.test(src)) return doc;
    try{
      var d=new DOMParser().parseFromString(doc,'text/html'),cut=0;
      $$('link[rel]',d).forEach(function(l){
        if(String(l.getAttribute('rel')).split(/\s+/).some(function(r){
          return HB_HINTS.test(r);})){l.remove();cut++;}});
      $$('script[type]',d).forEach(function(x){
        if(/speculationrules/i.test(x.getAttribute('type'))){
          x.remove();cut++;}});
      $$('meta[http-equiv]',d).forEach(function(m){
        if(/^\s*refresh\s*$/i.test(m.getAttribute('http-equiv'))){
          m.remove();cut++;}});
      return cut?'<!doctype html>'+d.documentElement.outerHTML:doc;
    }catch(e){return doc;}
  }
  function hbFrame(layer,s,a,editing){
    var k=pageScale(layer)||1,run=hbRunHere(a),nonce=hbNonce();
    var src=String(a.html||''),look=hbLook(s);
    var f=document.createElement('iframe');
    f.className='an-htmlframe';
    f.setAttribute('sandbox',hbSandbox(run));
    f.setAttribute('csp',hbCsp(run));
    f.setAttribute('referrerpolicy','no-referrer');
    f.setAttribute('title',a.name||('HTML box: '
      +(hbWords(a.html).slice(0,40)||'empty')));
    /* never in the Tab order: a box is picked up by its edge in the
       editor, and in the show it is woken by a click (hbKeyGuard) */
    f.setAttribute('tabindex','-1');
    f.style.width=(100/k).toFixed(4)+'%';
    f.style.height=(100/k).toFixed(4)+'%';
    f.style.transform='scale('+k.toFixed(5)+')';
    if(run.js) hbWatch(f,a,nonce,function(){
      if(!f.isConnected) return;
      var box=f.closest('.an-html');
      f.replaceWith(hbFrame(layer,s,a,editing));
      if(box) box.classList.remove('an-html-live','an-awake');
    });
    /* A box whose scripts run decides its ink in its own frame (the
       helper). Any other box is drawn with what is known of its HTML. If
       that is not known yet, it is drawn with the deck's ink, measured
       (hbPageOf), and if its page paints its own background its document
       is set again in place. The frame is not replaced, so whatever holds
       it (a print root) still does; a print waits for it
       (hbFramesReady). */
    function draw(){
      f.__jvLoaded=0;f.srcdoc=hbSrcdoc({html:src},run,look,nonce);}
    f.addEventListener('load',function(){f.__jvLoaded=1;});
    var pg0=run.js?null:hbPageNow(a,s);
    var own=run.js?false:pg0?pg0.own:hbOwnNow(src);
    if(own) look.own=1;
    else if(own===undefined)
      f.__jvInk=hbPageOf(a,s).then(function(pg){
        f.__jvInk=null;
        if(pg&&pg.own){look.own=1;draw();}
      });
    draw();
    return f;
  }
  /* A frame sent elsewhere. A srcdoc loads once, and again only when the
     frame is put back into a page, and then its helper says hello with
     the frame's own word. A load with no hello after it means the box
     sent its frame to another page (location.href, a meta refresh, a
     link): the request has gone, and what came back may even be drawn if
     that page agrees to the policy. The box's scripts are stopped for
     this visit and the box is drawn again from its own HTML without
     them; ticking Run scripts runs them again. */
  function hbWatch(f,a,nonce,redo){
    var loads=0,seen=0;
    f.__jvNonce=nonce;f.__jvHellos=0;
    f.addEventListener('load',function(){
      var n=++loads;
      setTimeout(function(){
        var h=f.__jvHellos;
        if(n>1&&h<=seen) hbStray(a,redo);
        seen=h;
      },600);
    });
  }
  function hbStray(a,redo){
    var k=hbKeyOf('js',String(a.html||'')),first=!HB_STOPPED[k];
    HB_STOPPED[k]=1;
    if(redo) redo();
    if(first) toast('Scripts stopped in an HTML box that tried to open '
      +'another web page. To run the scripts again, tick Run scripts on '
      +'the HTML box',8000);
  }
  function htmlBoxEl(layer,s,a,i,editing){
    var src=String(a.html||''),run=hbRunHere(a);
    var d=document.createElement('div');
    d.className='an-item an-html'+(selAnnot===i?' sel':'')
      +(run.js?' an-html-live':'')+(src.trim()?'':' an-html-empty');
    var w=a.w||HB_W,h=a.h||HB_H,ap=anchorPos(a,w,h);
    d.style.left=ap.x+'%';d.style.top=ap.y+'%';
    d.style.width=w+'%';d.style.height=h+'%';
    applyCommon(d,a);
    d.setAttribute('data-idx',i);
    if(src.trim()) d.appendChild(hbFrame(layer,s,a,editing));
    if(editing){
      var ph=document.createElement('div');
      ph.className='an-html-ph';
      ph.textContent='Empty HTML box — double-click to type HTML';
      d.appendChild(ph);
      if(run.heldJs||run.heldNet) d.appendChild(hbHeldBar(run,a,i));
      d.appendChild(hbChrome(a,i,run));
      d.appendChild(mkResize('Drag to resize the HTML box'));
      d.appendChild(mkRotate());
      d.addEventListener('dblclick',function(e){
        if(tool!=='select') return;
        if(e.target.closest
           &&e.target.closest('.an-code-tab,.an-html-src,.an-html-held'))
          return;
        e.stopPropagation();
        hbEditOpen(layer,i);
      });
    }
    return d;
  }
  /* A box whose switches are held says so on its face, in the editor
     only, with one button that allows them for every HTML box in the
     presentation. For a box whose scripts were stopped this visit
     (hbStray) it says why, with a button that runs them again. */
  function hbHeldBar(run,a,i){
    if(run.heldJs&&HB_STOPPED[hbKeyOf('js',String(a.html||''))])
      return hbStoppedBar(a);
    var both=run.heldJs&&run.heldNet;
    var what=both?'scripts and internet loading'
      :run.heldJs?'scripts':'internet loading';
    var bar=document.createElement('div');
    bar.className='an-html-held';
    bar.title='This HTML box was set to '+(both
      ?'run scripts and to load from the internet'
      :run.heldJs?'run scripts':'load from the internet')
      +' in another browser or by another person. Junoview keeps that '
      +'choice in each browser, never in the presentation file, so a '
      +'presentation someone hands you runs no scripts and loads nothing '
      +'from the internet until you allow '+what+' in this browser.';
    var t=document.createElement('span');
    t.textContent='This HTML box’s '+what+' '+(run.heldJs?'are':'is')
      +' held until you allow '+what+' in this browser';
    bar.appendChild(t);
    var b=document.createElement('button');
    b.type='button';b.className='an-html-allow';
    b.innerHTML=bic('play')+'<span>'+(both
      ?'Run scripts and load internet content in this presentation’s '
        +'HTML boxes'
      :run.heldJs?'Run scripts in this presentation’s HTML boxes'
      :'Load internet content in this presentation’s HTML boxes')
      +'</span>';
    b.addEventListener('click',function(e){
      e.stopPropagation();e.preventDefault();hbAllowDeck();});
    bar.appendChild(b);
    ['mousedown','pointerdown','dblclick'].forEach(function(ty){
      bar.addEventListener(ty,function(e){e.stopPropagation();});});
    return bar;
  }
  function hbStoppedBar(a){
    var bar=document.createElement('div');
    bar.className='an-html-held an-html-stopped';
    bar.title='The scripts in this HTML box sent the HTML box to another '
      +'web page, which a script can do even with Load from the internet '
      +'off. Junoview drew the HTML box again from its own HTML and '
      +'stopped the scripts until you run the scripts again.';
    var t=document.createElement('span');
    t.textContent='Scripts stopped in this HTML box: the HTML box tried '
      +'to open another web page';
    bar.appendChild(t);
    var b=document.createElement('button');
    b.type='button';b.className='an-html-allow';
    b.innerHTML=bic('play')+'<span>Run scripts in this HTML box again'
      +'</span>';
    b.addEventListener('click',function(e){
      e.stopPropagation();e.preventDefault();
      /* allowed again here; the deck itself does not change */
      hbAllow(a,['js']);
      renderSlide();
      toast('Scripts run again in this HTML box');
    });
    bar.appendChild(b);
    ['mousedown','pointerdown','dblclick'].forEach(function(ty){
      bar.addEventListener(ty,function(e){e.stopPropagation();});});
    return bar;
  }
  /* ---- The tab on its edge ----
     The code box's tab, with what an HTML box needs: which view it shows,
     and its two switches, named in full in their tooltips and ticked for
     what happens here (a held switch is not ticked; ticking it allows it
     in this browser). Shown while the box is selected or typed in, never
     in the show, a print, a thumbnail or an export. Its controls keep the
     keyboard where it is, so a click on one while typing does not close
     the editor first. */
  function hbChrome(a,i,run){
    var bar=document.createElement('div');
    bar.className='an-code-tab an-html-tab';
    var ic=document.createElement('span');
    ic.className='an-code-ic';ic.innerHTML=bic('html');
    bar.appendChild(ic);
    var nm=document.createElement('span');
    nm.className='an-html-name';nm.textContent='HTML';
    bar.appendChild(nm);
    var ed=document.createElement('button');
    ed.type='button';ed.className='an-html-edit';
    hbEditLabel(ed,false);
    ed.addEventListener('click',function(e){
      e.stopPropagation();
      var l=stage.querySelector('.annot-layer'),box=ed.closest('.an-html');
      var ta=box&&box.querySelector('.an-html-ta');
      if(ta){ta.blur();return;}
      if(l) hbEditOpen(l,i);
    });
    bar.appendChild(ed);
    bar.appendChild(hbCheck('an-html-js','Run scripts',
      'Run scripts in this HTML box. The scripts run sealed off from the '
        +'presentation: the scripts cannot reach the presentation’s '
        +'slides, this browser’s storage or cookies, or open windows. A '
        +'script can still send '
        +'this HTML box to a web address, even with Load from the '
        +'internet off, so run scripts only in HTML you trust',
      !!run.js,function(on){
        hbSet(i,function(x){
          if(on){x.js=1;hbAllow(x,['js']);} else delete x.js;},
          on?'Scripts run in this HTML box, sealed off from the presentation'
            :'Scripts are off in this HTML box');
      }));
    bar.appendChild(hbCheck('an-html-net','Load from the internet',
      'Let this HTML box load pictures, fonts, styles and media from https '
        +'addresses, and with scripts on, scripts and data. Off, the HTML box '
        +'shows only what is written in its HTML',!!run.net,function(on){
        hbSet(i,function(x){
          if(on){x.net=1;hbAllow(x,['net']);} else delete x.net;},
          on?'This HTML box may load from https addresses'
            :'This HTML box loads nothing from the internet');
      }));
    /* the layer's mousedown would start a move under the tab, and its
       double-click open the editor; and a press here keeps the focus
       where it is (an open editor stays open until the click lands) */
    ['mousedown','pointerdown'].forEach(function(t){
      bar.addEventListener(t,function(e){
        e.stopPropagation();
        if(!(e.target.closest&&e.target.closest('input')))
          e.preventDefault();
      });});
    ['click','dblclick'].forEach(function(t){
      bar.addEventListener(t,function(e){e.stopPropagation();});});
    bar.addEventListener('keydown',function(e){e.stopPropagation();});
    return bar;
  }
  function hbEditLabel(btn,editing){
    btn.innerHTML=bic(editing?'eye':'pen')+'<span>'
      +(editing?'Show rendered HTML':'Edit HTML')+'</span>';
    btn.title=editing
      ?'Close the HTML source and show this HTML box rendered (Esc)'
      :'Type or change the HTML in this HTML box (double-click the HTML '
        +'box, or press Enter)';
  }
  function hbCheck(cls,label,tip,on,fn){
    var l=document.createElement('label');
    l.className='an-html-opt '+cls;l.title=tip;
    var c=document.createElement('input');
    c.type='checkbox';c.checked=on;c.setAttribute('aria-label',tip);
    c.addEventListener('change',function(){fn(c.checked);});
    l.appendChild(c);
    var t=document.createElement('span');t.textContent=label;
    l.appendChild(t);
    return l;
  }
  /* A change from the tab applies to every selected HTML box when this
     one is among them, as the code box's does, as one undo step */
  function hbSet(i,fn,said){
    var s=pres.slides[cur]; if(!s) return;
    if(typeof flushTextEdits==='function') flushTextEdits();
    var idx=(typeof selIdxs==='function')?selIdxs():[];
    if(idx.indexOf(i)<0) idx=[i];
    var n=0;
    idx.forEach(function(j){
      var x=(s.annots||[])[j];
      if(x&&x.k==='html'&&!lockedAll(x)){fn(x);n++;}
    });
    var l=stage.querySelector('.annot-layer');
    if(!n){
      if(l){renderAnnots(l,s);selectAnnot(l,i);}
      toast('This HTML box is locked — unlock it on the Object tab');
      return;
    }
    markDirty();
    if(l){renderAnnots(l,s);selectAnnot(l,i);}
    if(said) toast(said+(n>1?' — '+n+' HTML boxes':''));
  }
  /* The tab is as wide as its controls whatever the box's size, so near
     the slide's right edge it would run off the slide. There it lines up
     with the box's right edge instead (a code box's tab too). paintSel
     calls this for a selected box. */
  function hbTabFit(el,layer){
    if(!el||!layer||!el.firstElementChild) return;
    var t=null;
    for(var c=el.firstElementChild;c;c=c.nextElementSibling)
      if(c.classList.contains('an-code-tab')){t=c;break;}
    if(!t) return;
    el.classList.remove('an-tab-end');
    var r=t.getBoundingClientRect(),L=layer.getBoundingClientRect();
    if(!r.width||r.right<=L.right+1) return;
    el.classList.add('an-tab-end');
    if(t.getBoundingClientRect().left<L.left-1)
      el.classList.remove('an-tab-end');
  }
  /* ---- Typing its HTML ----
     The code box's editor: a textarea over a <pre> coloured by the code
     box's HTML tokenizer (cbHtml), so the caret, selection and Ctrl+Z are
     the browser's, and Enter, Tab, Ctrl+/ and the brackets behave as in a
     code box (cbKey). The box keeps its size, so the source scrolls
     inside it: the textarea scrolls and the coloured copy follows. Both
     reserve the same gutter for a scroll bar, or the words would wrap at
     different widths. The source is written quietly while typing and
     loudly on leaving, as one undo step for the visit, and the box is
     drawn again from it then.
     A long source is coloured when typing pauses, not on every key; until
     then the textarea shows its own plain text so typing appears at once.
     A fully locked box is not typed into, as a locked text box is not. */
  var HB_SRC_SIZE=1.7,HB_PAINT_BIG=30000,HB_PAINT_WAIT=180;
  function hbEditOpen(layer,i){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    if(!a||a.k!=='html'||!layer||mode!=='edit') return false;
    if(lockedAll(a)){
      toast('This HTML box is locked — unlock it on the Object tab');
      return true;
    }
    var box=layer.querySelector('.an-item.an-html[data-idx="'+i+'"]');
    if(!box) return false;
    var ta=box.querySelector('.an-html-ta');
    if(ta){ta.focus();return true;}
    var T=cbTheme(''),opened=String(a.html||''),last=opened,typeT=null;
    var paintT=null;
    var ed=document.createElement('div');
    ed.className='an-html-src';
    ed.style.background=T.bg;ed.style.color=T.fg;
    ed.style.borderColor=T.edge;
    ed.style.fontSize=Math.max(10,(layerH(layer)||600)*HB_SRC_SIZE/100)
      .toFixed(2)+'px';
    ed.style.setProperty('--cb-sel',cbDark(T)?'#ffffff38':'#1f6feb2e');
    ed.style.setProperty('--cb-ink',T.fg);
    var pre=document.createElement('pre');
    pre.className='an-html-pre';
    var code=document.createElement('code');
    pre.appendChild(code);
    ta=document.createElement('textarea');
    ta.className='an-html-ta';
    ta.spellcheck=false;
    ['autocomplete','autocorrect','autocapitalize'].forEach(function(k){
      ta.setAttribute(k,'off');});
    ta.setAttribute('aria-label','HTML source of this HTML box');
    ta.placeholder='Type or paste HTML, for example <h2>Results</h2>';
    ta.value=opened;
    ta.style.caretColor=T.fg;
    /* Ctrl+Z takes back a run of typing, not a letter (53b's cbHistory) */
    cbHistory(ta);
    ed.appendChild(pre);ed.appendChild(ta);
    box.appendChild(ed);
    box.classList.add('an-editing');
    var btn=box.querySelector('.an-html-edit');
    if(btn) hbEditLabel(btn,true);
    function paint(){
      clearTimeout(paintT);paintT=null;
      code.innerHTML=ta.value
        ?cbHtml(ta.value,'html','')+(/\n$/.test(ta.value)?' ':''):' ';
      pre.scrollTop=ta.scrollTop;
      ed.classList.remove('an-src-raw');
    }
    function paintSoon(){
      if(ta.value.length<HB_PAINT_BIG){paint();return;}
      ed.classList.add('an-src-raw');
      clearTimeout(paintT);
      paintT=setTimeout(paint,HB_PAINT_WAIT);
    }
    function commit(quiet){
      var v=ta.value.replace(/\r/g,'');
      if(v===last) return;
      /* the deck moved on under the editor (an undo, another slide):
         these words are not this deck's any more */
      var s2=pres.slides[cur];
      if(!s2||(s2.annots||[]).indexOf(a)<0) return;
      /* what this browser allowed for the HTML before is allowed for
         what you typed into it here -- and only that: a held box stays
         held, whoever's HTML it now holds */
      var was=hbRunHere(a);
      last=v;a.html=v;
      if(was.js) hbAllow(a,['js']);
      if(was.net) hbAllow(a,['net']);
      markDirty(quiet);
    }
    paint();
    ta.__jvFlush=function(){clearTimeout(typeT);commit(true);};
    liveEdOn(ta);
    ta.addEventListener('input',function(){
      paintSoon();
      clearTimeout(typeT);
      typeT=setTimeout(function(){commit(true);},900);
    });
    ta.addEventListener('scroll',function(){pre.scrollTop=ta.scrollTop;});
    ta.addEventListener('keydown',function(e){cbKey(e,ta,{lang:'html'});});
    /* the caret's own clicks: never a move, a marquee or a second open */
    ['mousedown','pointerdown','click','dblclick'].forEach(function(t){
      ta.addEventListener(t,function(e){e.stopPropagation();});});
    ta.addEventListener('blur',function(){
      clearTimeout(typeT);clearTimeout(paintT);
      liveEdOff(ta);
      delete ta.__jvFlush;
      commit(true);
      ed.remove();
      box.classList.remove('an-editing');
      if(btn) hbEditLabel(btn,false);
      if(String(a.html||'')===opened) return;
      markDirty();
      hbRedraw(layer,box,a);
    });
    ta.focus();
    try{ta.setSelectionRange(ta.value.length,ta.value.length);}catch(e){}
    return true;
  }
  /* the box drawn again from its source, in place: the editor closes on
     a click that may be picking something else up, so the slide is not
     rebuilt under that click -- only this box's frame is */
  function hbRedraw(layer,box,a){
    var s=pres.slides[cur];
    var old=box.querySelector('.an-htmlframe'),has=!!String(a.html||'').trim();
    box.classList.toggle('an-html-empty',!has);
    box.classList.toggle('an-html-live',has&&!!hbRunHere(a).js);
    if(!has){if(old) old.remove();return;}
    var nf=hbFrame(layer,s,a,true);
    if(old) old.replaceWith(nf); else box.insertBefore(nf,box.firstChild);
  }
  /* ---- The keyboard stays the presentation's ----
     For every frame this file draws, in the window given:
     - its scripts' focus() is held still by its helper (hbHelper);
     - a frame that takes the keyboard anyway gives it back at once,
       before the next key, to whatever had it (the browser lets a frame
       focus itself, an inert one too);
     - only a box someone clicked may hold the keyboard. In the show, the
       scrolling page and a standalone export (`wake`), a press on a box
       whose scripts run wakes it: that press is the box's, not the
       show's, the frame takes the pointer and keyboard, and its scripts
       may focus. It sleeps again when the keyboard returns to the page. A
       key the awake box hands back is the show's; a key posted by any
       other frame is ignored. In the editor no box wakes: it is picked
       up by its face.
     Self-contained, reading nothing from the deck's scope, because the
     standalone export carries this function as text and the presenter
     window runs it on its own document. */
  function hbKeyGuard(W,opt){
    var D=W.document,awake=null,prev=null,wake=!!(opt&&opt.wake);
    var KEYS=/^(ArrowRight|ArrowLeft|PageDown|PageUp|Home|End| |Escape)$/;
    function isF(el){
      return !!el&&el.tagName==='IFRAME'&&!!el.classList
        &&el.classList.contains('an-htmlframe');
    }
    function tell(f,m){try{f.contentWindow.postMessage(m,'*');}catch(e){}}
    function sleep(){
      var f=awake;awake=null;
      if(!f) return;
      var b=f.closest&&f.closest('.an-html');
      if(b) b.classList.remove('an-awake');
      tell(f,{jvHtmlSleep:1});
    }
    function takeBack(){
      if(awake&&!awake.isConnected) sleep();
      var f=D.activeElement;
      if(!isF(f)||f===awake) return;
      try{f.blur();}catch(e){}
      var p=prev;
      if(p&&p!==D.body&&p.isConnected&&p.focus)
        try{p.focus({preventScroll:true});}catch(e){}
    }
    D.addEventListener('focusin',function(e){
      if(!isF(e.target)) prev=e.target;},true);
    W.addEventListener('blur',function(){W.setTimeout(takeBack,0);});
    /* one frame can take the keyboard from another with no event here */
    W.setInterval(takeBack,400);
    W.addEventListener('focus',sleep);
    W.addEventListener('message',function(e){
      var d=e.data,f=awake;
      if(!d||typeof d.jvHtmlKey!=='string'||!f) return;
      if(e.source!==f.contentWindow||D.activeElement!==f) return;
      if(!KEYS.test(d.jvHtmlKey)) return;
      try{f.blur();}catch(x){}
      sleep();
      try{W.focus();}catch(x){}
      D.dispatchEvent(new W.KeyboardEvent('keydown',
        {key:d.jvHtmlKey,bubbles:true,cancelable:true}));
    });
    if(!wake) return;
    function liveBox(t){
      var b=t&&t.closest&&t.closest('.an-html.an-html-live');
      return (b&&!b.closest('.deck.editing'))?b:null;
    }
    D.addEventListener('pointerdown',function(e){
      var b=liveBox(e.target);
      if(!b||!e.isTrusted) return;
      e.preventDefault();e.stopPropagation();
      var f=b.querySelector('iframe.an-htmlframe');
      if(!f) return;
      if(awake&&awake!==f) sleep();
      awake=f;b.classList.add('an-awake');
      tell(f,{jvHtmlWake:1});
      try{f.focus();}catch(x){}
    },true);
    /* the click after that press does not step the show either */
    D.addEventListener('click',function(e){
      if(liveBox(e.target)) e.stopPropagation();},true);
  }
  /* ---- A picture of it ----
     For the strip's thumbnails and the .pptx: the same document, drawn by
     the browser as an SVG image (an <svg> holding the HTML in a
     foreignObject). An image never runs a script and never loads from
     the network, so a picture is safe to make of anyone's HTML. Scripts
     are stripped anyway, and a box whose scripts drew something is
     pictured from what its frame posts back (hbSnap). Pictures are kept
     per source and size, so the strip does not parse a box again on every
     paint. */
  var HB_PICS={},HB_PIC_N=0;
  function hbPicKey(a,s){
    var R=hbRefSize(a),L=hbLook(s);
    return [Math.round(R.w),Math.round(R.h),L.ink,L.font,
      hbRunHere(a).js?1:0,String(a.html||'')].join('|');
  }
  function hbSvgOf(xhtml,R){
    var W=Math.round(R.w*100)/100,H=Math.round(R.h*100)/100;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="'+W+'" height="'
      +H+'" viewBox="0 0 '+W+' '+H+'"><foreignObject x="0" y="0" width="'
      +W+'" height="'+H+'">'+xhtml+'</foreignObject></svg>';
  }
  /* An SVG image is XML, and HTML is not. A comment holding "--" (such as
     a banner of dashes) or an attribute whose name is not a valid XML
     name (Vue's @click) makes the picture a parse error, leaving a broken
     thumbnail and a .pptx with only the source. Neither is drawn, so both
     are removed before the picture is written. */
  var HB_XML_NAME=/^[A-Za-z_][\w.-]*$/;
  function hbXmlSafe(root){
    var d=root.ownerDocument||root,
      w=d.createTreeWalker(root,NodeFilter.SHOW_COMMENT
        |NodeFilter.SHOW_PROCESSING_INSTRUCTION),n,dead=[];
    while((n=w.nextNode())) dead.push(n);
    dead.forEach(function(x){if(x.parentNode) x.parentNode.removeChild(x);});
    $$('*',root).forEach(function(el){
      [].slice.call(el.attributes).forEach(function(at){
        if(!at.namespaceURI&&!HB_XML_NAME.test(at.name))
          el.removeAttribute(at.name);
      });
    });
  }
  function hbXhtml(a,s,pg){
    var look=hbLook(s);
    if(pg&&pg.own) look.own=1;
    var d=new DOMParser().parseFromString(hbDoc(a.html,{},look),
      'text/html');
    $$('scr'+'ipt,iframe,object,embed,link,base,meta'
      +(hbRunHere(a).js?',noscript':''),d).forEach(function(n){n.remove();});
    /* the page a frame draws fills the frame; an image's root does not
       reach its edges unless it is told to, and takes the page's
       background, and the browser's ink, only when it is given them
       (hbPage) */
    var h=d.documentElement;
    hbXmlSafe(h);
    hbRoot(h,pg?pg.bg:'');
    return new XMLSerializer().serializeToString(h);
  }
  /* The page's background for a box whose scripts do not run, used for
     its picture: its document is laid out once in a frame of its own off
     the page, at the box's size, and read (hbPage). It is the one frame
     this file makes that this page can read, so its sandbox is
     allow-same-origin and nothing else: no script runs in it (the
     sandbox refuses them, and so does its policy, which is the
     scripts-off, internet-off one whatever the box asks) and its document
     holds no helper. A frame that runs scripts is never one this page can
     read (hbSandbox). So a background loaded from the internet (a style
     sheet from an https address) is not seen here: such a box keeps the
     deck's ink unless its HTML gives its words a colour. A box whose
     scripts run is asked again in its own frame once its style sheets
     have loaded.
     Measuring is one frame at a time, since each frame is laid out on
     this page's own thread, and answers are kept per picture (hbPicKey).
     The answer is {bg, own, key}, undefined from hbPageNow until known.
     What is measured is the box as it was when asked for, never as it is
     when its turn comes.
     A caller uses the answer it was given, not the cache. The cache holds
     60 answers (a key is a whole source); an answer still to come is
     never dropped, and hbPicUrl takes the answer itself, so a deck with
     more than 60 HTML boxes does not lose backgrounds. hbOwnNow keeps,
     per source, whether its page paints its own background, at whatever
     size it was measured: the ink a box's frame is drawn with (hbFrame),
     so a resize does not revert it to the deck's ink. */
  var HB_BGS={},HB_BG_N=0,hbBgLine=null,HB_OWN=[];
  function hbPageNow(a,s){var m=HB_BGS[hbPicKey(a,s)];return m?m.v:undefined;}
  function hbOwnNow(src){
    for(var i=0;i<HB_OWN.length;i++)
      if(HB_OWN[i][0]===src) return HB_OWN[i][1];
    return undefined;
  }
  function hbOwnSet(src,own){
    for(var i=0;i<HB_OWN.length;i++)
      if(HB_OWN[i][0]===src){HB_OWN.splice(i,1);break;}
    HB_OWN.unshift([src,!!own]);
    if(HB_OWN.length>60) HB_OWN.length=60;
  }
  function hbPageOf(a,s){
    var key=hbPicKey(a,s),m=HB_BGS[key];
    if(m) return m.p;
    if(++HB_BG_N>60){
      var keep={};
      for(var k in HB_BGS) if(HB_BGS[k].v===undefined) keep[k]=HB_BGS[k];
      HB_BGS=keep;HB_BG_N=1;
    }
    m=HB_BGS[key]={v:undefined};
    var src=String(a.html||''),R=hbRefSize(a),look=hbLook(s);
    function measure(){
      return new Promise(function(res){
        var f=null,run={};
        function fin(v){
          if(m.v!==undefined) return;
          m.v={bg:(v&&v.bg)||'',own:!!(v&&v.own),key:key};
          if(v) hbOwnSet(src,m.v.own);
          if(f&&f.parentNode) f.remove();
          res(m.v);
        }
        if(typeof document==='undefined'||!document.body||!src.trim()){
          fin({bg:'',own:false});return;}
        f=document.createElement('iframe');
        f.className='an-htmlmeasure';
        f.setAttribute('sandbox','allow-same-origin');
        f.setAttribute('csp',hbCsp(run));
        f.setAttribute('aria-hidden','true');f.tabIndex=-1;
        f.style.cssText='position:fixed;left:-99999px;top:0;border:0;'
          +'width:'+R.w+'px;height:'+R.h+'px;';
        f.addEventListener('load',function(){
          var v=null;
          try{v=hbPage(f.contentWindow);}catch(e){v=null;}
          fin(v);
        });
        setTimeout(function(){fin(null);},3000);
        f.srcdoc=hbSrcdoc({html:src},run,look);
        document.body.appendChild(f);
      });
    }
    hbBgLine=(hbBgLine||Promise.resolve()).then(measure,measure);
    m.p=hbBgLine;
    return m.p;
  }
  /* would the browser read this picture? '' when not: the strip draws
     the empty box then, and the .pptx takes the source */
  function hbPicOk(svg){
    try{
      var x=new DOMParser().parseFromString(svg,'image/svg+xml');
      return !x.getElementsByTagName('parsererror').length;
    }catch(e){return false;}
  }
  /* the picture as it can be drawn now: with the page's background and
     ink once known (`pg`, the answer hbPageOf gave the caller, when it
     belongs to this box as it is now; otherwise what is cached), and
     without them until then */
  function hbPicUrl(a,s,pg){
    var base=hbPicKey(a,s);
    if(!pg||pg.key!==base) pg=hbPageNow(a,s);
    var key=base+(pg===undefined?'|?':'');
    if(HB_PICS[key]!==undefined) return HB_PICS[key];
    var url='';
    try{
      var svg=hbSvgOf(hbXhtml(a,s,pg),hbRefSize(a));
      if(hbPicOk(svg))
        url='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
    }catch(e){url='';}
    if(++HB_PIC_N>60){HB_PICS={};HB_PIC_N=1;}
    HB_PICS[key]=url;
    return url;
  }
  /* the picture as a PNG, for a writer that wants pixels: twice the
     box's size on the reference page, no more than 2400 px a side */
  function hbPng(url,R){
    return new Promise(function(res){
      if(!url){res(null);return;}
      var done=false,im=new Image();
      function fin(v){if(!done){done=true;res(v);}}
      var k=Math.min(2,2400/Math.max(R.w,R.h));
      im.onload=function(){
        try{
          var c=document.createElement('canvas');
          c.width=Math.max(1,Math.round(R.w*k));
          c.height=Math.max(1,Math.round(R.h*k));
          c.getContext('2d').drawImage(im,0,0,c.width,c.height);
          fin(c.toDataURL('image/png'));
        }catch(e){fin(null);}
      };
      im.onerror=function(){fin(null);};
      setTimeout(function(){fin(null);},6000);
      im.src=url;
    });
  }
  /* A box whose scripts run is pictured as it is once they have run:
     drawn in a frame of its own off the page, given a moment, and asked
     for its page as it stands (the helper answers {html, text}, with
     canvases as pictures and the words the page shows). With no answer
     in time, a frame sent elsewhere, or a box whose scripts do not run
     here, it is pictured from its source. */
  var HB_SNAP_WAIT=700,hbSnapSeq=0,hbSnaps={};
  function hbSnap(a,s){
    return new Promise(function(res){
      var run=hbRunHere(a);
      if(!run.js||typeof document==='undefined'){res(null);return;}
      var R=hbRefSize(a),id=++hbSnapSeq,done=false,nonce=hbNonce();
      var f=document.createElement('iframe');
      f.className='an-htmlframe an-htmlsnap';
      f.setAttribute('sandbox',hbSandbox(run));
      f.setAttribute('csp',hbCsp(run));
      f.setAttribute('aria-hidden','true');f.tabIndex=-1;
      f.style.cssText='position:fixed;left:-99999px;top:0;border:0;width:'
        +R.w+'px;height:'+R.h+'px;';
      function fin(v){
        if(done) return;
        done=true;delete hbSnaps[id];
        if(f.parentNode) f.remove();
        res(v);
      }
      hbSnaps[id]={f:f,fin:fin};
      hbWatch(f,a,nonce,function(){fin(null);});
      f.addEventListener('load',function(){
        setTimeout(function(){
          try{f.contentWindow.postMessage({jvHtmlSnap:id},'*');}
          catch(e){fin(null);}
        },HB_SNAP_WAIT);
      });
      setTimeout(function(){fin(null);},4000);
      f.srcdoc=hbSrcdoc(a,run,hbLook(s),nonce);
      document.body.appendChild(f);
    });
  }
  /* what a box's frame posts: its hello, or the page it was asked for.
     Only from a frame of ours -- one drawn by this file. A key for the
     show is hbKeyGuard's. */
  function hbFrameOf(win){
    if(!win) return null;
    var fs=document.querySelectorAll('iframe.an-htmlframe');
    for(var i=0;i<fs.length;i++) if(fs[i].contentWindow===win) return fs[i];
    return null;
  }
  function hbMessage(e){
    var d=e&&e.data;
    if(!d||typeof d!=='object') return;
    if(d.jvHtmlSnapOf!=null){
      var w=hbSnaps[d.jvHtmlSnapOf];
      if(w&&w.f.contentWindow===e.source)
        w.fin(typeof d.html==='string'?{html:d.html,
          text:typeof d.text==='string'?d.text:null}:null);
      return;
    }
    if(typeof d.jvHtmlHello==='string'){
      var f=hbFrameOf(e.source);
      if(f&&f.__jvNonce&&f.__jvNonce===d.jvHtmlHello) f.__jvHellos++;
    }
  }
  /* the .pptx's pictures, made before the build (pptxOriginals): keyed
     by hbPicKey, so the dry run that counts what is lost and the build
     both read the same answer */
  function hbPptxPictures(out,jobs){
    (pres.slides||[]).forEach(function(sl){
      (sl.annots||[]).forEach(function(a){
        if(!a||a.k!=='html'||!String(a.html||'').trim()) return;
        var key='jvhtml:'+hbPicKey(a,sl);
        if(out[key]!==undefined) return;
        out[key]=null;
        var R=hbRefSize(a);
        jobs.push(hbSnap(a,sl).then(function(x){
          var svg=x?hbSvgOf(x.html,R):'';
          if(svg&&!hbPicOk(svg)) svg='';
          if(svg){
            out[key+':ran']=1;
            /* its alt text: the words on the page its scripts left */
            if(typeof x.text==='string')
              out[key+':words']=x.text.replace(/\s+/g,' ').trim();
            return hbPng('data:image/svg+xml;charset=utf-8,'
              +encodeURIComponent(svg),R);
          }
          /* from its source: once the page's background is known, from
             the answer itself (hbPicUrl) */
          return hbPageOf(a,sl).then(function(pg){
            return hbPng(hbPicUrl(a,sl,pg),R);});
        }).then(function(p){if(p) out[key]=p;},function(){}));
      });
    });
  }
  function hbPptxFor(a,s,box,note){
    var key='jvhtml:'+hbPicKey(a,s),orig=note.orig||{},png=orig[key]||null;
    if(!String(a.html||'').trim()) return null;
    if(!png) note.htmlSrc=(note.htmlSrc||0)+1;
    else if(hbRunHere(a).js&&!orig[key+':ran'])
      note.htmlJs=(note.htmlJs||0)+1;
    return hbPptxItem(a,box,png,orig[key+':words']);
  }
  /* Printing waits for the frames. A print or a standalone export is
     taken from the print root as soon as it is built, and a frame that
     has not drawn yet would print blank. First it waits for every frame
     whose ink is still being measured (hbFrame; its document is set again
     once that is known), up to three seconds plus a tenth of a second for
     each such frame, since a flat limit is too short for a deck with
     many HTML boxes. Then it waits for each frame's load, up to three
     seconds more (a frame that loaded before anyone asked counts at
     once), then a moment more where scripts run. */
  function hbFramesReady(root){
    var fs=root?$$('iframe.an-htmlframe',root):[];
    if(!fs.length) return Promise.resolve();
    var js=fs.some(function(f){
      return /allow-scripts/.test(f.getAttribute('sandbox')||'');});
    var inks=fs.map(function(f){return f.__jvInk;}).filter(Boolean);
    var inked=inks.length?Promise.race([Promise.all(inks),
      new Promise(function(r){setTimeout(r,3000+100*inks.length);})])
      :Promise.resolve();
    return inked.then(function(){return new Promise(function(res){
      var left=fs.length,done=false;
      function fin(){if(!done){done=true;setTimeout(res,js?400:30);}}
      fs.forEach(function(f){
        var one=false;
        function got(){if(!one){one=true;if(--left<=0) fin();}}
        if(f.__jvLoaded){got();return;}
        f.addEventListener('load',got);
        try{
          var d=f.contentDocument;
          if(d&&d.readyState==='complete'&&d.URL!=='about:blank') got();
        }catch(e){}
      });
      setTimeout(fin,3000);
    });});
  }
  /* The strip's thumbnail (miniDiagram, 50-review-and-overview.js): the
     picture in the box's place, or the empty box, never a broken image,
     when the browser will not draw it. Drawn at once, and drawn again
     with the page's background and ink when they were not yet known and
     the page turns out to paint its own (hbPageOf), using that answer
     rather than the cache. */
  function miniHtml(d,a,s){
    var bx=miniBox(d,a,'is-img is-html');
    if(!String(a.html||'').trim()) return;
    var url=hbPicUrl(a,s),known=hbPageNow(a,s)!==undefined;
    if(!url) return;
    var im=document.createElement('img');
    im.alt='';im.draggable=false;
    im.setAttribute('aria-hidden','true');
    im.onerror=function(){
      var k=hbPicKey(a,s);
      HB_PICS[k]=HB_PICS[k+'|?']='';
      if(im.parentNode) im.parentNode.removeChild(im);
    };
    im.src=url;
    bx.appendChild(im);
    if(!known) hbPageOf(a,s).then(function(pg){
      var u=(pg&&pg.own)?hbPicUrl(a,s,pg):'';
      if(u) im.src=u;
    });
  }
  /* ---- Making one ----
     Text > Write > HTML (and the command search, which reads the ribbon)
     arms a tool, as Text > Code does: startDraw in 25-selecting.js places
     the box where you click, at HB_W by HB_H+5, or as big as you drag,
     and opens its source.
     Pasting never makes one: HTML pasted onto a slide becomes words or a
     code box. A box that runs what it is given is made only by asking
     for one. */
  function htmlBoot(){
    window.addEventListener('message',hbMessage);
    /* another tab of this browser allowed a box: read the list again */
    window.addEventListener('storage',function(e){
      if(!e||e.key===HB_OK_KEY||e.key===null) hbOkList=null;});
    hbKeyGuard(window,{wake:1});
  }
