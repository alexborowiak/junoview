/* 46b-version-store.js holds where a presentation's versions are kept in
   this browser.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own.

   45-images.js decides when a version is taken and what History and a
   file make of the versions (snapTake, snapRead, the hf* functions). This
   file is where a version is stored: how its text is cut, what is
   written, and how the versions an older Junoview left are taken in. */

  /* ---- A version is its text with the pictures taken out ----
     A version used to be the whole text of the presentation, one record
     each, and a presentation's pictures are in every one. Now the text is
     cut at its pictures and each picture is stored once.

     The text is cut, not the object. A picture in the text is a base64
     data: URI, a run of letters, digits and four signs with no quote or
     backslash. It is cut out of the JSON text as it stands and put back
     by joining (vsCut), so the text a reader gets is the stored text by
     construction. Nothing is parsed and written again: JSON.parse and
     JSON.stringify do not keep the order of keys that look like numbers,
     and snapTake's "nothing changed", History's "you are here", compare
     and restore all rest on the exact characters. A version is {t, p}:
     the text between the pictures and the pictures' names, in order.
     Where a picture cannot be named the version is kept whole ({w}).

     A picture's name is its content: what it is ('i' an image, 'x'
     anything else), its length, and the SHA-256 of its characters, so two
     different pictures are never one record. crypto.subtle makes the
     hash, off the page's thread; a page without it (plain http on a
     network) keeps its versions whole.

     Each picture is stored once per presentation, as bytes, so clearing
     up is one presentation's business. As bytes, because the browser
     stores a string cut from a text that holds one character outside
     Latin-1 at two bytes a character, which would double every picture.

     A database of its own ('junoview-versions'). Older builds read the
     keys 'dhist:...' in the database 'junoview' and mishandle a record
     there that is not a string: a rename leaves it out and then deletes
     it, a save leaves it out of the file, History cannot open it, and
     nothing they delete knows of picture records. They never open this
     database. The 'junoview' database keeps its version number: an older
     tab's open of a newer one fails, and takes its drafts and file
     handles with it.
       index     [K]         {ix, ptr, pv}: the list History draws, where
                             the presentation is in it, and for each
                             version the pictures it names and what its
                             text weighs
       versions  [K, id]     {t, p} or {w}
       pictures  [K, name]   the picture's bytes
     K is the page's scope and the presentation's name, as the older keys
     had them, so one presentation's records are one key range.

     One transaction for each step that must not be seen half done
     (vsAdd). Writing a version: every picture it names is there (missing
     ones are put), then the version, then the index. Evicting: the
     index, then the version, then every picture no remaining version
     names, worked out inside the same transaction from the index as read
     inside it, so another tab's write cannot name a picture that is
     going. A crash leaves at worst nothing changed. */
  var VS_DB='junoview-versions';
  function vsLong(){return 1024;}   /* a picture shorter is left in the text */
  /* the key of one presentation's records: what followed 'dhist:' */
  function vsKey(name){
    return SCOPE+':'+(name||'untitled');
  }
  /* (ASCII classes only, and the same expression the file's packer cuts
     with: fszPacker, 60-saving-and-export.js) */
  function vsPicRe(){
    return /data:[A-Za-z0-9.+\/-]*(?:;[A-Za-z0-9.+=_-]+)*;base64,[A-Za-z0-9+\/=]*/g;
  }
  /* txt === t[0] + p[0] + t[1] + ... + p[n-1] + t[n] */
  function vsCut(txt){
    var t=[],p=[],last=0,m,re,T=vsLong();
    if(txt.length<=T||txt.indexOf('data:')<0) return {t:[txt],p:p};
    re=vsPicRe();
    while((m=re.exec(txt))){
      if(m[0].length<=T) continue;
      t.push(txt.slice(last,m.index));p.push(m[0]);
      last=m.index+m[0].length;
    }
    t.push(txt.slice(last));
    return {t:t,p:p};
  }
  var vsEncoder=null,vsDecoder=null;
  function vsBytes(s){
    if(!vsEncoder) vsEncoder=new TextEncoder();
    var b=vsEncoder.encode(s);
    /* a picture is ASCII, a byte a character; anything else is no
       picture of this store's */
    if(b.length!==s.length) throw new Error('not a picture');
    return b;
  }
  function vsStr(b){
    if(typeof b==='string') return b;
    if(!b||typeof b.byteLength!=='number') return null;
    if(!vsDecoder) vsDecoder=new TextDecoder();
    return vsDecoder.decode(b);
  }
  /* a piece of the text as the browser stores it smallest: a piece cut
     from a text held at two bytes a character is stored at two, whatever
     is in it -- made again from its bytes it is one byte a character */
  function vsFlat(s){
    if(s.length<16||/[^\x00-\x7f]/.test(s)) return s;
    try{
      if(!vsEncoder) vsEncoder=new TextEncoder();
      if(!vsDecoder) vsDecoder=new TextDecoder();
      var f=vsDecoder.decode(vsEncoder.encode(s));
      return f===s?f:s;
    }catch(e){return s;}
  }
  /* what text weighs as stored: a byte a character, two for a piece
     that holds anything outside ASCII */
  function vsWeigh(t){
    var n=0,i;
    for(i=0;i<t.length;i++)
      n+=t[i].length*(/[^\x00-\x7f]/.test(t[i])?2:1);
    return n;
  }
  function vsKindOf(s){
    return s.substr(5,6).toLowerCase()==='image/'?'i':'x';
  }
  function vsNameMake(s,hex){
    return vsKindOf(s)+s.length.toString(36)+'-'+hex;
  }
  /* the length of the picture a name names (0: no name of this store's) */
  function vsNameLen(nm){
    var m=/^[ix]([0-9a-z]+)-[0-9a-f]{64}$/.exec(String(nm||''));
    return m?parseInt(m[1],36):0;
  }
  function vsCanHash(){
    return typeof crypto!=='undefined'&&!!crypto&&!!crypto.subtle
      &&typeof crypto.subtle.digest==='function'
      &&typeof TextEncoder!=='undefined';
  }
  /* -> {n: the name, b: the bytes}, off the page's thread */
  function vsHash(s){
    var b;
    try{b=vsBytes(s);}catch(e){return Promise.reject(e);}
    return Promise.resolve(crypto.subtle.digest('SHA-256',b))
      .then(function(d){
        var u=new Uint8Array(d),hex='',i;
        for(i=0;i<u.length;i++) hex+=(u[i]<16?'0':'')+u[i].toString(16);
        return {n:vsNameMake(s,hex),b:b};
      });
  }
  /* the same name, made here and now: for the one picture a save meets
     that nobody has named yet (hfHas). 53d-html-box.js's SHA-256, which
     runs on the page's thread -- a picture of 3 MB is a tenth of a
     second, so never for a whole presentation */
  function vsNameNow(s){
    return vsNameMake(s,hbSha256(s));
  }

  /* ---- The pictures this page has named ----
     Naming a picture costs a hash of the whole picture, and the same
     pictures come round at every save. A picture named once is found
     again by its content: a short key (its length and five stretches,
     since the engine hashes a long string by its length alone) and then
     the whole string, compared on every hit.
     What is kept is the presentation's own string, never a piece of a
     version's text (which would keep that whole text alive), so the
     pictures of the presentation on screen cost nothing more. They are
     replaced each time the presentation is looked through (vsLearn). A
     presentation looked through for a file that is not on screen is a
     guest: its pictures are let go once the page has been quiet a while
     (vsKnownIdle). No decision rests on what is here: a picture not
     found is named again. */
  var vsKnownTab=null,vsKnownNames=null,vsKnownT=null;
  function vsKnownMake(){
    if(!vsKnownTab){vsKnownTab=new Map();vsKnownNames=new Map();}
    return vsKnownTab;
  }
  function vsKnownKey(s){
    var n=s.length,q=n>>2;
    return n+':'+s.substr(64,24)+s.substr(q,24)+s.substr(q*2,24)
      +s.substr(q*3,24)+s.substr(n-24,24);
  }
  function vsKnownGet(s){
    var row=vsKnownMake().get(vsKnownKey(s)),i;
    if(!row) return '';
    for(i=0;i<row.length;i++) if(row[i].s===s) return row[i].n;
    return '';
  }
  function vsKnownSet(s,name,guest){
    var tab=vsKnownMake(),k=vsKnownKey(s),row=tab.get(k),i;
    if(!row){row=[];tab.set(k,row);}
    for(i=0;i<row.length;i++) if(row[i].s===s){
      if(!guest) row[i].g=0;
      return;
    }
    row.push({s:s,n:name,g:guest?1:0});
    vsKnownNames.set(name,s);
  }
  /* the string of a picture this page has named, by its name */
  function vsKnownStr(name){
    vsKnownMake();
    return vsKnownNames.get(name)||'';
  }
  /* let go of every picture `keep` does not answer for */
  function vsKnownDrop(keep){
    var tab=vsKnownMake(),names=new Map();
    tab.forEach(function(row,k){
      var left=row.filter(keep);
      if(left.length) tab.set(k,left); else tab.delete(k);
      left.forEach(function(r){names.set(r.n,r.s);});
    });
    vsKnownNames=names;
  }
  /* the guests go, and what was readied for files that are not on screen
     (hfFiles), once nothing has asked for five minutes: a write of every
     file of a project readies them all first and writes them after */
  function vsKnownIdle(){
    if(vsKnownT) clearTimeout(vsKnownT);
    vsKnownT=setTimeout(function(){
      vsKnownT=null;
      vsKnownDrop(function(r){return !r.g;});
      if(typeof hfForget==='function') hfForget();
    },300000);
  }
  /* every picture in an object, each handed to fn as the string it is:
     the value itself where the value is one picture */
  function vsPicsIn(obj,fn){
    var stack=[obj],v,i,ks,T=vsLong();
    while(stack.length){
      v=stack.pop();
      if(typeof v==='string'){
        if(v.length>T) vsPicsOfStr(v,fn);
        continue;
      }
      if(!v||typeof v!=='object') continue;
      if(Array.isArray(v)){for(i=0;i<v.length;i++) stack.push(v[i]);}
      else {ks=Object.keys(v);
        for(i=0;i<ks.length;i++) stack.push(v[ks[i]]);}
    }
  }
  function vsPicsOfStr(v,fn){
    if(v.indexOf('data:')<0) return;
    /* a picture this page has named is not looked through again */
    if(vsKnownGet(v)){fn(v);return;}
    var re=vsPicRe(),m,T=vsLong();
    while((m=re.exec(v)))
      if(m[0].length>T) fn(m[0].length===v.length?v:m[0]);
  }
  /* the names of these pictures, in order: known ones as they are known,
     the rest hashed one after another. -> {names, bytes: name -> bytes of
     the ones hashed now}; rejects where a picture cannot be named */
  function vsNames(list){
    var names=[],bytes={};
    return vsSeq(list,function(s,i){
      var n=vsKnownGet(s);
      if(n){names[i]=n;return null;}
      if(!vsCanHash()) throw new Error('no hash');
      return vsHash(s).then(function(h){names[i]=h.n;bytes[h.n]=h.b;});
    }).then(function(){return {names:names,bytes:bytes};});
  }
  /* Look through a presentation: every picture in it is named, and found
     again from now on by its content. `own` is the presentation on
     screen (the caller, hfLoad, lets go of the pictures it no longer has
     once what replaces them is in place); otherwise it is a guest.
     Returns the names as a set, or null where they cannot be made. */
  function vsLearn(deck,own){
    var found=[];
    try{vsPicsIn(deck,function(s){found.push(s);});}
    catch(e){return Promise.resolve(null);}
    return vsNames(found).then(function(r){
      var set={};
      r.names.forEach(function(n){set[n]=1;});
      found.forEach(function(s,i){vsKnownSet(s,r.names[i],!own);});
      if(!own) vsKnownIdle();
      return set;
    },function(){return null;});
  }

  /* ---- A text, ready to be kept ----
     Returns {t, p, src, b, alt}: the pieces, the pictures' names, the
     string each picture is in the text (for the ones the store lacks),
     the bytes of the ones hashed now and, with `adopt` (a version from a
     file), the alt text of a placeholder picture, should this
     presentation's store not hold the picture the placeholder names
     (hfGoneRe). Or {w}: the text whole, where its pictures cannot be
     named. */
  function vsPack(txt,adopt){
    var c;
    try{c=vsCut(txt);}catch(e){return Promise.resolve({w:txt});}
    var pk={t:c.t,p:[],src:c.p,b:{},alt:[]};
    if(!c.p.length&&!adopt) return Promise.resolve(pk);
    return vsNames(c.p).then(function(r){
      pk.p=r.names;pk.b=r.bytes;
      return adopt?vsPackGone(pk):pk;
    },function(){return {w:txt};});
  }
  /* the placeholders in the text between the pictures, each made a
     picture this store may hold */
  function vsPackGone(pk){
    var t=[],p=[],src=[],alt=[];
    pk.t.forEach(function(piece,i){
      var re=hfGoneRe(),m,last=0;
      while((m=re.exec(piece))){
        t.push(piece.slice(last,m.index));
        p.push(m[1]);src.push(null);alt.push(m[0]);
        last=m.index+m[0].length;
      }
      t.push(piece.slice(last));
      if(i<pk.p.length){p.push(pk.p[i]);src.push(pk.src[i]);alt.push(null);}
    });
    return {t:t,p:p,src:src,b:pk.b,alt:alt};
  }
  /* is this text, cut and named, the stored version? Pieces against
     pieces: no text of 50 MB is made to find out */
  function vsSame(pk,rec,txt){
    var i;
    if(!rec) return false;
    if(typeof rec.w==='string') return rec.w===txt;
    if(pk.w!=null||!Array.isArray(rec.t)||!Array.isArray(rec.p)
       ||rec.p.length!==pk.p.length||rec.t.length!==pk.t.length)
      return false;
    for(i=0;i<rec.p.length;i++) if(rec.p[i]!==pk.p[i]) return false;
    for(i=0;i<rec.t.length;i++) if(rec.t[i]!==pk.t[i]) return false;
    return true;
  }

  /* ---- The database ---- */
  var vsConn=null;
  function vsDb(){
    if(vsConn) return vsConn;
    var p=new Promise(function(res,rej){
      var r,done=false;
      function fail(e){if(!done){done=true;rej(e);}}
      /* a blocked or wedged open must never leave the caller hanging */
      setTimeout(function(){fail(new Error('indexeddb timeout'));},8000);
      try{r=indexedDB.open(VS_DB,1);}catch(e){fail(e);return;}
      r.onupgradeneeded=function(){
        var db=r.result;
        ['index','versions','pictures'].forEach(function(n){
          try{if(!db.objectStoreNames.contains(n)) db.createObjectStore(n);}
          catch(e){}
        });
      };
      r.onsuccess=function(){
        if(done){try{r.result.close();}catch(e){}return;}
        done=true;res(r.result);
      };
      r.onerror=function(){fail(r.error);};
      r.onblocked=function(){fail(new Error('indexeddb blocked'));};
    });
    vsConn=p;
    p.then(function(db){
      function drop(){if(vsConn===p) vsConn=null;}
      db.onclose=drop;
      db.onversionchange=function(){drop();try{db.close();}catch(e){}};
    },function(){if(vsConn===p) vsConn=null;});
    return p;
  }
  /* every key of one presentation in a store */
  function vsRange(K){
    return IDBKeyRange.bound([K],[K,[]]);
  }
  /* One transaction over the three stores. fn(s) asks through s -- get,
     has, put, del, keys, wipe -- and each answers with a promise that
     settles inside the transaction, so a chain of them is one
     transaction as long as nothing else is waited for between two (no
     hash, no timer: have those in hand before). Resolves with what fn
     resolved once the transaction is durable; rejects, with nothing
     written, when fn rejects or the browser refuses (a full disk). */
  function vsTx(mode,fn){
    function run(db){
      return new Promise(function(res,rej){
        var t,out,failed=null;
        try{t=db.transaction(['index','versions','pictures'],mode);}
        catch(e){rej(e);return;}
        function ask(r){
          return new Promise(function(ok,no){
            r.onsuccess=function(){ok(r.result);};
            r.onerror=function(){no(r.error);};
          });
        }
        function st(n){return t.objectStore(n);}
        var s={
          get:function(n,k){return ask(st(n).get(k));},
          has:function(n,k){return ask(st(n).getKey(k)).then(function(v){
            return v!==undefined;});},
          put:function(n,k,v){return ask(st(n).put(v,k));},
          del:function(n,k){return ask(st(n).delete(k));},
          /* the last part of each key of K in a store (every key, whole,
             with no K) */
          keys:function(n,K){
            return ask(K===undefined?st(n).getAllKeys()
              :st(n).getAllKeys(vsRange(K))).then(function(ks){
              return K===undefined?ks:ks.map(function(k){return k[1];});});
          },
          all:function(n){return ask(st(n).getAll());},
          wipe:function(n,K){return ask(st(n).delete(vsRange(K)));}
        };
        t.oncomplete=function(){res(out);};
        t.onabort=function(){rej(failed||t.error||new Error('aborted'));};
        var p;
        try{p=Promise.resolve(fn(s));}catch(e){p=Promise.reject(e);}
        p.then(function(v){out=v;},function(e){
          failed=e||new Error('failed');
          try{t.abort();}catch(e2){rej(failed);}
        });
      });
    }
    return vsDb().then(run).catch(function(e){
      /* a kept connection the browser has since closed: open again, once */
      if(!(e&&e.name==='InvalidStateError')) throw e;
      vsConn=null;
      return vsDb().then(run);
    });
  }
  /* one after another */
  function vsSeq(list,fn){
    var i=0;
    function next(){
      if(i>=list.length) return Promise.resolve();
      var k=i++;
      return Promise.resolve(fn(list[k],k)).then(next);
    }
    return next();
  }
  function vsIndexNorm(v){
    var ok=v&&typeof v==='object'&&Array.isArray(v.ix);
    return {ix:ok?v.ix:[],
      ptr:(ok&&v.ptr&&typeof v.ptr==='object')?v.ptr:null,
      pv:(ok&&v.pv&&typeof v.pv==='object')?v.pv:{}};
  }
  /* {ix, ptr, pv} of one presentation, as stored */
  function vsIndex(K){
    return vsTx('readonly',function(s){
      return s.get('index',[K]);}).then(vsIndexNorm);
  }
  /* one version as stored -- {t, p} or {w} -- with no picture read */
  function vsRec(K,id){
    return vsTx('readonly',function(s){
      return s.get('versions',[K,id]);});
  }
  /* is the stored version `id` this text (`pk`: the text cut and named)?
     Read whole only where one of the two could not be cut */
  function vsIs(K,id,pk,txt){
    return vsRec(K,id).then(function(rec){
      if(!rec) return false;
      if(pk.w!=null&&typeof rec.w!=='string')
        return vsText(K,id).then(function(t){return t===txt;});
      return vsSame(pk,rec,txt);
    });
  }
  /* The text of a version, character for character what was stored: the
     pieces and the pictures between, each picture read once. */
  function vsText(K,id){
    return vsTx('readonly',function(s){
      return s.get('versions',[K,id]).then(function(rec){
        if(!rec) return null;
        if(typeof rec.w==='string') return rec.w;
        if(!Array.isArray(rec.t)||!Array.isArray(rec.p)
           ||rec.t.length!==rec.p.length+1) return null;
        var parts=[rec.t[0]],memo={};
        return vsSeq(rec.p,function(nm,i){
          var go=memo[nm]!==undefined?Promise.resolve(memo[nm])
            :s.get('pictures',[K,nm]).then(vsStr);
          return go.then(function(str){
            if(typeof str!=='string') throw new Error('a picture is gone');
            memo[nm]=str;
            parts.push(str,rec.t[i+1]);
          });
        }).then(function(){return parts.join('');});
      });
    });
  }
  /* the pictures the versions of `ix` name: from the index's own note of
     each, and from the version itself where the index has none */
  function vsNamed(s,K,ix,pv){
    var named={};
    return vsSeq(ix,function(e){
      var v=pv[e.id];
      if(v&&Array.isArray(v.p)){
        v.p.forEach(function(n){named[n]=1;});
        return null;
      }
      return s.get('versions',[K,e.id]).then(function(rec){
        if(rec&&Array.isArray(rec.p))
          rec.p.forEach(function(n){named[n]=1;});
      });
    }).then(function(){return named;});
  }
  /* every picture of K that no version of `ix` names goes */
  function vsSweep(s,K,ix,pv){
    return vsNamed(s,K,ix,pv).then(function(named){
      return s.keys('pictures',K).then(function(ks){
        return vsSeq(ks.filter(function(n){return !named[n];}),
          function(n){return s.del('pictures',[K,n]);});
      });
    });
  }
  /* one new version inside a transaction: its pictures, then itself.
     `have` the pictures K holds (a set, added to). The entry's `len` is
     the length of the text as it is kept. */
  function vsPutOne(s,K,x,have,pv){
    var pk=x.pk,id=x.e.id;
    if(pk.w!=null){
      pv[id]={p:[],b:vsWeigh([pk.w])};
      x.e.len=pk.w.length;
      return s.put('versions',[K,id],{w:pk.w});
    }
    var t=[vsFlat(pk.t[0])],p=[],len=pk.t[0].length;
    return vsSeq(pk.p,function(nm,i){
      var next=pk.t[i+1],b;
      if(have[nm]){
        p.push(nm);t.push(vsFlat(next));
        len+=vsNameLen(nm)+next.length;
        return null;
      }
      b=pk.b[nm]||(pk.src[i]!=null?vsBytes(pk.src[i]):null);
      if(b){
        have[nm]=1;
        p.push(nm);t.push(vsFlat(next));
        len+=b.length+next.length;
        return s.put('pictures',[K,nm],b);
      }
      /* a placeholder for a picture this store does not hold: the
         placeholder's own words stay in the text */
      if(pk.alt[i]==null) throw new Error('a picture is missing');
      t[t.length-1]=vsFlat(t[t.length-1]+pk.alt[i]+next);
      len+=pk.alt[i].length+next.length;
      return null;
    }).then(function(){
      pv[id]={p:p,b:vsWeigh(t)};
      x.e.len=len;
      return s.put('versions',[K,id],{t:t,p:p});
    });
  }
  /* Add versions to a presentation, in one transaction. `items` is
     [{e: the entry, pk: its text ready (vsPack)}]. `opt.sort` puts the
     list in order of time (versions from elsewhere: a file, the older
     form); `opt.ptr(ptr, byId)` gives where the presentation is
     afterwards (as it was, or none). The index is read inside the
     transaction, so another tab's version written since this page last
     looked is there. Eviction follows the rule every history follows
     (histEvict). Returns {ix, added, dropped}: the list as stored, the
     ids written and the ids that went. */
  function vsAdd(K,items,opt){
    opt=opt||{};
    return vsTx('readwrite',function(s){
      return s.get('index',[K]).then(function(v){
        var cur=vsIndexNorm(v),was={};
        cur.ix.forEach(function(e){was[e.id]=1;});
        var come=items.filter(function(x){return !was[x.e.id];});
        var next=cur.ix.concat(come.map(function(x){return x.e;}));
        if(opt.sort) next.sort(function(a,b){return a.at-b.at;});
        var drop=histEvict(next),gone={},byId={};
        drop.forEach(function(d){gone[d.id]=1;});
        come=come.filter(function(x){return !gone[x.e.id];});
        next.forEach(function(e){byId[e.id]=e;});
        var out={ix:next,added:come.map(function(x){return x.e.id;}),
          dropped:drop.map(function(d){return d.id;})};
        if(!come.length&&!drop.length&&!opt.ptr) return out;
        return s.keys('pictures',K).then(function(ks){
          var have={};
          ks.forEach(function(n){have[n]=1;});
          return vsSeq(come,function(x){
            return vsPutOne(s,K,x,have,cur.pv);});
        }).then(function(){
          drop.forEach(function(d){delete cur.pv[d.id];});
          var ptr=opt.ptr?opt.ptr(cur.ptr,byId):cur.ptr;
          return s.put('index',[K],{ix:next,ptr:ptr||null,pv:cur.pv});
        }).then(function(){
          return vsSeq(drop.filter(function(d){return was[d.id];}),
            function(d){return s.del('versions',[K,d.id]);});
        }).then(function(){
          return drop.some(function(d){return was[d.id];})
            ?vsSweep(s,K,next,cur.pv):null;
        }).then(function(){return out;});
      });
    });
  }
  /* change the index of a presentation in one transaction: fn(cur) edits
     {ix, ptr, pv} in place and says whether anything changed */
  function vsEdit(K,fn){
    return vsTx('readwrite',function(s){
      return s.get('index',[K]).then(function(v){
        var cur=vsIndexNorm(v);
        if(!fn(cur)) return false;
        return s.put('index',[K],{ix:cur.ix,ptr:cur.ptr||null,pv:cur.pv})
          .then(function(){return true;});
      });
    });
  }
  /* take versions out of a presentation: the index (their children
     joined to their parents, as eviction joins them), then the
     versions, then the pictures nobody names any more */
  function vsRemove(K,ids){
    var go={};
    ids.forEach(function(id){go[id]=1;});
    return vsTx('readwrite',function(s){
      return s.get('index',[K]).then(function(v){
        var cur=vsIndexNorm(v);
        var drop=cur.ix.filter(function(e){return go[e.id];});
        if(!drop.length) return 0;
        drop.forEach(function(d){
          cur.ix.forEach(function(e){
            if(e.p===d.id){if(d.p) e.p=d.p; else delete e.p;}});
        });
        cur.ix=cur.ix.filter(function(e){return !go[e.id];});
        drop.forEach(function(d){delete cur.pv[d.id];});
        if(cur.ptr&&go[cur.ptr.h]) cur.ptr=null;
        return s.put('index',[K],{ix:cur.ix,ptr:cur.ptr,pv:cur.pv})
          .then(function(){
            return vsSeq(drop,function(d){
              return s.del('versions',[K,d.id]);});
          }).then(function(){return vsSweep(s,K,cur.ix,cur.pv);})
          .then(function(){return drop.length;});
      });
    });
  }
  /* every record of a presentation goes */
  function vsDropAll(K){
    return vsTx('readwrite',function(s){
      return s.del('index',[K]).then(function(){
        return s.wipe('versions',K);
      }).then(function(){return s.wipe('pictures',K);});
    });
  }
  /* every record of a presentation, as stored, or null when it has no
     version... */
  function vsHold(K){
    return vsTx('readonly',function(s){
      return s.get('index',[K]).then(function(v){
        var had=vsIndexNorm(v);
        if(!had.ix.length) return null;
        return vsSeq(['versions','pictures'],function(n){
          had[n]={};
          return s.keys(n,K).then(function(ks){
            return vsSeq(ks,function(k){
              return s.get(n,[K,k]).then(function(r){had[n][k]=r;});});
          });
        }).then(function(){return had;});
      });
    });
  }
  /* ...and put back under the name K, unless that has versions by now */
  function vsPutBack(K,had){
    return vsTx('readwrite',function(s){
      return s.get('index',[K]).then(function(v){
        if(vsIndexNorm(v).ix.length) return false;
        return vsSeq(['versions','pictures'],function(n){
          return vsSeq(Object.keys(had[n]),function(k){
            return s.put(n,[K,k],had[n][k]);});
        }).then(function(){
          return s.put('index',[K],{ix:had.ix,ptr:had.ptr,pv:had.pv});
        }).then(function(){return true;});
      });
    });
  }
  /* the versions follow a presentation to its new name, pictures and
     all, in one transaction: what the new name held before goes */
  function vsRenameAll(K1,K2){
    return vsTx('readwrite',function(s){
      return s.get('index',[K1]).then(function(v){
        var cur=vsIndexNorm(v);
        if(!cur.ix.length) return false;
        return s.del('index',[K2]).then(function(){
          return s.wipe('versions',K2);
        }).then(function(){return s.wipe('pictures',K2);
        }).then(function(){return s.keys('pictures',K1);
        }).then(function(ks){
          return vsSeq(ks,function(n){
            return s.get('pictures',[K1,n]).then(function(b){
              return s.put('pictures',[K2,n],b);});
          });
        }).then(function(){
          return vsSeq(cur.ix,function(e){
            return s.get('versions',[K1,e.id]).then(function(rec){
              return rec?s.put('versions',[K2,e.id],rec):null;});
          });
        }).then(function(){
          return s.put('index',[K2],{ix:cur.ix,ptr:cur.ptr||null,pv:cur.pv});
        }).then(function(){return s.del('index',[K1]);
        }).then(function(){return s.wipe('versions',K1);
        }).then(function(){return s.wipe('pictures',K1);
        }).then(function(){return true;});
      });
    });
  }
  /* pictures of a presentation, read: {name: string} */
  function vsPics(K,names){
    var out={};
    if(!names.length) return Promise.resolve(out);
    return vsTx('readonly',function(s){
      return vsSeq(names,function(n){
        return s.get('pictures',[K,n]).then(function(b){
          var str=vsStr(b);
          if(typeof str==='string') out[n]=str;
        });
      }).then(function(){return out;});
    });
  }

  /* ---- Taking in the versions an older Junoview left ----
     Older builds kept a version as one record of the whole text: database
     'junoview', store 'handles', key dhist:<K>:<id>. The list is
     dhist:<K> and where the presentation is in it is ...:head. A tab of
     an older build can go on writing them, so the older form is read for
     ever: whenever this build looks at a presentation's versions
     (histIndexAt) it first takes in what lies under the older keys for
     that name (vsTake), one version at a time (vsMoveOne):
       the text is read, cut and named;
       the version is added to the list by its id, in order of time
       (vsAdd, one transaction: durable);
       the stored version is read back and compared with the older text,
       every piece and every picture (vsVerify);
       only then is the older record deleted.
     When no id of the older list is left, where the presentation was in
     the list is carried over as a file's is (hfAdopt), and the older list
     and its pointer go in one transaction that first checks the list
     still names nothing new (vsOldEnd); a version an older tab wrote
     meanwhile is taken in next time.
     Nothing is deleted that was not compared first. A version found over
     the limit on arrival is not kept, by the rule every history follows.
     A write the browser refuses (a full disk) stops the move with
     everything where it was, and File size says so. */
  var VS_OLD='dhist:';
  var vsMoveSt={};     /* K -> what this page knows of K's move */
  var vsMove={on:false,stop:false,err:'',moved:0,manual:false,
    bad:{},list:null,note:null};
  function vsMoveState(K){
    return vsMoveSt[K]||(vsMoveSt[K]={done:{},seen:{}});
  }
  /* an entry of the older list, as the plain fields an entry has */
  function vsEntCopy(e){
    var ent={};
    Object.keys(e).forEach(function(k){
      var x=e[k];
      if(/^(id|at|why|n|len|p|br|mk|nm)$/.test(k)
         &&(typeof x==='string'||typeof x==='number')) ent[k]=x;
    });
    if(typeof ent.at!=='number'||!isFinite(ent.at)) ent.at=0;
    return ent;
  }
  /* the stored version `id` against the text it was made from. With the
     text's own cut in hand (pk) the pieces are compared with the pieces
     and each picture's stored bytes with the picture in the text -- once
     a page for a picture (`seen`): a later version that names it was cut
     from its own text to that very name. Without, every piece and
     picture is read and laid against the text in turn. */
  function vsVerify(K,id,txt,pk,seen){
    return vsTx('readonly',function(s){
      return s.get('versions',[K,id]).then(function(rec){
        if(!rec) return false;
        if(typeof rec.w==='string') return rec.w===txt;
        if(!Array.isArray(rec.t)||!Array.isArray(rec.p)
           ||rec.t.length!==rec.p.length+1) return false;
        var ok=true,off=0,memo={};
        function lay(str){
          if(!ok) return;
          if(typeof str!=='string'||!txt.startsWith(str,off)) ok=false;
          else off+=str.length;
        }
        lay(rec.t[0]);
        return vsSeq(rec.p,function(nm,i){
          if(!ok) return null;
          var go;
          if(memo[nm]!==undefined) go=Promise.resolve(memo[nm]);
          else if(pk&&seen[nm]&&pk.p[i]===nm&&pk.src[i]!=null)
            /* compared once already; here still? */
            go=s.has('pictures',[K,nm]).then(function(y){
              return y?pk.src[i]:null;});
          else go=s.get('pictures',[K,nm]).then(vsStr);
          return go.then(function(str){
            memo[nm]=str;
            lay(str);
            if(ok) seen[nm]=1;
            lay(rec.t[i+1]);
          });
        }).then(function(){return ok&&off===txt.length;});
      });
    }).catch(function(){return false;});
  }
  /* the older list and its pointer go, in one transaction of the older
     database, if the list names nothing but what was taken in */
  function vsOldEnd(K,done){
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction('handles','readwrite'),os=t.objectStore('handles');
        var out=false,q=os.get(VS_OLD+K);
        q.onsuccess=function(){
          var ox=q.result;
          if(Array.isArray(ox)&&ox.some(function(e){
            return e&&typeof e.id==='string'&&!done[e.id];})) return;
          os.delete(VS_OLD+K+':head');
          os.delete(VS_OLD+K);
          out=true;
        };
        t.oncomplete=function(){res(out);};
        t.onerror=function(){rej(t.error);};
        t.onabort=function(){rej(t.error);};
      });
    });
  }
  /* a deleted presentation's versions of the older form go with it: the
     records its list names, the pointer, the list (what the build
     before this did for a deleted presentation) */
  function vsOldDrop(K){
    var okey=VS_OLD+K;
    return idbGet(okey).then(function(ox){
      return Promise.all((Array.isArray(ox)?ox:[]).map(function(e){
        return (e&&typeof e.id==='string')
          ?idbDel(okey+':'+e.id).catch(function(){}):null;
      })).then(function(){
        return idbDel(okey+':head').catch(function(){});
      }).then(function(){return idbDel(okey).catch(function(){});});
    }).catch(function(){});
  }
  /* every key of the older form, in order */
  function vsOldKeys(){
    return idbDo(function(db){
      return new Promise(function(res,rej){
        var t=db.transaction('handles','readonly');
        var q=t.objectStore('handles').getAllKeys(
          IDBKeyRange.bound(VS_OLD,VS_OLD+String.fromCharCode(65535)));
        q.onsuccess=function(){res(q.result||[]);};
        q.onerror=function(){rej(q.error);};
      });
    });
  }
  /* which of those keys are lists (-> their K): a key that is another
     key and ":head" or ":v..." is that list's pointer or version. Only
     when that other key is there: a presentation may itself be named
     like a version ("v2draft1"), and is a list. A pointer or version
     whose list is gone is listed too, and found to be no list
     (vsMoveOne: 'none') -- left alone. */
  function vsOldLists(keys){
    var set={},out=[];
    keys.forEach(function(k){set[k]=1;});
    keys.forEach(function(k){
      var at=k.lastIndexOf(':'),tail=k.slice(at+1),head=k.slice(0,at);
      if(at>VS_OLD.length&&(tail==='head'||/^v[0-9a-z]{6,24}$/.test(tail))
         &&set[head]) return;
      out.push(k.slice(VS_OLD.length));
    });
    return out;
  }
  /* an id for a version whose own id the list already has */
  function vsFreeId(ix,id){
    var have={},k=0,nid;
    ix.forEach(function(e){have[e.id]=1;});
    do{nid=(id+'x'+(k?k.toString(36):'')).slice(0,24);k++;}
    while(have[nid]&&k<2000);
    return nid;
  }
  /* One version of K moved (or the end of K's move). Returns 'none'
     (nothing of the older form), 'more' or 'done'. */
  function vsMoveOne(K){
    var st=vsMoveState(K),okey=VS_OLD+K;
    return idbGet(okey).then(function(ox){
      if(!Array.isArray(ox)) return 'none';
      var e=null,i;
      for(i=0;i<ox.length&&!e;i++)
        if(ox[i]&&typeof ox[i].id==='string'&&!st.done[ox[i].id]) e=ox[i];
      if(!e){
        /* where the presentation was in the list, then the list */
        return idbGet(okey+':head').catch(function(){return null;})
          .then(function(optr){
            if(!optr||typeof optr.h!=='string') return null;
            return vsEdit(K,function(cur){
              var byId={};
              cur.ix.forEach(function(x){byId[x.id]=x;});
              var mine=cur.ptr&&byId[cur.ptr.h],theirs=byId[optr.h];
              if(!theirs||(mine&&theirs.at<=mine.at)) return false;
              cur.ptr={h:theirs.id,
                br:typeof optr.br==='string'?optr.br:(theirs.br||'')};
              return true;
            });
          }).then(function(){return vsOldEnd(K,st.done);})
          .then(function(ended){
            if(ended){delete vsMoveSt[K];return 'done';}
            return 'more';
          });
      }
      return idbGet(okey+':'+e.id).then(function(txt){
        /* no text under the id: taken in before, or never readable */
        if(typeof txt!=='string'){st.done[e.id]=1;return 'more';}
        return vsMoveText(K,e,txt,st).then(function(){
          return idbDel(okey+':'+e.id);
        }).then(function(){
          st.done[e.id]=1;
          vsMove.moved++;
          return 'more';
        });
      });
    });
  }
  /* the text of one older version kept, and found identical; rejects
     (with everything where it was) when it is not */
  function vsMoveText(K,e,txt,st){
    return vsIndex(K).then(function(cur){
      var had=cur.ix.some(function(x){return x.id===e.id;});
      /* kept under this id already (a move cut short before the older
         record went): compared, piece by piece, with what is stored */
      if(had) return vsVerify(K,e.id,txt,null,st.seen).then(function(same){
        if(same) return true;
        /* another text under the same id: both are kept */
        var ent=vsEntCopy(e);
        ent.id=vsFreeId(cur.ix,e.id);
        return vsMoveNew(K,ent,txt,st);
      });
      return vsMoveNew(K,vsEntCopy(e),txt,st);
    });
  }
  function vsMoveNew(K,ent,txt,st){
    return vsPack(txt).then(function(pk){
      return vsAdd(K,[{e:ent,pk:pk}],{sort:true}).then(function(r){
        /* over the limit on arrival: not kept */
        if(r.dropped.indexOf(ent.id)>=0) return true;
        return vsVerify(K,ent.id,txt,pk.w!=null?null:pk,st.seen)
          .then(function(same){
            if(same) return true;
            return vsRemove(K,[ent.id]).catch(function(){})
              .then(function(){
                throw new Error('a moved version did not read back '
                  +'as it was written');
              });
          });
      });
    });
  }
  /* one step at a time across every tab of this browser, where the
     browser can say so (two tabs moving one version would each read
     50 MB to find the other had done it) */
  function vsLocked(fn,ifFree){
    var L=(typeof navigator!=='undefined')&&navigator.locks;
    if(!L||typeof L.request!=='function') return Promise.resolve().then(fn);
    return L.request('junoview-versions-move',ifFree?{ifAvailable:true}:{},
      function(lock){return lock===null?'busy':fn();});
  }
  /* Take in everything of the older form for K. One at a time for a K
     however many ask. Never rejects: a move that cannot go on leaves the
     rest where it is, and History shows what has come over. */
  var vsTaking={};
  function vsTake(K){
    if(vsTaking[K]) return vsTaking[K];
    var moved=vsMove.moved;
    var run=idbGet(VS_OLD+K).then(function(ox){
      if(!Array.isArray(ox)||vsMove.bad[K]) return false;
      function step(){
        return vsLocked(function(){return vsMoveOne(K);})
          .then(function(r){
            vsMoveSay();
            return r==='more'?vsBreath().then(step):true;
          });
      }
      return step();
    }).catch(function(e){
      vsMoveFail(K,e);
      return false;
    }).then(function(r){
      delete vsTaking[K];
      if(vsMove.moved!==moved) vsTakenRefresh(K);
      return r;
    });
    vsTaking[K]=run;
    return run;
  }
  /* versions came over for K after what a file of the presentation
     carries was made ready (a tab of an older build wrote them, or they
     were found after the page loaded): made ready again, or the next
     save would write the versions as they were before (hfFiles) */
  function vsTakenRefresh(K){
    if(typeof hfLoad!=='function') return;
    var names={};
    if(pres&&pres.name&&vsKey(pres.name)===K) names[pres.name]=1;
    Object.keys(hfFiles).forEach(function(nm){
      if(vsKey(nm)===K) names[nm]=1;});
    Object.keys(names).forEach(function(nm){hfLoad(nm);});
  }
  /* back to the page between two versions: a key pressed meanwhile is
     answered before the next 50 MB is read */
  function vsBreath(){
    return new Promise(function(res){setTimeout(res,0);});
  }
  function vsMoveFail(K,e){
    var full=!!(e&&(e.name==='QuotaExceededError'
      ||/quota/i.test(String(e.message||''))));
    vsMove.err=full?'full':'failed';
    vsMove.bad[K]=1;
    vsMoveSay();
  }
  function vsMoveSay(){
    if(typeof vsMove.note==='function'){
      try{vsMove.note();}catch(e){}
    }
  }
  /* the older lists of every presentation in this browser, whichever
     page or project wrote them: [K] */
  function vsOldAll(){
    return vsOldKeys().then(vsOldLists).catch(function(){return [];});
  }
  /* What is still in the older form: {decks, n, chars}. These are the
     versions the older lists name whose text is still under the older
     keys, and the characters the lists say those texts have. */
  function vsOldCount(){
    return vsOldKeys().then(function(keys){
      var set={},lists=vsOldLists(keys),out={decks:0,n:0,chars:0};
      keys.forEach(function(k){set[k]=1;});
      return vsSeq(lists,function(K){
        return idbGet(VS_OLD+K).then(function(ox){
          if(!Array.isArray(ox)) return;
          var n=0;
          ox.forEach(function(e){
            if(!e||typeof e.id!=='string'||!set[VS_OLD+K+':'+e.id]) return;
            n++;out.chars+=(+e.len||0);
          });
          if(n){out.decks++;out.n+=n;}
        }).catch(function(){});
      }).then(function(){return out;});
    }).catch(function(){return {decks:0,n:0,chars:0};});
  }

  /* ---- Every other presentation's, in the background ----
     The presentation on screen is taken in when it is first looked at.
     Every other list in this browser (any page's or project's, listed or
     not) is moved one version at a time while the page is visible,
     nobody has pressed a key or button for a few seconds, and no save is
     out. A step reads one text, and the page's own share of it is the
     read and the cut. A reload starts where the move stopped: what is
     left is what is still under the older keys. File size shows how much
     is left and has the button that moves it now, with its progress, and
     stops it. */
  var vsBusyAt=0,vsSaves=0,vsMoveT=null;
  function vsTouched(){vsBusyAt=Date.now();}
  /* a save that is out: counted in and out by the saves themselves */
  function vsSaveSeen(op){
    vsSaves++;
    Promise.resolve(op).then(null,function(){}).then(function(){vsSaves--;});
    return op;
  }
  function vsQuiet(){
    if(typeof document==='undefined') return true;
    if(document.visibilityState!=='visible') return false;
    if(Date.now()-vsBusyAt<4000) return false;
    if(vsSaves>0||(typeof projSaving!=='undefined'&&projSaving)) return false;
    if(typeof folderWriting==='object'&&folderWriting
       &&Object.keys(folderWriting).length) return false;
    try{if(document.querySelector(':active')) return false;}catch(e){}
    return true;
  }
  function vsMoveSoon(ms){
    if(vsMoveT) clearTimeout(vsMoveT);
    vsMoveT=setTimeout(function(){vsMoveT=null;vsMoveTick();},ms);
  }
  /* one step of the background move, then the next when the page is
     quiet again */
  function vsMoveTick(){
    if(vsMove.on||vsMove.err==='full') return;
    if(!vsQuiet()){vsMoveSoon(3000);return;}
    vsMove.on=true;
    vsMoveStep(true).then(function(more){
      vsMove.on=false;
      vsMoveSay();
      if(more) vsMoveSoon(600);
    });
  }
  /* -> whether anything is left to move. `polite`: gives way to another
     tab that is moving */
  function vsMoveStep(polite){
    var find=(vsMove.list&&vsMove.list.length)?Promise.resolve(vsMove.list)
      :vsOldAll().then(function(l){
        vsMove.list=l.filter(function(K){return !vsMove.bad[K];});
        return vsMove.list;});
    return find.then(function(list){
      if(!list.length) return false;
      var K=list[0];
      /* through the history's own queue: never across a version that is
         being written or read here */
      return histRun(function(){
        return vsLocked(function(){return vsMoveOne(K);},polite)
          .then(null,function(e){return {err:e||new Error('failed')};});
      }).then(function(r){
        if(r&&r.err){
          vsMoveFail(K,r.err);
          list.shift();
          return vsMove.err!=='full';
        }
        /* ('busy': another tab is moving; this one looks again later) */
        if(r==='done') vsTakenRefresh(K);
        if(r==='done'||r==='none') list.shift();
        return true;
      });
    }).catch(function(){return false;});
  }
  /* Move them now (File size's button): one step after another, whatever
     the page is doing, until none is left or Stop is pressed. */
  function vsMoveNow(){
    if(vsMove.manual) return Promise.resolve(false);
    vsMove.manual=true;vsMove.stop=false;vsMove.err='';vsMove.bad={};
    vsMove.list=null;
    if(vsMoveT){clearTimeout(vsMoveT);vsMoveT=null;}
    function wait(){
      /* the background step that is out ends first */
      return vsMove.on?new Promise(function(res){setTimeout(res,150);})
        .then(wait):Promise.resolve();
    }
    function step(){
      if(vsMove.stop) return Promise.resolve(false);
      return vsMoveStep(false).then(function(more){
        vsMoveSay();
        return more?vsBreath().then(step):false;
      });
    }
    return wait().then(step).then(function(){
      vsMove.manual=false;
      vsMoveSay();
      if(vsMove.err!=='full') vsMoveSoon(20000);
      return true;
    });
  }
  function vsMoveStop(){vsMove.stop=true;}
  function vsMoveBoot(){
    if(typeof indexedDB==='undefined') return;
    ['keydown','pointerdown','wheel'].forEach(function(ev){
      document.addEventListener(ev,vsTouched,{capture:true,passive:true});
    });
    document.addEventListener('pointermove',function(e){
      if(e.buttons) vsBusyAt=Date.now();
    },{capture:true,passive:true});
    vsBusyAt=Date.now();
    vsMoveSoon(20000);
  }

  /* ---- What this browser keeps, counted ----
     For File size. Counted from what is stored: every picture's key (its
     name holds its length, and a picture is stored a byte a character)
     and, from each presentation's index, the weight of each version's
     text as it was written. The browser's own estimate of the site is not
     used, because it lags behind a deletion. `name` is the presentation
     to count apart. Returns {mine:{n,bytes}, all:{n,bytes,decks},
     old:{n,chars,decks}}. */
  function vsCount(name){
    var K=vsKey(name),out={mine:{n:0,bytes:0},all:{n:0,bytes:0,decks:0},
      old:{n:0,chars:0,decks:0}};
    return vsTx('readonly',function(s){
      return s.keys('index').then(function(iks){
        return s.all('index').then(function(recs){
          recs.forEach(function(v,i){
            var cur=vsIndexNorm(v),k=iks[i]&&iks[i][0],b=0;
            if(!cur.ix.length) return;
            cur.ix.forEach(function(e){
              b+=(cur.pv[e.id]&&+cur.pv[e.id].b)||0;});
            out.all.n+=cur.ix.length;out.all.bytes+=b;out.all.decks++;
            if(k===K){out.mine.n=cur.ix.length;out.mine.bytes+=b;}
          });
          return s.keys('pictures');
        });
      }).then(function(pks){
        pks.forEach(function(k){
          var b=vsNameLen(k[1]);
          out.all.bytes+=b;
          if(k[0]===K) out.mine.bytes+=b;
        });
      });
    }).catch(function(){}).then(vsOldCount).then(function(old){
      out.old=old;
      return out;
    });
  }
  /* browser-verification hooks: the store as it is (by a presentation's
     key, vsKey), and the move */
  window.SemDeckVersions={
    key:vsKey,
    count:function(){return vsCount(pres&&pres.name);},
    index:function(K){return vsIndex(K);},
    text:function(K,id){return vsText(K,id);},
    rec:function(K,id){return vsRec(K,id);},
    pics:function(K){return vsTx('readonly',function(s){
      return s.keys('pictures',K);});},
    all:function(){return vsTx('readonly',function(s){
      return s.keys('index').then(function(a){
        return s.keys('versions').then(function(b){
          return s.keys('pictures').then(function(c){
            return {index:a,versions:b,pictures:c};});});});});},
    take:function(K){return vsTake(K);},
    move:function(){return vsMoveNow();},
    stop:vsMoveStop,
    state:function(){return {on:vsMove.on,manual:vsMove.manual,
      err:vsMove.err,moved:vsMove.moved,quiet:vsQuiet()};},
    /* the background move looks now (not: moves now -- the page has to
       be quiet) */
    tick:function(){vsMoveSoon(0);}
  };
