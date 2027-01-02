/* 66b-phone-remote.js: a phone on the same network moves the show and
   shows the speaker notes.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- QR code ----
     As much of the QR standard as an address needs: byte mode, error
     correction level M, versions 1 to 10 (up to 213 bytes). Drawn here,
     so nothing is fetched to show it. */
  /* per version: error-correction codewords per block, then the number of
     blocks and the data codewords in each, for the two groups */
  var QR_BLOCKS=[null,[10,1,16,0,0],[16,1,28,0,0],[26,1,44,0,0],
    [18,2,32,0,0],[24,2,43,0,0],[16,4,27,0,0],[18,4,31,0,0],
    [22,2,38,2,39],[22,3,36,2,37],[26,4,43,1,44]];
  /* the centres of the alignment patterns, across and down */
  var QR_ALIGN=[null,[],[6,18],[6,22],[6,26],[6,30],[6,34],[6,22,38],
    [6,24,42],[6,26,46],[6,28,50]];
  var QR_EXP=null,QR_LOG=null;
  /* GF(256) with the QR polynomial, built the first time a code is made */
  function qrTables(){
    if(QR_EXP) return;
    QR_EXP=[];QR_LOG=[];
    var x=1,i;
    for(i=0;i<255;i++){
      QR_EXP[i]=x;QR_LOG[x]=i;
      x<<=1;if(x&256) x^=0x11d;
    }
    for(i=255;i<512;i++) QR_EXP[i]=QR_EXP[i-255];
  }
  function qrMul(a,b){return (a&&b)?QR_EXP[QR_LOG[a]+QR_LOG[b]]:0;}
  /* the n error-correction codewords of one block of data */
  function qrRs(data,n){
    qrTables();
    var g=[1],i,k;
    for(i=0;i<n;i++){
      var ng=[g[0]];
      for(k=1;k<g.length;k++) ng.push(g[k]^qrMul(g[k-1],QR_EXP[i]));
      ng.push(qrMul(g[g.length-1],QR_EXP[i]));
      g=ng;
    }
    var out=[];
    for(i=0;i<n;i++) out.push(0);
    data.forEach(function(b){
      var f=b^out.shift();
      out.push(0);
      for(var j=0;j<n;j++) out[j]^=qrMul(g[j+1],f);
    });
    return out;
  }
  function qrUtf8(s){
    if(typeof TextEncoder!=='undefined')
      return Array.prototype.slice.call(new TextEncoder().encode(String(s)));
    var e=unescape(encodeURIComponent(String(s))),o=[];
    for(var i=0;i<e.length;i++) o.push(e.charCodeAt(i));
    return o;
  }
  function qrDataCount(ver){
    var b=QR_BLOCKS[ver];return b[1]*b[2]+b[3]*b[4];
  }
  /* the smallest version that holds this many bytes, or 0 */
  function qrVersionFor(len){
    for(var v=1;v<=10;v++)
      if(qrDataCount(v)*8>=4+(v<10?8:16)+len*8) return v;
    return 0;
  }
  /* the bytes as the symbol carries them: mode, count, data, padding,
     then each block's data and error correction, interleaved */
  function qrCodewords(bytes,ver){
    var b=QR_BLOCKS[ver],nd=qrDataCount(ver),bits=[],i;
    function put(v,len){for(var k=len-1;k>=0;k--) bits.push((v>>>k)&1);}
    put(4,4);put(bytes.length,ver<10?8:16);
    bytes.forEach(function(x){put(x,8);});
    put(0,Math.min(4,nd*8-bits.length));
    while(bits.length%8) bits.push(0);
    var data=[];
    for(i=0;i<bits.length;i+=8){
      var v=0;
      for(var k=0;k<8;k++) v=(v<<1)|bits[i+k];
      data.push(v);
    }
    for(i=0;data.length<nd;i++) data.push(i%2?0x11:0xec);
    var blocks=[],at=0;
    [[b[1],b[2]],[b[3],b[4]]].forEach(function(gr){
      for(var j=0;j<gr[0];j++){
        var d=data.slice(at,at+gr[1]);at+=gr[1];
        blocks.push({d:d,e:qrRs(d,b[0])});
      }
    });
    var out=[],most=Math.max(b[2],b[4]),c;
    for(c=0;c<most;c++)
      blocks.forEach(function(bl){if(c<bl.d.length) out.push(bl.d[c]);});
    for(c=0;c<b[0];c++) blocks.forEach(function(bl){out.push(bl.e[c]);});
    return out;
  }
  function qrMaskOn(k,x,y){
    switch(k){
      case 0: return (x+y)%2===0;
      case 1: return y%2===0;
      case 2: return x%3===0;
      case 3: return (x+y)%3===0;
      case 4: return (Math.floor(x/3)+Math.floor(y/2))%2===0;
      case 5: return x*y%2+x*y%3===0;
      case 6: return (x*y%2+x*y%3)%2===0;
      default: return ((x+y)%2+x*y%3)%2===0;
    }
  }
  /* level M's format bits for a mask, written in both places */
  function qrFormat(set,n,mask){
    var data=mask,rem=data,i;
    for(i=0;i<10;i++) rem=(rem<<1)^((rem>>>9)*0x537);
    var f=((data<<10)|rem)^0x5412;
    function bit(i2){return ((f>>>i2)&1)===1;}
    for(i=0;i<=5;i++) set(8,i,bit(i));
    set(8,7,bit(6));set(8,8,bit(7));set(7,8,bit(8));
    for(i=9;i<15;i++) set(14-i,8,bit(i));
    for(i=0;i<8;i++) set(n-1-i,8,bit(i));
    for(i=8;i<15;i++) set(8,n-15+i,bit(i));
    set(8,n-8,true);
  }
  /* how hard a masked symbol is to read: the standard's four rules */
  function qrPenalty(m){
    var n=m.length,p=0,dark=0,x,y;
    function line(get){
      var run=0,last=-1,s='';
      for(var i=0;i<n;i++){
        var c=get(i);s+=c;
        if(c===last){run++;if(run===5) p+=3; else if(run>5) p++;}
        else {last=c;run=1;}
      }
      s='0000'+s+'0000';
      ['10111010000','00001011101'].forEach(function(pat){
        for(var at=s.indexOf(pat);at>=0;at=s.indexOf(pat,at+1)) p+=40;
      });
    }
    for(y=0;y<n;y++) line(function(i){return m[y][i];});
    for(x=0;x<n;x++) line(function(i){return m[i][x];});
    for(y=0;y<n;y++) for(x=0;x<n;x++){
      dark+=m[y][x];
      if(x<n-1&&y<n-1){
        var c=m[y][x];
        if(m[y][x+1]===c&&m[y+1][x]===c&&m[y+1][x+1]===c) p+=3;
      }
    }
    var tot=n*n;
    p+=(Math.ceil(Math.abs(dark*20-tot*10)/tot)-1)*10;
    return p;
  }
  /* The symbol for `text`: {ver, size, mask, m}, m a list of rows of 0 and
     1. `mask` forces one of the eight masks; without it the one the
     penalty rules like best is taken. Null when the text is too long. */
  function qrMake(text,mask){
    var bytes=qrUtf8(text),ver=qrVersionFor(bytes.length);
    if(!ver) return null;
    var n=17+4*ver,m=[],fn=[],x,y,i;
    for(y=0;y<n;y++){
      m.push([]);fn.push([]);
      for(x=0;x<n;x++){m[y].push(0);fn[y].push(0);}
    }
    function set(cx,cy,dark){m[cy][cx]=dark?1:0;fn[cy][cx]=1;}
    for(i=0;i<n;i++){set(6,i,i%2===0);set(i,6,i%2===0);}
    [[3,3],[n-4,3],[3,n-4]].forEach(function(c){
      for(var dy=-4;dy<=4;dy++) for(var dx=-4;dx<=4;dx++){
        var px=c[0]+dx,py=c[1]+dy;
        if(px<0||py<0||px>=n||py>=n) continue;
        var d=Math.max(Math.abs(dx),Math.abs(dy));
        set(px,py,d!==2&&d!==4);
      }
    });
    var al=QR_ALIGN[ver],na=al.length;
    for(var ai=0;ai<na;ai++) for(var bi=0;bi<na;bi++){
      if((ai===0&&bi===0)||(ai===0&&bi===na-1)||(ai===na-1&&bi===0))
        continue;
      for(var ey=-2;ey<=2;ey++) for(var ex=-2;ex<=2;ex++)
        set(al[ai]+ex,al[bi]+ey,Math.max(Math.abs(ex),Math.abs(ey))!==1);
    }
    /* the format's places are held now and written once the mask is
       chosen; a version of 7 or more also carries its number */
    qrFormat(set,n,0);
    if(ver>=7){
      var r=ver;
      for(i=0;i<12;i++) r=(r<<1)^((r>>>11)*0x1f25);
      var vb=(ver<<12)|r;
      for(i=0;i<18;i++){
        var on=((vb>>>i)&1)===1,va=n-11+i%3,vc=Math.floor(i/3);
        set(va,vc,on);set(vc,va,on);
      }
    }
    var cw=qrCodewords(bytes,ver),bit=0,total=cw.length*8;
    for(var right=n-1;right>=1;right-=2){
      if(right===6) right=5;
      for(var vert=0;vert<n;vert++) for(var j=0;j<2;j++){
        var cx=right-j,up=((right+1)&2)===0,cy=up?n-1-vert:vert;
        if(!fn[cy][cx]&&bit<total){
          m[cy][cx]=(cw[bit>>>3]>>>(7-(bit&7)))&1;bit++;
        }
      }
    }
    function masked(k){
      var o=m.map(function(row){return row.slice();});
      for(var yy=0;yy<n;yy++) for(var xx=0;xx<n;xx++)
        if(!fn[yy][xx]&&qrMaskOn(k,xx,yy)) o[yy][xx]^=1;
      qrFormat(function(fx,fy,dark){o[fy][fx]=dark?1:0;},n,k);
      return o;
    }
    var best=null,bestK=0,bestP=Infinity;
    if(mask>=0&&mask<8){best=masked(mask);bestK=mask;}
    else for(var k=0;k<8;k++){
      var t=masked(k),pk=qrPenalty(t);
      if(pk<bestP){bestP=pk;best=t;bestK=k;}
    }
    return {ver:ver,size:n,mask:bestK,m:best};
  }
  /* the symbol as an SVG: black on white, with the four-module quiet
     zone round it that readers need */
  function qrSvg(q){
    var n=q.size,b=4,d='';
    for(var y=0;y<n;y++){
      for(var x=0;x<n;x++){
        if(!q.m[y][x]) continue;
        var run=1;
        while(x+run<n&&q.m[y][x+run]) run++;
        d+='M'+(x+b)+' '+(y+b)+'h'+run+'v1h-'+run+'z';
        x+=run-1;
      }
    }
    var w=n+2*b;
    return '<svg class="prm-qr" viewBox="0 0 '+w+' '+w+'" '
      +'shape-rendering="crispEdges" aria-hidden="true">'
      +'<rect width="'+w+'" height="'+w+'" fill="#fff"/>'
      +'<path fill="#000" d="'+d+'"/></svg>';
  }

  /* ---- Phone remote ----
     While presenting, Phone remote (in the show's bar) shows a QR code and
     a short address. A phone on the same network opens it and has Next,
     Back, the slide number and the speaker notes. Its presses reach the
     show through the app (server/remote.py), which listens on the network
     only once the presenter presses "Let a phone on this network
     connect"; until then nothing does. The web build has no server, so
     there the pop-up says it needs the Junoview app. */
  var PRM={on:false,tried:false,lan:true,url:'',phone:-1,busy:false,
    t:0,polling:false,again:false,pop:null,said:null};
  function prmInApp(){
    return typeof APP!=='undefined'&&!!APP&&APP.mode==='app'
      &&typeof APP.api==='function';
  }
  /* where the show is, as the phone shows it */
  function prmShow(){
    var on=mode==='view',sl=(pres.slides&&pres.slides[cur])||{};
    var shown=typeof shownSlides==='function'?shownSlides():[];
    var at=shown.indexOf(cur),end=on&&showEndIs();
    return {on:on,n:at>=0?at+1:0,of:shown.length,end:end,
      click:on?revealCount:0,clicks:on&&!end?slideStops(sl):0,
      title:deckShownName(pres.name),
      notes:on&&!end?notesWords(sl.notes).slice(0,20000):''};
  }
  function prmPhoneSays(){
    return PRM.phone>=0&&PRM.phone<5?'A phone is connected'
      :'Waiting for a phone';
  }
  /* the editor's half of the conversation, while the remote is on: say
     where the show is, take the phone's presses */
  function prmTick(){
    clearTimeout(PRM.t);
    if(!PRM.on||!prmInApp()) return;
    if(PRM.polling){PRM.again=true;return;}
    PRM.polling=true;PRM.again=false;
    APP.api('/api/remotesync',{show:prmShow()}).then(function(r){
      PRM.polling=false;
      if(!r||!r.running){PRM.on=false;prmDraw();return;}
      PRM.phone=typeof r.phone==='number'?r.phone:-1;
      var go=r.go||[];
      go.forEach(function(g){
        if(mode!=='view') return;
        if(g==='next') advance();
        else if(g==='back') backStep();
      });
      if(PRM.said) PRM.said.textContent=prmPhoneSays();
      clearTimeout(PRM.t);
      PRM.t=setTimeout(prmTick,(PRM.again||go.length)?30:500);
    },function(){
      PRM.polling=false;
      PRM.t=setTimeout(prmTick,2000);
    });
  }
  /* a step of the show: the phone hears of it at once */
  function prmSoon(){
    if(!PRM.on) return;
    clearTimeout(PRM.t);
    PRM.t=setTimeout(prmTick,30);
  }
  function prmStart(){
    if(PRM.busy||!prmInApp()) return;
    PRM.busy=true;prmDraw();
    toast('Starting the phone remote. If Windows asks about its firewall, '
      +'allow private networks',9000);
    APP.api('/api/remotestart',{}).then(function(r){
      PRM.busy=false;PRM.tried=true;
      PRM.on=!!(r&&r.running);PRM.lan=!!(r&&r.lan);
      PRM.url=(r&&r.url)||'';PRM.phone=-1;
      prmDraw();prmTick();
    },function(e){
      PRM.busy=false;
      toast('The phone remote could not start: '+((e&&e.message)||e),8000);
      prmDraw();
    });
  }
  function prmStop(){
    if(!prmInApp()) return;
    clearTimeout(PRM.t);
    APP.api('/api/remotestop',{}).then(function(){
      PRM.on=false;PRM.url='';prmDraw();
      toast('The phone remote is off: nothing on the network can reach '
        +'this computer through it');
    },function(e){toast('Could not stop the phone remote: '
      +((e&&e.message)||e),8000);});
  }
  function prmButton(icon,words,fn,cls){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn '+(cls||'');
    b.innerHTML=bic(icon)+' ';
    b.appendChild(document.createTextNode(words));
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  /* the pop-up's face, for the state the remote is in */
  function prmDraw(){
    var m=PRM.pop;
    if(!m||!m.isConnected||m.hidden) return;
    m.innerHTML='';PRM.said=null;
    var h=document.createElement('div');
    h.className='prm-h';h.textContent='Phone remote';
    m.appendChild(h);
    function para(t,cls){
      var p=document.createElement('p');
      p.className='prm-say'+(cls?' '+cls:'');p.textContent=t;
      m.appendChild(p);return p;
    }
    if(!prmInApp()){
      para('The phone remote needs the Junoview app on this computer. A '
        +'web page cannot let a phone connect to it.');
      return;
    }
    if(!PRM.on){
      if(PRM.tried&&!PRM.lan)
        para('This computer is not on a network a phone can reach. Join the '
          +'same Wi-Fi as the phone, then try again.','prm-warn');
      para('A phone on the same network as this computer can move the '
        +'slides and show your speaker notes.');
      var go=prmButton('phone','Let a phone on this network connect',
        prmStart,'prm-go');
      go.disabled=PRM.busy;
      m.appendChild(go);
      para('Until you press it, nothing on the network can reach this '
        +'computer.','prm-quiet');
      return;
    }
    var q=qrMake(PRM.url);
    if(q){
      var qd=document.createElement('div');
      qd.className='prm-qrbox';qd.innerHTML=qrSvg(q);
      m.appendChild(qd);
    }
    var ad=document.createElement('div');
    ad.className='prm-url';ad.textContent=PRM.url;
    m.appendChild(ad);
    PRM.said=para(prmPhoneSays(),'prm-state');
    PRM.said.setAttribute('role','status');
    para('Point the phone\u2019s camera at the code, or type the address. '
      +'Anyone on this network who has it can move the slides.','prm-quiet');
    m.appendChild(prmButton('stop','Stop letting a phone connect',prmStop,
      'prm-go'));
  }
  function prmOpen(btn){
    if(PRM.pop&&PRM.pop.isConnected&&!PRM.pop.hidden){
      overlayDrop(PRM.pop);PRM.pop=null;return;
    }
    var m=document.createElement('div');
    m.className='dc-menu prm-pop';
    m.setAttribute('role','dialog');
    m.setAttribute('aria-label','Phone remote');
    /* a click inside is not a click on the show */
    m.addEventListener('click',function(e){e.stopPropagation();});
    PRM.pop=m;
    overlayMount(btn,m);
    prmDraw();
    floatMenu(btn,m);
    /* the remote may already be on, from before this page was opened */
    if(!PRM.on&&prmInApp())
      APP.api('/api/remotestatus',{}).then(function(r){
        if(r&&r.running&&!PRM.on){
          PRM.on=true;PRM.lan=true;PRM.url=r.url||'';
          prmDraw();floatMenu(btn,m);prmTick();
        }
      },function(){});
  }
  /* shown while presenting only; leaving the show closes the pop-up, and
     the remote stays on until it is stopped */
  function prmSync(){
    var b=$('#deck-phone');
    if(b) b.hidden=(mode!=='view');
    if(mode!=='view'&&PRM.pop){overlayDrop(PRM.pop);PRM.pop=null;}
    prmSoon();
  }
  function prmBoot(){
    var b=$('#deck-phone');
    if(b) b.addEventListener('click',function(e){
      e.stopPropagation();prmOpen(b);});
  }
