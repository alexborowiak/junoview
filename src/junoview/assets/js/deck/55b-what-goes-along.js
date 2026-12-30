/* 55b-what-goes-along.js: what a file keeps for a slide goes along when the
   slide goes into another file.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- What goes along ----
     The words of a slide name values and sources, a button runs a script,
     and a box wears a text style: things its file keeps. A slide put into
     another file (pasted, moved or copied in File control, joined, merged,
     reused, linked) takes along those that file has not got. One that is
     there under the same name is that file's, and is worn as it is there, as
     a pasted title wears that file's title.

     A file's own styles are counted, t1, t2, in every file, so their number
     says nothing of which style it is. Their name does. Its layouts are
     counted too, my1, my2: a layout that is another one there under its
     number gets a number of its own, or changing the one there would move
     the boxes of this slide (layoutFlow).

     The other things a slide needs have ways of their own: its figures and
     clips (embAbsorb, mediaAbsorb), its colours (kitCarryColours), its
     master (slideMastHere, folderCarry, partMasters). */

  /* both pieces of a master, each clone set as `fn` names it; '' for none */
  function mastSets(m,fn){
    ['cmp','cmp2'].forEach(function(k){
      if(typeof m[k]!=='string'||!m[k]) return;
      var id=fn(m[k]);
      if(id) m[k]=id; else delete m[k];
    });
    return m;
  }
  /* the objects of these slides, in one list */
  function alongObjs(slides){
    return [].concat.apply([],(slides||[]).map(function(s){
      return (s&&s.annots)||[];}));
  }
  /* every style the objects of `list` wear, at every step, as `fn` names
     it */
  function alongWear(list,fn){
    (list||[]).forEach(function(a){
      if(!a||a.k!=='text') return;
      [a].concat(Array.isArray(a.states)?a.states:[]).forEach(function(o){
        if(o&&typeof o.style==='string'&&o.style) o.style=fn(o.style);});
    });
  }
  /* {scripts: [..], types: {id: {t: the style, s: its look}}}: the scripts
     the objects of `list` run and the styles they wear that are the file
     `p`'s own, each with the ones it is a variation of. null for none. */
  function alongOf(p,list){
    var n={},scr=Array.isArray(p.scripts)?p.scripts:[],
      own=Array.isArray(p.types)?p.types:[];
    var txt=scr.length?JSON.stringify(list,function(k,v){
      return k==='src'?undefined:v;})||'':'';
    scr.forEach(function(x){
      if(x&&x.id&&txt.indexOf(JSON.stringify(x.id))>=0)
        (n.scripts=n.scripts||[]).push(deep(x));
    });
    function wear(id){
      var t=own.filter(function(x){return x&&x.id===id;})[0];
      if(!t||(n.types&&n.types[id])) return id;
      n.types=n.types||{};
      n.types[id]={t:deep(t),s:(p.styles&&p.styles[id])
        ?deep(p.styles[id]):null};
      if(t.of) wear(t.of);
      return id;
    }
    if(own.length) alongWear(list,wear);
    return n.scripts||n.types?n:null;
  }
  /* ...into the file `d`, for the objects of `list`: a style that is there
     under another number, or is given one, is worn by it. `same(id)`: the
     style of this number is the same one in both, as in two versions of
     one file. `same` true: they all are, and no number changes. */
  function alongPut(n,d,list,same){
    if(!n) return;
    (n.scripts||[]).forEach(function(x){
      var l=Array.isArray(d.scripts)?d.scripts:[];
      if(l.some(function(y){return y&&y.id===x.id;})) return;
      d.scripts=l.concat([Object.assign(deep(x),{name:scrUnique(
        String(x.name||'script.py'),l.map(function(y){return y.name;}))})]);
    });
    var to={},made=false;
    function said(t){return String(t.label||'').trim().toLowerCase();}
    function has(f){
      return (Array.isArray(d.types)?d.types:[]).filter(function(x){
        return x&&x.id&&f(x);})[0];}
    function take(id){
      var e=n.types&&n.types[id];
      if(!e) return id;
      if(to[id]) return to[id];
      var at=has(function(x){return x.id===id;}),k=1;
      to[id]=id;
      if(at&&(same===true||(same&&same(id))||said(at)===said(e.t))) return id;
      var hit=same!==true&&has(function(x){return said(x)===said(e.t);});
      if(hit) return (to[id]=hit.id);
      var t=deep(e.t);
      if(at){
        while(has(function(x){return x.id==='t'+k;})) k++;
        to[id]=t.id='t'+k;
      }
      d.types=(Array.isArray(d.types)?d.types:[]).concat([t]);
      if(e.s){
        d.styles=Object.assign({},d.styles);d.styles[t.id]=deep(e.s);}
      if(t.of) t.of=take(t.of);
      made=true;
      return t.id;
    }
    if(n.types) alongWear(list,take);
    if(made&&typeof pres!=='undefined'&&d===pres) syncCustomTypes();
  }
  /* the layout of the file `p`'s own that the slide `s` is laid out with,
     null for none */
  function alongLayOf(p,s){
    var L=(Array.isArray(p.layouts)?p.layouts:[]).filter(function(x){
      return x&&x.id&&x.id===s.lay;})[0];
    return L?deep(L):null;
  }
  /* ...into the file `d`, for the slide `s`. `mast(id)`: what the layout's
     master is called there, '' for none. `same(id)`: as alongPut's. */
  function alongLay(L,d,s,mast,same){
    if(!L){
      if(!same&&/^my\d+$/.test(s.lay||'')) delete s.lay;
      return;
    }
    var list=Array.isArray(d.layouts)?d.layouts:[],n=1,m;
    function there(id){
      return list.some(function(x){return !!x&&x.id===id;});}
    if(same&&there(L.id)&&same(L.id)) return;
    L=deep(L);
    m=L.mast?mast(L.mast):'';
    if(m) L.mast=m; else delete L.mast;
    function look(x){return JSON.stringify(Object.assign({},x,{id:0}));}
    var hit=list.filter(function(x){return !!x&&look(x)===look(L);})[0];
    if(!hit){
      var to=L.id;
      while(there(to)) to='my'+(n++);
      L.id=to;
      d.layouts=list.concat([L]);
      hit=L;
    }
    s.lay=hit.id;
  }
  /* the named values and the sources that `txt` names, from the file `p`
     into `d` */
  function alongMarks(p,d,txt){
    var vals=Array.isArray(p.vals)?p.vals:[];
    vals.forEach(function(x){
      var l=Array.isArray(d.vals)?d.vals:[];
      if(!x||!x.n||txt.indexOf(valTok(x.n))<0||l.length>=VAL_MOST
         ||l.some(function(y){return y&&y.n===x.n;})) return;
      d.vals=l.concat([deep(x)]);
    });
    ['bib','bibg'].forEach(function(k){
      var m=p[k];
      if(!m||typeof m!=='object') return;
      Object.keys(m).forEach(function(key){
        if(txt.indexOf(key)<0||(d.bib&&d.bib[key])||(d[k]&&d[k][key])) return;
        if(!d[k]||typeof d[k]!=='object') d[k]={};
        d[k][key]=deep(m[key]);
      });
    });
  }
