/* 46c2-merge-rows.js holds what is different about one slide in two
   branches, as things to choose.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. Pairing and properties: 46c-slide-merge.js. */
  /* ---- WORDS, a passage at a time -----------------------------------------
     Three lists of lines (a text box's paragraphs, the lines of the notes):
     what is the same in all three stays, and each stretch between is one
     passage, changed by one branch, by the other, or by both. A stretch
     where each changed lines the other left alone is a passage for each:
     one changed a paragraph and the other the next, which is no conflict.
     It is told a line at a time where all three have as many lines, and
     not where a line was put in or taken out, which moves the rest. */
  function mgLcs(a,b){
    var n=a.length,m=b.length,s=0,e=0,out=[],i,j,k;
    while(s<n&&s<m&&a[s]===b[s]){out.push([s,s]);s++;}
    while(e<n-s&&e<m-s&&a[n-1-e]===b[m-1-e]) e++;
    var N=n-s-e,M=m-s-e;
    if(N>0&&M>0&&N*M<=4e6){
      var t=[];
      for(i=0;i<=N;i++) t.push(new Int32Array(M+1));
      for(i=N-1;i>=0;i--) for(j=M-1;j>=0;j--)
        t[i][j]=a[s+i]===b[s+j]?t[i+1][j+1]+1:Math.max(t[i+1][j],t[i][j+1]);
      for(i=0,j=0;i<N&&j<M;){
        if(a[s+i]===b[s+j]){out.push([s+i,s+j]);i++;j++;}
        else if(t[i+1][j]>=t[i][j+1]) i++; else j++;
      }
    }
    for(k=e;k>0;k--) out.push([n-k,m-k]);
    return out;
  }
  /* [{st, o:[from,to], a:[from,to], b:[from,to]}] over the three lists: st
     'same', 'mine' (only `a` changed it), 'theirs' (only `b`) or 'both'.
     `o` null: they share no version, and a difference is 'diff' */
  function mgDiff3(o,a,b){
    var none=!o;
    if(none) o=a;
    var ma={},mb={},out=[],io=0,ia=0,ib=0;
    mgLcs(o,a).forEach(function(p){ma[p[0]]=p[1];});
    mgLcs(o,b).forEach(function(p){mb[p[0]]=p[1];});
    function eq(x,xs,y,ys){
      if(xs[1]-xs[0]!==ys[1]-ys[0]) return false;
      for(var k=0;k<xs[1]-xs[0];k++)
        if(x[xs[0]+k]!==y[ys[0]+k]) return false;
      return true;
    }
    function lines(n){
      var l=[];
      for(var k=0;k<n;k++){
        var x=o[io+k],y=a[ia+k],z=b[ib+k];
        if(y!==z&&x!==y&&x!==z) return null;
        l.push({st:y===z?'same':x===y?'theirs':'mine',o:[io+k,io+k+1],
          a:[ia+k,ia+k+1],b:[ib+k,ib+k+1]});
      }
      return l;
    }
    function put(to,ta,tb){
      var O=[io,to],A=[ia,ta],B=[ib,tb],n=to-io;
      if(to>io||ta>ia||tb>ib){
        var st=eq(a,A,b,B)?'same':none?'diff':eq(o,O,a,A)?'theirs'
          :eq(o,O,b,B)?'mine':'both';
        out=out.concat((st==='both'&&ta-ia===n&&tb-ib===n&&lines(n))
          ||[{st:st,o:O,a:A,b:B}]);
      }
      io=to;ia=ta;ib=tb;
    }
    for(var i=0;i<o.length;i++){
      if(!mgHas(ma,i)||!mgHas(mb,i)) continue;
      put(i,ma[i],mb[i]);
      out.push({st:'same',o:[i,i+1],a:[ia,ia+1],b:[ib,ib+1]});
      io=i+1;ia++;ib++;
    }
    put(o.length,a.length,b.length);
    /* a run of one kind is one */
    return out.reduce(function(l,c){
      var p=l[l.length-1];
      if(p&&p.st===c.st){
        p.o[1]=c.o[1];p.a[1]=c.a[1];p.b[1]=c.b[1];
      } else l.push(c);
      return l;
    },[]);
  }
  /* a text box's paragraphs as lines, or null where its words are one thing
     (a box of several pages, Markdown, an equation, a references box, a
     list kept the older way) */
  function mgParas(a){
    if(!a||a.k!=='text'||a.md||a.maths||a.bib||(Array.isArray(a.pg)&&a.pg.length)
      ||a.list) return null;
    return parasOf(a,0);
  }
  function mgParaLine(p){return paraOpen(p)+(p.h||'');}
  function mgParasPlain(ps){
    return ps.map(function(p){
      return (p.list?(listIsOrdered(p.list)?'1. ':'• '):'')+paraPlain(p.h);
    }).join('\n');
  }

  /* ---- Everything different about one slide ----
     `c` is {bs, ms, ts}, the slide as the two parted, here and there (bs
     may be null: no version in common, or a slide both made). Returns
     {objs:[{key, r, st, rows}], slide: [rows], pairs, names}. A row is
     one thing to choose: {id, g, st, say, keys, ...}. Its st is 'theirs'
     (changed on the other branch), 'mine' (on this one alone), 'both' (a
     conflict) or 'diff' (nothing in common to tell by). An object's `st`
     is 'add' (only there), 'back' (deleted here, not there), 'del'
     (deleted there, not here), else ''. Its `clash` means deleted on one
     branch and changed on the other. */
  var MG_SLIDE_KEYS=[
    ['look','Background and layout',['bg','bgp','border','lay','layout','mast','page']],
    ['title','Title and subtitle',['title','sub','tprops','sprops']],
    ['when','Transition and timing',['trans','tdur','adv','advb','advc','goal',
      'narr']],
    ['opts','Slide settings',['label','opt','hide','cuts','hidden','lbl','rord']]];
  var MG_UNIT_SAY={font:'typeface and emphasis',textSize:'text size',
    textColor:'colour',textOpacity:'text opacity',textFx:'text effects',
    textAlign:'alignment',textSpace:'spacing and lists',boxFill:'fill',
    bgOpacity:'background opacity',border:'border or line',
    opacity:'opacity and blend',
    shadow:'shadow',corners:'corners',glow:'glow',softEdge:'soft edges',
    mirror:'reflection',
    picture:'picture corrections',crop:'crop',shape:'shape',
    align:'alignment',table:'table look',style:'named style',pen:'pen',
    fit:'AutoFit',colours:'code colours',place:'moved',size:'resized',
    turn:'turned or flipped',out:'how the object leaves',
    'in':'how the object arrives',motion:'movement',focus:'focus',
    path:'motion paths',step:'what the object turns into',
    page:'the clicks its pages turn on',
    lnk:'links to other objects',click:'click action',clone:'clone set',
    cap:'caption',note:'linked note',name:'name',alt:'alt text',
    dec:'decorative',lock:'lock',hide:'hidden',priv:'private',
    hoh:'what handouts show',lbl:'label',
    lockar:'aspect ratio lock',grp:'group',fold:'folder in Layers',
    folded:'what is collapsed',type:'chart type',wrap:'text wrapping',
    sync:'zoom together',slot:'place in the layout',book:'flip book buttons',
    made:'what it was made from',cols:'columns',inset:'space round the words',
    nowrap:'line wrapping',eqn:'equation number',flow:'running text',
    result:'what the code printed'};
  /* (a property with no name here is never shown by its key) */
  function mgUnitSay(u){
    return mgHas(MG_UNIT_SAY,u.u)?MG_UNIT_SAY[u.u]:'other settings';
  }
  /* a unit's property that one word says, and how its value reads */
  function mgUnitKey(u,from,to){
    var named={};
    if(u.g!=='look') return null;
    CH_FIELDS.forEach(function(p){named[p[0]]=p[1];});
    var k=u.keys.filter(function(p){
      return !mgSame(from[p],to[p])&&named[p];})[0];
    return k?[k,k==='size'?'text size':named[k]]:null;
  }
  function mgValSay(k,v,s){
    return k!=='size'?chVal(k,v):v==null?'default'
      :ptLabel(ptShow(sizePt(v,pageOf(s))));
  }
  /* "colour red → amber": what a unit's change is, where one value says it;
     and "colour amber", what it is on one side */
  function mgUnitFrom(u,from,to,s){
    var k=mgUnitKey(u,from,to);
    return !k?mgUnitSay(u):k[1]+' '+mgValSay(k[0],from[k[0]],s)+' → '
      +mgValSay(k[0],to[k[0]],s);
  }
  function mgUnitIs(u,from,to,s){
    var k=mgUnitKey(u,from,to);
    return k?k[1]+' '+mgValSay(k[0],to[k[0]],s):mgUnitSay(u);
  }
  function mgObjRows(r,names,c,key){
    var rows=[],U,by={};
    if(r.m.k!==r.t.k){
      /* a shape with words put in it, and the like: one thing to take */
      var kst=!r.b?'diff':mgAlike(r,'b','m',names)?'theirs'
        :mgAlike(r,'b','t',names)?'mine':'both';
      var now=chRole(r.t);
      return [{id:key+'/all/'+kst,g:'all',st:kst,
        say:'became '+(/^[aeiou]/i.test(now)?'an ':'a ')+now}];
    }
    U=mgUnits(r,names);
    var words=U['words.words'];
    if(words&&words.st!=='same'){
      var done=mgWordRows(r,key)||mgCellRows(r,key);
      if(done){rows=rows.concat(done);words=null;}
    }
    Object.keys(U).forEach(function(id){
      var u=U[id];
      if(u.st==='same'||(u.g==='words'&&!words)) return;
      /* both changed it: one to choose for each property */
      var rid=key+'/'+u.g+'/'+u.st+(u.st==='both'?'/'+u.u:'');
      var row=by[rid];
      if(!row){
        row=by[rid]={id:rid,g:u.g,st:u.st,keys:[],units:[]};
        rows.push(row);
      }
      row.keys=row.keys.concat(u.keys);
      row.units.push(u);
    });
    Object.keys(by).forEach(function(rid){
      var row=by[rid];
      if(row.g==='words'){
        var mk=mkOf(r.m),mt=mkOf(r.t);
        row.say=row.units.every(function(u){return u.u==='result';})
          ?mgUnitSay(row.units[0]):mk&&mt&&!mgSame(mk.p,mt.p)?'moved':'';
        row.whole=0;
        row.o=r.b?mgWordsOf(r.b):'';row.a=mgWordsOf(r.m);row.t=mgWordsOf(r.t);
        if(row.a===row.t){row.o=row.a=row.t='';}
        return;
      }
      row.say=row.units.map(function(u){
        return mgUnitFrom(u,r.m,r.t,c.ms);}).filter(function(x,i,l){
          return l.indexOf(x)===i;}).join(', ');
    });
    return rows.sort(function(x,y){
      return MG_ORDER.indexOf(x.g)-MG_ORDER.indexOf(y.g);});
  }
  /* the words an object says, or a mark is on, for a person to read beside
     another's */
  function mgWordsOf(a){
    if(!a) return '';
    if(mkOf(a)) return a.mk.t?String(a.mk.w||''):'';
    if(a.k==='text') return a.bib?'':plainOf(String(a.html||esc(a.text||''))
      .replace(/<\/p>(?=<p)/gi,'\n').replace(/<br\s*\/?>/gi,'\n'));
    if(a.k==='code') return String(a.text||'');
    if(a.k==='html') return String(a.html||'').slice(0,600);
    if(a.k==='web') return String(a.url||'');
    if(a.k==='table') return (a.rows||[]).map(function(r){
      return (Array.isArray(r)?r:[]).join('\t');}).join('\n');
    if(a.k==='chart') return (a.series||[]).map(function(s){
      return (s&&s.name||'series')+': '+((s&&s.ys)||[]).join(', ');})
      .concat(chsGroups(a).map(function(g){
        var k=g[g.length-1]+1;
        return 'Step '+chsNo(a,k)+': '+chsSay(a,k);}),
        a.gen?String(a.gen.src||''):[]).join('\n');
    return '';
  }
  /* a text box's words, a passage to a row */
  function mgWordRows(r,key){
    var P={b:r.b?mgParas(r.b):null,m:mgParas(r.m),t:mgParas(r.t)};
    if(!P.m||!P.t||(r.b&&!P.b)) return null;
    var ch=mgDiff3(P.b&&P.b.map(mgParaLine),P.m.map(mgParaLine),
      P.t.map(mgParaLine)),out=[];
    ch.forEach(function(x,n){
      if(x.st==='same') return;
      var cut=function(w,a){return P[w]?P[w].slice(a[0],a[1]):[];};
      var A=mgParasPlain(cut('m',x.a)),B=mgParasPlain(cut('t',x.b));
      out.push({id:key+'/words/'+n,g:'words',st:x.st,chunk:n,
        o:mgParasPlain(cut('b',x.o)),a:A,t:B,
        say:A===B?'formatting of the words':''});
    });
    return out.length?out:null;
  }
  /* a table's cells, where all the sides have the same rows and columns */
  function mgCellRows(r,key){
    if(r.m.k!=='table') return null;
    function dim(a){
      var R=a&&a.rows;
      if(!Array.isArray(R)||!R.length) return '';
      var n=(R[0]||[]).length;
      return R.every(function(x){return Array.isArray(x)&&x.length===n;})
        ?R.length+'x'+n:'';
    }
    var d=dim(r.m);
    if(!d||d!==dim(r.t)||(r.b&&d!==dim(r.b))) return null;
    var rest=['b','m','t'].map(function(w){
      var o={};
      Object.keys(r[w]||{}).forEach(function(p){
        var g=mgGroupOf(p,'table');
        if(g&&g[0]==='words'&&p!=='rows') o[p]=r[w][p];});
      return o;
    });
    if(!mgSame(rest[1],rest[2])) return null;
    var got={theirs:[],mine:[],both:[],diff:[]},out=[];
    r.m.rows.forEach(function(R,i){R.forEach(function(v,j){
      var t=r.t.rows[i][j],b=r.b?r.b.rows[i][j]:null;
      if(String(v)===String(t)) return;
      got[!r.b?'diff':String(b)===String(v)?'theirs'
        :String(b)===String(t)?'mine':'both'].push([i,j]);
    });});
    function say(a,L){
      return L.map(function(p){return a.rows[p[0]][p[1]];}).join('\n');}
    ['theirs','mine','diff'].forEach(function(st){
      var L=got[st];
      if(!L.length) return;
      out.push({id:key+'/cells/'+st,g:'words',st:st,cells:L,
        o:r.b?say(r.b,L):'',a:say(r.m,L),t:say(r.t,L),
        say:L.length+' cell'+(L.length===1?'':'s')});
    });
    got.both.forEach(function(p){
      out.push({id:key+'/cells/both/'+p.join('.'),g:'words',st:'both',cells:[p],
        o:say(r.b,[p]),a:say(r.m,[p]),t:say(r.t,[p]),
        say:'row '+(p[0]+1)+', column '+(p[1]+1)});
    });
    return out.length?out:null;
  }
  /* what the sides are compared by: {pair: an index -> the pair it is of,
     rank: an index -> {claim: its click's place among the clicks that every
     side has}}, for each side */
  function mgNames(pairs,c){
    var n={b:{pair:{},rank:{}},m:{pair:{},rank:{}},t:{pair:{},rank:{}}};
    pairs.forEach(function(r,i){
      ['b','m','t'].forEach(function(w){
        if(r[w+'i']>=0) n[w].pair[r[w+'i']]='p'+i;});
    });
    var tl={},seen={},sides=0,keep=pres;
    function claim(cl){
      return /^(p|path|focus|page|step)$/.test(cl.k)?cl.k+':'+cl.j
        :cl.k;}
    [['b','bs','base'],['m','ms','mine'],['t','ts','theirs']].forEach(
      function(w){
        if(!c[w[1]]) return;
        sides++;
        try{
          pres=c[w[2]]||pres;
          tl[w[0]]=timelineOf(c[w[1]]);
        }catch(e){tl[w[0]]=[];}finally{pres=keep;}
        tl[w[0]].forEach(function(k){k.forEach(function(cl){
          var id=n[w[0]].pair[cl.i]+'/'+claim(cl);
          seen[id]=(seen[id]||0)+1;});});
      });
    Object.keys(tl).forEach(function(w){
      var at=0;
      tl[w].forEach(function(k){
        var sh=k.filter(function(cl){
          return seen[n[w].pair[cl.i]+'/'+claim(cl)]===sides;});
        if(!sh.length) return;
        at++;
        sh.forEach(function(cl){
          var R=n[w].rank[cl.i]||(n[w].rank[cl.i]={});
          R[claim(cl)]=at;
          if(cl.k==='p'&&cl.j===0) R['in']=at;
        });
      });
    });
    return n;
  }
  function mgCompare(c){
    var out={objs:[],slide:[],pairs:[],conflicts:0,take:0};
    if(!c.ms||!c.ts) return out;
    var bs=c.bs||null;
    var pairs=mgPairs(bs?(bs.annots||[]):null,c.ms.annots||[],c.ts.annots||[]);
    var names=mgNames(pairs,c);
    out.pairs=pairs;
    pairs.forEach(function(r){
      var key=mgKey(r),o={key:key,r:r,st:'',rows:[],clash:false};
      if(r.m&&r.t) o.rows=mgObjRows(r,names,c,key);
      else if(r.t){
        o.st=r.b?'back':'add';
        o.clash=!!(r.b&&!mgAlike(r,'b','t',names));
      } else if(r.m&&r.b){
        o.st='del';
        o.clash=!mgAlike(r,'b','m',names);
      } else if(r.m&&!bs){
        /* nothing in common to tell by: it may have been deleted there */
        o.st='del';
      } else return;                       /* only here: nothing to take */
      if(o.st) o.rows=[{id:key+'/'+o.st,g:'all',whole:o.st,say:'',
        st:o.clash?'both':o.st==='back'?'mine':bs?'theirs':'diff'}];
      if(o.rows.length) out.objs.push(o);
    });
    MG_SLIDE_KEYS.forEach(function(g){
      var keys=g[2].filter(function(k){return !mgSame(c.ms[k],c.ts[k]);});
      ['both','theirs','mine','diff'].forEach(function(st){
        var ks=keys.filter(function(k){
          var s=!bs?'diff':mgSame(bs[k],c.ms[k])?'theirs'
            :mgSame(bs[k],c.ts[k])?'mine':'both';
          return s===st;});
        if(ks.length) out.slide.push({id:'slide/'+g[0]+'/'+st,g:g[0],st:st,
          keys:ks,name:g[1],say:mgSlideSay(ks)});
      });
    });
    var N=function(s){return s&&s.notes?String(s.notes).split('\n'):[];};
    mgDiff3(bs?N(bs):null,N(c.ms),N(c.ts)).forEach(function(x,n){
      if(x.st==='same') return;
      var cut=function(s,a){return N(s).slice(a[0],a[1]).join('\n');};
      out.slide.push({id:'slide/notes/'+n,g:'notes',st:x.st,chunk:n,
        name:'Speaker notes',say:'',o:bs?cut(bs,x.o):'',a:cut(c.ms,x.a),
        t:cut(c.ts,x.b)});
    });
    var cms=mgCmts(c.ms,c.ts,bs);
    if(cms.length) out.slide.push(mgCmtRow(cms,bs));
    out.slide=out.slide.concat(mgGrpRows(c,pairs));
    var ord=mgOrderState(c,pairs);
    if(ord) out.slide.push({id:'slide/order',g:'order',st:ord,
      name:'Order of the objects',say:'front to back'});
    [].concat.apply([],out.objs.map(function(o){return o.rows;}))
      .concat(out.slide).forEach(function(w){
        if(w.st==='both') out.conflicts++;
        else if(w.st!=='mine') out.take++;
      });
    return out;
  }
  function mgSlideSay(ks){
    var w={bg:'background',border:'border',lay:'layout',layout:'layout',
      mast:'master',page:'page size',trans:'transition',tdur:'transition length',
      adv:'timing',advb:'timing',advc:'timing',goal:'target time',
      narr:'recorded narration',label:'name',opt:'optional',hide:'hidden',
      cuts:'custom shows',hidden:'code trail',lbl:'label',
      rord:'reading order',title:'title',sub:'subtitle',tprops:'title look',
      sprops:'subtitle look'};
    var out=[];
    ks.forEach(function(k){if(out.indexOf(w[k]||k)<0) out.push(w[k]||k);});
    return out.join(', ');
  }
  /* The replies of a comment there that are not here: [{q, old}], `old` the
     reply here whose words were changed there since. */
  function mgReplies(m,x){
    var M=(m.re||[]).slice(),out=[];
    function take(q,like){
      for(var i=0;i<M.length;i++)
        if(M[i].t===q.t&&like(M[i])) return M.splice(i,1)[0];
      return null;
    }
    (x.re||[]).filter(function(q){
      return !take(q,function(y){return y.text===q.text;});
    }).forEach(function(q){
      var y=take(q,function(z){return z.ed||q.ed;});
      if(!y||(q.ed||0)>(y.ed||0)) out.push({q:q,old:y});
    });
    return out;
  }
  /* What the other branch did to the comments, for this one to take: [{x, m,
     how}], `x` the comment there, `m` the one here, `how` what was done:
     'new', 're' (answered), 'done' (marked done, or opened again), 'ed' (its
     words) and 'del'. One deleted here since is not brought back, one
     touched here since is not deleted, and of words both changed the later
     stand. */
  function mgCmts(ms,ts,bs){
    function by(s){
      var o={};
      ((s&&s.comments)||[]).forEach(function(x){if(x&&x.id) o[x.id]=x;});
      return o;
    }
    var M=by(ms),T=by(ts),B=by(bs),out=[];
    Object.keys(T).forEach(function(id){
      var x=T[id],m=M[id],b=B[id],how=[];
      if(!m){if(!b) out.push({x:x,m:null,how:['new']});return;}
      if(mgReplies(m,x).length) how.push('re');
      if(!x.done!==!m.done&&(b?!b.done===!m.done:x.done)) how.push('done');
      if(x.text!==m.text&&((b&&b.text===m.text)||(x.ed||0)>(m.ed||0)))
        how.push('ed');
      if(how.length) out.push({x:x,m:m,how:how});
    });
    Object.keys(M).forEach(function(id){
      if(B[id]&&!T[id]&&mgSame(B[id],M[id]))
        out.push({x:null,m:M[id],how:['del']});});
    return out;
  }
  function mgCmtRow(cms,bs){
    var n={},a=[],t=[];
    function add(k){n[k]=(n[k]||0)+1;}
    cms.forEach(function(q){
      q.how.forEach(function(h){
        add(h!=='done'?h:q.x.done?'done':'open');});
      /* the words of each, as they are here and there */
      if(q.m&&q.how.join()!=='re') a.push(q.m.text);
      if(q.x&&q.how.join()!=='re') t.push(q.x.text);
      if(q.m&&q.x) mgReplies(q.m,q.x).forEach(function(r){
        if(r.old) a.push(r.old.text);
        t.push(r.q.text);});
    });
    return {id:'slide/comments',g:'comments',st:bs?'theirs':'diff',
      name:'Comments',o:'',a:a.join('\n'),t:t.join('\n'),
      say:[['new',function(k){return k+' comment'+(k===1?'':'s');}],
        ['re',function(k){return k+' answered';}],
        ['done',function(k){return k+' marked done';}],
        ['open',function(k){return k+' opened again';}],
        ['ed',function(k){return k+' reworded';}],
        ['del',function(k){return k+' deleted';}]].filter(function(w){
          return n[w[0]];}).map(function(w){return w[1](n[w[0]]);})
        .join(', ')};
  }
  /* The names and colours of groups (s.grpmeta), of the groups both have: a
     group there is the one here that an object of the two is in. A row's
     `grps`: [[its number there, its number here]]. */
  function mgGrpRows(c,pairs){
    var to={},rows={};
    function meta(s,g){
      var m=(g!=null&&s&&s.grpmeta&&s.grpmeta[g])||{};
      return {name:m.name||'',color:m.color||''};
    }
    pairs.forEach(function(r){
      if(!r.m||!r.t||typeof r.m.grp!=='number'||typeof r.t.grp!=='number'
         ||to[r.t.grp]) return;
      to[r.t.grp]=1;
      var M=meta(c.ms,r.m.grp),T=meta(c.ts,r.t.grp),
        B=r.b&&r.b.grp!=null?meta(c.bs,r.b.grp):null;
      if(mgSame(M,T)) return;
      var st=!B?'diff':mgSame(B,M)?'theirs':mgSame(B,T)?'mine':'both';
      var w=rows[st]||(rows[st]={id:'slide/groups/'+st,g:'groups',st:st,
        name:'Groups',grps:[],o:'',a:[],t:[],say:''});
      w.grps.push([r.t.grp,r.m.grp]);
      w.a.push(M.name||'Group '+r.m.grp);w.t.push(T.name||'Group '+r.m.grp);
      if(M.color!==T.color) w.say='names and colours';
      else if(!w.say) w.say='names';
    });
    return Object.keys(rows).map(function(st){
      var w=rows[st];
      w.a=w.a.join('\n');w.t=w.t.join('\n');
      return w;});
  }
  /* did the objects both have change order, and on which branch */
  function mgOrderState(c,pairs){
    var both=pairs.filter(function(r){return r.m&&r.t;});
    function ord(k){
      return both.map(function(r){return pairs.indexOf(r);})
        .sort(function(x,y){return pairs[x][k]-pairs[y][k];}).join(',');
    }
    var M=ord('mi'),T=ord('ti');
    if(M===T) return '';
    if(!c.bs||both.some(function(r){return r.bi<0;})) return 'diff';
    var B=ord('bi');
    return B===M?'theirs':B===T?'mine':'both';
  }
