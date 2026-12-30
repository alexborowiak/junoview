/* 46c3-merge-make.js holds the slide that two branches' work makes, from
   what was chosen.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. What is different: 46c2-merge-rows.js. */
  /* ---- The slide, made ----
     Nothing here changes a deck: `c` is {base, mine, theirs, bs, ms, ts,
     mi, ti} and the result is a slide of its own, with what was taken
     counted. `pick` is {row id: 'take' | 'both'} ('both' of a passage of
     words keeps the two, one under the other), or {whole: 1}, the other
     branch's slide.

     What is taken brings what holds on to it: a build is put among this
     slide's clicks where it was among the other's (mgBuilds), a tied line
     end finds its object again by what the object is and not by its
     number (mgTies), and likewise a caption its figure, a group its
     members, a comment the object it is pinned to, a link both its ends
     (mgLinks). */
  function mgPicked(pick,id){return pick[id]==='take'||pick[id]==='both';}
  function mgEntries(c,cmp,pick,s){
    var list=[],mine={};
    cmp.objs.forEach(function(o){mine[cmp.pairs.indexOf(o.r)]=o;});
    cmp.pairs.forEach(function(r,n){
      if(r.mi<0) return;
      var o=mine[n];
      if(o&&o.st==='del'&&mgPicked(pick,o.rows[0].id)) return;
      list.push({r:r,o:s.annots[r.mi],src:'m',got:0,mi:r.mi});
    });
    list.sort(function(a,b){return a.mi-b.mi;});
    /* what only the other has, after the object it follows there */
    cmp.pairs.filter(function(r){return r.mi<0&&r.ti>=0;})
      .sort(function(a,b){return a.ti-b.ti;}).forEach(function(r){
        var o=mine[cmp.pairs.indexOf(r)];
        if(!o||!mgPicked(pick,o.rows[0].id)) return;
        var at=-1;
        for(var k=r.ti-1;k>=0&&at<0;k--)
          list.forEach(function(e,i){if(e.r.ti===k) at=i;});
        list.splice(at+1,0,{r:r,o:deep(r.t),src:'t',got:1});
      });
    /* and in the other's order, the places the two share */
    if(cmp.slide.some(function(w){
      return w.g==='order'&&mgPicked(pick,w.id);})){
      var sh=list.filter(function(e){return e.r.ti>=0;}),
        to=sh.slice().sort(function(a,b){return a.r.ti-b.r.ti;}),j=0;
      list=list.map(function(e){return e.r.ti>=0?to[j++]:e;});
    }
    return list;
  }
  function mgTakeKeys(o,t,keys){
    keys.forEach(function(p){
      if(t[p]===undefined) delete o[p];
      else o[p]=(t[p]&&typeof t[p]==='object')?deep(t[p]):t[p];
    });
  }
  /* every way there is of being on a click */
  function mgAllBuilds(){
    return {'in':1,out:1,focus:1,path:1,page:1,step:1};}
  function mgTakeRow(e,w,how){
    var o=e.o,t=e.r.t;
    e.got++;
    if(w.g==='all'){
      var keep=o.oid;
      e.o=deep(t);if(keep) e.o.oid=keep;
      e.src='t';e.grpT=1;e.ties='t';e.anim=mgAllBuilds();
      return;
    }
    if(w.cells){
      w.cells.forEach(function(p){o.rows[p[0]][p[1]]=t.rows[p[0]][p[1]];});
      return;
    }
    if(w.chunk!=null){
      (e.words=e.words||{})[w.chunk]=how;
      return;
    }
    /* a mark comes as it is drawn there, which it is not compared by
       (mgBare); how thick a highlighter is goes by what it is on */
    if(w.keys.indexOf('mk')>=0) mgTakeKeys(o,t,['x','y','w','h','rot','pts',
      'pw','more'].concat([o,t].some(function(a){
        return a.mk&&a.mk.f==='hl';})?['sw','brush']:[]));
    mgTakeKeys(o,t,w.keys);
    if(w.keys.indexOf('c1')>=0||w.keys.indexOf('c2')>=0) e.ties='t';
    if(w.keys.indexOf('grp')>=0) e.grpT=1;
    if(w.keys.indexOf('states')>=0) (e.anim=e.anim||{}).step=1;
    if(w.g==='anim') w.units.forEach(function(u){
      (e.anim=e.anim||{})[u.u]=1;});
    if(w.g==='links') e.links='t';
  }
  /* a box's words, its passages as they were chosen */
  function mgWordsMake(e){
    var P={b:e.r.b?mgParas(e.r.b):null,m:mgParas(e.r.m),t:mgParas(e.r.t)},ps=[];
    mgDiff3(P.b&&P.b.map(mgParaLine),P.m.map(mgParaLine),P.t.map(mgParaLine))
      .forEach(function(x,n){
        var how=e.words[n]||'keep';
        if(how!=='take') ps=ps.concat(P.m.slice(x.a[0],x.a[1]));
        if(how!=='keep'&&x.st!=='same') ps=ps.concat(P.t.slice(x.b[0],x.b[1]));
      });
    parasStore(e.o,0,ps);
    if(String(e.o.text||'').trim()) delete e.o.ph;
    else if(e.r.t.ph) e.o.ph=e.r.t.ph;
  }
  /* A mark, or a focus, on words of box `e` is on the same ones as on the
     other branch when the box now says just what it does there. With
     passages of both it finds its words itself (48q2 mkFind). */
  function mgOnWords(list,e){
    var o=e.o,t=e.r&&e.r.t,say=mgWordsOf(o);
    if(e.src!=='m'||o.k!=='text'||!t||say===mgWordsOf(e.r.m)
       ||say!==mgWordsOf(t)) return;
    if(o.focus&&t.focus&&mgSame(mgBare(o).focus,mgBare(t).focus))
      o.focus=deep(t.focus);
    list.forEach(function(x){
      var m=mkOf(x.o),n=mkOf(x.r&&x.r.t);
      if(!m||!n||!m.t||!n.t||m.w!==n.w||mkIds(m).indexOf(o.oid)<0) return;
      m.t=n.t.slice();
      if(n.k) m.k=n.k; else delete m.k;
    });
  }
  function mgMake(c,cmp,pick){
    if(pick.whole) return mgMakeWhole(c,cmp);
    var s=deep(c.ms),took=0;
    s.annots=s.annots||[];
    var list=mgEntries(c,cmp,pick,s),by={};
    list.forEach(function(e){by[mgKey(e.r)]=e;});
    cmp.objs.forEach(function(o){
      o.rows.forEach(function(w){
        if(!mgPicked(pick,w.id)) return;
        took++;
        var e=by[o.key];
        if(e&&!o.st) mgTakeRow(e,w,pick[w.id]);
      });
    });
    list.forEach(function(e){if(e.words) mgWordsMake(e);});
    mgOids(list);
    list.forEach(function(e){mgOnWords(list,e);});
    s.annots=list.map(function(e){return e.o;});
    cmp.slide.forEach(function(w){
      if(!mgPicked(pick,w.id)) return;
      took++;
      if(w.keys) mgTakeKeys(s,c.ts,w.keys);
    });
    if(cmp.slide.some(function(w){return w.g==='notes'&&mgPicked(pick,w.id);})){
      var N=function(x){return x&&x.notes?String(x.notes).split('\n'):[];},
        M=N(c.ms),T=N(c.ts),ls=[];
      mgDiff3(c.bs?N(c.bs):null,M,T).forEach(function(x,n){
        var how=pick['slide/notes/'+n]||'keep';
        if(how!=='take') ls=ls.concat(M.slice(x.a[0],x.a[1]));
        if(how!=='keep'&&x.st!=='same') ls=ls.concat(T.slice(x.b[0],x.b[1]));
      });
      if(ls.join('').trim()) s.notes=ls.join('\n'); else delete s.notes;
    }
    mgGroups(c,s,list);
    cmp.slide.forEach(function(w){
      if(w.g!=='groups'||!mgPicked(pick,w.id)) return;
      s.grpmeta=s.grpmeta||{};
      w.grps.forEach(function(g){
        var m=c.ts.grpmeta&&c.ts.grpmeta[g[0]];
        if(m) s.grpmeta[g[1]]=deep(m); else delete s.grpmeta[g[1]];});
    });
    mgTies(c,s,list);
    mgCaptions(c,s,list);
    mgBuilds(c,s,list);
    mgComments(c,s,list,mgPicked(pick,'slide/comments'));
    mgReading(c,s,list);
    return {slide:s,took:took,list:list};
  }
  /* the other branch's slide: in this slide's place in this file, its
     objects by the names they have here, the comments of both */
  function mgMakeWhole(c,cmp){
    var s=deep(c.ts),list;
    ['sid','sec','alt','lk','ci','cs','cp'].forEach(function(k){
      if(c.ms[k]!==undefined) s[k]=deep(c.ms[k]); else delete s[k];});
    s.annots=s.annots||[];
    list=s.annots.map(function(o,i){
      var r=cmp.pairs.filter(function(x){return x.ti===i;})[0];
      return {r:r,o:o,src:'t',got:1,links:'t'};
    });
    var was={};
    list.forEach(function(e){
      var old=e.o.oid;
      if(e.r&&e.r.m&&e.r.m.oid) e.o.oid=e.r.m.oid;
      if(old) was[old]=e.o.oid;
    });
    list.forEach(function(e){
      if(e.o.tie&&was[e.o.tie.id]) e.o.tie.id=was[e.o.tie.id];
      mkRetie(e.o,was);});
    if(Array.isArray(s.rord)) s.rord=s.rord.map(function(x){return was[x]||x;});
    var cms=deep(c.ms.comments||[]),have={};
    cms.forEach(function(x){if(x&&x.id) have[x.id]=1;});
    (c.ts.comments||[]).forEach(function(x){
      if(x&&(!x.id||!have[x.id])) cms.push(deep(x));});
    if(cms.length) s.comments=cms; else delete s.comments;
    mgOids(list);
    mgComments(c,s,list,false);
    return {slide:s,took:1,list:list,whole:1};
  }
  /* a name each: the one it has here, or else there */
  function mgOids(list){
    var seen={},was={};
    list.forEach(function(e){
      if(e.src==='m'&&e.o.oid) seen[e.o.oid]=1;});
    list.forEach(function(e){
      var id=((e.r&&e.r.t)||{}).oid;
      if(e.src!=='m'||e.o.oid||!id||seen[id]) return;
      e.o.oid=id;seen[id]=1;
    });
    list.forEach(function(e){
      if(e.src==='m') return;
      var old=e.o.oid;
      if(!old||seen[old]) e.o.oid=mintOid();
      if(old) was[old]=e.o.oid;
      seen[e.o.oid]=1;
    });
    /* a mark (48q) is on what was taken with it */
    list.forEach(function(e){if(e.src!=='m') mkRetie(e.o,was);});
  }
  /* groups: what is taken joins the group its fellows are in here */
  function mgGroups(c,s,list){
    var to={},n={},fresh={};
    list.forEach(function(e){
      var t=e.r&&e.r.t;
      if(t&&typeof t.grp==='number'&&e.src==='m'&&!e.grpT
         &&typeof e.o.grp==='number') to[t.grp]=e.o.grp;
    });
    var next=1;
    list.forEach(function(e){
      if(typeof e.o.grp==='number'&&e.src==='m'&&!e.grpT)
        next=Math.max(next,e.o.grp+1);});
    list.forEach(function(e){
      if((e.src!=='t'&&!e.grpT)||typeof e.o.grp!=='number') return;
      var g=e.o.grp;
      if(to[g]==null){
        to[g]=next++;
        fresh[to[g]]=1;
        var m=c.ts.grpmeta&&c.ts.grpmeta[g];
        if(m){s.grpmeta=s.grpmeta||{};s.grpmeta[to[g]]=deep(m);}
      }
      e.o.grp=to[g];
    });
    list.forEach(function(e){
      if(typeof e.o.grp==='number') n[e.o.grp]=(n[e.o.grp]||0)+1;});
    list.forEach(function(e){
      if(fresh[e.o.grp]&&n[e.o.grp]<2){
        if(s.grpmeta) delete s.grpmeta[e.o.grp];
        delete e.o.grp;
      }
    });
  }
  /* a line end tied to an object finds the object again; one whose object
     is not here is let go where it was drawn (c.ends, when it is known) */
  function mgTies(c,s,list){
    list.forEach(function(e){
      var o=e.o;
      if(o.k!=='arrow') return;
      var from=(e.src==='t'||e.ties==='t')?'ti':'mi';
      var here=from==='ti'?(e.r&&e.r.ti):(e.r&&e.r.mi);
      var ends=c.ends&&c.ends[from]&&c.ends[from][here];
      ['1','2'].forEach(function(w){
        var t=o['c'+w];
        if(!t||typeof t.i!=='number') return;
        var to=-1;
        list.forEach(function(x,i){if(x.r&&x.r[from]===t.i) to=i;});
        if(to>=0){o['c'+w]=tieAt(t,to);return;}
        delete o['c'+w];
        if(ends){o['x'+w]=ends['x'+w];o['y'+w]=ends['y'+w];}
      });
    });
  }
  /* a caption and its figure: each has the other's name */
  function mgCaptions(c,s,list){
    function figHas(id){
      return list.filter(function(e){return e.o.cap===id;})[0];}
    list.forEach(function(e){
      var o=e.o,id=o.capOf;
      if(!id||figHas(id)||(e.src!=='t'&&e.links!=='t')) return;
      var fig=null;
      (c.ts.annots||[]).forEach(function(a,i){
        if(a&&a.cap===id)
          fig=list.filter(function(x){return x.r&&x.r.ti===i;})[0]||null;});
      if(!fig){delete o.capOf;return;}
      if(!fig.o.cap){fig.o.cap=id;return;}
      /* the figure has a name of its own here: a caption of its own too? */
      var other=list.some(function(x){
        return x!==e&&x.o.capOf===fig.o.cap;});
      if(other) delete o.capOf; else o.capOf=fig.o.cap;
    });
  }
  /* what is taken arrives where it arrived among the other's clicks: on the
     click of something both slides have, or on one of its own after it */
  function mgBuilds(c,s,list){
    function kindOf(cl){return cl.k==='p'?'in':cl.k;}
    var take=list.map(function(e){
      return e.anim||(e.src==='t'&&!(e.r&&e.r.mi>=0)
        ?mgAllBuilds():null);});
    if(!list.some(function(e,i){
      return take[i]&&(e.o.anim||e.o.focus||e.o.out!=null||e.o.paths
        ||e.o.pgAt||e.o.states);}))
      return;
    /* this slide's clicks without what is being put in */
    var mine,theirs,keep=pres;
    try{
      mine=timelineOf({annots:s.annots}).map(function(x){
        return x.filter(function(cl){
          return !(take[cl.i]&&take[cl.i][kindOf(cl)]);});
      }).filter(function(x){return x.length;});
      pres=c.theirs||pres;
      theirs=timelineOf(c.ts);
    }finally{pres=keep;}
    var idx={},out=mine,at=-1;
    list.forEach(function(e,i){if(e.r&&e.r.ti>=0) idx[e.r.ti]=i;});
    theirs.forEach(function(click){
      var add=[],found=-1;
      click.forEach(function(cl){
        if(!mgHas(idx,cl.i)) return;
        var q={i:idx[cl.i],k:cl.k};
        if(cl.j!=null) q.j=cl.j;
        if(take[q.i]&&take[q.i][kindOf(cl)]){add.push(q);return;}
        out.forEach(function(o,n){
          if(found<0&&o.some(function(y){
            return y.i===q.i&&y.k===q.k&&(y.j==null||y.j===q.j);})) found=n;});
      });
      if(found>=0){
        at=found;
        out[found]=out[found].concat(add);
      } else if(add.length){
        out.splice(at+1,0,add);
        at++;
      }
    });
    timelineWrite(s,out);
  }
  /* what was done there to the comments pinned to what was taken, and, asked
     for, to every one (mgCmts) */
  function mgComments(c,s,list,all){
    var here={},oids={},gone={};
    list.forEach(function(e){
      var t=e.r&&e.r.t;
      if(t&&t.oid) oids[t.oid]=e;
    });
    (s.comments||[]).forEach(function(x){if(x&&x.id) here[x.id]=x;});
    var out=(s.comments||[]).slice();
    mgCmts(c.ms,c.ts,c.bs).forEach(function(w){
      var x=w.x,e=x&&x.oid?oids[x.oid]:null;
      if(!all&&!(e&&e.got)) return;
      var old=here[(x||w.m).id];
      if(!x){gone[w.m.id]=1;return;}
      if(old){
        mgReplies(old,x).forEach(function(r){
          if(r.old){r.old.text=r.q.text;r.old.ed=r.q.ed;}
          else old.re=(old.re||[]).concat([deep(r.q)]);
        });
        if(old.re) old.re.sort(function(p,q){return (p.t||0)-(q.t||0);});
        if(w.how.indexOf('done')>=0){
          if(x.done) old.done=1; else delete old.done;}
        if(w.how.indexOf('ed')>=0){
          old.text=x.text;
          if(x.ed) old.ed=x.ed; else delete old.ed;}
        return;
      }
      var y=deep(x);
      if(y.oid){if(e) y.oid=e.o.oid; else delete y.oid;}
      out.push(y);
    });
    out=out.filter(function(x){return !(x&&gone[x.id]);});
    /* pinned to an object the merge took off: the slide's */
    var live={},was={};
    list.forEach(function(e){if(e.o.oid) live[e.o.oid]=1;});
    (c.ms.annots||[]).concat(c.ts.annots||[]).forEach(function(a){
      if(a&&a.oid) was[a.oid]=1;});
    out.forEach(function(x){
      if(x&&x.oid&&!live[x.oid]&&was[x.oid]) delete x.oid;});
    if(out.length) s.comments=out; else delete s.comments;
  }
  /* an authored reading order has what is put in where the other reads it */
  function mgReading(c,s,list){
    if(!Array.isArray(s.rord)||!Array.isArray(c.ts.rord)) return;
    var name={};
    list.forEach(function(e){
      var t=e.r&&e.r.t;
      if(t&&t.oid) name[t.oid]=e.o.oid;});
    var T=c.ts.rord.map(function(x){return name[x]||x;}),live={};
    list.forEach(function(e){live[e.o.oid]=1;});
    s.rord=s.rord.map(function(x){return name[x]||x;})
      .filter(function(x){return live[x];});
    list.forEach(function(e){
      if(e.src!=='t'||s.rord.indexOf(e.o.oid)>=0) return;
      var i=T.indexOf(e.o.oid),at=-1;
      if(i<0) return;
      for(var k=i-1;k>=0&&at<0;k--) at=s.rord.indexOf(T[k]);
      s.rord.splice(at+1,0,e.o.oid);
    });
  }

  /* ---- What the slide needs of its deck ----
     What a slide names by an id (a master, a set of clones, a layout, a
     type of text, a colour, a custom show, a script) is taken as the same
     thing on both branches if it was there when they parted or is the
     same in both. One that is not here comes along. One made on each
     branch under one id (the ids are counted, so they meet) is brought
     under an id of its own. The references cited and the values named
     come too. */
  function mgCarry(c,d,s){
    var B=c.base||{},T=c.theirs||{},txt=JSON.stringify(s);
    /* (`fit`: the thing by what the things it names are called here) */
    function bring(store,id,next,fit){
      var v=T[store]&&T[store][id],mine=d[store]&&d[store][id],to=id;
      if(!v||(mine&&B[store]&&B[store][id])) return id;
      if(fit) v=fit(deep(v));
      if(mine){
        if(mgSame(mine,v)) return id;
        to=Object.keys(d[store]).filter(function(k){
          return mgSame(d[store][k],v);})[0];
        if(to) return to;
        to=next(d[store]);
      }
      if(!d[store]||typeof d[store]!=='object') d[store]={};
      d[store][to]=deep(v);
      return to;
    }
    /* was the layout or the style of this id there when they parted? */
    function known(store){return function(id){
      return (Array.isArray(B[store])?B[store]:[]).some(function(x){
        return !!x&&x.id===id;});};}
    function count(p){return function(st){
      var n=1;
      while(st[p+n]) n++;
      return p+n;
    };}
    function cmp(id){return bring('components',id,count('c'));}
    function mast(id){
      var to=bring('masters',id,count('m'),function(m){
        return mastSets(m,cmp);});
      return d.masters&&d.masters[to]?to:'';
    }
    (s.annots||[]).forEach(function(a){
      if(a&&typeof a.cmp==='string'&&a.cmp) a.cmp=cmp(a.cmp);});
    if(s.mast) s.mast=mast(s.mast);
    if(!s.mast) delete s.mast;
    if(Array.isArray(s.cuts)) s.cuts=s.cuts.map(function(id){
      return id===CUT_NONE?id:bring('cuts',id,count('k'));});
    alongLay(alongLayOf(T,s),d,s,mast,known('layouts'));
    /* a colour of the deck's own by name */
    var tc=T.tokens&&T.tokens.c;
    if(tc) Object.keys(tc).forEach(function(k){
      if(txt.indexOf('"@'+k+'"')<0&&txt.indexOf('"@'+k+'~')<0) return;
      var mine=d.tokens&&d.tokens.c;
      if(mine&&mine[k]) return;
      if(mgHas(TOKENS_DEFAULT.c,k)) return;
      d.tokens=d.tokens||{};d.tokens.c=d.tokens.c||{};
      d.tokens.c[k]=tc[k];
    });
    alongPut(alongOf(T,s.annots),d,s.annots,known('types'));
    alongMarks({vals:T.vals},d,txt);
    var cited={};
    citeTextsOf(s).forEach(function(w){
      citeKeysIn(w).forEach(function(k){cited[k]=1;});});
    Object.keys(cited).forEach(function(k){
      ['bib','bibg'].forEach(function(store){
        var v=T[store]&&T[store][k];
        if(!v||(d.bib&&d.bib[k])||(d[store]&&d[store][k])) return;
        if(!d[store]||typeof d[store]!=='object') d[store]={};
        d[store][k]=deep(v);
      });
    });
  }
  /* Links between objects (42-links.js), both ways. An object taken
     follows what it followed there, where that is here (found by its name
     for links, or as the same object of the same slide), and what
     followed it there follows it here. `d` is the deck the slide `si` is
     already in. */
  function mgLinks(c,d,si,list){
    var slides=d.slides||[],byLid={};
    slides.forEach(function(sl,n){
      (sl.annots||[]).forEach(function(a){
        if(a&&a.lid) byLid[a.lid]={a:a,si:n};});});
    /* the theirs object a lid is, and the object here it stands for */
    function there(lid){
      var hit=null;
      (c.theirs.slides||[]).forEach(function(sl){
        (sl.annots||[]).forEach(function(a,i){
          if(a&&a.lid===lid) hit={a:a,s:sl,i:i};});});
      return hit;
    }
    function here(h){
      if(!h) return null;
      if(h.s.sid===c.ts.sid){
        var e=list.filter(function(x){return x.r&&x.r.ti===h.i;})[0];
        return e?e.o:null;
      }
      var hit=null;
      slides.forEach(function(sl){
        if(hit||sl.sid!==h.s.sid) return;
        (sl.annots||[]).forEach(function(a){
          if(a&&h.a.oid&&a.oid===h.a.oid) hit=a;});
      });
      return hit;
    }
    /* the name for links `o` goes by, given one if it has none */
    function lidOf(o,want){
      if(o.lid) return o.lid;
      var x=byLid[want];
      o.lid=(want&&!x)?want:lnkMint();
      byLid[o.lid]={a:o};
      return o.lid;
    }
    list.forEach(function(e){
      var o=e.o,t=e.r&&e.r.t;
      if(!t) return;
      var whole=e.src==='t',mine=(whole||e.links==='t');
      if(!mine) return;
      /* its own name: another object's here is not its own */
      var want=t.lid||'';
      if(whole&&o.lid&&byLid[o.lid]&&byLid[o.lid].a!==o) delete o.lid;
      if(Array.isArray(o.lnk)){
        o.lnk=o.lnk.map(function(l){
          if(!l||!l.of) return null;
          var h=there(l.of),a=h?here(h):(byLid[l.of]&&byLid[l.of].a);
          return (a&&a!==o)?{of:lidOf(a,l.of),k:l.k}:null;
        }).filter(Boolean);
        if(!o.lnk.length) delete o.lnk;
      }
      if(!whole||!want) return;
      /* what followed it there */
      (c.theirs.slides||[]).forEach(function(sl){
        (sl.annots||[]).forEach(function(q,i){
          (q&&Array.isArray(q.lnk)?q.lnk:[]).forEach(function(l){
            if(!l||l.of!==want) return;
            var a=here({a:q,s:sl,i:i});
            if(!a||a===o) return;
            var id=lidOf(o,want);
            if((a.lnk||[]).some(function(z){return z.of===id&&z.k===l.k;})) return;
            a.lnk=(a.lnk||[]).concat([{of:id,k:l.k}]);
          });
        });
      });
    });
  }
  /* where a slide only the other branch has goes: after the slide it follows
     there (the nearest one before it that is here), under that one's heading */
  function mgPlaceOf(c,d,sid){
    var T=c.theirs.slides||[],at=-1,i;
    for(i=0;i<T.length;i++) if(T[i].sid===sid) at=i;
    for(i=at-1;i>=0;i--){
      for(var j=0;j<d.slides.length;j++)
        if(d.slides[j].sid===T[i].sid) return j+1;
    }
    return 0;
  }
