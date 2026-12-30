/* 48q2-mark-words.js: which words a mark is on, as they are typed in and as
   their box turns into other words.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The words a mark is on ----
     A mark's `t` counts the characters of its box (mkUnits, 48q), which have
     nothing between two paragraphs. Here a text is read with a MK_GAP there
     (mkRead), so that two words in two paragraphs are two words, and a place
     in one is a place in that string.

     In the step of its box that has its words where `t` says, a mark goes
     along with what is typed: it is on what is written in their place, and
     goes when they are deleted. In a step that says something else it is on
     the same words if they are there, or on those in their place (mkPut),
     and otherwise it is not seen until its own are back. */
  var MK_GAP='\u2029';
  function mkRead(u){
    return u.map(function(q){return (q.p?MK_GAP:'')+q.c;}).join('')
      .replace(/\xa0/g,' ');}
  /* PURE. ...of what a box keeps, where it has not been drawn */
  function mkRaw(txt){
    var t=String(txt||'').replace(/^\n+|\n+$/g,''),at=0,out='';
    texFind(t).forEach(function(f){out+=t.slice(at,f.at)+'\ufffc';at=f.end;});
    return (out+t.slice(at)).replace(/\n+/g,MK_GAP).replace(/\xa0/g,' ');
  }
  /* PURE. How many characters there are before place i */
  function mkCount(txt,i){return txt.slice(0,i).split(MK_GAP).join('').length;}
  /* PURE. The characters t[0] to t[1] as places, [from, to] */
  function mkIn(txt,t){
    function at(n){
      for(var i=0;i<txt.length;i++) if(txt.charAt(i)!==MK_GAP&&!n--) return i;
      return txt.length;
    }
    var b=t[1]>0?Math.min(txt.length,at(t[1]-1)+1):0;
    return [t[1]>t[0]?at(t[0]):b,b];
  }
  /* PURE. Is place i in the middle of a word? Never in a script that is
     written with no spaces. */
  var MK_LETTER=/[\p{L}\p{N}\p{M}]/u,MK_CLOSE=new RegExp('[\\p{sc=Han}'
    +'\\p{sc=Hiragana}\\p{sc=Katakana}\\p{sc=Thai}\\p{sc=Lao}\\p{sc=Khmer}'
    +'\\p{sc=Myanmar}]','u');
  function mkMid(txt,i){
    var a=txt.charAt(i-1),b=txt.charAt(i);
    return MK_LETTER.test(a)&&MK_LETTER.test(b)&&!MK_CLOSE.test(a+b);
  }
  /* PURE. The place nearest to `a` where the words `w` are, as whole words,
     or null. Only the first 60 characters of a mark's words are kept, and
     `long` is how many there are. */
  function mkSeek(txt,w,a,long){
    var re,m,b,best=null;
    if(!w) return null;
    re=new RegExp(w.split('').map(function(c){
      return c.replace(/[\\^$.*+?()[\]{}|\/-]/,'\\$&');}).join(MK_GAP+'?'),'g');
    while((m=re.exec(txt))){
      b=m.index+m[0].length;
      re.lastIndex=m.index+1;
      if(mkMid(txt,m.index)||w.length<60&&mkMid(txt,b)) continue;
      if(!best||Math.abs(m.index-a)<Math.abs(best[0]-a)) best=[m.index,
        w.length<60?b:Math.min(txt.length,Math.max(b,m.index+(long|0)))];
    }
    return best;
  }
  /* PURE. The one stretch `was` and `now` differ in: what was from p to e is
     from p to f */
  function mkEdit(was,now){
    var L=was.length,n=now.length,m=Math.min(L,n),p=0,q=0;
    while(p<m&&was.charAt(p)===now.charAt(p)) p++;
    while(q<m-p&&was.charAt(L-1-q)===now.charAt(n-1-q)) q++;
    return {p:p,e:L-q,f:n-q};
  }
  /* PURE. Where a to b of `was` is in `now` when nothing round it has
     changed, or nothing in it: [from, to, 1 if its end was typed over]. Null
     when the change is of some of it and of what is beside it. */
  function mkKept(was,now,a,b){
    var c=mkEdit(was,now),d=now.length-was.length;
    if(c.p>=b) return [a,b,0];
    if(c.e<=a) return [a+d,b+d,0];
    if(c.p>=a&&c.e<=b) return [a,b+d,c.e===b?1:0];
    /* (all of it, with the spaces beside it) */
    return c.p<=a&&c.e>=b&&!/\S/.test(was.slice(c.p,a)+was.slice(b,c.e))
      ?[c.p,c.f,1]:null;
  }
  /* PURE. The words of `now` in the place of a to b of `was`, going by the
     words beside them that are in both: [from, to], or null when there is no
     telling. Between a word and an end of the text, only as many as there
     were. */
  function mkPut(was,now,a,b){
    function words(t){
      var re=/\S+/g,out=[],m;
      while((m=re.exec(t))) out.push({a:m.index,b:m.index+m[0].length,
        w:m[0].toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu,'')
          ||m[0]});
      return out;
    }
    var X=words(was),Y=words(now),n=X.length,k=Y.length,T=[],with_={},i,j,r;
    var x0=-1,x1=-1,y0,y1;
    X.forEach(function(q,o){if(q.b>a&&q.a<b){if(x0<0) x0=o;x1=o;}});
    if(x0<0||!k||n*k>4e5) return null;
    /* the longest run of words that are in both, in order */
    for(i=n;i>=0;i--){
      T[i]=[];
      for(j=k;j>=0;j--) T[i][j]=i===n||j===k?0:X[i].w===Y[j].w
        ?T[i+1][j+1]+1:Math.max(T[i+1][j],T[i][j+1]);
    }
    for(i=j=0;i<n&&j<k;){
      if(X[i].w===Y[j].w&&T[i][j]===T[i+1][j+1]+1) with_[i++]=j++;
      else if(T[i+1][j]>=T[i][j+1]) i++; else j++;
    }
    if(x0&&with_[x0-1]==null||x1<n-1&&with_[x1+1]==null) return null;
    y0=x0?with_[x0-1]+1:0;y1=x1<n-1?with_[x1+1]-1:k-1;
    if(y1<y0||!x0!==(x1===n-1)&&y1-y0!==x1-x0) return null;
    r=[Y[y0].a,Y[y1].b];
    /* a full stop after them is not one of them, if it was not */
    j=prtTrim(was,a,b);
    return j[0]===a&&j[1]===b?prtTrim(now,r[0],r[1]):r;
  }
  /* PURE. Where the words from a to b of `was` are in `now`, the same text
     edited: [from, to, on], empty when they are gone. `w`: those words.
     `on`: what is typed next where they end goes on from what was typed over
     them, so it is theirs too; `hot`: it was so before. With no `was` they
     are looked for, and are where they were when they are not found. */
  function mkMoved(was,now,a,b,w,hot){
    var n=now.length,c,r,m;
    if(was==null)
      return (now.slice(a,b).split(MK_GAP).join('').slice(0,60)===w&&[a,b]
        ||mkSeek(now,w,a,b-a)||[Math.min(a,n),Math.min(b,n)]).concat(0);
    if(was===now) return [a,b,hot?1:0];
    c=mkEdit(was,now);
    if(c.p===c.e&&c.p>=b){
      if(hot&&!/\S/.test(was.slice(b,c.p))) return [a,c.f,1];
      /* letters on the end of a word are more of it */
      m=c.p===b&&b>a&&MK_LETTER.test(was.charAt(b-1))&&!mkMid(was,b)
        &&/^[\p{L}\p{N}\p{M}]+/u.exec(now.slice(c.p,c.f));
      if(m) return [a,b+m[0].length,0];
    }
    r=mkKept(was,now,a,b);
    if(r) return r;
    if(c.p<=a&&c.e>=b){
      r=mkSeek(now.slice(c.p,c.f),w,a-c.p,b-a);
      if(r) return [r[0]+c.p,r[1]+c.p,0];
    }
    r=mkPut(was,now,a,b);
    if(r) return r.concat(0);
    /* what replaced words from the middle of them on is theirs */
    return c.p>a&&c.p<b?[a,c.f,1]:c.e>a&&c.e<b
      ?[c.f,b+n-was.length,0]:[c.f,c.f,0];
  }
  /* What a box said when its marks were last put on it, by object: {st, n:
     its steps then and how many, by: {the step the words are of: them}} */
  var mkSaid=new WeakMap();
  /* the marks, and the focuses, that go on with what is typed (mkMoved) */
  var mkHot=new WeakSet();
  /* What the box `h` says as a layer has it, and what it said: {own: the
     step whose words those are, was: what that one said, or null, others:
     what the steps with other words say}. `now`: what it says; `live`: it is
     being typed in, which makes the words the lit step's own. */
  function mkTold(layer,h,now,live){
    var o=stpOf(h),said=mkSaid.get(o),n=chsOf(o).length,own=0,k,L;
    if(said&&(said.st!==o.states||said.n!==n)) said=null;
    function by(q){return said&&said.by[q]!=null?said.by[q]:null;}
    if(!n) return {own:0,was:by(0),others:[]};
    k=o!==h?stpNth(h):layer._stpOn&&layer._stpOn.get(o)||0;
    L=stpTexts(o);
    L.forEach(function(q){if(q[0]<=k) own=q[0];});
    if(live&&own<k&&by(own)!=null&&by(own)!==now) own=k;
    return {own:own,was:by(own),others:L.filter(function(q){
      return q[0]!==own;}).map(function(q){
        var t=by(q[0]);return t==null?mkRaw(q[1]):t;})};
  }
  function mkSay(layer,h,now,live){
    var own=mkTold(layer,h,now,live).own,o=stpOf(h),said=mkSaid.get(o),
      n=chsOf(o).length;
    if(!said||said.st!==o.states||said.n!==n)
      mkSaid.set(o,said={st:o.states,n:n,by:{}});
    said.by[own]=now;
  }
  /* Where the words of a mark (`m`: its t and w) are among the characters
     `u` of its box: [from, to, 1 if this is the step it was put on in], from
     and to the same when they were deleted, and null when they are not in
     this step. `write`: it is kept up with, `key` being the mark, or the
     focus, that has them. */
  function mkFind(layer,h,m,u,live,write,key){
    var now=mkRead(u),r=mkFindIn(mkTold(layer,h,now,live),m,now,mkHot.has(key)),
      at;
    if(!r) return null;
    if(write&&r[2]!=null){if(r[2]) mkHot.add(key); else mkHot.delete(key);}
    at=[mkCount(now,r[0]),mkCount(now,r[1])];
    if(r[2]==null) return at.concat(0);
    if(write){
      m.t=at.slice();
      m.w=mkText(u).slice(at[0],Math.min(at[1],at[0]+60));
    }
    return at.concat(1);
  }
  /* PURE. ...as places in `now`, what the box says. `T`: mkTold. The third
     is null in another step than its own, and otherwise whether what is
     typed next is its too (mkMoved). */
  function mkFindIn(T,m,now,hot){
    var src=null,at,r,from=T.was==null?now:T.was,t=[m.t[0]|0,m.t[1]|0],
      w=String(m.w||'').replace(/\xa0/g,' ');
    function has(x){
      var q=mkIn(x,t);
      return x.slice(q[0],q[1]).split(MK_GAP).join('').slice(0,60)===w;}
    if(w&&T.others.length){
      src=T.others.filter(has)[0];
      if(src==null&&!has(from)){
        src=T.others.filter(function(x){return mkSeek(x,w,0);})[0];
        if(src==null) return null;
      }
    }
    if(src!=null){
      at=has(src)?mkIn(src,t):mkSeek(src,w,t[0],t[1]-t[0]);
      r=mkSeek(now,w,at[0],at[1]-at[0])||mkKept(src,now,at[0],at[1])
        ||mkPut(src,now,at[0],at[1]);
    } else {
      at=mkIn(from,t);
      r=mkMoved(T.was,now,at[0],at[1],w,hot);
    }
    if(!r) return null;
    r=[r[0],r[1],src==null?r[2]|0:null];
    while(r[1]>r[0]&&/\s/.test(now.charAt(r[1]-1))) r[1]--;
    while(r[1]>r[0]&&/\s/.test(now.charAt(r[0]))) r[0]++;
    return src!=null&&r[1]<=r[0]?null:r;
  }
