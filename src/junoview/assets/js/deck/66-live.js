/* 66-live.js: live share, a prototype in testing. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- Live share ----
     The editor's half of `junoview --live-server` (server/live.py). A
     presentation shared live lives on a server run by someone in the
     group. Each committed edit goes up a moment later (markDirty ->
     liveEdited), and everyone else's arrive over one EventSource. Who is
     here, and on which slide, rides the same stream.

     The deck goes up whole, as its file (deckFileText), figures and all,
     so a colleague with no notebook sees the same. Two saves that crossed
     are merged (liveMerge) by slide, then by object, then within a box's
     words. Two edits to the same words resolve to the last save's. That
     limit is the prototype's, and the panel says so.

     The link is `#junoview-live=<room>` on the server's own page (it
     serves the app), or `#junoview-live=<room>@<server>` on junoview.com,
     which the server lets in (CORS). Whoever opens it is asked only what
     the room's access needs: nothing, a passcode, or an email and its
     code. */
  var LIVE=null;               /* the one live presentation, or null */
  var LIVE_KEY='jv-live:';     /* + server: its host key; + deck: its room */
  var livePushTimer=0,liveWhoTimer=0,liveSlideAt=-1;
  function liveStore(k,v){
    if(v===undefined){
      try{return JSON.parse(lsGet(LIVE_KEY+k)||'null');}catch(e){return null;}
    }
    lsSet(LIVE_KEY+k,v===null?'':JSON.stringify(v),true);
  }
  function liveNick(){return String(lsGet(LIVE_KEY+'nick')||'');}
  function liveApi(srv,method,path,body,tok,hostKey){
    var h={'Content-Type':'application/json'};
    if(tok) h.Authorization='Bearer '+tok;
    if(hostKey) h['X-Host-Key']=hostKey;
    return fetch(srv+'/live/api'+path,{method:method,headers:h,
      body:body?JSON.stringify(body):undefined,cache:'no-store'})
      .then(function(r){
        return r.json().catch(function(){return {};}).then(function(j){
          if(r.ok) return j;
          var e=new Error(j.error||('the server did not answer properly ('+r.status+')'));
          e.status=r.status;e.body=j;throw e;
        });
      });
  }
  /* ---- A picture goes up once ----
     Every picture in a deck (a figure's snapshot, a pasted image, a clip)
     is a data: URL inside its text, so every save would send all of them
     again and every other browser would fetch all of them again. The
     server keeps each one once, named by the SHA-256 of its text (live.py
     _lean), and the deck it holds says `jvasset:<hash>` there. What goes
     up names the pictures (liveLean); a save naming one the server lacks
     is answered 428 with the list, and those go up once (liveAssetsUp).
     What comes down is filled back in (liveFat), each picture fetched
     once and kept for the page's life, and then by the browser's own
     cache (the server marks them immutable). The hash is computed here in
     plain script, because crypto.subtle does not exist on a plain-HTTP
     network address (192.168...), which is where a live server on this
     computer is reached. */
  var LIVE_DATA_RE=new RegExp('data:[A-Za-z]+/[A-Za-z0-9.+-]+;base64,'
    +'[A-Za-z0-9+/=]{4096,}','g');
  var LIVE_REF_RE=new RegExp('jvasset:([0-9a-f]{64})','g');
  var liveBlobs={};          /* hash -> data: URL, every picture seen here */
  var liveHashes=new Map();  /* data: URL -> hash, so each is hashed once */
  var LIVE_SHA_K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,
    0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,
    0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,
    0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,
    0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,
    0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,
    0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,
    0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,
    0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,
    0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,
    0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
  function liveSha256(s){
    var b=new TextEncoder().encode(String(s)),n=b.length,i,j;
    var nw=(((n+8)>>6)+1)<<4,m=new Int32Array(nw),W=new Int32Array(64);
    for(i=0;i<n;i++) m[i>>2]|=b[i]<<(24-(i&3)*8);
    m[n>>2]|=0x80<<(24-(n&3)*8);
    m[nw-2]=Math.floor(n/536870912);m[nw-1]=n*8;
    var H=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,
      0x9b05688c,0x1f83d9ab,0x5be0cd19];
    for(i=0;i<nw;i+=16){
      for(j=0;j<16;j++) W[j]=m[i+j];
      for(j=16;j<64;j++){
        var x=W[j-15],y=W[j-2];
        W[j]=(W[j-16]+(((x>>>7)|(x<<25))^((x>>>18)|(x<<14))^(x>>>3))
          +W[j-7]+(((y>>>17)|(y<<15))^((y>>>19)|(y<<13))^(y>>>10)))|0;
      }
      var a=H[0],c1=H[1],c2=H[2],d=H[3],e=H[4],f=H[5],g=H[6],h=H[7];
      for(j=0;j<64;j++){
        var t1=(h+(((e>>>6)|(e<<26))^((e>>>11)|(e<<21))^((e>>>25)|(e<<7)))
          +((e&f)^(~e&g))+LIVE_SHA_K[j]+W[j])|0;
        var t2=((((a>>>2)|(a<<30))^((a>>>13)|(a<<19))^((a>>>22)|(a<<10)))
          +((a&c1)^(a&c2)^(c1&c2)))|0;
        h=g;g=f;f=e;e=(d+t1)|0;d=c2;c2=c1;c1=a;a=(t1+t2)|0;
      }
      H[0]=(H[0]+a)|0;H[1]=(H[1]+c1)|0;H[2]=(H[2]+c2)|0;H[3]=(H[3]+d)|0;
      H[4]=(H[4]+e)|0;H[5]=(H[5]+f)|0;H[6]=(H[6]+g)|0;H[7]=(H[7]+h)|0;
    }
    return H.map(function(v){
      return ('0000000'+(v>>>0).toString(16)).slice(-8);}).join('');
  }
  /* the text as it goes up: each long picture named, and kept here so it
     can be sent if the server asks for it */
  function liveLean(txt){
    return String(txt).replace(LIVE_DATA_RE,function(d){
      var h=liveHashes.get(d);
      if(!h){h=liveSha256(d);liveHashes.set(d,h);}
      liveBlobs[h]=d;
      return 'jvasset:'+h;
    });
  }
  /* the text as it comes down: every picture it names, filled back in --
     fetched from the server only the first time */
  function liveFat(srv,room,tok,txt){
    var need=[];
    String(txt).replace(LIVE_REF_RE,function(m,h){
      if(!liveBlobs[h]&&need.indexOf(h)<0) need.push(h);
      return m;
    });
    return Promise.all(need.map(function(h){
      return fetch(srv+'/live/api/rooms/'+encodeURIComponent(room)
        +'/assets/'+h,{headers:{Authorization:'Bearer '+tok}})
        .then(function(r){
          if(!r.ok){var e=new Error('a picture did not arrive');
            e.status=r.status;throw e;}
          return r.text();
        }).then(function(d){liveBlobs[h]=d;});
    })).then(function(){
      return String(txt).replace(LIVE_REF_RE,function(m,h){
        return liveBlobs[h]||m;});
    });
  }
  /* the pictures a save named that the server does not hold, sent */
  function liveAssetsUp(L,missing){
    return Promise.all((missing||[]).map(function(h){
      if(!liveBlobs[h]) return Promise.reject(new Error('a picture is '
        +'missing, so the last change was not sent'));
      return liveApi(L.srv,'PUT','/rooms/'+L.room+'/assets/'+h,
        {data:liveBlobs[h]},L.token);
    }));
  }
  /* a room's presentation, its pictures filled in */
  function liveDeckGet(srv,room,tok){
    return liveApi(srv,'GET','/rooms/'+room+'/deck',null,tok)
      .then(function(d){
        return liveFat(srv,room,tok,d.deck).then(function(t){
          d.deck=t;return d;});
      });
  }
  function liveSrvOf(s){
    s=String(s||'').trim().replace(/\/+$/,'');
    if(s&&!/^https?:\/\//i.test(s)) s='https://'+s;
    return s;
  }
  /* The one presentation of a live deck is the one the server checks. The
     server reads the last presentation of a file's list, so this must
     too, or a comment-only link could send [anything, the original] and
     the server would check the original while every editor took the
     other. The server refuses a save of more than one, and both read the
     last, as in a downloaded file (live.py _main_deck). Returns it raw,
     or null when the text holds no presentation. */
  function liveOneOf(txt){
    var obj=parseDeckText(txt);
    if(obj&&typeof obj==='object'&&Array.isArray(obj.presentations))
      obj=obj.presentations;
    var list=Array.isArray(obj)?obj.filter(function(p){
      return p&&typeof p==='object'&&!Array.isArray(p);})
      :(obj&&typeof obj==='object')?[obj]:[];
    var one=list[list.length-1];
    return one&&Array.isArray(one.slides)?one:null;
  }
  /* ...normalised (its pictures absorbed). A live deck's refs are its
     names on every computer, so they stay as they come (embAbsorb) */
  function liveDeckOf(txt){
    var one=liveOneOf(txt);
    return one?normPres(one,null,{first:1}):null;
  }
  /* ...and brought into this browser as a deck of its own: that one
     presentation, never the file's others */
  function liveImport(txt){
    var one=liveOneOf(txt);
    if(!one){toast('That live presentation could not be read',8000);return 0;}
    return importDeckText(JSON.stringify({junoview:1,presentations:[one]}),
      false,'keep',false,{first:1});
  }
  /* Merge by slide, and within a slide by object. `base` is the deck both
     sides started from, `mine` and `theirs` what each made of it. Theirs
     is the answer, with every slide I changed or added put back in, the
     ones I deleted taken out (unless they changed them), and any
     deck-level field I changed. Slides are matched by sid, the id every
     slide keeps for life.
     A slide both of us changed is merged the same way one level down
     (its objects by oid, its own fields one by one), so two people on
     different boxes of one slide both keep their work. Only the same
     object changed by both goes to the last save. A slide whose objects
     do not all carry an oid falls back to mine, whole. The helpers live
     in here so the function can be lifted and run on its own (the
     test). */
  function liveMerge(base,mine,theirs){
    function js(o){return JSON.stringify(o);}
    function bySid(s){return s&&s.sid;}
    function byOid(a){return a&&a.oid;}
    /* the three-way merge of one list, keyed; `both` merges an item the
       two sides each changed (null: mine wins) */
    function list(b,m,t,key,both){
      var was={},wasObj={},mineHas={};
      (b||[]).forEach(function(x){
        if(key(x)){was[key(x)]=js(x);wasObj[key(x)]=x;}});
      (m||[]).forEach(function(x){if(key(x)) mineHas[key(x)]=1;});
      var out=deep(t||[]).filter(function(x){
        var k=key(x);
        return !(k&&was[k]&&!mineHas[k]&&js(x)===was[k]);
      });
      (m||[]).forEach(function(x,i){
        var k=key(x);
        if(!k||was[k]===js(x)) return;             /* untouched by me */
        var at=-1;
        out.forEach(function(y,j){if(key(y)===k) at=j;});
        if(at>=0) out[at]=(both&&k in was&&js(out[at])!==was[k])
          ?both(wasObj[k],x,out[at]):deep(x);       /* changed by me */
        else if(!(k in was))                        /* added by me */
          out.splice(Math.min(i,out.length),0,deep(x));
        /* else they deleted what I edited: it stays deleted */
      });
      return out;
    }
    function allKeyed(xs){
      return (xs||[]).every(function(x){return !!byOid(x);});
    }
    /* Two edits inside one box's words. Each side's change is the span
       between what it kept of the start and of the end. Spans that do
       not touch both go in, so one person fixing the first sentence and
       another the last keeps both. Spans that overlap (or meet at one
       place) are the same edit twice: the last save's. Only the fields
       that hold words are merged this way, never a style name or a
       colour, where splicing two changes would make a third value nobody
       chose. */
    var WORDS={text:1,html:1,notes:1},words=liveSplice;
    /* an object, or a slide's own fields, both sides changed: field by
       field, mine where only I changed it, the words merged where we both
       did, and mine otherwise */
    /* a slide's comments, by id, so two people commenting at once both
       keep theirs. A comment both touched keeps every reply either side
       has (by when and what), and its other fields are merged field by
       field. */
    function byId(c){return c&&c.id;}
    function comment(b,m,t){
      var out=fields(b,m,t,'re'),seen={},re=[];
      (t.re||[]).concat(m.re||[]).forEach(function(r){
        var k=r&&(r.t+'|'+r.text);
        if(k&&!seen[k]){seen[k]=1;re.push(deep(r));}
      });
      re.sort(function(x,y){return (x.t||0)-(y.t||0);});
      if(re.length) out.re=re;
      return out;
    }
    function fields(b,m,t,skip){
      var out=deep(t);
      Object.keys(b).concat(Object.keys(m)).forEach(function(f){
        if(f===skip||js(m[f])===js(b[f])) return;
        if(f==='comments'&&Array.isArray(m[f])){
          out[f]=list(b[f]||[],m[f],t[f]||[],byId,comment);
          return;
        }
        if(m[f]===undefined) delete out[f];
        else if(WORDS[f]&&typeof m[f]==='string'&&typeof b[f]==='string'
          &&typeof t[f]==='string') out[f]=words(b[f],m[f],t[f]);
        else out[f]=deep(m[f]);
      });
      return out;
    }
    function obj(b,m,t){return fields(b,m,t,'');}
    function slide(b,m,t){
      var out=fields(b,m,t,'annots');
      if(js(m.annots)!==js(b.annots))
        out.annots=(allKeyed(b.annots)&&allKeyed(m.annots)
          &&allKeyed(t.annots))
          ?list(b.annots,m.annots,t.annots,byOid,obj):deep(m.annots);
      return out;
    }
    var out=deep(theirs);
    out.slides=list(base.slides,mine.slides,theirs.slides,bySid,slide);
    Object.keys(mine).forEach(function(f){
      if(f==='slides'||f==='name') return;
      if(!liveAlike('d',mine[f],base[f])) out[f]=deep(mine[f]);
    });
    return out;
  }
  /* the words changed between `b` and `x`: what stands from `a` to `z` in
     `b` is `mid` in `x` */
  function liveSpan(b,x){
    var p=0,n=Math.min(b.length,x.length);
    while(p<n&&b[p]===x[p]) p++;
    var s=0;
    while(s<n-p&&b[b.length-1-s]===x[x.length-1-s]) s++;
    return {a:p,z:b.length-s,mid:x.slice(p,x.length-s)};
  }
  /* Two edits inside one box's words, from the same words `b`: `m` mine
     and `t` theirs. Each side's change is the span between what it kept
     of the start and of the end. Spans that do not touch both go in, so
     one person fixing the first sentence and another the last keeps both.
     Spans that overlap (or meet at one place) are the same edit twice:
     mine. The server splices the same way (live.py _splice), and
     liveMerge and the small changes below share this one. */
  function liveSplice(b,m,t){
    if(m===b) return t;
    if(t===b||t===m) return m;
    var e1=liveSpan(b,m),e2=liveSpan(b,t);
    if(!(e1.z<e2.a||e2.z<e1.a)) return m;   /* the same place: mine */
    var lo=e1.a<e2.a?e1:e2,hi=e1.a<e2.a?e2:e1;
    return b.slice(0,lo.a)+lo.mid+b.slice(lo.z,hi.a)+hi.mid
      +b.slice(hi.z);
  }
  /* ---- A save is a few small changes ----
     What goes up is what changed since the copy the server last confirmed
     (LIVE.base), worked out by comparing it with the deck on screen, so
     no editing code has to say what it did (liveOps). The server applies
     the changes in order, without a version to match, and sends them on
     as applied (live.py apply_ops). Every browser applies them in version
     order (liveFeed) to its copy of the server's deck and to the deck on
     screen. Words go up while they are typed (the input listener at the
     end), not only when the box is left. A change from someone else to
     the slide whose box is being typed in waits for the box to be left,
     since a redraw would shut it (liveHeld); everything else shows at
     once. An older server, or a deck whose objects are not all named, is
     sent the whole deck. */
  var LIVE_OPS_WORDS={text:1,html:1,notes:1};
  /* Two values alike. For the deck's own settings, none and empty are too:
     looking at the styles makes an empty list of them, which is no change
     to send and no reason to keep out someone else's. */
  function liveAlike(kind,a,b){
    function none(v){
      return v==null||(typeof v==='object'&&!Object.keys(v).length);}
    return JSON.stringify(a)===JSON.stringify(b)
      ||(kind==='d'&&none(a)&&none(b));
  }
  /* the changes that turn `base` into `mine`, or null when they cannot
     be said by ids (a slide or object with none: send it whole) */
  function liveOps(base,mine){
    function js(o){return JSON.stringify(o);}
    function keyed(xs,k){return (xs||[]).every(function(x){
      return x&&typeof x[k]==='string'&&!!x[k];});}
    function fields(kind,b,m,skip,where,ops){
      var seen={};
      Object.keys(b).concat(Object.keys(m)).forEach(function(f){
        if(seen[f]||skip[f]) return;
        seen[f]=1;
        if(liveAlike(kind,b[f],m[f])) return;
        var op={o:kind};
        Object.keys(where).forEach(function(k){op[k]=where[k];});
        op.f=f;
        if(m[f]===undefined) op.x=1;
        else {
          op.v=deep(m[f]);
          if(LIVE_OPS_WORDS[f]&&typeof b[f]==='string'
            &&typeof m[f]==='string') op.w=b[f];
        }
        ops.push(op);
      });
    }
    /* a keyed list's adds, removes and order; `each` for items in both */
    function items(bl,ml,key,add,rm,order,each,ops){
      var bAt={},mAt={};
      bl.forEach(function(x){bAt[x[key]]=x;});
      ml.forEach(function(x){mAt[x[key]]=x;});
      bl.forEach(function(x){if(!mAt[x[key]]) ops.push(rm(x[key]));});
      ml.forEach(function(x,i){if(!bAt[x[key]]) ops.push(add(x,i));});
      ml.forEach(function(x){if(bAt[x[key]]) each(bAt[x[key]],x);});
      var bo=bl.filter(function(x){return mAt[x[key]];}).map(function(x){
        return x[key];});
      var mo=ml.filter(function(x){return bAt[x[key]];}).map(function(x){
        return x[key];});
      if(order&&js(bo)!==js(mo)) ops.push(order(ml.map(function(x){
        return x[key];})));
    }
    var ops=[],bad=false;
    fields('d',base,mine,{slides:1,name:1,emb:1,media:1},{},ops);
    var bs=base.slides||[],ms=mine.slides||[];
    if(!keyed(bs,'sid')||!keyed(ms,'sid')) return null;
    items(bs,ms,'sid',
      function(s,i){return {o:'S+',s:s.sid,at:i,v:deep(s)};},
      function(k){return {o:'S-',s:k};},
      function(l){return {o:'S=',l:l};},
      function(b,s){
        if(bad||js(b)===js(s)) return;
        fields('s',b,s,{sid:1,annots:1,comments:1},{s:s.sid},ops);
        var ba=b.annots||[],ma=s.annots||[];
        if(js(ba)!==js(ma)){
          if(!keyed(ba,'oid')||!keyed(ma,'oid')){bad=true;return;}
          items(ba,ma,'oid',
            function(a,i){return {o:'A+',s:s.sid,i:a.oid,at:i,v:deep(a)};},
            function(k){return {o:'A-',s:s.sid,i:k};},
            function(l){return {o:'A=',s:s.sid,l:l};},
            function(x,y){
              if(js(x)!==js(y))
                fields('a',x,y,{oid:1},{s:s.sid,i:y.oid},ops);
            },ops);
        }
        var bc=b.comments||[],mc=s.comments||[];
        if(js(bc)!==js(mc)){
          if(!keyed(bc,'id')||!keyed(mc,'id')){bad=true;return;}
          items(bc,mc,'id',
            function(c){return {o:'C',s:s.sid,c:c.id,v:deep(c)};},
            function(k){return {o:'C',s:s.sid,c:k,x:1};},
            null,
            function(x,y){
              if(js(x)!==js(y)) ops.push({o:'C',s:s.sid,c:y.id,v:deep(y)});
            },ops);
        }
      },ops);
    return bad?null:ops;
  }
  function liveIdx(xs,k,v){
    for(var i=0;i<(xs||[]).length;i++) if(xs[i]&&xs[i][k]===v) return i;
    return -1;
  }
  /* the items `order` names in its order, in the places those held; the
     rest (added meanwhile by someone else) where they are (_reorder) */
  function liveReorder(xs,key,order){
    var rank={},n=0;
    order.forEach(function(k){if(typeof k==='string') rank[k]=n++;});
    function named(x){
      return x&&Object.prototype.hasOwnProperty.call(rank,x[key]);}
    var got=xs.filter(named).sort(function(a,b){
      return rank[a[key]]-rank[b[key]];});
    var j=0;
    return xs.map(function(x){return named(x)?got[j++]:x;});
  }
  function liveSetF(h,op){
    if(!h||typeof op.f!=='string'||!op.f) return false;
    if(op.x){delete h[op.f];return true;}
    if(!('v' in op)) return false;
    h[op.f]=deep(op.v);
    return true;
  }
  function liveCmt(s,op){
    if(typeof op.c!=='string'||!op.c) return false;
    if(!Array.isArray(s.comments)) s.comments=[];
    var j=liveIdx(s.comments,'id',op.c);
    if(op.x){if(j<0) return false;s.comments.splice(j,1);return true;}
    var v=op.v;
    if(!v||typeof v!=='object'||v.id!==op.c) return false;
    if(j<0){s.comments.push(deep(v));return true;}
    var seen={},re=[];
    (s.comments[j].re||[]).concat(v.re||[]).forEach(function(r){
      if(!r||typeof r!=='object') return;
      var k=JSON.stringify([r.t===undefined?null:r.t,
        r.text===undefined?null:r.text]);
      if(!seen[k]){seen[k]=1;re.push(deep(r));}
    });
    re.sort(function(x,y){return (x.t||0)-(y.t||0);});
    var c=deep(v);
    if(re.length) c.re=re;
    s.comments[j]=c;
    return true;
  }
  /* One change, as applied, onto deck `d`: the same as the server's
     apply_ops, which has already done any splicing. Returns true when it
     found what it changes. A figure or a clip (E) is not on the deck
     object: it goes into the stores (liveAbsorb). */
  function liveApply(d,op){
    if(!op||typeof op!=='object') return false;
    if(!Array.isArray(d.slides)) d.slides=[];
    var o=op.o,at;
    if(o==='d') return op.f!=='slides'&&liveSetF(d,op);
    if(o==='S='){
      if(!Array.isArray(op.l)) return false;
      d.slides=liveReorder(d.slides,'sid',op.l);
      return true;
    }
    if(o==='E') return true;
    if(typeof op.s!=='string'||!op.s) return false;
    var j=liveIdx(d.slides,'sid',op.s),s=j>=0?d.slides[j]:null;
    if(o==='S+'){
      if(s||!op.v||op.v.sid!==op.s) return false;
      at=typeof op.at==='number'&&op.at>=0?op.at:d.slides.length;
      d.slides.splice(Math.min(at,d.slides.length),0,deep(op.v));
      return true;
    }
    if(!s) return false;
    if(o==='S-'){d.slides.splice(j,1);return true;}
    if(o==='s') return !{sid:1,annots:1,comments:1}[op.f]&&liveSetF(s,op);
    if(o==='C') return liveCmt(s,op);
    if(!Array.isArray(s.annots)) s.annots=[];
    if(o==='A='){
      if(!Array.isArray(op.l)) return false;
      s.annots=liveReorder(s.annots,'oid',op.l);
      return true;
    }
    if(typeof op.i!=='string'||!op.i) return false;
    var k=liveIdx(s.annots,'oid',op.i);
    if(o==='A+'){
      if(k>=0||!op.v||op.v.oid!==op.i) return false;
      at=typeof op.at==='number'&&op.at>=0?op.at:s.annots.length;
      s.annots.splice(Math.min(at,s.annots.length),0,deep(op.v));
      return true;
    }
    if(k<0) return false;
    if(o==='A-'){s.annots.splice(k,1);return true;}
    if(o==='a') return op.f!=='oid'&&liveSetF(s.annots[k],op);
    return false;
  }
  /* what a field change targets, on deck `d` (null when it is gone) */
  function liveHost(d,op){
    if(op.o==='d') return d;
    var j=liveIdx(d.slides,'sid',op.s),s=j>=0?d.slides[j]:null;
    if(!s||op.o==='s') return s;
    if(op.o!=='a') return null;
    var k=liveIdx(s.annots,'oid',op.i);
    return k>=0?s.annots[k]:null;
  }
  function liveIsField(op){return op.o==='d'||op.o==='s'||op.o==='a';}
  /* what a field change finds on deck `d`: undefined where it was not set */
  function liveWas(d,op){
    var h=liveIsField(op)?liveHost(d,op):null,v=h?h[op.f]:undefined;
    return v===undefined?v:deep(v);
  }
  /* where a change lands, so a change held back can keep mine from
     undoing it: a field, an object, a slide, an order, a comment */
  function liveOpKey(op){
    var o=op.o;
    if(o==='d') return 'd|'+op.f;
    if(o==='S='||o==='E') return o;
    if(o==='S+'||o==='S-') return 'S|'+op.s;
    if(o==='s') return 's|'+op.s+'|'+op.f;
    if(o==='A+'||o==='A-') return 'A|'+op.s+'|'+op.i;
    if(o==='A=') return 'A=|'+op.s;
    if(o==='a') return 'a|'+op.s+'|'+op.i+'|'+op.f;
    if(o==='C') return 'C|'+op.s+'|'+op.c;
    return o;
  }
  /* A change waits while one before it to the same slide does, or to the
     list of slides: put on the page out of turn, the older one would land
     on top of it, and go back to everyone as an edit made here. */
  function liveBehind(L,op){
    function list(o){return /^S[+=-]$/.test(o.o);}
    return L.held.some(function(h){
      return h.op.s===op.s||(list(h.op)&&list(op));});
  }
  function liveHeldBlocks(L,op){
    var k=liveOpKey(op),obj=op.o==='a'?'A|'+op.s+'|'+op.i:'';
    var sl=op.s?'S|'+op.s:'';
    return L.held.some(function(h){
      var hk=liveOpKey(h.op);
      return hk===k||(obj&&hk===obj)||(sl&&hk===sl);
    });
  }
  /* a figure's snapshot or a clip someone placed, into this page's
     stores (as a deck's own `emb` and `media` are absorbed) */
  function liveAbsorb(L,op){
    if(!op.v||typeof op.r!=='string') return;
    var one={};one[op.r]=op.v;
    if(op.k==='emb'&&typeof embAbsorb==='function')
      embAbsorb({emb:one},function(){return '';},'',{first:1});
    else if(op.k==='media'&&typeof mediaAbsorb==='function')
      mediaAbsorb({media:one});
    L.carried[op.k+':'+op.r]=1;
  }
  /* the figures and clips a server's copy already carries */
  function liveCarriedOf(txt){
    var one=null,out={};
    try{one=liveOneOf(txt);}catch(e){}
    ['emb','media'].forEach(function(k){
      Object.keys((one&&one[k])||{}).forEach(function(r){out[k+':'+r]=1;});
    });
    return out;
  }
  /* ...and the ones the deck on screen places that it does not: sent as
     changes of their own (E) before the change that places them */
  function liveCarriedOps(L){
    var probe={slides:[],live:pres.live},asked=[];
    function need(k){
      if(L.carried[k]) return false;
      asked.push(k);return true;
    }
    (pres.slides||[]).forEach(function(s){
      var hit=[];
      (s.annots||[]).forEach(function(a){
        if(!a) return;
        var n=false;
        if(a.k==='cell'&&a.ref&&need('emb:'+a.ref)) n=true;
        if(a.k==='flip'&&typeof flipFrames==='function')
          flipFrames(a).forEach(function(f){
            if(f&&f.ref&&need('emb:'+f.ref)) n=true;});
        if(typeof mediaKeysOf==='function')
          mediaKeysOf(a).forEach(function(k){if(need('media:'+k)) n=true;});
        if(n) hit.push(a);
      });
      var nk=s.narr&&s.narr.vkey;
      var narr=nk&&need('media:'+nk)?s.narr:null;
      if(hit.length||narr){
        var one={annots:hit};
        if(narr) one.narr=narr;
        probe.slides.push(one);
      }
    });
    if(!probe.slides.length) return [];
    /* embedAssets is the one door every self-contained copy passes; its
       count is the save messages', not this */
    var kept=lastEmbCount;
    try{embedAssets([probe]);}finally{lastEmbCount=kept;}
    var ops=[];
    ['emb','media'].forEach(function(k){
      Object.keys(probe[k]||{}).forEach(function(r){
        ops.push({o:'E',k:k,r:r,v:probe[k][r]});});
    });
    /* asked once: one with no copy to send (its notebook not open) is not
       looked for on every keystroke; a send that fails asks again */
    asked.forEach(function(k){L.carried[k]=1;});
    L.carryAsked=asked;
    return ops;
  }
  /* Versions in order. A change arrives twice (as my save's answer and on
     the stream), and others' may come before or after mine, so each
     version is taken once, in order. A version missing for a moment is
     waited for; one missing for good means the whole deck is fetched. */
  function liveFeed(L,ev){
    if(!ev||typeof ev.rev!=='number'||!Array.isArray(ev.ops)) return;
    L.chain=L.chain.then(function(){
      if(LIVE!==L||ev.rev<=L.rev||L.queue[ev.rev]) return;
      return liveFat(L.srv,L.room,L.token,JSON.stringify(ev.ops))
        .then(function(t){
          if(LIVE!==L||ev.rev<=L.rev) return;
          L.queue[ev.rev]={ops:JSON.parse(t),from:ev.from,seq:ev.seq,
            by:ev.by};
          liveDrain(L);
        });
    }).catch(function(){
      if(LIVE===L){L.queue={};livePull('',true);}
    });
  }
  function liveDrain(L){
    while(L.queue[L.rev+1]){
      var q=L.queue[L.rev+1];
      delete L.queue[L.rev+1];
      L.rev++;
      liveTake(L,q);
    }
    Object.keys(L.queue).forEach(function(r){
      if(+r<=L.rev) delete L.queue[r];});
    clearTimeout(L.gapT);
    if(Object.keys(L.queue).length) L.gapT=setTimeout(function(){
      if(LIVE===L&&Object.keys(L.queue).length){
        L.queue={};livePull('',true);}
    },2500);
  }
  /* one version's changes: onto the server's copy here, and onto the
     deck on screen -- mine already there unless the server spliced it */
  function liveTake(L,q){
    var own=q.from===L.me;
    var sent=own&&L.inflight&&L.inflight.seq===q.seq?L.inflight.ops:null;
    var shown=!!(pres&&pres.name===L.name);
    var at=shown&&pres.slides[cur]?pres.slides[cur].sid:'';
    var typing=shown&&liveTyping(),drawn=false,here=false,moved=false;
    /* the box left or the drag over: what waited for it goes first */
    if(shown&&!typing&&!livePress) liveHeldFlush(L,true);
    var was=shown?livePlace():null;
    q.ops.forEach(function(op){
      var pre=liveWas(L.base,op);
      liveApply(L.base,op);
      if(op.o==='E'){liveAbsorb(L,op);drawn=true;return;}
      if((!shown&&!L.away)||(own&&!op.m)) return;
      var mineV;
      if(sent) sent.forEach(function(x){
        if(liveOpKey(x)===liveOpKey(op)) mineV=x.v;});
      if(!shown){liveScreen(op,pre,mineV,L.away);return;}
      var onCur=op.o==='d'||op.o==='S='||(!!op.s&&op.s===at);
      if(livePress||(typing&&onCur)||liveBehind(L,op)){
        L.held.push({op:op,pre:pre,mine:mineV,own:own});
        return;
      }
      liveScreen(op,pre,mineV,null,own);
      drawn=true;
      if(onCur) here=true;
      if(op.s===at&&/^A[+=-]$/.test(op.o)) moved=true;
    });
    if(was&&drawn&&livePlaceBack(was)){
      here=true;
      toast((q.by||'Someone')+' deleted the slide you were on',5000);
    }
    if(L.held.length&&!L.heldT) L.heldT=setInterval(function(){
      if(LIVE!==L){return;}
      if(livePress||(pres&&pres.name===L.name&&liveTyping())) return;
      clearInterval(L.heldT);L.heldT=0;
      if(!pres||pres.name!==L.name) return;   /* liveLeaving has them */
      liveHeldFlush(L,true);
      /* a change of mine to the same words waited for these (livePush
         sends none that a held change blocks) */
      liveEdited();
    },400);
    if(!shown){L.draftOwed=true;liveDraftSoon(L);}
    if(drawn) liveRedraw(here,moved);
  }
  /* a change onto the deck on screen. A field I have changed and not
     yet sent keeps mine (words: both edits, spliced) -- it goes up next
     and lands on theirs. `mine`: what I sent, when this is my own change
     back spliced with someone else's. `d`: the live deck, when it is
     not the one on screen. Someone else's change to the one on screen is
     written down for undo (histOther). */
  function liveScreen(op,pre,mine,d,own){
    stpBareFor(function(){livePutOn(op,pre,mine,d||pres);});
    if(!d&&!own) histOther(op,pre);
  }
  function livePutOn(op,pre,mine,d){
    if(!liveIsField(op)){liveApply(d,op);return;}
    var h=liveHost(d,op);
    if(!h) return;
    var now=h[op.f],js=JSON.stringify;
    if(js(now)===js(op.x?undefined:op.v)) return;
    function strs(){
      for(var i=0;i<arguments.length;i++)
        if(typeof arguments[i]!=='string') return false;
      return true;
    }
    if(mine!==undefined){
      if(js(now)===js(mine)) liveSetF(h,op);
      else if(strs(mine,now,op.v)) h[op.f]=liveSplice(mine,now,op.v);
      return;
    }
    if(liveAlike(op.o,now,pre)) liveSetF(h,op);
    else if(LIVE_OPS_WORDS[op.f]&&strs(pre,now,op.v))
      h[op.f]=liveSplice(pre,now,op.v);
  }
  /* ---- Your place, kept ----
     The slide on screen and what is selected on it are numbers. A slide or
     an object someone else adds, deletes or moves changes the numbers, so
     both are followed by the things themselves as the change lands, before
     anything is drawn: a key pressed in between must not act on another
     slide. The slides picked in the strip are held as slides already
     (filmPick). */
  function livePlace(){
    var s=pres.slides[cur],an=(s&&s.annots)||[];
    function it(i){return typeof i==='number'?an[i]:i;}
    return {s:s,at:cur,set:selSet.map(it),on:it(selAnnot)};
  }
  /* ...true when the slide itself is gone: the one now in its place shows */
  function livePlaceBack(p){
    var i=pres.slides.indexOf(p.s),an=(p.s&&p.s.annots)||[];
    function to(x){return x&&typeof x==='object'?an.indexOf(x):x;}
    function there(x){return x!=null&&x!==-1;}
    cur=Math.max(0,Math.min(i<0?p.at:i,pres.slides.length-1));
    if(i<0){
      activePane=-1;selAnnot=null;selSet=[];
      if(mode==='view') revealCount=0;
      return !!p.s;
    }
    selSet=p.set.map(to).filter(there);
    selAnnot=to(p.on);
    if(!there(selAnnot)) selAnnot=selSet.length?selSet[selSet.length-1]:null;
    return false;
  }
  function liveHeldFlush(L,draw){
    if(!L.held.length) return;
    var held=L.held,was=livePlace();
    L.held=[];
    held.forEach(function(x){liveScreen(x.op,x.pre,x.mine,null,x.own);});
    livePlaceBack(was);
    if(draw) liveRedraw(true,true);
  }
  /* the deck on screen drawn again after changes arrived -- once a
     frame, however many came */
  var liveDrawT=0,liveDrawHere=false,liveDrawMoved=false;
  function liveRedraw(here,moved){
    liveDrawHere=liveDrawHere||here;liveDrawMoved=liveDrawMoved||moved;
    if(liveDrawT) return;
    liveDrawT=setTimeout(function(){
      liveDrawT=0;
      var h=liveDrawHere,m=liveDrawMoved;
      liveDrawHere=liveDrawMoved=false;
      var L=LIVE;
      if(!L||!pres||pres.name!==L.name) return;
      L.applying=true;
      try{
        filmGen++;deckChanged();
        if(typeof scheduleDraftWrite==='function') scheduleDraftWrite();
        cur=Math.max(0,Math.min(cur,pres.slides.length-1));
        if(h||m) refresh(); else if(typeof renderCreate==='function'
          &&mode!=='view') renderCreate();
        status();
      }finally{L.applying=false;}
      liveMarks();
    },30);
  }
  /* Another file is about to be loaded (deckLeaving). The live deck left
     takes in what was held back from it and sends what it owes: from
     L.away, its copy as it was left, when a save is still out. Coming
     back to it, its draft is the newest first. */
  function liveLeaving(){
    var L=LIVE;
    if(!L||!pres) return;
    if(pres.name!==L.name){liveDraftNow(L);return;}
    if(L.held.length){liveHeldFlush(L,false);scheduleDraftWrite();}
    L.away=deep(pres);
    if(liveStore('unsent:'+L.name)) livePush();
  }
  function liveDraftNow(L){
    clearTimeout(L.draftT);L.draftT=0;
    if(LIVE!==L||!L.draftOwed||(pres&&pres.name===L.name)) return;
    L.draftOwed=false;
    var d=deep(L.away||L.base);d.name=L.name;
    draftSet(L.name,JSON.stringify(d),true);
  }
  /* the live deck while another is on screen: its draft follows */
  function liveDraftSoon(L){
    if(L.draftT) return;
    L.draftT=setTimeout(function(){
      liveDraftNow(L);
    },1500);
  }
  /* ---- the readout: the pill in the title row, and the thumbnails ---- */
  function livePill(people){
    var b=$('#live-pill');
    if(!b) return;
    /* only over the live deck: another one on screen (its "(not shared)"
       copy, say) is not shared and must not look it */
    var was=b.hidden?'':b.textContent;
    b.hidden=!LIVE||!pres||pres.name!==LIVE.name;
    if(people&&LIVE) LIVE.people=people;
    liveMarks();
    liveAirDraw();   /* the switch beside Present, with the pill */
    if(b.hidden){if(was) fitQat();return;}
    var ppl=LIVE.people||[],others=ppl.filter(function(p){
      return p.me!==LIVE.me;});
    b.classList.toggle('live-off',!!LIVE.off);
    /* what the user may do, when it is less than everything, and the chat
       lines not yet read */
    b.textContent=LIVE.off?'Live, reconnecting'
      :LIVE.role==='follow'?'Live, following along'
      :'Live, '+(others.length?(others.length+1)+' here':'just you')
        +(LIVE.followers?', '+LIVE.followers+' following':'')
        +(LIVE.canLead&&LIVE.control&&!LIVE.control.you
          ?', followers follow '+LIVE.control.name:'')
        +(LIVE.canLead&&LIVE.paused?', paused':'')
        +(LIVE.role==='comment'||LIVE.role==='text'
          ?', '+LIVE_ROLES[LIVE.role]:'')
        +(LIVE.unread?', '+LIVE.unread+' new':'');
    b.title=ppl.length?ppl.map(function(p){
        return (p.me===LIVE.me?'You':p.name)+' on slide '+slideNo(p.slide);})
        .join(', '):'Connecting';
    if(b.textContent!==was) fitQat();
  }
  /* Who is on which slide, shown on the slide. Each thumbnail someone
     else is on wears their initials (their names on hover). The strip
     redraws its rows at will, so the marks are put back after any change
     to it, by an observer whose own echo of the marking is thrown
     away. */
  function liveInitials(n){
    return String(n||'?').trim().split(/\s+/).slice(0,2).map(function(w){
      return w.charAt(0).toUpperCase();}).join('')||'?';
  }
  function liveMarks(){
    var host=$('#film-list');
    if(!host) return;
    $$('.live-here',host).forEach(function(e){
      if(e.parentNode) e.parentNode.classList.remove('live-on');
      e.remove();
    });
    if(LIVE&&!LIVE.off&&pres&&pres.name===LIVE.name){
      var at={};
      (LIVE.people||[]).forEach(function(p){
        if(p.me===LIVE.me) return;
        (at[p.slide]=at[p.slide]||[]).push(p.name||'Someone');
      });
      Object.keys(at).forEach(function(i){
        var row=host.querySelector('.film-row[data-idx="'+i+'"]');
        if(!row) return;
        var b=document.createElement('span');
        b.className='live-here';
        b.textContent=at[i].map(liveInitials).join(' ');
        b.title=at[i].join(', ')+(at[i].length>1?' are':' is')
          +' on this slide';
        row.classList.add('live-on');
        row.appendChild(b);
      });
    }
    if(LIVE&&LIVE.mo) LIVE.mo.takeRecords();
  }
  /* ---- going live ---------------------------------------------------- */
  /* Only one live presentation at a time, and the user is told. Sharing
     or opening a second one stops the first one's connection. The first
     is picked up again when it is next on screen (liveArriving). Returns
     the name of the one stopped, or ''. */
  function liveConnect(o){
    var gone=LIVE&&LIVE.name!==pres.name?LIVE.name:'';
    liveStop(true);
    LIVE={srv:o.srv,room:o.room,token:o.token,owner:!!o.owner,
      name:pres.name,rev:o.rev||0,base:deep(pres),sent:'',
      me:Math.random().toString(36).slice(2,12),people:[],
      link:o.link||'',off:false,mode:o.mode||'',emails:o.emails||'',
      where:o.where||'',invite:o.invite||'',at:o.at||null,
      /* what this link may do, read from the server (liveWhoAmI). Copies
         are off as last heard until it answers, so nothing is copied in
         the moment before it does (liveNoCopy). */
      role:o.owner?'admin':(o.role||'edit'),anim:true,
      copies:!!o.owner||o.copies!==false,
      chat:[],unread:0,
      /* versions waiting their turn, changes held back from the slide
         being typed on, my save in flight, the figures and clips the
         server's copy carries, and whether it takes changes at all
         (liveWhoAmI; until it says, a save goes whole) */
      queue:{},held:[],chain:Promise.resolve(),seq:0,waitRev:0,
      busy:false,inflight:null,carried:liveCarriedOf(o.txt||''),
      opsOk:false,
      /* following along (a follow link), and leading (the one a follow
         link follows), both read again from /me */
      talk:o.talk!==false,follow:false,following:false,lead:null,
      canLead:false,followers:0,
      /* which computer the followers follow now ({name, you, gone}; null
         for none yet), and when this page heard it */
      control:null,controlAt:0,takeNow:false,
      /* sharing to the followers paused (the server's) */
      paused:false,
      /* how many slides the followers have been shown */
      shown:0,
      /* what code printed or drew for the presenter in this show, by
         object */
      ran:new Map()};
    liveStore('deck:'+pres.name,{srv:o.srv,room:o.room,token:o.token,
      owner:!!o.owner,link:LIVE.link,mode:LIVE.mode,emails:LIVE.emails,
      where:LIVE.where,invite:LIVE.invite,role:LIVE.role,at:LIVE.at,
      copies:LIVE.copies});
    LIVE.restream=stream;
    livePressWatch(true);
    stream();
    /* the stream, opened again when the browser gave up on it */
    function stream(){
    /* `me` rides along, so the server counts this page as gone when its
       stream closes, said goodbye or not. The token is the newest the
       server gave (liveWhoAmI renews it). */
    var es=new EventSource(o.srv+'/live/api/rooms/'+encodeURIComponent(o.room)
      +'/events?t='+encodeURIComponent(LIVE.token)
      +'&me='+encodeURIComponent(LIVE.me));
    LIVE.es=es;
    es.addEventListener('open',function(){
      if(!LIVE||LIVE.es!==es) return;
      var was=LIVE.off;LIVE.off=false;liveHere();
      liveWhoAmI();
      if(was) livePull();   /* what landed while the line was down */
    });
    /* the room's chat, and its settings (copies on or off) */
    es.addEventListener('chat',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var m=null;try{m=JSON.parse(e.data);}catch(err){}
      if(!m) return;
      LIVE.chat.push(m);
      /* muted followers' lines arrive without counting as new */
      var quiet=m.role==='follow'&&liveMuted(LIVE);
      if(m.me!==LIVE.me&&!livePanelOn('chat')&&!quiet) LIVE.unread++;
      if(m.me!==LIVE.me&&!quiet) liveHeard('sound');
      livePill();livePanelDraw();
    });
    es.addEventListener('settings',function(e){
      if(!LIVE||LIVE.es!==es) return;
      try{LIVE.copies=JSON.parse(e.data).copies!==false;}catch(err){}
      liveRecKeep(LIVE);
      liveCopiesGate();livePanelDraw();
    });
    es.addEventListener('deck',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      if(livePanelOn('changes')) liveLogLoad();
      /* a save as changes is applied as it came, in its turn */
      if(Array.isArray(d.ops)){liveFeed(LIVE,d);return;}
      /* what this follower may hold changed (shown afresh, back from a
         pause, looking ahead turned on or off): fetched again */
      if(d.again){livePull('',false,true);return;}
      if(d.from===LIVE.me||d.rev<=LIVE.rev) return;
      if(livePushTimer) return;   /* my push goes first, and merges */
      livePull(d.by);
    });
    es.addEventListener('people',function(e){
      if(!LIVE||LIVE.es!==es) return;
      try{
        var pd=JSON.parse(e.data);
        LIVE.followers=pd.followers||0;
        livePill(pd.people);
      }catch(err){}
    });
    /* where the presenter is, for a follower; and whether a follower's
       comments and chat are on */
    es.addEventListener('lead',function(e){
      if(!LIVE||LIVE.es!==es) return;
      try{LIVE.lead=JSON.parse(e.data);}catch(err){return;}
      liveFollowApply();
    });
    /* what code printed with the presenter's sliders (48t) */
    es.addEventListener('ran',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      liveRanTake(LIVE,d.ran);
      liveFollowApply();
    });
    /* control of the followers moved, or its holder's pages closed or
       came back */
    es.addEventListener('control',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      liveControlSet(LIVE,d);
    });
    /* sharing to the followers paused or back on */
    es.addEventListener('pause',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      LIVE.paused=!!d.paused;
      livePill();livePanelDraw();liveAirDraw();liveFollowApply();
      /* back on, where this computer is counts as shown again */
      if(!LIVE.paused&&LIVE.canLead){liveLeadLast='';liveLeadSoon();}
    });
    /* a slide shown for the first time, or what a click brought on: into
       this follower's copy, then followed to */
    es.addEventListener('reveal',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      if(Array.isArray(d.ops)&&d.ops.length) liveReveal(LIVE,d.ops);
    });
    es.addEventListener('talk',function(e){
      if(!LIVE||LIVE.es!==es) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      if(LIVE.owner||d.invite!==LIVE.invite) return;
      LIVE.talk=d.talk!==false;
      liveFollowBar();
      if(!LIVE.talk&&livePanelOn('chat')) livePanelClose();
    });
    /* The access changed, and with it this browser's way in. A guest's
       token is dead, so it stops here, once, and says why (the stream's
       own refusal would say it a second time). Only when it was this
       link, and only when it signs its holders out: a change of role
       reconnects, and liveWhoAmI reads the new one. An admin who changed
       or removed their own link (LIVE.selfOut, liveInviteSet) is told
       that, not that someone else did it. */
    es.addEventListener('access',function(e){
      if(!LIVE||LIVE.es!==es||LIVE.owner) return;
      var d={};try{d=JSON.parse(e.data);}catch(err){}
      if(d.invite&&d.invite!==LIVE.invite) return;
      if(!d.out) return;
      var by=LIVE.selfOut;
      liveForget(LIVE.name);
      liveStop(true);
      toast(by==='remove'?'You removed your link, so live share stopped '
        +'in this browser'
        :by==='way'?'You changed who can open your link, so you were signed out. Open '
          +'the link again'
        :'An admin changed your link. Open it again',
        9000);
    });
    /* The browser gave up: signed out, or only the server away? A server
       restart closes every stream for good, which must not be taken for
       a refusal, or every guest would lose their link. So the server is
       asked. If it no longer lets the user in, the link is forgotten; if
       it does not answer, the stream is tried again until it does. */
    es.addEventListener('error',function(){
      if(!LIVE||LIVE.es!==es) return;
      LIVE.off=true;livePill();
      if(es.readyState!==2) return;
      var L=LIVE;
      liveApi(L.srv,'GET','/rooms/'+L.room+'/me',null,L.token)
        .then(function(m){
          if(LIVE!==L) return;
          if(m&&m.token){L.token=m.token;liveRecKeep(L);}
          L.restream();})
        .catch(function(e2){
          if(LIVE!==L) return;
          if(e2.status===401||e2.status===404){
            liveLost(L.name,e2.status,L.owner);
            liveForget(L.name);
            liveStop(true);
          } else setTimeout(function(){
            if(LIVE===L&&L.es===es) L.restream();},5000);
        });
    });
    }
    clearInterval(liveWhoTimer);
    liveWhoTimer=setInterval(function(){
      if(!LIVE) return;
      if(cur!==liveSlideAt) liveHere();
      liveLeadSoon();liveFollowCheck();
      if(pres&&pres.name!==LIVE.shownFor){   /* another deck on screen */
        LIVE.shownFor=pres.name;livePill();}
    },2000);
    LIVE.beat=setInterval(liveHere,25000);
    var film=$('#film-list'),mt=0;
    if(film&&window.MutationObserver){
      LIVE.mo=new MutationObserver(function(){
        clearTimeout(mt);mt=setTimeout(liveMarks,60);});
      LIVE.mo.observe(film,{childList:true,subtree:true});
    }
    livePill();
    if(LIVE.role==='follow') setTimeout(liveFollowSync,0);
    if(gone) toast(liveGoneWords(gone),8000);
    return gone;
  }
  function liveGoneWords(nm){
    return 'Stopped live sharing of “'+nm+'”. One live presentation at '
      +'a time';
  }
  /* the stored sign-in follows what the server said last (the token it
     renewed, the level, copies on or off), so a reload starts from them.
     Copies off holds before anyone has asked. */
  function liveRecKeep(L){
    var rec=liveStore('deck:'+L.name);
    if(!rec||rec.room!==L.room) return;
    rec.token=L.token;rec.role=L.role;rec.copies=L.copies;
    liveStore('deck:'+L.name,rec);
  }
  /* Why a sign-in stopped working, and the way back. A guest opens the
     link again. Whoever shared the presentation has no link to open, and
     opens it from the Servers page as its owner. */
  function liveLost(nm,status,owner){
    if(status===404){
      toast('“'+nm+'” is no longer on its live server',9000);return;}
    var say='Live share of “'+nm+'” stopped: the live server no longer '
      +'accepts this browser’s sign-in';
    if(owner&&APP.serversShow){
      toastActs(say+'. Open the presentation again from Live servers',
        [['Live servers',function(){APP.serversShow();}]],12000);
      return;
    }
    toast(say+'. Open the link again',10000);
  }
  /* What this link may do, asked of the server on connecting and on every
     reconnect, since an admin changing a link's role ends its streams and
     the role read here is the new one. Said once when it changes, and
     always in the pill. */
  var LIVE_ROLES={follow:'following along',comment:'comment only',
    text:'words only',
    edit:'can edit',present:'can edit and present',admin:'admin'};
  function liveWhoAmI(){
    var L=LIVE;
    if(!L) return;
    liveApi(L.srv,'GET','/rooms/'+L.room+'/me',null,L.token)
      .then(function(m){
        if(LIVE!==L) return;
        var was=L.role+'|'+L.anim;
        L.role=m.role;L.anim=m.anim!==false;L.copies=m.copies!==false;
        L.opsOk=!!m.ops;
        /* a follower's comments on or off; whether a follow link follows
           this sign-in */
        L.talk=m.talk!==false;L.canLead=!!m.lead;
        L.control=m.control&&m.control.name?m.control:null;
        L.paused=!!m.paused;
        L.shown=m.shown||0;
        L.controlAt=Date.now();
        /* the server renews the sign-in on each connect. It is kept, so
           it lapses only when the presentation goes unopened for the
           server's 30 days. */
        if(m.token) L.token=m.token;
        liveRecKeep(L);
        if(was!==L.role+'|'+L.anim&&L.known)
          toast('Your access here is now: '+liveRoleWords(L),7000);
        L.known=true;
        livePill();liveCopiesGate();livePanelDraw();
        liveFollowSync();liveLeadSoon();liveAirDraw();liveFollowApply();
      }).catch(function(){});
  }
  function liveRoleWords(L){
    return LIVE_ROLES[L.role]+(L.role==='edit'&&!L.anim
      ?', animations locked':'');
  }
  /* Copies off. Whoever is not an admin gets no Download and no Export
     while the live deck is on screen, and loses this browser's copy when
     they lose the link. It cannot stop a screenshot, and the panel says
     so. */
  function liveCopiesGate(){
    var d=$('#deck');
    if(!d) return;
    d.classList.toggle('live-nocopy',!!(LIVE&&!LIVE.copies
      &&LIVE.role!=='admin'&&pres&&pres.name===LIVE.name));
  }
  /* The one guard every way of making a copy asks: Print and Ctrl+P, the
     exports, review, Download, Duplicate, the embedded copy, a collection
     from the slides, a group's download. Hiding File's rows alone is not
     enough, since Ctrl+P prints, the command search presses hidden rows,
     and Duplicate in the side pane makes a copy that outlives the link.
     Returns true (and says so) when copies are off for presentation `nm`
     (the one on screen when none is named) and this browser is not an
     admin there, read from the live connection, or the stored sign-in
     when another deck is live. */
  /* (asked without saying anything) */
  function liveCopiesOff(nm){
    var L=(LIVE&&LIVE.name===nm)?LIVE:(nm?liveStore('deck:'+nm):null);
    return !!L&&L.copies===false&&!L.owner&&L.role!=='admin';
  }
  function liveNoCopy(nm){
    nm=nm||(pres&&pres.name);
    if(!liveCopiesOff(nm)) return false;
    toast(pres&&pres.name===nm?'Copies are off for this presentation'
      :'Copies are off for “'+nm+'”',6000);
    return true;
  }
  /* the link is no use any more: its sign-in goes, and -- copies off --
     so does this browser's copy of the deck */
  function liveForget(nm){
    var nocopy=LIVE&&LIVE.name===nm&&!LIVE.copies&&LIVE.role!=='admin';
    liveStore('deck:'+nm,null);liveStore('unsent:'+nm,null);
    if(!nocopy) return;
    if(pres&&pres.name===nm&&APP.deckClose) APP.deckClose();
    draftDel(nm);
    toast('Copies are off for “'+nm+'”, so this browser’s '
      +'copy was removed',8000);
  }
  function liveStop(quiet){
    if(!LIVE) return;
    try{LIVE.es.close();}catch(e){}
    clearInterval(LIVE.beat);clearInterval(liveWhoTimer);
    clearInterval(LIVE.heldT);clearTimeout(LIVE.gapT);
    clearTimeout(LIVE.draftT);
    if(LIVE.mo) LIVE.mo.disconnect();
    clearTimeout(livePushTimer);livePushTimer=0;
    liveApi(LIVE.srv,'POST','/rooms/'+LIVE.room+'/here',
      {me:LIVE.me,leaving:true},LIVE.token).catch(function(){});
    LIVE=null;livePressWatch(false);
    livePill();liveCopiesGate();livePanelClose();
    liveFollowStop();
    if(!quiet) toast('You left live share. The presentation stays on the server');
  }
  function liveHere(){
    /* a follower is never on the list of who is here */
    if(!LIVE||LIVE.role==='follow') return;
    liveSlideAt=cur;
    liveApi(LIVE.srv,'POST','/rooms/'+LIVE.room+'/here',
      {me:LIVE.me,name:liveNick()||'Someone',
       slide:pres.name===LIVE.name?cur:0},LIVE.token)
      .then(function(j){livePill(j.people);}).catch(function(){});
  }
  /* What this page may write of what a slide keeps up by itself: where the
     marks and focuses on words are, as those are typed (1), and taking off
     the ones whose words have gone as well (2). A save is refused for what
     its link may not change, and with it whatever was typed. */
  function liveUpkeep(){
    var L=LIVE;
    if(!L||!pres||pres.name!==L.name||/^(admin|present)$/.test(L.role)
      ||L.role==='edit'&&L.anim!==false) return 2;
    return L.role==='edit'||L.role==='text'?1:0;
  }
  /* ---- edits out ----------------------------------------------------- */
  /* markDirty's hook: a committed edit to the live deck goes up soon */
  function liveEdited(){
    if(!LIVE||LIVE.applying||!pres||pres.name!==LIVE.name) return;
    clearTimeout(livePushTimer);
    /* a change is a few bytes, so it goes a moment after the edit; the
       whole deck, to an older server, still waits for a pause */
    livePushTimer=setTimeout(livePush,LIVE.opsOk?150:1200);
    liveUnsent(LIVE);
  }
  /* An edit not yet on the server is written down, with the version it
     was made on, until a save carries it. A page closed inside the 1.2 s
     wait (or offline) would otherwise leave it in this browser's draft
     only, and the next open would take the server's copy over it.
     liveArriving reads this. */
  function liveUnsent(L){liveStore('unsent:'+L.name,{rev:L.rev});}
  /* Every object is named before the deck leaves. An object gets its oid
     lazily, when its slide is first edited, in each browser on its own,
     so the same box could wear a different id in each and the by-object
     merge would match nothing. Naming them here makes the sharer's ids
     everyone's. Invisible, so no undo step. */
  function liveNameObjects(d){
    /* ...and every slide its sid, the same way. A fresh deck's slides
       have none when it is shared and get them on its first save, and the
       server's log would then read every slide as deleted and added
       again. */
    if(d===pres&&typeof ensureSids==='function') ensureSids();
    (d&&d.slides||[]).forEach(function(s){ensureOids(s);});
  }
  /* a guide's practice slide is nobody else's: what is done while it is in
     the file waits for the guide's end (gdStop) */
  function livePractice(){
    return typeof gdPracticeOn==='function'&&gdPracticeOn();
  }
  /* The changes since the server's copy, sent. One save is in flight at a
     time, and the next is worked out only once the last has come back
     (waitRev), so nothing is sent twice or against a stale copy. */
  function livePush(tries){
    livePushTimer=0;
    var L=LIVE,here=!!L&&pres.name===L.name,P=here?pres:L&&L.away;
    if(!P||(here&&livePractice())) return;
    if(!L.opsOk) return livePushWhole(tries);
    if(L.busy){L.again=true;return;}
    if(L.rev<L.waitRev){livePushTimer=setTimeout(livePush,60);return;}
    liveNameObjects(P);
    var ops=stpBareFor(function(){return liveOps(L.base,P);});
    if(ops===null) return livePushWhole(tries);
    /* never undo a change held back from the slide being typed on */
    if(L.held.length) ops=ops.filter(function(op){
      return !liveHeldBlocks(L,op);});
    if(here) ops=liveCarriedOps(L).concat(ops);
    /* a follower's link sends comments and nothing else: whatever else
       differs here is the show's, not theirs to send */
    if(L.role==='follow') ops=ops.filter(function(op){return op.o==='C';});
    if(!ops.length){
      if(!L.held.length) liveStore('unsent:'+L.name,null);
      return;
    }
    var seq=++L.seq,asked=L.carryAsked||[];
    L.carryAsked=[];
    L.busy=true;L.again=false;L.inflight={seq:seq,ops:ops};
    liveApi(L.srv,'PATCH','/rooms/'+L.room+'/deck',
      {ops:JSON.parse(liveLean(JSON.stringify(ops))),seq:seq,
       name:liveNick(),me:L.me},L.token)
      .then(function(j){
        if(LIVE!==L) return;
        L.busy=false;
        if(j.ops&&j.ops.length){
          L.waitRev=j.rev;
          liveFeed(L,{rev:j.rev,ops:j.ops,from:L.me,seq:seq});
        }
        if(L.again||livePushTimer){
          clearTimeout(livePushTimer);livePushTimer=setTimeout(livePush,0);}
      }).catch(function(e){
        if(LIVE!==L) return;
        L.busy=false;
        asked.forEach(function(k){delete L.carried[k];});
        if(e.status===428&&(tries||0)<2){
          liveAssetsUp(L,e.body&&e.body.missing).then(function(){
            if(LIVE===L) livePush((tries||0)+1);
          }).catch(function(e2){
            toast('Live share: a picture could not be sent ('+e2.message
              +')',8000);
          });
          return;
        }
        if(e.status===403){
          toast('That change was undone: '+e.message,8000);
          livePull('',false,true);
          return;
        }
        /* a server that does not take changes after all: send whole from
           now on */
        if(e.status===404||e.status===405||e.status===501){
          L.opsOk=false;livePushWhole(tries);return;}
        L.off=true;livePill();
        toast('Live share: this change has not reached the server yet ('
          +e.message+'). The change is kept here',8000);
      });
  }
  /* The whole deck, as its file: for an older server, a deck whose
     objects are not all named, and the first save after a merge */
  function livePushWhole(tries){
    livePushTimer=0;
    if(!LIVE||pres.name!==LIVE.name||livePractice()) return;
    liveNameObjects(pres);
    var txt=deckFileText(null,pres);
    if(txt===LIVE.sent) return;
    var sentDeck=deep(pres),L=LIVE;
    liveApi(L.srv,'PUT','/rooms/'+L.room+'/deck',
      {deck:liveLean(txt),base:L.rev,name:liveNick(),me:L.me},L.token)
      .then(function(j){
        if(LIVE!==L) return;
        L.rev=j.rev;L.sent=txt;L.base=sentDeck;
        if(!livePushTimer) liveStore('unsent:'+L.name,null);
      }).catch(function(e){
        if(LIVE!==L) return;
        /* pictures the server does not hold yet go up once, and then the
           save is retried (twice at most: a third ask is a fault) */
        if(e.status===428&&(tries||0)<2){
          liveAssetsUp(L,e.body&&e.body.missing).then(function(){
            if(LIVE===L) livePush((tries||0)+1);
          }).catch(function(e2){
            toast('Live share: a picture could not be sent ('+e2.message
              +')',8000);
          });
          return;
        }
        if(e.status===409) livePull('',true);   /* crossed: merge, resend */
        /* not this link's to change: say so, and put back the server's
           copy, so what is on screen is what everyone has */
        else if(e.status===403){
          toast('That change was undone: '+e.message,8000);
          livePull('',false,true);
        }
        else {L.off=true;livePill();
          toast('Live share: this change has not reached the server yet ('
            +e.message+'). The change is kept here',8000);}
      });
  }
  /* ---- edits in ------------------------------------------------------ */
  function livePull(by,merge,discard){
    if(!LIVE) return;
    var L=LIVE;
    liveDeckGet(L.srv,L.room,L.token)
      .then(function(j){
        if(LIVE!==L) return;
        var theirs=liveDeckOf(j.deck);
        if(!theirs) return;
        /* `discard`: the server refused my change, so the copy on screen
           becomes the server's, whatever I had made of it */
        if(discard) liveStore('unsent:'+L.name,null);
        L.pending={theirs:theirs,rev:j.rev,txt:j.deck,by:by,
          discard:!!discard};
        liveApplyPending();
      }).catch(function(e){
        if(LIVE===L){L.off=true;livePill();}
        if(merge) toast('Live share: could not fetch the newer copy ('
          +e.message+')',8000);
      });
  }
  /* The newer copy goes on screen when nobody is typing, and is merged
     then, not when it arrived. A box being typed in waits for the next
     quiet second rather than lose the caret. The words typed there reach
     the deck only when the box is left, so a merge worked out on arrival
     would hold none of them and the copy put on screen a second later
     would wipe them out. Only the newest copy waits, and the merge reads
     the deck as it is at that moment. */
  function liveTyping(){
    var a=document.activeElement;
    return !!(a&&deckEl.contains(a)&&(a.isContentEditable
      ||/^(TEXTAREA|SELECT)$/.test(a.tagName)
      ||(a.tagName==='INPUT'
        &&!/^(checkbox|radio|range|color|button|file)$/.test(a.type))));
  }
  /* A button of the mouse, a pen or a finger is down: a drag, a stroke, a
     selection box, a thumbnail on its way. It measures the page it began
     on, and a page drawn again under it gives it nonsense, so everything
     waits until it ends. Listened for while a deck is live. */
  var livePress=false;
  function livePressed(e){
    livePress=e.type==='dragstart'
      ||(/^pointer(down|move)$/.test(e.type)&&e.buttons>0);
  }
  function livePressWatch(on){
    livePress=false;
    ['pointerdown','pointermove','pointerup','pointercancel','dragstart',
      'dragend','drop'].forEach(function(ev){
      window[on?'addEventListener':'removeEventListener'](ev,livePressed,
        true);});
  }
  function liveApplyPending(){
    var L=LIVE;
    if(!L||!L.pending) return;
    if(pres.name===L.name&&(livePress||liveTyping())){
      if(!L.waitT) L.waitT=setTimeout(function(){
        L.waitT=0;if(LIVE===L) liveApplyPending();},1000);
      return;
    }
    var p=L.pending;L.pending=null;
    /* changes held back from the slide being typed on are the server's
       already (in L.base): put them onto the screen first, or the merge
       reads their absence as mine and undoes them */
    if(pres.name===L.name) liveHeldFlush(L,false);
    L.queue={};L.carried=liveCarriedOf(p.txt);
    var mine=(pres.name===L.name)?deep(pres):null;
    var dirty=!p.discard&&mine
      &&JSON.stringify(mine)!==JSON.stringify(L.base);
    var next=dirty?liveMerge(L.base,mine,p.theirs):p.theirs;
    L.last={dirty:!!dirty,base:L.base,mine:mine,theirs:p.theirs,out:next};
    L.rev=p.rev;L.base=deep(p.theirs);L.sent=dirty?'':p.txt;
    liveInstall(next,p.by);
    if(dirty){   /* mine, on top of theirs, now */
      liveUnsent(L);
      clearTimeout(livePushTimer);livePushTimer=0;livePush();
    }
  }
  /* The deck on screen becomes `np`, by the changes between the two where
     they can be said (liveOps): your place, what is selected and the undo
     steps stay, and a line that dropped for a moment changes nothing on
     screen. */
  function liveInstall(np,by){
    var L=LIVE;
    if(!L) return;
    np.name=L.name;
    draftSet(L.name,JSON.stringify(np),true);
    if(pres.name!==L.name) return;   /* it is waiting in its draft */
    var ops=stpBareFor(function(){return liveOps(pres,np);});
    if(ops){
      var was=livePlace();
      ops.forEach(function(op){
        liveScreen(op,liveWas(pres,op));
      });
      livePlaceBack(was);
      if(ops.length) liveRedraw(true);
      if(by&&ops.length) toast(by+' changed the presentation',2200);
      return;
    }
    var at=cur;
    L.applying=true;
    try{
      loadPresentationObj(np);
      cur=Math.max(0,Math.min(at,pres.slides.length-1));
      refresh();
      status();
    }finally{L.applying=false;}
    if(by) toast(by+' changed the presentation',2200);
  }
  /* ---- the doors ----------------------------------------------------- */
  /* one short line in the dialog; the rest goes behind its "?" */
  var LIVE_WHAT='A prototype in testing: not for confidential work yet.';
  var LIVE_HELP='The presentation is kept on a live server, never on junoview.com: '
    +'this computer’s, or one connected from File > Live servers. Everyone '
    +'with a link sees each change a moment later. When two people change '
    +'the same words, the last save wins.\n\nA link can need nothing, a '
    +'passcode, or a listed email address with a one-time code.\n\nWith '
    +'Allow copies off, only admins can download, print or export. A '
    +'screenshot cannot be stopped.';
  /* a row of the form shown only for its way in */
  function liveWhen(mode){return function(v){return v.mode===mode;};}
  /* the link's address: the server's own page at the address people reach
     it by (its network or https one) when it serves the app; otherwise
     junoview.com, pointed at it */
  function liveAtOf(hello,s){
    var base=(hello.url||s).replace(/\/+$/,'');
    return {base:hello.app?base+'/':'https://junoview.com/',
      tail:hello.app?'':'@'+encodeURIComponent(base)};
  }
  function liveOpen(){
    if(!pres) return;
    if(LIVE&&LIVE.name===pres.name) return livePanel();
    var last=liveStore('last')||{};
    var keys=liveStore('keys')||{};
    /* The local app starts one itself. Its own server (127.0.0.1,
       token-guarded) can run the live server in its process, so the two
       "this computer" answers need no address and no key. The others are
       the online servers connected on the Servers page (File > Live
       servers), chosen by name here and never typed. The web build cannot
       start anything; with nothing connected it goes to that page. */
    var local=APP.mode==='app'&&typeof APP.api==='function';
    var online=Object.keys(keys);
    if(!local&&!online.length){
      toast('Live share needs an online server first',9000);
      if(APP.serversShow) APP.serversShow({guide:1});
      return;
    }
    var opts=[];
    if(local) opts.push(
      ['here','This computer: only you (to try it out)'],
      ['lan','This computer: people on the same network']);
    /* by the name given on the Servers page, where there is one */
    var names=liveStore('names')||{};
    online.forEach(function(s){
      opts.push(['srv:'+s,(names[s]||s.replace(/^https?:\/\//,''))
        +' (online)']);});
    opts.push(['connect','Connect an online server']);
    var pick=last.where==='other'&&keys[last.srv]?'srv:'+last.srv
      :last.where==='lan'&&local?'lan':local?'here':'srv:'+online[0];
    askText({title:'Live share (prototype)',what:LIVE_WHAT,
      help:LIVE_HELP,ok:'Share live',rows:[
        {k:'where',label:'Live server',type:'select',value:pick,
          options:opts},
        {k:'nick',label:'Your name',value:liveNick()},
        /* the first link's level; the panel's Links tab makes more, one
           for each kind of access */
        {k:'level',label:'Access',type:'select',
          value:last.level||'edit',options:LIVE_LEVELS},
        {k:'mode',label:'Who can open the link',type:'select',
          value:last.mode||'link',options:LIVE_MODES},
        /* each shown only for its own way in, and the passcode not on
           screen as it is typed */
        {k:'passcode',label:'Passcode',type:'password',value:'',
          when:liveWhen('passcode')},
        {k:'emails',label:'Email addresses',value:last.emails||'',
          when:liveWhen('emails')},
        {k:'copies',label:'Allow copies',type:'check',
          value:last.copies!==false}]},
    function(v){
      if(!v) return;
      if(v.where==='connect'){
        if(APP.serversShow) APP.serversShow();
        return;
      }
      var where=/^srv:/.test(v.where)?'other':v.where==='lan'?'lan':'here';
      var s=where==='other'?String(v.where).slice(4):'';
      if(v.mode==='passcode'&&String(v.passcode).length<4){
        toast('A passcode needs at least 4 characters');return;}
      lsSet(LIVE_KEY+'nick',String(v.nick||'').slice(0,60),true);
      liveStore('last',{srv:where==='other'?s:last.srv,where:where,
        mode:v.mode,emails:v.emails,level:v.level,copies:!!v.copies});
      toast(where==='other'?'Sharing “'+pres.name+'” live'
        :'Starting a live server on this computer…'
          +(where==='lan'?' If Windows asks, allow it on private networks':''),
        12000);
      var hello={},key=where==='other'?keys[s]:'',sentTxt='';
      var started=where==='other'?Promise.resolve(null)
        :APP.api('/api/livestart',{network:where==='lan',keep:true});
      started.then(function(r){
        if(r){s=r.srv;key=r.key;
          /* the Servers tab appears with it */
          if(APP.liveServersChanged) APP.liveServersChanged();
          if(where==='lan'&&!r.lan) toast('Others cannot reach this computer, so '
            +'the link works here only',
            9000);}
        return liveApi(s,'GET','/hello');
      }).then(function(h){
        hello=h;
        liveNameObjects(pres);
        sentTxt=deckFileText(null,pres);
        return liveApi(s,'POST','/rooms',{name:pres.name,
          deck:sentTxt,copies:!!v.copies,
          invites:[liveLevelBody(v)]},null,key);
      }).then(function(j){
        var at=liveAtOf(hello,s);
        var first=(j.invites||[])[0]||{};
        liveConnect({srv:s,room:j.room,token:j.token,owner:true,rev:j.rev,
          txt:sentTxt,
          link:liveLinkOf(at,j.room,first.id),at:at,mode:v.mode,
          emails:v.mode==='emails'?v.emails:'',where:where});
        if(LIVE) LIVE.invites=j.invites||[];
        livePanel('links');
      }).catch(function(e){
        toast('Could not share live: '+(e.status?e.message
          :'no live server answered at '+s),10000);
      });
    });
  }
  /* ---- Levels and links ---- */
  var LIVE_LEVELS=[['follow','Follow along (view only, follows you)'],
    ['comment','Comment only'],
    ['text','Change words only (nothing moves)'],
    ['edit','Edit everything'],
    ['edit-noanim','Edit everything but animations'],
    ['present','Present (edit, and present to the followers from another '
      +'computer)'],
    ['admin','Admin (also manages the links)']];
  /* who can open a link -- each option a who, under that label */
  var LIVE_MODES=[['link','Anyone with the link'],
    ['passcode','Anyone with the link and the passcode'],
    ['emails','Only these email addresses (each is sent a code)']];
  /* a level as the server keeps it: a role, and whether animations are
     the link's to change */
  function liveLevelBody(v){
    var lv=v.level||'edit';
    return {role:lv==='edit-noanim'?'edit':lv,anim:lv!=='edit-noanim',
      mode:v.mode||'link',passcode:v.passcode||'',emails:v.emails||''};
  }
  function liveLevelOf(inv){
    return inv.role==='edit'&&inv.anim===false?'edit-noanim':inv.role;
  }
  function liveWords(list,k){
    var hit=list.filter(function(x){return x[0]===k;})[0];
    return hit?hit[1]:k;
  }
  function liveLinkOf(at,room,iid){
    return at.base+'#junoview-live='+room+(iid?'.'+iid:'')+at.tail;
  }
  function liveCopy(text){
    if(navigator.clipboard&&navigator.clipboard.writeText)
      navigator.clipboard.writeText(text).then(function(){
        toast('Link copied');},function(){toast(text,12000);});
    else toast(text,12000);
  }
  /* ---- The live panel ----
     One panel for everything live, opened from the pill. People shows who
     is here and on which slide, your access, your link, and stop. Links
     (an admin's) shows each link's level and way in, with copy, change,
     revoke, a new one, and copies on or off. Changes is the server's log
     of who changed what, and Chat is the room's chat. It is a docked
     panel, not an overlay, so chat stays open while the user edits. It
     owns its own close button, and it sits in #deck above the stage's z
     ladder (the slide ranks against the chrome). Built on first use and
     drawn again from LIVE whenever it changes; a box being typed in keeps
     its text across a redraw. */
  var livePanelTab='people',livePanelEl=null,liveLog=[];
  function livePanelOn(tab){
    return !!(livePanelEl&&!livePanelEl.hidden&&(!tab||livePanelTab===tab));
  }
  function livePanelClose(){if(livePanelEl) livePanelEl.hidden=true;}
  function livePanel(tab){
    if(!LIVE) return;
    if(!livePanelEl){
      livePanelEl=document.createElement('div');
      livePanelEl.className='live-panel';livePanelEl.id='live-panel';
      livePanelEl.setAttribute('role','dialog');
      livePanelEl.setAttribute('aria-label','Live share');
      ($('#deck')||document.body).appendChild(livePanelEl);
      /* the editor's own keys stay out of the panel's boxes */
      ['keydown','keyup','keypress'].forEach(function(ev){
        livePanelEl.addEventListener(ev,function(e){e.stopPropagation();});
      });
    }
    if(tab) livePanelTab=tab;
    if(livePanelTab==='links'&&LIVE.role!=='admin') livePanelTab='people';
    livePanelEl.hidden=false;
    if(livePanelTab==='chat'){LIVE.unread=0;livePill();liveChatLoad();}
    if(livePanelTab==='changes') liveLogLoad();
    if(livePanelTab==='links') liveLinksLoad();
    livePanelDraw();
  }
  function liveEl(tag,cls,text){
    var e=document.createElement(tag);
    if(cls) e.className=cls;
    if(text!=null) e.textContent=text;
    return e;
  }
  function liveBtn(text,fn,cls){
    var b=liveEl('button','dbtn'+(cls?' '+cls:''),text);
    b.type='button';
    b.addEventListener('click',function(e){e.stopPropagation();fn();});
    return b;
  }
  function liveAgo(t){
    var s=Math.max(0,Math.round((Date.now()-t)/1000));
    return s<60?'just now':s<3600?Math.round(s/60)+' min ago'
      :s<86400?Math.round(s/3600)+' h ago':new Date(t).toLocaleDateString();
  }
  function livePanelDraw(){
    var P=livePanelEl;
    if(!P||P.hidden) return;
    if(!LIVE){P.hidden=true;return;}
    var typed=$('.live-chat-in',P),draft=typed?typed.value:'';
    var hadFocus=typed&&document.activeElement===typed;
    P.innerHTML='';
    var head=liveEl('div','live-head');
    head.appendChild(liveEl('span','live-title','Live share'));
    head.appendChild(liveEl('span','live-proto','prototype'));
    head.appendChild(liveEl('span','deck-spring'));
    head.appendChild(liveBtn('Close',livePanelClose));
    P.appendChild(head);
    var tabs=liveEl('div','live-tabs');
    [['people','People'],['links','Links'],['changes','Changes'],
     ['chat','Chat'+(LIVE.unread?' ('+LIVE.unread+')':'')]]
      .forEach(function(t){
        if(t[0]==='links'&&LIVE.role!=='admin') return;
        var b=liveBtn(t[1],function(){livePanel(t[0]);},
          livePanelTab===t[0]?'on':'');
        b.setAttribute('aria-pressed',livePanelTab===t[0]?'true':'false');
        tabs.appendChild(b);
      });
    P.appendChild(tabs);
    var body=liveEl('div','live-body');
    P.appendChild(body);
    ({people:livePeopleDraw,links:liveLinksDraw,changes:liveLogDraw,
      chat:liveChatDraw})[livePanelTab](body);
    var again=$('.live-chat-in',P);
    if(again){again.value=draft;if(hadFocus) again.focus();}
  }
  function livePeopleDraw(B){
    var L=LIVE;
    B.appendChild(liveEl('div','live-note','You: '+(liveNick()||'(no name)')
      +', '+liveRoleWords(L)+(L.copies?'':'. Copies are off'
      +(L.role==='admin'?' for the others':': no Download or Export here'))));
    if(L.canLead) B.appendChild(liveControlRow(L));
    (L.people||[]).forEach(function(p){
      var row=liveEl('div','live-row');
      row.appendChild(liveEl('span','live-who',(p.me===L.me?'You':p.name)));
      row.appendChild(liveBtn('slide '+slideNo(p.slide),function(){
        if(pres.name===L.name&&pres.slides[p.slide]){
          cur=p.slide;refresh();}
      }));
      B.appendChild(row);
    });
    var act=liveEl('div','live-row');
    if(L.link) act.appendChild(liveBtn('Copy my link',function(){
      liveCopy(L.link);},'primary'));
    act.appendChild(liveBtn('Stop sharing here',function(){
      liveForget(L.name);liveStop();}));
    B.appendChild(act);
  }
  function liveLinksLoad(){
    var L=LIVE;
    if(!L||L.role!=='admin') return;
    liveApi(L.srv,'GET','/rooms/'+L.room+'/invites',null,L.token)
      .then(function(j){if(LIVE===L){L.invites=j.invites||[];
        livePanelDraw();}}).catch(function(){});
  }
  function liveLinksDraw(B){
    var L=LIVE;
    B.appendChild(liveEl('div','live-note','Changing who can open a link, or '
      +'removing it, signs out the people who came in by it.'));
    (L.invites||[]).forEach(function(inv){
      /* The link this admin came in by. Changing who can open it, or
         removing it, signs its holders out, this browser too, so the link
         says so and asks first. */
      var mine=!L.owner&&!!L.invite&&inv.id===L.invite;
      var box=liveEl('div','live-link');
      var top=liveEl('div','live-row');
      var sel=liveEl('select','ask-in ask-sel');
      LIVE_LEVELS.forEach(function(o){
        var op=liveEl('option','',o[1]);op.value=o[0];
        if(o[0]===liveLevelOf(inv)) op.selected=true;
        sel.appendChild(op);
      });
      sel.addEventListener('change',function(){
        var b=liveLevelBody({level:sel.value});
        if(mine&&b.role!=='admin'){
          askYes({title:'Change your own link?',what:'You came in by this '
            +'link. With “'+liveWords(LIVE_LEVELS,sel.value)+'” you can no '
            +'longer manage the links.',ok:'Change the link',cancel:'Keep admin'},
          function(y){
            if(y===true) liveInviteSet(inv.id,{role:b.role,anim:b.anim});
            else sel.value=liveLevelOf(inv);
          });
          return;
        }
        liveInviteSet(inv.id,{role:b.role,anim:b.anim});
      });
      top.appendChild(sel);
      if(mine) top.appendChild(liveEl('span','live-mine','Your link'));
      box.appendChild(top);
      box.appendChild(liveEl('div','live-note',liveWords(LIVE_MODES,inv.mode)
        +(inv.mode==='emails'&&inv.emails.length
          ?': '+inv.emails.join(', '):'')));
      var acts=liveEl('div','live-row');
      acts.appendChild(liveBtn('Copy link',function(){
        liveCopy(liveLinkOf(L.at||{base:'',tail:''},L.room,inv.id));},
        'primary'));
      acts.appendChild(liveBtn('Who can open the link',function(){
        liveWayIn(inv,mine);}));
      acts.appendChild(liveBtn('Remove',function(){
        askYes(mine?{title:'Remove your own link?',what:'You came in by this link, '
          +'so removing it signs you out.',
          ok:'Remove link',cancel:'Keep link',danger:true}
          :{title:'Remove this link?',what:'The link stops working and its people '
            +'are signed out.',
          ok:'Remove link',cancel:'Keep link',danger:true},function(y){
          if(y===true) liveInviteSet(inv.id,{revoke:true},
            mine?'remove':'');});
      },'dbtn-warn'));
      box.appendChild(acts);
      /* a follow link's comments and chat: on or off for its followers
         (the server's), and muted here (this browser's) */
      if(inv.role==='follow'){
        box.appendChild(liveCheck('Followers can comment and chat',
          inv.talk!==false,function(on){liveInviteSet(inv.id,{talk:on});}));
        box.appendChild(liveCheck('Mute followers’ comments and chat',liveMuted(L),
          function(on){liveStore('mute:'+L.room,on||null);livePill();}));
        /* off, followers hold only what has been shown */
        box.appendChild(liveCheck('Followers can look ahead at slides '
          +'not shown yet',inv.ahead===true,
          function(on){liveInviteSet(inv.id,{ahead:on});}));
        if(inv.ahead!==true){
          var sr=liveEl('div','live-row');
          sr.appendChild(liveEl('span','live-note','Followers have '
            +(L.shown===1?'1 slide':(L.shown||0)+' slides')+' shown so far'));
          sr.appendChild(liveIcBtn('reset','Start again',liveShownReset));
          box.appendChild(sr);
        }
      }
      /* what a Present link is for, shown on the link */
      if(inv.role==='present') box.appendChild(liveEl('div','live-note',
        'Open this link on the computer you present from, such as a '
        +'lecture-theatre computer. When that computer presents, the '
        +'followers follow that computer instead of this one; Take '
        +'control, under People, brings the followers back.'
        +((L.invites||[]).some(function(v){return v.role==='follow';})?''
          :' There is no Follow along link yet, so nobody follows the '
          +'presenting computer.')));
      B.appendChild(box);
    });
    var more=liveEl('div','live-row');
    more.appendChild(liveBtn('New link',liveNewLink,'primary'));
    B.appendChild(more);
    var cp=liveEl('label','live-row live-check');
    var ck=liveEl('input');ck.type='checkbox';ck.checked=!!L.copies;
    ck.addEventListener('change',function(){
      liveApi(L.srv,'POST','/rooms/'+L.room+'/settings',
        {copies:ck.checked},L.token).then(function(j){
        if(LIVE===L){L.copies=j.copies!==false;livePanelDraw();}
      }).catch(function(e){toast('Could not change the setting: '+e.message);});
    });
    cp.appendChild(ck);
    cp.appendChild(liveEl('span','',' Allow copies (download, print, '
      +'export) for everyone but admins'));
    B.appendChild(cp);
  }
  function liveCheck(words,on,fn){
    var row=liveEl('label','live-row live-check');
    var ck=liveEl('input');ck.type='checkbox';ck.checked=!!on;
    ck.addEventListener('change',function(){fn(ck.checked);});
    row.appendChild(ck);
    row.appendChild(liveEl('span','',' '+words));
    return row;
  }
  /* followers' comments and chat muted, in this browser */
  function liveMuted(L){return !!(L&&liveStore('mute:'+L.room));}
  /* `byMe`: this browser signs itself out by it ('way' or 'remove'),
     noted before the server answers -- its stream hears of the change
     first -- so the sign-out says who did it */
  function liveInviteSet(iid,body,byMe){
    var L=LIVE;
    if(byMe) L.selfOut=byMe;
    liveApi(L.srv,'POST','/rooms/'+L.room+'/invites/'+iid,body,L.token)
      .then(function(){liveLinksLoad();})
      .catch(function(e){
        if(LIVE===L) L.selfOut='';
        toast('Could not change the link: '+e.message);});
  }
  function liveWayIn(inv,mine){
    askText({title:'Who can open the link',what:mine?'Saving signs you out too. '
      +'Open the link again to come back.'
      :'Saving signs out the people who came in by this link.',
      ok:mine?'Save and sign out':'Save',rows:[
      {k:'mode',label:'Who can open the link',type:'select',value:inv.mode,
        options:LIVE_MODES},
      {k:'passcode',label:'New passcode',type:'password',value:'',
        when:liveWhen('passcode')},
      {k:'emails',label:'Email addresses',
        value:(inv.emails||[]).join(', '),when:liveWhen('emails')}]},
    function(v){
      if(!v) return;
      if(v.mode==='passcode'&&String(v.passcode).length<4){
        toast('A passcode needs at least 4 characters');return;}
      liveInviteSet(inv.id,{mode:v.mode,passcode:v.passcode,
        emails:v.emails},mine?'way':'');
    });
  }
  function liveNewLink(){
    var L=LIVE;
    askText({title:'New link',what:'Each link has its own access. Send it only to '
      +'the people meant to '
      +'have it.',
      ok:'Make the link',rows:[
      {k:'level',label:'Access',type:'select',value:'comment',
        options:LIVE_LEVELS},
      {k:'mode',label:'Who can open the link',type:'select',value:'link',
        options:LIVE_MODES},
      {k:'passcode',label:'Passcode',type:'password',value:'',
        when:liveWhen('passcode')},
      {k:'emails',label:'Email addresses',value:'',
        when:liveWhen('emails')}]},function(v){
      if(!v||LIVE!==L) return;
      if(v.mode==='passcode'&&String(v.passcode).length<4){
        toast('A passcode needs at least 4 characters');return;}
      liveApi(L.srv,'POST','/rooms/'+L.room+'/invites',liveLevelBody(v),
        L.token).then(function(inv){
        liveCopy(liveLinkOf(L.at||{base:'',tail:''},L.room,inv.id));
        liveLinksLoad();
        if(inv.role==='follow') liveWhoAmI();
      }).catch(function(e){toast('Could not make the link: '+e.message);});
    });
  }
  /* the server's log: who changed what, newest first; a slide named in
     it is a way to that slide */
  function liveLogLoad(){
    var L=LIVE;
    if(!L) return;
    liveApi(L.srv,'GET','/rooms/'+L.room+'/log',null,L.token)
      .then(function(j){if(LIVE===L){liveLog=j.log||[];livePanelDraw();}})
      .catch(function(){});
  }
  function liveLogDraw(B){
    if(!liveLog.length){
      B.appendChild(liveEl('div','live-note','No changes yet.'));return;}
    liveLog.slice().reverse().forEach(function(e){
      var row=liveEl('div','live-log');
      row.appendChild(liveEl('div','live-who',e.by+', '
        +liveAgo(e.t*1000)));
      (e.what||[]).forEach(function(w){
        var m=/^slide (\d+)/.exec(w);
        if(m) row.appendChild(liveBtn(w,function(){
          var i=+m[1]-1;
          if(LIVE&&pres.name===LIVE.name&&pres.slides[i]){
            cur=i;refresh();}
        },'live-what'));
        else row.appendChild(liveEl('div','live-what',w));
      });
      B.appendChild(row);
    });
  }
  function liveChatLoad(){
    var L=LIVE;
    if(!L||L.chatLoaded) return;
    liveApi(L.srv,'GET','/rooms/'+L.room+'/chat',null,L.token)
      .then(function(j){
        if(LIVE!==L) return;
        L.chatLoaded=true;
        var seen={};
        L.chat.forEach(function(m){seen[m.t+'|'+m.text]=1;});
        L.chat=(j.chat||[]).filter(function(m){
          return !seen[m.t+'|'+m.text];}).concat(L.chat);
        livePanelDraw();
      }).catch(function(){});
  }
  function liveChatDraw(B){
    var L=LIVE,list=liveEl('div','live-chat'),admin=L.role==='admin';
    /* a Present link's holder is the host at the lectern, and sees the
       private questions as the admins do */
    var host=admin||L.role==='present';
    if(!L.chat.length)
      list.appendChild(liveEl('div','live-note','Nothing said yet.'));
    L.chat.forEach(function(m){
      list.appendChild(liveChatRow(m,m.me===L.me,host));});
    B.appendChild(list);
    B.appendChild(liveChatForm(L,host));
    /* the chat away from the slides (in a window of its own, or on
       another computer) and a sound for each new line */
    var tools=liveEl('div','live-row');
    tools.appendChild(liveIcBtn('expand','Open chat in a new window',
      liveChatPop));
    if(admin) tools.appendChild(liveIcBtn('link',
      'Copy chat link for another computer',liveChatLink));
    B.appendChild(tools);
    B.appendChild(liveCheck('Sound for new messages',liveSoundOn('sound'),
      function(on){liveStore('sound',on);if(on) liveChime();}));
    setTimeout(function(){list.scrollTop=list.scrollHeight;},0);
  }
  /* ---- Chat for a talk ----
     A line goes to everyone, or only to the host (the admins and the
     owner, the server keeping it from everyone else; live.py chat). The
     chat opens as a page of its own: in a new window with this browser's
     sign-in, or on another computer by a chat link (an admin link that
     opens the chat page, not the presentation). A sound plays for each
     line from someone else: on in the chat page, off in the editor,
     whose speakers may be the room's. The live panel itself is off the
     slide while presenting, as it would be on the projector. */
  var liveChatTo='all';
  function liveChatRow(m,mine,admin){
    var priv=m.to==='host';
    var row=liveEl('div','live-msg'+(mine?' mine':'')+(priv?' live-priv':''));
    row.appendChild(liveEl('div','live-who',(mine?'You':m.by)+', '
      +liveAgo(m.t)+(priv?(mine?', only to the host'
        :admin?', private question':''):'')));
    row.appendChild(liveEl('div','',m.text));
    return row;
  }
  /* the box a line is typed in, for the panel and the chat page alike;
     `c` names the room and the sign-in ({srv, room, token, me}) */
  function liveChatForm(c,admin){
    var wrap=liveEl('div','live-chat-form'),to=null;
    var form=liveEl('div','live-row');
    var inp=liveEl('input','ask-in live-chat-in');
    inp.type='text';inp.maxLength=1000;
    function hint(){
      inp.placeholder=to&&to.value==='host'?'Ask the host privately'
        :'Say something';
    }
    if(!admin){
      to=liveEl('select','ask-in ask-sel live-chat-to');
      to.setAttribute('aria-label','Who sees the message');
      [['all','To everyone'],['host','Only to the host']].forEach(function(o){
        var op=liveEl('option','',o[1]);op.value=o[0];
        if(o[0]===liveChatTo) op.selected=true;
        to.appendChild(op);
      });
      to.addEventListener('change',function(){liveChatTo=to.value;hint();});
      wrap.appendChild(to);
    }
    hint();
    function send(){
      var t=inp.value.trim();
      if(!t) return;
      inp.value='';
      var body={text:t,name:liveNick()||'Someone',me:c.me};
      if(to&&to.value==='host') body.to='host';
      liveApi(c.srv,'POST','/rooms/'+c.room+'/chat',body,c.token)
        .catch(function(e){toast('Not sent: '+e.message);inp.value=t;});
    }
    inp.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();send();}});
    form.appendChild(inp);
    form.appendChild(liveBtn('Send',send,'primary'));
    wrap.appendChild(form);
    return wrap;
  }
  /* a sound for a new line: two short notes, made here (no file) */
  var liveAudio=null,liveChimes=0;
  function liveSoundOn(k){
    var v=liveStore(k);
    return v===null?k==='sound-page':!!v;
  }
  function liveChime(){
    try{
      var A=window.AudioContext||window.webkitAudioContext;
      if(!A) return;
      liveAudio=liveAudio||new A();
      if(liveAudio.state==='suspended') liveAudio.resume();
      var t0=liveAudio.currentTime;
      [[880,0],[1320,0.13]].forEach(function(n){
        var o=liveAudio.createOscillator(),g=liveAudio.createGain();
        o.type='sine';o.frequency.value=n[0];
        g.gain.setValueAtTime(0.0001,t0+n[1]);
        g.gain.exponentialRampToValueAtTime(0.2,t0+n[1]+0.02);
        g.gain.exponentialRampToValueAtTime(0.0001,t0+n[1]+0.28);
        o.connect(g);g.connect(liveAudio.destination);
        o.start(t0+n[1]);o.stop(t0+n[1]+0.3);
      });
      liveChimes++;
    }catch(e){}
  }
  function liveHeard(k){if(liveSoundOn(k)) liveChime();}
  function liveChatPop(){
    var L=LIVE;
    if(!L) return;
    var w=window.open(location.href.split('#')[0]+'#junoview-live-chat='
      +L.room+'@'+encodeURIComponent(L.srv),'jv-live-chat-'+L.room,
      'width=440,height=760');
    if(!w) toast('The new window was blocked. Allow pop-ups, or use Copy chat '
      +'link',9000);
  }
  /* an admin link that opens the chat page: one per presentation, kept */
  function liveChatLink(){
    var L=LIVE;
    if(!L||L.role!=='admin') return;
    var at=L.at||{base:location.origin+location.pathname,tail:''};
    function copy(iid){
      liveCopy(at.base+'#junoview-live-chat='+L.room+'.'+iid+at.tail);
      toast('Chat link copied. It is an admin link: keep it to yourself',9000);
    }
    var kept=liveStore('chatlink:'+L.room);
    liveApi(L.srv,'GET','/rooms/'+L.room+'/invites',null,L.token)
      .then(function(j){
        if((j.invites||[]).some(function(v){
          return v.id===kept&&v.role==='admin';})) return copy(kept);
        return liveApi(L.srv,'POST','/rooms/'+L.room+'/invites',
          {role:'admin',mode:'link'},L.token).then(function(inv){
          liveStore('chatlink:'+L.room,inv.id);
          liveLinksLoad();
          copy(inv.id);
        });
      }).catch(function(e){toast('Could not make the link: '+e.message);});
  }
  /* The chat page: a window of its own. It uses this browser's sign-in
     for the room when it has one (a new window), else the link's
     (another computer). */
  function liveTokenFor(room,srv){
    try{
      for(var i=0;i<localStorage.length;i++){
        var k=localStorage.key(i);
        if(!k||k.indexOf(LIVE_KEY+'deck:')!==0) continue;
        var r=JSON.parse(localStorage.getItem(k)||'null');
        if(r&&r.room===room&&r.srv===srv&&r.token) return r.token;
      }
    }catch(e){}
    return '';
  }
  function liveChatPage(room,iid,srv,n){
    if(APP.draftsPending&&APP.draftsPending()&&n<80){
      setTimeout(function(){liveChatPage(room,iid,srv,n+1);},100);
      return;
    }
    var tok=liveTokenFor(room,srv);
    if(tok) return liveChatOpenPage(room,srv,tok);
    if(iid) return liveJoin(room,iid,srv,true);
    toast('Not signed in to that chat. Open the chat link again',10000);
  }
  var liveCP=null;
  function liveChatOpenPage(room,srv,tok){
    var C={srv:srv,room:room,token:tok,me:'chat-'
      +Math.random().toString(36).slice(2,10),chat:[],admin:false,
      name:'',here:0,followers:0,es:null};
    liveCP=C;
    var el=liveEl('div','live-chatpage');
    el.setAttribute('role','main');
    el.setAttribute('aria-label','Live chat');
    document.body.appendChild(el);
    /* the editor's own keys stay out of the page */
    ['keydown','keyup','keypress'].forEach(function(ev){
      el.addEventListener(ev,function(e){e.stopPropagation();});});
    /* a browser plays a sound only after a click on the page */
    el.addEventListener('pointerdown',function(){
      try{
        var A=window.AudioContext||window.webkitAudioContext;
        if(!liveAudio&&A) liveAudio=new A();
        if(liveAudio&&liveAudio.state==='suspended') liveAudio.resume()
          .then(draw);
      }catch(e){}
    });
    function draw(){
      var typed=$('.live-chat-in',el),draft=typed?typed.value:'';
      var focus=typed&&document.activeElement===typed;
      var sel=$('.live-chat-to',el);
      el.innerHTML='';
      var head=liveEl('div','live-cp-head');
      head.appendChild(liveEl('span','live-title','Chat'+(C.name?': '
        +C.name:'')));
      head.appendChild(liveEl('span','live-cp-count',
        (C.here?C.here+' here':'')+(C.followers?(C.here?', ':'')
          +C.followers+' following':'')));
      el.appendChild(head);
      el.appendChild(liveCheck('Sound for new messages',
        liveSoundOn('sound-page'),function(on){
          liveStore('sound-page',on);if(on) liveChime();draw();}));
      if(liveSoundOn('sound-page')&&(!liveAudio
        ||liveAudio.state!=='running'))
        el.appendChild(liveEl('div','live-note','Click anywhere on this '
          +'page once to let sounds play'));
      var list=liveEl('div','live-chat live-cp-list');
      if(!C.chat.length) list.appendChild(liveEl('div','live-note',
        'Nothing said yet.'+(C.admin?' Questions sent only to you show '
          +'here marked private.':'')));
      C.chat.forEach(function(m){
        list.appendChild(liveChatRow(m,m.me===C.me,C.admin));});
      el.appendChild(list);
      el.appendChild(liveChatForm(C,C.admin));
      var again=$('.live-chat-in',el);
      if(again){again.value=draft;if(focus) again.focus();}
      if(sel&&$('.live-chat-to',el)) $('.live-chat-to',el).value=sel.value;
      list.scrollTop=list.scrollHeight;
    }
    function stream(){
      var es=new EventSource(srv+'/live/api/rooms/'+encodeURIComponent(room)
        +'/events?t='+encodeURIComponent(C.token)+'&me='
        +encodeURIComponent(C.me));
      C.es=es;
      es.addEventListener('chat',function(e){
        var m=null;try{m=JSON.parse(e.data);}catch(err){}
        if(!m) return;
        C.chat.push(m);
        if(m.me!==C.me) liveHeard('sound-page');
        draw();
      });
      es.addEventListener('people',function(e){
        try{
          var d=JSON.parse(e.data);
          C.here=(d.people||[]).length;C.followers=d.followers||0;
        }catch(err){}
        draw();
      });
      es.addEventListener('error',function(){
        if(es.readyState===2) setTimeout(function(){
          if(liveCP===C&&C.es===es) stream();},5000);
      });
    }
    liveApi(srv,'GET','/rooms/'+room+'/me',null,tok).then(function(m){
      C.admin=m.role==='admin'||m.role==='present';
      C.name=m.name||'';
      if(m.token) C.token=m.token;
      document.title='Chat: '+C.name;
      return liveApi(srv,'GET','/rooms/'+room+'/chat',null,C.token);
    }).then(function(j){
      C.chat=j.chat||[];
      draw();
      stream();
    }).catch(function(e){
      el.innerHTML='';
      el.appendChild(liveEl('div','live-note','The chat could not be '
        +'opened: '+(e.status?e.message:'no live server answered at '
        +srv)));
    });
    draw();
  }
  /* browser-verification hook */
  window.SemLiveChatPage=function(){
    return liveCP&&{admin:liveCP.admin,lines:liveCP.chat.length,
      chimes:liveChimes,name:liveCP.name};
  };
  /* someone opened a live link */
  /* `chat`: the link of a chat window on another computer: the same
     sign-in, then the chat page instead of the presentation */
  function liveJoin(room,iid,srv,chat){
    var info;
    liveApi(srv,'GET','/rooms/'+encodeURIComponent(room)+'/info?i='
      +encodeURIComponent(iid))
      .then(function(i){
        info=i;
        var rows=[{k:'nick',label:'Your name',value:liveNick()}];
        if(i.mode==='passcode') rows.push({k:'pc',label:'Passcode',
          type:'password',autocomplete:'current-password',value:''});
        if(i.mode==='emails') rows.push({k:'em',label:'Your email',value:''});
        return new Promise(function(res){
          askText({title:chat?'Open the chat of “'+i.name+'”?'
              :'Open “'+i.name+'” live?',
            what:'Shared from '+srv+'. You can '
              +({follow:'follow along while the presentation is shown',
                comment:'read and comment',text:'change the words and '
                +'comment',edit:'edit',
                present:'edit and present',admin:'edit, and manage who '
                +'can open the presentation'})[i.role||'edit']+'. '+LIVE_WHAT,
            help:LIVE_HELP,
            ok:i.mode==='emails'?'Send me a code':'Open it',rows:rows},res);
        });
      }).then(function(v){
        if(!v) return null;
        lsSet(LIVE_KEY+'nick',String(v.nick||'').slice(0,60),true);
        var r='/rooms/'+encodeURIComponent(room);
        if(info.mode!=='emails')
          return liveApi(srv,'POST',r+'/join',{i:iid,passcode:v.pc||''});
        return liveApi(srv,'POST',r+'/join',{i:iid,email:v.em})
          .then(function(){return liveCode(srv,r,iid,v.em,'first','');});
      }).then(function(j){
        if(!j) return null;
        if(chat){liveChatOpenPage(room,srv,j.token);return null;}
        return liveDeckGet(srv,room,j.token)
          .then(function(d){d.token=j.token;return d;});
      }).then(function(d){
        if(!d) return;
        if(!liveImport(d.deck)) return;
        var at={base:location.origin+location.pathname,
          tail:srv===location.origin?'':'@'+encodeURIComponent(srv)};
        var gone=liveConnect({srv:srv,room:room,token:d.token,rev:d.rev,
          txt:d.deck,
          link:liveLinkOf(at,room,iid),at:at,mode:info.mode,
          invite:iid,role:info.role,copies:info.copies,
          talk:info.talk});
        /* what this link allows, rather than "edits here reach everyone"
           for someone who can only comment */
        var can=({follow:'Following along. Back and Next look around; '
          +'Rejoin live comes back',
          comment:'Open live. You can comment here',
          present:'Open live. When you present here, the people following '
          +'along follow this computer',
          text:'Open live. You can edit the words here'})[info.role]
          ||'Open live. Edits here reach everyone with the link';
        toast((gone?liveGoneWords(gone)+'. ':'')+can,8000);
      }).catch(function(e){
        toast('Could not open it live: '+(e.status?e.message
          :'no live server answered at '+srv),10000);
      });
  }
  /* An emailed code, asked for until it is right or the person stops. A
     wrong code asks again, with what was typed still in the box to
     correct; Send a new code asks the server for another (the old one
     then stops working). `say` is which question: first, wrong or sent.
     Resolves to the server's {token}, or null. */
  function liveCode(srv,r,iid,em,say,typed){
    var what={first:'If '+em+' is on the list, a six-digit code is on its '
        +'way to that address.',
      wrong:'Check the code sent to '+em+', or send a new one. A code lasts '
        +'ten minutes.',
      sent:'A new code is on its way to '+em+'. The old code no longer works.'}[say];
    return new Promise(function(res){
      askText({title:say==='wrong'?'That code is not right'
        :'Check your email',what:what,label:'Code',value:typed||'',
        ok:say==='wrong'?'Try again':'Open it',alt:'Send a new code'},
      function(code,why){res({code:code,why:why});});
    }).then(function(a){
      if(a.why==='alt')
        return liveApi(srv,'POST',r+'/join',{i:iid,email:em})
          .then(function(){return liveCode(srv,r,iid,em,'sent','');});
      if(a.code===null) return null;
      return liveApi(srv,'POST',r+'/verify',{i:iid,email:em,code:a.code})
        .catch(function(e){
          if(e.status===403) return liveCode(srv,r,iid,em,'wrong',a.code);
          throw e;
        });
    });
  }
  /* The Servers page's open. A presentation on a server whose host key
     this browser holds is opened as its owner (POST .../host). It is the
     copy kept here when it was shared from here (liveArriving takes the
     server's on top, with the fresh owner token), or else the server's,
     brought in as a deck of its own, as a link's is (liveJoin). */
  APP.liveHostOpen=function(srv,key,room,where){
    var hello={};
    return liveApi(srv,'GET','/hello').then(function(h){
      hello=h;
      return liveApi(srv,'POST','/rooms/'+encodeURIComponent(room)+'/host',
        {},null,key);
    }).then(function(j){
      return liveFat(srv,room,j.token,j.deck).then(function(t){
        j.deck=t;return j;});
    }).then(function(j){
      if(LIVE&&LIVE.room===room){
        if((!pres||pres.name!==LIVE.name)&&APP.deckOpen)
          APP.deckOpen(LIVE.name,0);
        livePanel('links');
        return;
      }
      var at=liveAtOf(hello,srv),first=(j.invites||[])[0]||{};
      var mine=liveStore('deck:'+j.name);
      if(mine&&mine.room===room&&(savedByName(j.name)||draftGet(j.name))){
        mine.token=j.token;mine.owner=true;mine.role='admin';
        mine.link=liveLinkOf(at,room,first.id);mine.at=at;
        liveStore('deck:'+j.name,mine);
        if(APP.deckOpen&&APP.deckOpen(j.name,0)) return;
      }
      if(!liveImport(j.deck)) return;
      liveConnect({srv:srv,room:room,token:j.token,owner:true,rev:j.rev,
        txt:j.deck,
        link:liveLinkOf(at,room,first.id),at:at,mode:first.mode||'link',
        where:where||'other'});
      if(LIVE) LIVE.invites=j.invites||[];
      livePanel('links');
      /* the import puts it on screen without saying so to the address,
         which still named the Servers page */
      if(APP.updateHash) APP.updateHash();
    }).catch(function(e){
      toast('Could not open it: '+(e.status?e.message
        :'no live server answered at '+srv),10000);
    });
  };
  function liveJoinWhenReady(room,iid,srv,n){
    if(APP.draftsPending&&APP.draftsPending()&&n<80){
      setTimeout(function(){liveJoinWhenReady(room,iid,srv,n+1);},100);
      return;
    }
    liveJoin(room,iid,srv);
  }
  /* a step of the boot sequence: a live link, a host-key link, or a deck
     that was live before this reload */
  function liveBoot(){
    var h=String(location.hash||'');
    /* room.link: the link names its level and its way in */
    var m=/^#junoview-live=([A-Za-z0-9_-]{16,64})(?:\.([A-Za-z0-9_-]{4,20}))?(?:@(.+))?$/
      .exec(h);
    var k=/^#junoview-live-host=([A-Za-z0-9_-]{8,80})$/.exec(h);
    /* a chat window: this browser's own sign-in (a new window), or a chat
       link's (another computer) */
    var c=/^#junoview-live-chat=([A-Za-z0-9_-]{16,64})(?:\.([A-Za-z0-9_-]{4,20}))?(?:@(.+))?$/
      .exec(h);
    if(c){
      try{history.replaceState(null,'',location.pathname+location.search);}
      catch(e){}
      var cs=location.origin;
      try{if(c[3]) cs=liveSrvOf(decodeURIComponent(c[3]));}catch(e){}
      liveChatPage(c[1],c[2]||'',cs,0);
      return;
    }
    if(m||k){
      try{history.replaceState(null,'',location.pathname+location.search);}
      catch(e){}
    }
    if(k){
      var keys=liveStore('keys')||{};
      keys[location.origin]=k[1];liveStore('keys',keys);
      liveStore('last',{srv:location.origin,where:'other',mode:'link'});
      toast('Connected to this live server. Use File › Live share to '
        +'share',9000);
      /* it is one of the Servers page's online servers now */
      if(APP.liveServersChanged) APP.liveServersChanged();
      return;
    }
    if(m){
      var srv=location.origin;
      try{if(m[3]) srv=liveSrvOf(decodeURIComponent(m[3]));}catch(e){}
      /* the editor's dialogs need the draft store's answer first, as
         the handoff does */
      liveJoinWhenReady(m[1],m[2]||'',srv,0);
      return;
    }
    liveArriving();
  }
  /* loadPresentation's hook: a deck that was live when this browser last
     had it (a reload, or switching back to it) picks the line up again
     and takes the server's copy. At boot this fires when the draft store
     answers and the deck takes the screen, not before. */
  function liveArriving(again){
    var nm=pres&&pres.name;
    if(!nm) return;
    if(LIVE&&LIVE.name===nm){   /* back to it, still joined */
      LIVE.away=null;
      if(liveStore('unsent:'+nm)) liveEdited();
      return;
    }
    var was=liveStore('deck:'+nm);
    if(!was||!was.srv||!was.room||!was.token) return;
    liveDeckGet(was.srv,was.room,was.token)
      .then(function(d){
        if(!pres||pres.name!==nm||(LIVE&&LIVE.name===nm)) return;
        var mine=deep(pres),unsent=liveStore('unsent:'+nm);
        liveConnect({srv:was.srv,room:was.room,token:was.token,
          owner:was.owner,rev:d.rev,txt:d.deck,link:was.link,mode:was.mode,
          emails:was.emails,where:was.where,invite:was.invite,
          role:was.role,at:was.at,copies:was.copies});
        var theirs=liveDeckOf(d.deck);
        if(!theirs||!LIVE) return;
        LIVE.base=deep(theirs);LIVE.sent=d.deck;
        /* edits this browser had not sent. On the version the server
           still holds, they simply go now. On an older one, with no
           common copy left to merge from, they are kept as a deck of
           their own and the user is told, never written over in
           silence. */
        if(unsent&&JSON.stringify(mine)!==JSON.stringify(LIVE.base)){
          if(unsent.rev===d.rev){   /* mine is the deck on screen */
            livePush();
            toast('Sent the edits made here before the page closed',5000);
            return;
          }
          var keep=nm+' (not shared)',k=1;
          while(savedByName(keep)||draftGet(keep)){
            k++;keep=nm+' (not shared '+k+')';}
          mine.name=keep;
          draftSet(keep,JSON.stringify(mine),true);
          toast('Unsent edits from before the page closed are kept as '
            +'“'+keep+'”',12000);
        }
        liveStore('unsent:'+nm,null);
        liveInstall(theirs);
      }).catch(function(e){
        /* this computer's own live server, gone with the app that ran it:
           started again (same data, same rooms), then retried */
        if(!e.status&&!again&&(was.where==='here'||was.where==='lan')
          &&APP.mode==='app'&&typeof APP.api==='function'){
          APP.api('/api/livestart',{network:was.where==='lan',keep:true})
            .then(function(){liveArriving(true);}).catch(function(){});
          return;
        }
        if(e.status===401||e.status===404){
          liveStore('deck:'+nm,null);
          liveLost(nm,e.status,was.owner);
        }
      });
  }
  /* A page closed or reloaded says it has gone, or the others' count
     holds it for the server's 70 seconds. A beacon outlives the page; it
     carries no header, so the token rides in the address, as the
     stream's does. */
  window.addEventListener('pagehide',function(){
    if(!LIVE||!navigator.sendBeacon) return;
    try{navigator.sendBeacon(LIVE.srv+'/live/api/rooms/'+LIVE.room
      +'/here?t='+encodeURIComponent(LIVE.token),
      JSON.stringify({me:LIVE.me,leaving:true}));}catch(e){}
  });
  /* ---- Follow along ----
     A link for something shared live where the follower sees the
     presenter's pointer and which slide they are on (not the whole
     computer), cannot make edits, can leave and view elsewhere in view
     only mode, and has a button, Rejoin live, that takes them back to the
     presenter. Followers see exactly what the presenter is showing,
     whether presenting or editing. Comments and chat are on, but can be
     muted or turned off.
     The presenter (whoever made the follow link; live.py _leads) sends
     where they are: the slide, its build step, presenting or editing, the
     pointer over the slide as fractions of it, and the sliders they moved
     on it (sldValues, sldPrinted). This is sent at most eight times a
     second, and only when it changed (liveLeadSoon). The
     server keeps the last for anyone opening the link late and sends it
     to the followers alone.
     A follower watches in present mode: the presenter's slide, built as
     far as the follower's when they present and whole when they edit (the
     editor shows every object), with the presenter's pointer as a dot.
     Any way of moving (keys, a click, a swipe, Back and Next) that lands
     somewhere else is looking around alone (liveFollowCheck), and
     Rejoin live goes back. No other key reaches the editor, and the
     server refuses anything but a comment from this link. */
  var liveFollowEl=null,liveDotEl=null;
  function liveFollowSync(){
    var L=LIVE,on=!!(L&&L.role==='follow');
    if(on&&!L.follow){
      L.follow=true;L.following=true;
      liveApi(L.srv,'GET','/rooms/'+L.room+'/lead',null,L.token)
        .then(function(st){
          if(LIVE!==L) return;
          if(st&&typeof st.n==='number'&&!L.lead) L.lead=st;
          liveRanTake(L,st&&st.ran);
          liveFollowApply();
        }).catch(function(){});
      liveFollowApply();
    } else if(!on) liveFollowStop();
  }
  function liveRanTake(L,ran){
    if(ran&&typeof ran==='object') Object.keys(ran).forEach(function(oid){
      var o=sldSafe(ran[oid]);
      if(o) L.ran.set(oid,o);});
  }
  function liveFollowStop(){
    var was=!!(LIVE&&LIVE.follow);
    if(LIVE) LIVE.follow=false;
    var d=$('#deck');
    if(d) d.classList.remove('live-follower');
    if(liveFollowEl) liveFollowEl.hidden=true;
    if(liveDotEl) liveDotEl.hidden=true;
    /* what following put up comes down with it */
    if(livePausedEl) livePausedEl.hidden=true;
    if(liveToolOn&&typeof setTalkTool==='function'&&talkTool===liveToolOn)
      setTalkTool('');
    liveToolOn='';
    if(was&&typeof talkBlack==='function') talkBlack(false);
  }
  /* the slide and build step the presenter shows, here -- or null */
  function liveFollowTarget(L){
    var st=L.lead;
    if(L.paused||!st||typeof st.n!=='number'||st.away||!pres
      ||pres.name!==L.name||!pres.slides.length) return null;
    var i=liveIdx(pres.slides,'sid',st.s);
    /* a slide this follower was not sent (hidden, another version) is no
       slide to follow to, never the one at its place */
    if(i<0&&st.s) return null;
    if(i<0) i=Math.max(0,Math.min(st.n,pres.slides.length-1));
    var all=buildsForSlide(i);
    return {i:i,step:st.mode==='show'?Math.max(0,Math.min(st.step||0,all))
      :all};
  }
  function liveFollowApply(){
    var L=LIVE;
    if(!L||!L.follow) return;
    var t=liveFollowTarget(L);
    if(L.following&&t){
      L.followSetting=true;
      try{
        if(mode!=='view') setUIMode('view');
        if(cur!==t.i) go(t.i);
        if(revealCount!==t.step){revealCount=t.step;renderSlide(true);}
        /* its sliders where the presenter's are, until the show ends */
        sldFollow(pres.slides[t.i],L.lead.kn,L.ran);
        if(L.lead.mode!=='show'){sldNow.clear();L.ran.clear();}
      }finally{L.followSetting=false;}
    } else if(mode!=='view'&&pres&&pres.name===L.name){
      L.followSetting=true;
      try{setUIMode('view');}finally{L.followSetting=false;}
    }
    liveFollowBar();liveLeadDot();livePausedCover();
  }
  /* Sharing paused, as a follower sees it: a cover over the whole page
     saying so, and the bar above it */
  var livePausedEl=null;
  function livePausedCover(){
    var L=LIVE,on=!!(L&&L.follow&&L.paused);
    if(!on){if(livePausedEl) livePausedEl.hidden=true;return;}
    if(!livePausedEl){
      livePausedEl=document.createElement('div');
      livePausedEl.className='live-paused';
      livePausedEl.setAttribute('role','status');
      livePausedEl.appendChild(liveEl('b','','Paused'));
      livePausedEl.appendChild(liveEl('span','','The presenter has paused sharing.'));
      ($('#deck')||document.body).appendChild(livePausedEl);
    }
    livePausedEl.hidden=false;
  }
  /* moved somewhere the presenter is not: looking around */
  function liveFollowCheck(){
    var L=LIVE;
    if(!L||!L.follow||L.followSetting) return;
    if(mode!=='view'&&pres&&pres.name===L.name) return liveFollowApply();
    if(!L.following) return;
    var t=liveFollowTarget(L);
    if(t&&(cur!==t.i||revealCount!==t.step)) liveFollowOwn();
  }
  /* ...or has moved a slider: what is on this screen is this follower's
     own until Rejoin live */
  function liveFollowOwn(){
    var L=LIVE;
    if(!L||!L.follow||!L.following||!liveFollowTarget(L)) return;
    L.following=false;liveFollowBar();liveLeadDot();
  }
  function liveIcBtn(ic,text,fn,cls){
    var b=liveBtn(text,fn,cls);
    if(bic(ic)) b.insertAdjacentHTML('afterbegin',bic(ic)+' ');
    return b;
  }
  function liveFollowBar(){
    var L=LIVE;
    if(!L||!L.follow){if(liveFollowEl) liveFollowEl.hidden=true;return;}
    if(!liveFollowEl){
      liveFollowEl=document.createElement('div');
      liveFollowEl.className='live-follow';
      liveFollowEl.setAttribute('role','region');
      liveFollowEl.setAttribute('aria-label','Follow along');
      ($('#deck')||document.body).appendChild(liveFollowEl);
    }
    var dk=$('#deck');
    if(dk) dk.classList.add('live-follower');
    var E=liveFollowEl,st=L.lead,t=liveFollowTarget(L);
    var who=(st&&st.name)||'the presenter';
    E.hidden=false;E.innerHTML='';
    E.appendChild(liveEl('span','live-follow-what',
      L.paused?'Sharing is paused'
      :!st||typeof st.n!=='number'?'Waiting for '+who+' to start'
      :st.away||!t?who+' is not showing this presentation right now'
      :L.following?'Following '+who+', slide '+slideNo(t.i)
      :'Looking on your own, '+who+' is on slide '+slideNo(t.i)));
    var row=liveEl('span','live-follow-row');
    function away(fn){
      return function(){L.following=false;fn();liveFollowBar();liveLeadDot();};
    }
    if(!L.paused){
      row.appendChild(liveIcBtn('prev','Back',away(backStep)));
      row.appendChild(liveIcBtn('next','Next',away(advance)));
    }
    if(!L.following&&t) row.appendChild(liveIcBtn('return','Rejoin live',
      function(){L.following=true;liveFollowApply();},'primary'));
    if(L.talk!==false){
      if(!L.paused)
        row.appendChild(liveIcBtn('comment','Comment',liveFollowComment));
      row.appendChild(liveIcBtn('text','Chat',function(){
        if(livePanelOn('chat')) livePanelClose(); else livePanel('chat');}));
    } else row.appendChild(liveEl('span','live-follow-off',
      'Comments are off'));
    E.appendChild(row);
  }
  /* a comment on the slide on screen, from a follower: the one change
     their link may send */
  function liveFollowComment(){
    var L=LIVE,s=pres&&pres.slides[cur];
    if(!L||!s) return;
    askText({title:'Comment on slide '+slideNo(cur),label:'Comment',value:'',
      ok:'Send'},function(text){
      text=String(text||'').trim();
      if(!text||LIVE!==L||!pres.slides[cur]) return;
      var c={id:typeof cmtId==='function'?cmtId()
        :'c'+Date.now().toString(36),text:text.slice(0,2000),t:Date.now()};
      if(liveNick()) c.by=liveNick();
      var sl=pres.slides[cur];
      sl.comments=(Array.isArray(sl.comments)?sl.comments:[]).concat([c]);
      markDirty(true);
      toast('Comment sent to '+((L.lead&&L.lead.name)||'the presenter'),
        4000);
    });
  }
  /* the presenter's pointer, where it is on their slide */
  function liveSlideBox(){
    var el=stage&&(stage.querySelector('.slide')||stage);
    return el?el.getBoundingClientRect():null;
  }
  /* The presenter's pointer. Only the presenter's is ever sent
     (liveLeadSoon); a follower's never leaves their browser. It is an
     arrow where the mouse is, with no name. With the show's laser (P) or
     magnifier (M) in hand, the follower sees that same laser or
     magnifier, drawn by the show's own code, and a black or white screen
     (B, W) is theirs too. */
  var LIVE_ARROW='<svg viewBox="0 0 18 24" aria-hidden="true"><path '
    +'d="M1.5 1.5v18.2l4.6-4.4 3 6.9 3.1-1.3-3-6.8h6.3Z" fill="#fff" '
    +'stroke="#111" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  var liveToolOn='';
  function liveLeadDot(){
    var L=LIVE,st=L&&L.lead,r=liveSlideBox();
    /* only a follower's page: the presenter's own laser and black
       screen are theirs */
    if(!L||!L.follow){if(liveDotEl) liveDotEl.hidden=true;return;}
    var live=!!(L&&L.follow&&L.following&&!L.paused&&st&&!st.away
      &&mode==='view');
    var on=!!(live&&r&&typeof st.x==='number'&&typeof st.y==='number');
    var tool=live&&(st.tool==='laser'||st.tool==='lens')?st.tool:'';
    /* the show's laser or magnifier, aimed where the presenter's is */
    if(typeof talkPointAt==='function'){
      if(tool&&on) talkPointAt(tool,st.x*100,st.y*100);
      else if(liveToolOn&&typeof setTalkTool==='function'
        &&talkTool===liveToolOn) setTalkTool('');
      liveToolOn=tool&&on?tool:'';
    }
    if(typeof talkBlack==='function')
      talkBlack(!!(live&&st.black&&st.mode==='show'),!!(st&&st.white));
    if(!on||tool){if(liveDotEl) liveDotEl.hidden=true;return;}
    if(!liveDotEl){
      liveDotEl=document.createElement('div');
      liveDotEl.className='live-lead-dot';
      liveDotEl.setAttribute('aria-hidden','true');
      liveDotEl.innerHTML=LIVE_ARROW;
      ($('#deck')||document.body).appendChild(liveDotEl);
    }
    liveDotEl.style.left=(r.left+st.x*r.width)+'px';
    liveDotEl.style.top=(r.top+st.y*r.height)+'px';
    liveDotEl.hidden=false;
  }
  /* a follower's keys: moving around is theirs (and leaves following),
     anything else the editor would do is not. In the window's capture,
     ahead of the editor's own listeners; a box being typed in (the chat,
     a question) keeps its keys. */
  var LIVE_NAV_KEYS={ArrowLeft:1,ArrowRight:1,ArrowUp:1,ArrowDown:1,
    PageUp:1,PageDown:1,' ':1,Home:1,End:1,Backspace:1,Enter:1};
  window.addEventListener('keydown',function(e){
    var L=LIVE;
    if(!L||!L.follow||!pres||pres.name!==L.name) return;
    var t=e.target;
    if(t&&(t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)))
      return;
    /* a button of the bar, the panel or a question still on screen (one
       left holding the focus after its dialog closed is not) */
    var box=t&&t.closest&&t.closest('#ask-dlg,.live-panel,.live-follow');
    if(box&&!box.hidden&&box.getClientRects().length) return;
    setTimeout(liveFollowCheck,60);
    if(e.ctrlKey||e.metaKey||e.altKey||LIVE_NAV_KEYS[e.key]) return;
    e.preventDefault();e.stopImmediatePropagation();
  },true);
  ['mousedown','touchend','wheel'].forEach(function(ev){
    window.addEventListener(ev,function(){
      if(LIVE&&LIVE.follow) setTimeout(liveFollowCheck,60);
    },{capture:true,passive:true});
  });
  window.addEventListener('resize',function(){
    if(LIVE&&LIVE.follow) liveLeadDot();});
  /* ---- the presenter's half ---- */
  /* One computer presents at a time. A Present link, opened on the
     lecture-theatre computer, may lead the followers as the link's maker
     does (live.py _leads), but the server lets only one sign-in lead at a
     time. Starting to present takes control, and so does Take control
     (Live share > People). A computer without control sends nothing, so
     one left in the editor at home never pulls the followers away from
     the one presenting. Control whose holder closed every page is free a
     minute later. */
  var liveLeadT=0,liveLeadLast='',liveLeadAt=0,livePtr=null,
    liveLeadShow=false;
  function liveLeadSoon(){
    var L=LIVE;
    if(!L||!L.canLead||liveLeadT) return;
    liveLeadT=setTimeout(function(){
      liveLeadT=0;
      var L2=LIVE;
      if(!L2||!L2.canLead) return;
      var on=!!(pres&&pres.name===L2.name),s=on&&pres.slides[cur];
      var scr=on&&mode==='view'&&typeof talkBlackEl!=='undefined'
        ?talkBlackEl:null;
      var st={s:(s&&s.sid)||'',n:on?cur:0,step:on?revealCount:0,
        mode:mode==='view'?'show':'edit',
        x:on&&livePtr?livePtr[0]:null,y:on&&livePtr?livePtr[1]:null,
        away:!on,name:liveNick()||'The presenter',
        /* the pointer in hand, and a black screen or a white one */
        tool:on&&mode==='view'&&typeof talkTool==='string'?talkTool:'',
        /* the objects whose click has not come */
        hold:on?liveHeld():[],
        /* the sliders moved on the slide (48t) */
        kn:on&&mode==='view'?sldValues(s):{},
        black:!!scr,white:!!scr&&scr.classList.contains('white')};
      var show=on&&st.mode==='show';
      var take=!!L2.takeNow||(show&&!liveLeadShow);
      liveLeadShow=show;L2.takeNow=false;
      if(!take&&!liveControlMine(L2)) return;
      var js=JSON.stringify(st),ran=show?liveRan(s):null;
      if(js===liveLeadLast&&!take&&!ran) return;
      liveLeadLast=js;liveLeadAt=Date.now();
      if(take) st.take=true;
      if(ran){st.ran=ran;sldSent(ran,true);}
      liveApi(L2.srv,'POST','/rooms/'+L2.room+'/lead',st,L2.token)
        .then(function(j){
          if(LIVE!==L2) return;
          if(L2.followers!==j.followers){L2.followers=j.followers;livePill();}
          /* how many slides the followers hold now */
          if(typeof j.shown==='number'&&L2.shown!==j.shown){
            L2.shown=j.shown;if(livePanelOn('links')) livePanelDraw();}
          if(!L2.control||!L2.control.you)
            liveControlSet(L2,{name:st.name,you:true,gone:false});
        }).catch(function(e){
          if(LIVE!==L2) return;
          if(ran) sldSent(ran,false);
          if(e.status===403) L2.canLead=false;
          if(e.status===409){
            liveLeadLast='';
            liveControlSet(L2,e.body&&e.body.control);
          }
        });
    },Math.max(0,125-(Date.now()-liveLeadAt)));
  }
  /* What code printed or drew is much larger than the rest, a picture
     often, so it goes twice a second at most, and always the latest of it. */
  var liveRanAt=0;
  function liveRan(s){
    var ran=sldPrinted(s),wait=liveRanAt+500-Date.now();
    if(ran&&wait>0){setTimeout(liveLeadSoon,wait);return null;}
    if(ran) liveRanAt=Date.now();
    return ran;
  }
  /* Followers get only what has been shown. The server keeps a follower's
     copy to the slides the presenter has been on, and on each, none of
     the objects whose click has not come yet. This screen knows those
     (.an-prebuild, built by the show's own plan, so every kind of build
     counts the same). A box built bullet by bullet is sent whole once its
     first bullet is on. When editing, the editor shows everything, so
     every object with a build is held back and leafing through in the
     editor gives no answer away. */
  function liveHeld(){
    var s=pres&&pres.slides[cur],out=[];
    if(!s||!stage) return out;
    liveNameObjects(pres);
    if(mode!=='view'){
      (s.annots||[]).forEach(function(a){
        if(a&&a.oid&&a.anim&&typeof a.anim==='object') out.push(a.oid);});
      return out;
    }
    $$('.an-prebuild',stage).forEach(function(el){
      var it=el.closest('[data-idx]');
      var a=it&&(s.annots||[])[+it.getAttribute('data-idx')];
      if(a&&a.oid&&out.indexOf(a.oid)<0) out.push(a.oid);
    });
    return out;
  }
  /* a follower takes what was shown: onto the server's copy here and the
     deck on screen, pictures fetched as for any change */
  function liveReveal(L,ops){
    L.chain=L.chain.then(function(){
      if(LIVE!==L) return;
      return liveFat(L.srv,L.room,L.token,JSON.stringify(ops))
        .then(function(t){
          if(LIVE!==L) return;
          var got=JSON.parse(t),on=!!(pres&&pres.name===L.name);
          var was=on?livePlace():null;
          got.forEach(function(op){
            liveApply(L.base,op);
            if(on) stpBareFor(function(){liveApply(pres,op);});
          });
          if(on){livePlaceBack(was);liveRedraw(true,true);}
          liveFollowApply();
        });
    }).catch(function(){if(LIVE===L) livePull('',false,true);});
  }
  /* Start again: the followers hold no slide until it is shown */
  function liveShownReset(){
    var L=LIVE;
    if(!L) return;
    askYes({title:'Start again?',what:'Followers lose the slides shown so far '
      +'until you show them again.',
      ok:'Start again',cancel:'Keep them'},function(y){
      if(y!==true||LIVE!==L) return;
      liveApi(L.srv,'POST','/rooms/'+L.room+'/shown',{},L.token)
        .then(function(){
          if(LIVE!==L) return;
          L.shown=0;livePanelDraw();
          liveLeadLast='';liveLeadSoon();
          toast('Started again: followers keep only what you show from '
            +'now',6000);
        }).catch(function(e){toast('Could not start again: '+e.message,8000);});
    });
  }
  /* whether this page may send where it is: nobody holds control, this
     sign-in does, or its holder closed every page over a minute ago */
  function liveControlMine(L){
    var c=L.control;
    return !c||!!c.you||!!(c.gone&&Date.now()-L.controlAt>60000);
  }
  /* control as the server said it; moving away from this computer is
     said once, and control free (or back) sends where this page is */
  function liveControlSet(L,c){
    if(!L) return;
    var was=L.control;
    L.control=c&&c.name?c:null;L.controlAt=Date.now();
    var now=L.control;
    if(L.canLead&&was&&was.you&&now&&!now.you&&!now.gone)
      toast('The followers now follow '+now.name+' elsewhere. Take control, in '
        +'Live share › People, brings them back',9000);
    livePill();livePanelDraw();
    if(liveControlMine(L)){liveLeadLast='';liveLeadSoon();}
  }
  /* the pointer aimed from the presenter window (talkPointAt), as a share
     of the slide */
  function liveAim(p){
    if(!LIVE||!LIVE.canLead) return;
    if(p&&(isNaN(p[0])||isNaN(p[1]))) p=null;
    livePtr=p?[Math.round(p[0]*1e4)/1e4,Math.round(p[1]*1e4)/1e4]:null;
    liveLeadSoon();
  }
  /* Live or paused, on the row beside Present. Shown while a Follow along
     link follows this computer. Red, "Live": the people following along
     see this presentation now. Plain, "Paused": they see a cover, are
     sent nothing new, and catch up when it is back on (live.py pause). */
  function liveAirDraw(){
    var b=$('#live-air');
    if(!b) return;
    var L=LIVE,show=!!(L&&L.canLead&&pres&&pres.name===L.name);
    var was=b.hidden;
    b.hidden=!show;
    if(show){
      var off=!!L.paused;
      b.setAttribute('aria-pressed',off?'false':'true');
      b.innerHTML=(bic(off?'pause':'eye')||'')+' <span>'
        +(off?'Paused':'Live')+'</span>';
      b.title=off?'Paused. Click to share again'
        :'Live: followers see this screen. Click to pause';
    }
    if(was!==b.hidden&&typeof fitTabStrip==='function') fitTabStrip();
  }
  function liveAirToggle(){
    var L=LIVE;
    if(!L||!L.canLead) return;
    var want=!L.paused;
    L.paused=want;liveAirDraw();livePill();
    liveApi(L.srv,'POST','/rooms/'+L.room+'/pause',{paused:want},L.token)
      .then(function(j){
        if(LIVE!==L) return;
        L.paused=!!j.paused;liveAirDraw();livePill();livePanelDraw();
        if(!L.paused){liveLeadLast='';liveLeadSoon();}
        toast(L.paused?'Paused: the people following along see a paused '
          +'screen':'Sharing again: the people following along see your '
          +'slides',5000);
      }).catch(function(e){
        if(LIVE!==L) return;
        L.paused=!want;liveAirDraw();livePill();
        toast('Could not '+(want?'pause':'carry on')+': '+e.message,8000);
      });
  }
  function liveTakeControl(){
    var L=LIVE;
    if(!L||!L.canLead) return;
    L.takeNow=true;liveLeadLast='';liveLeadSoon();
  }
  /* the People tab's line: which computer the followers follow */
  function liveControlRow(L){
    var c=L.control,row=liveEl('div','live-row live-control');
    row.appendChild(liveEl('span','live-note',!c
      ?'The followers follow this computer when it moves or presents'
      :c.you?'The followers follow this computer'
      :'The followers follow '+c.name+' on another computer'
        +(c.gone?', which has closed the presentation':'')));
    if(c&&!c.you) row.appendChild(liveIcBtn('present','Take control',
      liveTakeControl,'primary'));
    /* and the switch, here as well as beside Present */
    row.appendChild(liveIcBtn(L.paused?'play':'pause',
      L.paused?'Share again':'Pause sharing',liveAirToggle));
    if(L.paused) row.appendChild(liveEl('span','live-note',
      'Paused: the followers see a paused screen'));
    return row;
  }
  document.addEventListener('mousemove',function(e){
    var L=LIVE;
    if(!L||!L.canLead||!pres||pres.name!==L.name) return;
    var r=liveSlideBox();
    if(!r||!r.width||!r.height) return;
    var x=(e.clientX-r.left)/r.width,y=(e.clientY-r.top)/r.height;
    var p=x>=0&&x<=1&&y>=0&&y<=1?[Math.round(x*1e4)/1e4,
      Math.round(y*1e4)/1e4]:null;
    if((p&&livePtr&&p[0]===livePtr[0]&&p[1]===livePtr[1])||(!p&&!livePtr))
      return;
    livePtr=p;liveLeadSoon();
  },true);
  /* Words go up as they are typed. A box commits its words when it is
     left, or after 0.9 s without a key (editableText). A live deck
     commits them every 0.2 s while typing instead, in place with the box
     staying open, and each commit is a change that goes up (liveEdited).
     The slide notes and a table cell commit the same way. */
  var liveTypeT=0;
  document.addEventListener('input',function(e){
    if(!LIVE||!LIVE.opsOk||liveTypeT||!pres||pres.name!==LIVE.name) return;
    var t=e.target;
    if(!t||!deckEl.contains(t)||!(t.isContentEditable
      ||t.tagName==='TEXTAREA')) return;
    liveTypeT=setTimeout(function(){
      liveTypeT=0;
      if(LIVE&&!LIVE.applying&&typeof flushTextEdits==='function')
        flushTextEdits();
    },200);
  },true);
  menuAction('#mi-live',liveOpen);
  onBtn('#live-air',liveAirToggle);
  onBtn('#live-pill',function(){
    if(livePanelOn()) livePanelClose(); else livePanel();});
  window.SemLiveMerge=liveMerge;   /* browser-verification hook */
  /* ...and the live deck as it is on screen, and as the server's copy
     here has it */
  window.SemLiveDeck=function(){
    return LIVE&&pres&&pres.name===LIVE.name?{screen:deep(pres),
      base:deep(LIVE.base)}:null;
  };
  /* ...and the last copy taken in: what was merged, from what */
  window.SemLiveLast=function(){return LIVE&&LIVE.last||null;};
  /* ...and where this page stands: its links, level, copies */
  window.SemLiveInfo=function(){
    return LIVE&&{room:LIVE.room,role:LIVE.role,anim:LIVE.anim,
      copies:LIVE.copies,link:LIVE.link,invites:LIVE.invites||null,
      opsOk:LIVE.opsOk,rev:LIVE.rev,held:LIVE.held.length,
      follow:LIVE.follow,following:LIVE.following,canLead:LIVE.canLead,
      talk:LIVE.talk,followers:LIVE.followers,mode:mode,cur:cur,
      control:LIVE.control,paused:LIVE.paused,shown:LIVE.shown,
      step:revealCount,
      links:(LIVE.invites||[]).map(function(v){
        return liveLinkOf(LIVE.at||{base:'',tail:''},LIVE.room,v.id);})};
  };
