/* 46-history.js holds the version graph: what changed, when, on which
   branch, and how to get back to it.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own.

   The store is 45-images.js's (snapTake, snapWrite, snapRead, the index
   and the head pointer). This file is the surface over it: when a
   version is taken, what a version is called, the graph, the change
   model, the three views over it, and the two ways back (restore,
   branch). */

  /* ---- When a dot appears ----
     A version is taken when you save, when you open the deck, when you
     take a checkpoint, before anything that replaces the deck, and once
     you have been editing for a while and then stop, so a session of work
     is one entry, not hundreds. DH_IDLE_MS is how long a pause counts as
     a stop; DH_GAP_MS is how much work has to have happened since the
     last version for the pause to be worth recording. */
  var DH_IDLE_MS=30000, DH_GAP_MS=300000;
  var histIdleT=null, histLastAt=0;
  function histIdleTick(){
    if(histIdleT) clearTimeout(histIdleT);
    histIdleT=setTimeout(function(){
      histIdleT=null;
      if(!pres||!pres.slides) return;
      if(Date.now()-histLastAt<DH_GAP_MS) return;
      histLastAt=Date.now();
      snapTake('while you worked');
    },DH_IDLE_MS);
  }
  /* every write through snapWrite resets the clock, so a save inside the
     five minutes means the pause after it is not a second entry */
  function histNoteWrite(){histLastAt=Date.now();}

  /* ---- What a version is called ----
     The time, unless you named it: "14:32" is what you look for on a
     timeline. "saved" is a reason, not a name, and belongs in the second
     line with the slide count. */
  /* One formatter: toLocaleTimeString builds a whole ICU date formatter
     on every call, which is slow for a list of versions. The same options
     give the same words. */
  var histClockFmt=null;
  function histClock(ms){
    try{
      if(!histClockFmt) histClockFmt=new Intl.DateTimeFormat([],
        {hour:'2-digit',minute:'2-digit'});
      return histClockFmt.format(new Date(ms));
    }catch(e){return '';}
  }
  function histLabel(e){
    return (e&&e.nm)||histClock(e&&e.at)||'version';
  }
  function histWhen(ms){
    var d=Math.round((Date.now()-ms)/1000);
    if(d<90) return 'just now';
    if(d<5400) return Math.round(d/60)+' min ago';
    if(d<86400*2) return Math.round(d/3600)+' h ago';
    return new Date(ms).toLocaleDateString();
  }
  /* naming a version is an index edit: the snapshot itself never changes
     (one transaction on the list as it is read inside it) */
  function histSetName(id,nm){
    var name=pres.name;
    return histRun(function(){
      return vsEdit(vsKey(name),function(cur){
        var hit=null;
        cur.ix.forEach(function(e){if(e.id===id) hit=e;});
        if(!hit) return false;
        if(nm) hit.nm=nm; else delete hit.nm;
        return true;
      }).then(function(did){
        if(did) hfLoad(name);
        return did;
      });
    });
  }

  /* ---- The graph ------------------------------------------------------
     One lane per branch, a dot per version, an elbow where a branch
     leaves its parent — the shape every version-control client draws,
     because it is the only drawing that answers "what came from what"
     at a glance. The lane order is the order the branches first appear
     going forwards in time, so the trunk is lane 0 and always leftmost. */
  var DH_LANE_COL=['#39a9c0','#f0a848','#a586e8','#46a892','#ff6b57',
    '#6b9bff','#e5484d','#8aa0b0'];
  var DH_LANE_W=18, DH_ROW_H=46;
  function histLanes(ix){
    var lane={},n=0;
    ix.forEach(function(e){
      var br=e.br||'';
      if(lane[br]==null) lane[br]=n++;
    });
    return lane;
  }
  function laneColor(i){return DH_LANE_COL[i%DH_LANE_COL.length];}
  function histGraphSvg(i,rows,lane,span,pos){
    var e=rows[i],own=lane[e.br||'']||0;
    var lanes=Object.keys(lane).length;
    var w=Math.max(1,lanes)*DH_LANE_W,h=DH_ROW_H,mid=h/2;
    var s='<svg class="dh-gsvg" width="'+w+'" height="'+h+'" '
      +'viewBox="0 0 '+w+' '+h+'" aria-hidden="true">';
    /* every lane alive across this row keeps its thread visible */
    Object.keys(span).forEach(function(L){
      var sp=span[L],x=(+L)*DH_LANE_W+DH_LANE_W/2;
      if(i<sp.a||i>sp.b) return;
      var y1=(i===sp.a)?mid:0, y2=(i===sp.b)?mid:h;
      if(y1===y2) return;
      s+='<line x1="'+x+'" y1="'+y1+'" x2="'+x+'" y2="'+y2+'" '
        +'stroke="'+laneColor(+L)+'" stroke-width="2" opacity=".55"/>';
    });
    /* ...and a branch shows where it left the line it came from */
    var pi=e.p!=null?pos[e.p]:null;
    if(pi!=null&&pi>i){
      var pl=lane[rows[pi].br||'']||0;
      if(pl!==own){
        var x1=own*DH_LANE_W+DH_LANE_W/2, x2=pl*DH_LANE_W+DH_LANE_W/2;
        s+='<path d="M'+x1+' '+mid+' C'+x1+' '+(mid+12)+' '
          +x2+' '+(mid+10)+' '+x2+' '+h+'" fill="none" stroke="'
          +laneColor(own)+'" stroke-width="2" opacity=".55"/>';
      }
    }
    /* a merge is a dashed line from the version a slide was taken from up
       to the version the merge made, in the colour of its branch */
    rows.forEach(function(q,j){
      if(j>i) return;
      (Array.isArray(q.mg)?q.mg:[]).forEach(function(mm){
        var to=pos[mm.v];
        if(to==null||to<=j||i>to) return;
        var L2=lane[rows[to].br||'']||0,x3=L2*DH_LANE_W+DH_LANE_W/2,
          x4=(lane[q.br||'']||0)*DH_LANE_W+DH_LANE_W/2;
        if(x3===x4) return;
        s+=i===j
          ?'<path d="M'+x3+' '+h+' C'+x3+' '+(mid+10)+' '+x4+' '+(mid+12)
            +' '+x4+' '+mid+'"'
          :'<path d="M'+x3+' '+(i===to?mid:h)+' V0"';
        s+=' fill="none" stroke="'+laneColor(L2)
          +'" stroke-width="2" stroke-dasharray="3 3"/>';
      });
    });
    var cx=own*DH_LANE_W+DH_LANE_W/2;
    s+='<circle class="dh-dot" cx="'+cx+'" cy="'+mid+'" r="'
      +(e.mk?5.5:4.5)+'" fill="'+(e.mk?laneColor(own):'#0e1b28')
      +'" stroke="'+laneColor(own)+'" stroke-width="2.5"/>';
    return s+'</svg>';
  }

  /* ---- What changed ---------------------------------------------------
     deckDiff answers "which slides"; this answers "and what about
     them". The field vocabulary is OH_WORDS's — the same words the
     object's own history uses, so one change is described one way
     wherever you read about it. */
  var DH_ROLE={text:'text box',cell:'figure',image:'picture',
    table:'table',rect:'shape',arrow:'arrow',draw:'drawing',
    flip:'flip book',chart:'chart',
    /* box kinds, named as elsewhere in the app (for example "HTML box"
       rather than "html") */
    web:'web page',code:'code box',html:'HTML box'};
  function chRole(a){
    if(!a) return 'object';
    if(isShapeText(a)) return 'shape';
    if(mkOf(a)) return mkDef(a.mk.f)[2].toLowerCase();
    if(a.k==='text'&&a.style){
      var d=styleDef(a.style);
      if(d&&d.label) return d.label.toLowerCase();
    }
    return DH_ROLE[a.k]||a.k||'item';
  }
  var CH_FIELDS=[['color','colour'],['txcol','colour'],
    ['bgc','background'],['bgcol','background'],['fillc','fill'],['fp','fill'],
    ['blend','blend mode'],
    ['size','text size'],['font','typeface'],['style','named style'],
    ['align','alignment'],['op','opacity'],['rot','rotation'],
    ['ref','figure'],['b','bold'],['i','italic'],
    ['chs','character spacing'],['tol','text outline'],
    ['tsh','text shadow'],['tgl','text glow'],
    ['hoh','what handouts show']];
  var CH_NAMED={'#e5484d':'red','#ff6b57':'coral','#f0a848':'amber',
    '#39a9c0':'cyan','#46a892':'green','#6b9bff':'blue',
    '#a586e8':'violet','#ffffff':'white','#16202b':'ink',
    '#0e1926':'dark'};
  function chVal(k,v){
    if(v==null||v==='') return 'none';
    if(v===0) return 'off';
    if(v===1&&(k==='b'||k==='i')) return 'on';
    /* an effect on the words, by its colour */
    if(k==='chs') return v>0?'looser':'tighter';
    if(k==='hoh') return hohSay(v);
    if(typeof v==='object') return v.c?chVal('color',v.c):'on';
    if(typeof v==='string'&&v.charAt(0)==='@')
      return (TOKEN_LABELS[v.slice(1)]||v.slice(1)).toLowerCase();
    if(typeof v==='string'&&CH_NAMED[v.toLowerCase()])
      return CH_NAMED[v.toLowerCase()];
    /* "rgba(57, 169, 192, 0.25)" is a dump, not a sentence. Parse it
       and say the nearest named hue with how see-through it is, which
       is what you would say out loud. */
    if(typeof v==='string'&&/^(#|rgb)/i.test(v)){
      var c=parseColor(v);
      if(c){
        var hex='#'+[c.r,c.g,c.b].map(function(n){
          return ('0'+n.toString(16)).slice(-2);}).join('');
        var near='',best=1e9;
        Object.keys(CH_NAMED).forEach(function(k){
          var p=parseColor(k); if(!p) return;
          var d=Math.abs(p.r-c.r)+Math.abs(p.g-c.g)+Math.abs(p.b-c.b);
          if(d<best){best=d;near=CH_NAMED[k];}
        });
        var nm2=(best<=60?near:hex);
        return c.a<1?(nm2+' at '+Math.round(c.a*100)+'%'):nm2;
      }
    }
    if(k==='style'){
      var d=styleDef(v);
      return d&&d.label?d.label.toLowerCase():String(v);
    }
    if(typeof v==='number') return (Math.round(v*10)/10)+'';
    return String(v).slice(0,24);
  }
  function chText(a){
    if(!a) return '';
    return String(a.text||a.html||'').replace(/<[^>]*>/g,' ')
      .replace(/\s+/g,' ').trim();
  }
  /* What a slide has beside its boxes, and a file beside its slides, in
     the editor's words. A change to one is a difference like any other:
     two versions with other speaker notes are not the same, and going
     back to the older takes the notes with it. Every key a file keeps
     (deck_schema.py) is in one of these, said some other way, or no
     difference (tests/test_history_has_a_word_for_it.py). */
  var CH_SLIDE={notes:'speaker notes',bg:'page colour',bgp:'page colour',
    border:'page border',mast:'slide master',layout:'layout',lay:'layout',
    panes:'figures',trans:'transition',tdur:'transition',adv:'timing',
    advb:'timing',advc:'timing',goal:'time goal',narr:'narration',
    sec:'section',opt:'optional',label:'version name',alt:'other versions',
    lbl:'label',comments:'comments',rord:'reading order',
    cuts:'custom shows',title:'title',sub:'subtitle',tprops:'title',
    sprops:'subtitle',grpmeta:'group names',hidden:'code trail'};
  /* what a slide is, and where it came from: no difference to see */
  var CH_SLIDE_OFF=/^(sid|lk|ci|cs|cp|bibAuto)$/;
  var CH_FILE={styles:'text styles',types:'text styles',
    tstyles:'text styles',scale:'text styles',slot:'text styles',
    tokens:'theme',kit:'brand kit',masters:'slide masters',layouts:'layouts',
    components:'clones',head:'header and footer',foot:'header and footer',
    lbeo:'header and footer',wmark:'watermark',showNums:'slide numbers',
    lbpn:'page numbers',lbhn:'heading numbers',lbln:'line numbers',
    eqno:'equation numbers',sections:'sections',ownName:'sections',
    pzMark:'section names on slides',xfer:'transition between sections',
    cuts:'custom shows',guides:'guides',cropMarks:'crop marks',
    notes:'notes for the talk',pad:'scratchpad',talkMins:'length of the talk',
    auto:'timing',animRule:'animation rule',tapzoom:'enlarge on click',
    lecs:'lecture ink',hideTrace:'code trail',cbIso:'code settings',
    cbLive:'code settings',cbShowRun:'code settings',cbBtnOff:'code settings',
    cbBtnOut:'code settings',cbDir:'data folder',scripts:'scripts',
    live:'live links',bib:'references',cite:'citation style',
    vals:'named values',lbfn:'footnotes',lbver:'versions of a page',
    lbfont:'typefaces',lbhy:'hyphenation',lblang:'hyphenation',
    lbtrack:'change tracking',lbok:'what Proofread ignores',lbwc:'word count',
    sbl:'look of the board',sbv:'starting point',labels:'labels',
    ntypes:'note types',nboard:'board columns',nviews:'saved views',
    ntbl:'table columns'};
  /* ...and what a note has, on a notes page */
  var CH_NOTE={title:'title',th:'title',text:'words',html:'words',
    items:'words',pics:'pictures',color:'colour',labels:'labels',
    type:'type',num:'type',props:'fields',fields:'fields',due:'reminder',
    day:'day',pin:'pin',span:'size',ht:'size',tpl:'template',
    tday:'template',aliases:'other names'};
  /* A value as text, keys in one order, without the bookkeeping in it.
     Nothing in it ({}, [], what holds only those) is the same as none; and
     an `at` is bookkeeping when it is a time in ms, not when it is a corner
     or a click. */
  function chSig(v){
    if(v==null||v==='') return '';
    if(Array.isArray(v)) return v.length?'['+v.map(chSig).join()+']':'';
    if(typeof v!=='object') return JSON.stringify(v);
    var in_=Object.keys(v).sort().filter(function(k){
      return !/^(_.*|oid|fold|sig)$/.test(k)&&!(k==='at'&&v[k]>1e11);
    }).map(function(k){
      var s=chSig(v[k]);return s&&k+':'+s;}).filter(Boolean).join();
    return in_&&'{'+in_+'}';
  }
  function chOther(a,b,words){
    var out=[];
    Object.keys(words).forEach(function(k){
      if(out.indexOf(words[k])<0&&chSig(a[k])!==chSig(b[k]))
        out.push(words[k]);});
    return out;
  }
  /* whether the boxes both slides have are drawn in the same order */
  function chSameOrder(a,b){
    function ids(x,y){
      var has={};
      ((y&&y.annots)||[]).forEach(function(o){if(o&&o.oid) has[o.oid]=1;});
      return ((x&&x.annots)||[]).map(function(o){return o&&o.oid;})
        .filter(function(id){return id&&has[id];}).join();
    }
    return ids(a,b)===ids(b,a);
  }
  /* What else about a box can be different, beside its fields above and its
     place: the part of it a property is of, by the merge's name for it
     (mgGroupOf), as said after what the box is. A part with no word here is
     "changed" and no more. */
  var CH_PART={result:'result','in':'animation',out:'animation',
    motion:'animation',focus:'animation',path:'animation',step:'animation',
    page:'animation',place:'moved',size:'resized',turn:'flipped',
    font:'typeface',textSize:'text size',textColor:'colour',
    textOpacity:'text opacity',textFx:'text effects',textAlign:'alignment',
    textSpace:'spacing and lists',align:'alignment',
    inset:'space round the words',cols:'columns',nowrap:'line wrapping',
    fit:'AutoFit',type:'type',shape:'shape',boxFill:'fill',
    bgOpacity:'background opacity',border:'border',shadow:'shadow',
    opacity:'opacity',style:'named style',picture:'corrections',crop:'crop',
    table:'look',colours:'colours',pen:'pen',eqn:'equation number',
    click:'link',lnk:'links',clone:'clones',
    cap:'caption',note:'linked note',name:'name',alt:'alt text',lock:'lock',
    grp:'group',fold:'folder',wrap:'text wrapping',lbl:'label',
    slot:'place in the layout',dec:'settings',priv:'settings',
    lockar:'settings',sync:'settings',book:'settings',made:'settings'};
  /* ...and what is in it, by what it is */
  var CH_IN={text:'formatting',table:'cells',chart:'numbers',code:'code',
    video:'clip',flip:'figures',web:'address'};
  function chParts(a,b){
    var hit={},out=[],own={hide:1,x:1,y:1,w:1,h:1},as=chRole(b);
    CH_FIELDS.forEach(function(p){own[p[0]]=1;});
    Object.keys(Object.assign({},a,b)).forEach(function(p){
      var g=own[p]?null:mgGroupOf(p,b.k,p in b?b:a);
      if(g&&chSig({v:a[p]})!==chSig({v:b[p]})) hit[g[1]]=1;});
    if(hit.words) out.push(CH_IN[b.k]||'');
    Object.keys(CH_PART).forEach(function(u){
      if(hit[u]&&out.indexOf(CH_PART[u])<0) out.push(CH_PART[u]);});
    return out.map(function(w){return w===as?'':w;});
  }
  /* how much of a code box is collapsed: all of it, lines of it, its
     output */
  function chShut(a){
    return a.k!=='code'?0:(cbShut(a)?1e6:0)+(a.folds||[]).length
      +(a.foldOut?1:0);
  }
  /* a box without its place and size, which have their own words */
  function chRest(a){
    var o={};
    Object.keys(a).forEach(function(k){
      if(!/^[xywh]$/.test(k)) o[k]=a[k];});
    return chSig(o);
  }
  function annotChanges(a,b){
    var out=[];
    CH_FIELDS.forEach(function(p){
      var k=p[0];
      if(JSON.stringify(a[k])===JSON.stringify(b[k])) return;
      out.push({field:p[1],from:chVal(k,a[k]),to:chVal(k,b[k])});
    });
    /* a logbook's text is as big as its page's margins leave it */
    if(a.flow&&b.flow) return out;
    if(Math.abs((a.x||0)-(b.x||0))>0.4||Math.abs((a.y||0)-(b.y||0))>0.4)
      out.push({field:'moved'});
    if(Math.abs((a.w||0)-(b.w||0))>0.4||Math.abs((a.h||0)-(b.h||0))>0.4)
      out.push({field:'resized'});
    /* (a mark's place is on its object, and its own only by hand) */
    if(a.mk&&b.mk&&chSig(a.mk.p)!==chSig(b.mk.p)) out.push({field:'moved'});
    if(!a.hide!==!b.hide) out.push({field:b.hide?'hidden':'shown'});
    if(chShut(a)!==chShut(b))
      out.push({field:chShut(b)>chShut(a)?'collapsed':'expanded'});
    if(b.k==='code'&&layFolder(a)!==layFolder(b)) out.push({field:'folder'});
    /* its words, which are kept with how they look; and a border, a link, a
       crop, an animation, what is in a table or a chart */
    var re=b.k!=='code'&&chText(a)!==chText(b);
    if(re) out.push({field:'words'});
    chParts(a,b).forEach(function(w){
      if(!w||(re&&w===CH_IN.text)||out.some(function(o){
        return o.field===w;})) return;
      out.push({field:w});});
    if(!out.length&&chRest(a)!==chRest(b)) out.push({field:''});
    /* a hair's nudge, when it is all there is */
    if(!out.length) [['x','moved'],['y','moved'],['w','resized'],
      ['h','resized']].some(function(p){
      if(Math.abs((a[p[0]]||0)-(b[p[0]]||0))<0.01) return false;
      out.push({field:p[1]});return true;});
    return out;
  }
  /* Pair the boxes of two versions of one slide: object ids first,
     because they are exact, then position and kind for whatever is left.
     A snapshot older than oids has nothing else to offer, and neither
     does a comparison where one side has oids and the other does not.
     Requiring both sides to be oid-less would report every box as removed
     and added. */
  function chPair(A,B){
    var pairs=[],usedA={},takenB={},byA={};
    A.forEach(function(a,i){if(a&&a.oid) byA[a.oid]=i;});
    /* 1. exact, by id */
    B.forEach(function(b,j){
      if(!b||!b.oid||byA[b.oid]==null) return;
      var i=byA[b.oid];
      if(usedA[i]) return;
      usedA[i]=1;takenB[j]=1;pairs.push({a:A[i],b:b});
    });
    /* 2. same slot, same kind */
    B.forEach(function(b,j){
      if(!b||takenB[j]) return;
      if(!A[j]||usedA[j]||A[j].k!==b.k) return;
      usedA[j]=1;takenB[j]=1;pairs.push({a:A[j],b:b});
    });
    /* 3. anywhere, same kind -- one box of a kind that moved down the
       list is still that box */
    B.forEach(function(b,j){
      if(!b||takenB[j]) return;
      for(var i=0;i<A.length;i++){
        if(!A[i]||usedA[i]||A[i].k!==b.k) continue;
        usedA[i]=1;takenB[j]=1;pairs.push({a:A[i],b:b});
        return;
      }
    });
    /* 4. what is left really is new, or really is gone */
    B.forEach(function(b,j){
      if(b&&!takenB[j]) pairs.push({a:null,b:b});});
    A.forEach(function(a,i){
      if(a&&!usedA[i]) pairs.push({a:a,b:null});});
    return pairs;
  }
  /* The boxes of a slide in two versions, in pairs, and each as the merge
     reads it ({ta, tb}, mgTied): a click by its place among the clicks both
     versions have, a line's end by the box it is tied to. So a click put in
     before others, or a box taken out from under others, is no change to
     them. */
  function chTied(then,now,r){
    var A=(r.a&&r.a.annots)||[],B=(r.b&&r.b.annots)||[],P=chPair(A,B),
      rows=P.map(function(p){
        return {b:null,m:p.a,t:p.b,bi:-1,mi:A.indexOf(p.a),
          ti:B.indexOf(p.b)};}),
      n=mgNames(rows,{ms:r.a,ts:r.b,mine:then,theirs:now});
    P.forEach(function(p,i){
      if(!p.a||!p.b) return;
      p.ta=mgTied(p.a,n.m,rows[i].mi);p.tb=mgTied(p.b,n.t,rows[i].ti);});
    return P;
  }
  /* the paper: the file's, and a slide's or a section's own */
  function chPaper(a,b,no,name,lb){
    var out=[],nm=function(v){return v?pageById(v).label:'the file\u2019s';};
    function put(f,from,to){
      out.push({no:no,name:name,role:'page',verb:'changed',field:f,
        from:from,to:to});}
    if((a.pg||'')!==(b.pg||'')) put('size',nm(a.pg),nm(b.pg));
    if(!lb) return out;
    if(JSON.stringify(a.m||0)!==JSON.stringify(b.m||0)) put('margins');
    if((a.cols||1)!==(b.cols||1)) put('columns',a.cols||1,b.cols||1);
    if(!a.fp!==!b.fp) put('header and footer');
    return out;
  }
  /* a notes page, note by note: which came, went, and what about the
     others is different. One in the bin is gone. */
  function chNotes(then,now){
    var A=then.cards||[],B=now.cards||[],byA={},byB={},out=[];
    function here(n){return !!n&&!n.bin;}
    A.forEach(function(n){byA[n.id]=n;});
    B.forEach(function(n){byB[n.id]=n;});
    function put(n,verb,field){
      out.push({no:0,id:n.id,name:jnName(n),role:'note',verb:verb,
        field:field});}
    B.forEach(function(b){
      var a=byA[b.id];
      if(!here(b)) return;
      if(!here(a)){put(b,'added');return;}
      chOther(a,b,CH_NOTE).forEach(function(w){put(b,'changed',w);});
      if(!a.arch!==!b.arch) put(b,b.arch?'archived':'unarchived');
    });
    A.forEach(function(a){
      if(here(a)&&!here(byB[a.id])) put(a,'removed');});
    /* the order of those in both */
    function ids(x,has){
      return x.filter(function(n){return has[n.id];})
        .map(function(n){return n.id;}).join();}
    if(ids(A,byB)!==ids(B,byA))
      out.push({no:0,name:'',role:'order of the notes',verb:'changed'});
    return out;
  }
  function deckChanges(then,now){
    var d=deckDiff(then,now),lb=presKind(now)==='logbook',
      it=lb?'page':presKind(now)==='starboard'?'board':'slide',
      out=chPaper({pg:then.page||'16x9',m:then.lbm},
        {pg:now.page||'16x9',m:now.lbm},0,'',lb);
    if(lb){
      var sa=then.lbsp||{},sb=now.lbsp||{};
      Object.keys(Object.assign({},sa,sb)).forEach(function(k){
        out=out.concat(chPaper(sa[k]||{},sb[k]||{},0,
          k?secName(k):(now.slides||[]).some(function(s){return s.sec;})
            ?'The first section':'',true));});
    }
    /* the size of a logbook's text in points: what is kept is a share of
       its page, which a change of paper changes and the words do not */
    function pt(a,s,of){
      var mm=pageById((s&&s.page)||of.page).mm[1];
      return Math.round((a.size||0)/100*mm*72/25.4*2)/2+' pt';}
    d.rows.forEach(function(r){
      var no=r.b?slideNoOf(now,r.bi):slideNoOf(then,r.ai);
      var nm=lb?'':r.b?slideTitle(r.b):(r.a?slideTitle(r.a):'');
      if(r.st==='added'){
        out.push({no:no,name:nm,role:it,verb:'added'});return;}
      if(r.st==='removed'){
        out.push({no:no,name:nm,role:it,verb:'removed'});return;}
      if(r.st==='moved')
        out.push({no:no,name:nm,role:it,verb:'moved'});
      if(r.st!=='changed'&&r.st!=='moved') return;
      var said=out.length;
      if(!lb&&r.a&&r.b) out=out.concat(chPaper({pg:r.a.page},{pg:r.b.page},
        no,nm));
      chTied(then,now,r).forEach(function(p){
        if(p.a&&p.b){
          annotChanges(p.ta,p.tb).forEach(function(c){
            if(lb&&p.b.flow&&c.field==='text size'){
              c.from=pt(p.a,r.a,then);c.to=pt(p.b,r.b,now);
              if(c.from===c.to) return;
            }
            out.push({no:no,name:nm,role:chRole(p.b),verb:'changed',
              field:c.field,from:c.from,to:c.to});
          });
        } else if(p.b){
          out.push({no:no,name:nm,role:chRole(p.b),verb:'added'});
        } else {
          out.push({no:no,name:nm,role:chRole(p.a),verb:'removed'});
        }
      });
      if(!r.a||!r.b) return;
      if(!r.a.hide!==!r.b.hide)
        out.push({no:no,name:nm,role:it,
          verb:r.b.hide?'hidden':'shown'});
      chOther(r.a,r.b,CH_SLIDE).concat(
        chSameOrder(r.a,r.b)?[]:['layer order']).forEach(function(w){
        out.push({no:no,name:nm,role:w,verb:'changed'});});
      /* a hair's nudge, or what has no word of its own */
      if(r.st==='changed'&&out.length===said&&chSlideSig(r.a)!==chSlideSig(r.b))
        out.push({no:no,name:nm,role:it,verb:'changed'});
    });
    if(presKind(now)==='notes') out=out.concat(chNotes(then,now));
    chOther(then,now,CH_FILE).forEach(function(w){
      out.push({no:0,name:'',role:w,verb:'changed'});});
    return out;
  }
  /* a slide as text, without what it is and where it came from */
  function chSlideSig(s){
    var o={};
    Object.keys(s||{}).forEach(function(k){
      if(!CH_SLIDE_OFF.test(k)) o[k]=s[k];});
    return chSig(o);
  }
  /* what is said as it stands, with no "changed" after it */
  var CH_DONE=/^(moved|resized|flipped|hidden|shown|collapsed|expanded)$/;
  /* one change, as a sentence. The slide it happened on is the caller's
     to add, because that is the half the two views disagree about. */
  function chSentence(c){
    if(c.verb==='added') return c.role+' added';
    if(c.verb==='removed') return c.role+' removed';
    if(/^(moved|hidden|shown|archived|unarchived)$/.test(c.verb))
      return c.role+' '+c.verb;
    if(!c.field) return c.role+' changed';
    if(CH_DONE.test(c.field))
      return c.role+' '+c.field;
    if(c.field==='words') return c.role+' reworded';
    if(c.to==null) return c.role+' '+c.field+' changed';
    return c.role+' '+c.field+' '+c.from+' \u2192 '+c.to;
  }
  function chSummary(list){
    if(!list.length) return 'no difference';
    var kinds={};
    list.forEach(function(c){
      var k=c.verb==='changed'?(c.field||'changed'):c.verb;
      if(c.role==='page'&&c.verb==='changed'&&c.field) k='page '+k;
      if(c.role==='note'&&c.verb==='changed'&&k!=='words') k='changed';
      kinds[k]=(kinds[k]||0)+1;
    });
    /* "1 reworded, 2 added, 1 colour change": a count reads with its verb,
       or with "change" after the thing changed */
    return Object.keys(kinds).slice(0,4).map(function(k){
      var n=kinds[k];
      if(k==='words') return n+' reworded';
      if(CH_DONE.test(k)||/^(added|removed|changed|(un)?archived)$/.test(k))
        return n+' '+k;
      return n+' '+(/^(text )?\w+[^s]s$/.test(k)?k.slice(0,-1):k)
        +(n===1?' change':' changes');}).join(', ')
      +(Object.keys(kinds).length>4?', and more':'');
  }

  /* ---- The panel ------------------------------------------------------
     An overlay, like the overview map and the notes editor: it wants the
     screen while you are comparing and none of it after. */
  var histSel='', histAgainst='', histView='slide', histAllSlides=false;
  /* a logbook's comparison opens on its words (46e); By page, By type
     and Pictures are a press away, and the choice is kept */
  var histWords=true;
  /* Whether the comparison was picked by hand. The newest version
     defaults to being compared with the version before it, applied only
     when nothing was picked by hand. Testing `if(histAgainst)` cannot
     tell the default from a pick, because the default is itself a
     non-empty histAgainst, and the per-slide "Put it back" and "Use the
     old one" buttons, which appear only when comparing against the live
     deck, would become unreachable. A fact the code needs is stored, not
     inferred from a value with two sources. */
  var histAgainstPicked=false;
  function histPanelClose(){
    var ov=$('#deck-history');
    if(ov) ov.remove();
    document.removeEventListener('keydown',histPanelKey,true);
    /* a comparison you chose belongs to the visit you chose it in. Kept
       across a close, the next open would read one old version against
       another with no per-slide restore. */
    histAgainst='';histAgainstPicked=false;
    histLiveAtHead=null;   /* read again next open */
  }
  function histPanelKey(e){
    if(!$('#deck-history')) return;
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();histPanelClose();}
  }
  function histRows(ov,ix){
    var rail=ov.querySelector('#dh-list');
    rail.innerHTML='';
    if(!ix.length){
      rail.innerHTML='<div class="selpane-empty">No versions yet.</div>';
      return;
    }
    var rows=ix.slice().reverse();
    var lane=histLanes(ix),lanes=Object.keys(lane).length;
    var pos={},span={},kids={};
    ix.forEach(function(e){if(e.p) kids[e.p]=(kids[e.p]||0)+1;});
    rows.forEach(function(e,i){pos[e.id]=i;});
    rows.forEach(function(e,i){
      var L=lane[e.br||'']||0;
      if(!span[L]) span[L]={a:i,b:i};
      else {span[L].a=Math.min(span[L].a,i);span[L].b=Math.max(span[L].b,i);}
    });
    rail.style.setProperty('--dh-gutter',
      (Math.max(1,lanes)*DH_LANE_W)+'px');
    rows.forEach(function(e,i){
      var L=lane[e.br||'']||0;
      var row=document.createElement('div');
      row.className='dh-r';
      var g=document.createElement('span');
      g.className='dh-gutter';
      g.innerHTML=histGraphSvg(i,rows,lane,span,pos);
      row.appendChild(g);
      var b=document.createElement('button');
      b.className='dh-snap'+(e.id===histSel?' on':'')
        +(e.id===histHead?' head':'')
        +(e.mk?' checkpoint':'');
      b.style.setProperty('--dh-lane',laneColor(L));
      var l1=document.createElement('span');
      l1.className='dh-when';
      /* "you are here" only while the deck is this version; once edited,
         it says so */
      l1.textContent=histLabel(e)
        +(e.id===histHead&&histLiveAtHead!==null
          ?(histLiveAtHead?', you are here'
            :', edited since')
          :'');
      var l2=document.createElement('span');
      l2.className='dh-why';
      /* the branch is named on a row only when there is more than one;
         the heading names the one you are on */
      l2.textContent=(lanes>1?'Branch '+(e.br||'main')+', ':'')+e.why+', '
        +histWhen(e.at)
        +((kids[e.id]||0)>1?(', '+kids[e.id]+' branches'):'');
      b.appendChild(l1);b.appendChild(l2);
      b.title=new Date(e.at).toLocaleString()
        +(lanes>1?'\nBranch: '+(e.br||'main'):'')
        +(e.mk?'\nA checkpoint, which is always kept':'')
        +(e.id===histHead?'\nThe version you are working from':'');
      b.addEventListener('click',function(){
        histSel=e.id;histRows(ov,ix);
        histAutoAgainst(ix,e).then(function(ag){
          if(histSel!==e.id) return;   /* a later click won */
          histAgainst=ag;histCompare(ov,e);});});
      row.appendChild(b);
      var ren=document.createElement('button');
      ren.className='dbtn dh-ren';
      ren.innerHTML=bic('pen');
      ren.title='Name this version';
      ren.setAttribute('aria-label','Name this version');
      ren.addEventListener('click',function(ev){
        ev.stopPropagation();
        askText({title:'Name this version',value:e.nm||histClock(e.at),
          placeholder:histClock(e.at),ok:'Save name'},
        function(v){
        if(v===null) return;
        v=v.trim();
        histSetName(e.id,v).then(function(){
          if(v) e.nm=v; else delete e.nm;
          histRows(ov,ix);
        });
        });
      });
      row.appendChild(ren);
      rail.appendChild(row);
    });
  }
  /* The diagrams make a forty-slide comparison cheap. A real render is
     opt-in per row, built by the same renderer used by presenter
     and notes previews, then scaled into the two comparison columns. */
  function histFullSlides(row,r,then,now,btn){
    var old=row.querySelector('.dh-full');
    if(old){
      old.remove();row.classList.remove('dh-open');
      btn.setAttribute('aria-expanded','false');
      btn.innerHTML=bic('expand')+' Show full slides';
      return;
    }
    var full=document.createElement('div');full.className='dh-full';
    var made=[];
    [['then',r.a,then,r.ai],['now',r.b,now,r.bi]]
      .forEach(function(side){
        var cell=document.createElement('div');
        cell.className='dh-fullcell';
        var cap=document.createElement('span');cap.className='dh-cap';
        cap.textContent=side[0]+(side[1]?', full slide':', not there');
        cell.appendChild(cap);
        if(side[1]&&side[3]>=0){
          var frame=document.createElement('div');
          frame.className='dh-fullframe';
          var node=withDeck(side[2],function(){
            return buildSlideNode(side[3],true);
          });
          if(node){
            /* History is a comparison, never a second live editor. */
            node.setAttribute('inert','');
            node.setAttribute('aria-hidden','true');
            frame.appendChild(node);made.push({frame:frame,node:node});
          }
          cell.appendChild(frame);
        } else {
          var miss=document.createElement('div');
          miss.className='dh-fullmissing';miss.textContent='No slide here';
          cell.appendChild(miss);
        }
        full.appendChild(cell);
      });
    row.appendChild(full);
    made.forEach(function(p){
      var fw=p.frame.clientWidth||480,
        k=slideNodeK(p.node,fw,p.frame.clientHeight||270);
      p.node.style.left=Math.max(0,
        (fw-k*parseFloat(p.node.style.width))/2)+'px';
      p.node.style.transform='scale('+(k||0.5).toFixed(4)+')';
      p.node.style.transformOrigin='top left';
    });
    row.classList.add('dh-open');
    btn.setAttribute('aria-expanded','true');
    btn.innerHTML=bic('minus')+' Hide full slides';
  }
  /* ---- The three views ----
     By slide, by type, and the pictures: three readings of one list, so
     they share deckChanges rather than each walking the decks again. A
     notes page has the first, by note. */
  function chBySlide(body,list,lb){
    var by={},order=[],nts=presKind(pres)==='notes';
    list.forEach(function(c){
      var k=c.no+'|'+(c.id||'')+'|'+c.name;
      if(!by[k]){by[k]=[];order.push(k);}
      by[k].push(c);
    });
    order.forEach(function(k){
      var no=by[k][0].no,nm=by[k][0].name;
      var row=document.createElement('div');
      row.className='dh-ch';
      var h=document.createElement('span');
      h.className='dh-chslide';
      h.textContent=isStarboard()?'The board'
        :nts?nm||'The notes page'
        :+no?(lb?'Page ':'Slide ')+no+(nm?(', '+nm):'')
        :nm||(lb?'The logbook':'Every slide');
      row.appendChild(h);
      var w=document.createElement('span');
      w.className='dh-chwhat';
      w.textContent=by[k].map(chSentence).join(', ');
      row.appendChild(w);
      body.appendChild(row);
    });
  }
  function chByType(body,list,lb){
    var by={},order=[];
    list.forEach(function(c){
      var k=chSentence(c);
      if(!by[k]){by[k]=[];order.push(k);}
      if(by[k].indexOf(c.no)<0) by[k].push(c.no);
    });
    order.sort(function(x,y){return by[y].length-by[x].length;});
    order.forEach(function(k){
      var row=document.createElement('div');
      row.className='dh-ch';
      var h=document.createElement('span');
      h.className='dh-chwhat dh-chlead';
      h.textContent=k;
      row.appendChild(h);
      var w=document.createElement('span');
      w.className='dh-chslide';
      var ns=by[k].filter(Boolean).sort(function(x,y){return x-y;});
      w.textContent=ns.length&&!isStarboard()
        ?(lb?'page':'slide')+(ns.length===1?' ':'s ')
        +ns.join(', '):'';
      row.appendChild(w);
      body.appendChild(row);
    });
  }
  function chSlideRows(body,d,then,now){
    var any=false;
    d.rows.forEach(function(r){
      if(!histAllSlides&&r.st==='same') return;
      any=true;
      var row=document.createElement('div');
      row.className='dh-row st-'+r.st;
      var lab=document.createElement('span');
      lab.className='dh-st';
      lab.textContent=r.st==='same'?'unchanged':r.st;
      row.appendChild(lab);
      [['then',r.a,then],['now',r.b,now]].forEach(function(side){
        var cell=document.createElement('div');
        cell.className='dh-cell';
        var cap=document.createElement('span');
        cap.className='dh-cap';
        cap.textContent=side[1]
          ?(side[0]+', '+slideNoOf(side[2],side[0]==='then'?r.ai:r.bi))
          :(side[0]+', not there');
        cell.appendChild(cap);
        if(side[1])
          cell.appendChild(withDeck(side[2],function(){
            return miniOf(side[1],104);}));
        row.appendChild(cell);
      });
      var acts=document.createElement('div');
      acts.className='dh-acts';
      var look=document.createElement('button');
      look.className='dbtn dh-look';
      look.innerHTML=bic('expand')+' Show full slides';
      look.setAttribute('aria-expanded','false');
      look.addEventListener('click',function(){
        histFullSlides(row,r,then,now,look);
      });
      acts.appendChild(look);
      /* putting one slide back only means anything against the LIVE
         deck: against another version there is nothing to put it into */
      if(r.a&&!histAgainst&&(r.st==='removed'||r.st==='changed')){
        var rb=document.createElement('button');
        rb.className='dbtn dh-one';
        rb.innerHTML=bic('reload')
          +(r.st==='removed'?' Put back':' Use the old version');
        rb.addEventListener('click',function(){
          snapTake('before putting a slide back').then(function(){
            histRestoreSlide(r,then);
            histPanelClose();
          });
        });
        acts.appendChild(rb);
      }
      /* ...or chosen parts of it */
      if(r.st==='changed'&&!histAgainst&&histSel&&mgCan()){
        var mb=document.createElement('button');
        mb.className='dbtn dh-merge';
        mb.innerHTML=bic('merge')+' Merge this '+mgWord();
        mb.title='See both, and choose what to take';
        var msid=(r.b||r.a).sid;
        mb.addEventListener('click',function(){
          var vid=histSel;
          histPanelClose();
          mgOpen({sid:msid,vid:vid});
        });
        acts.appendChild(mb);
      }
      row.appendChild(acts);
      body.appendChild(row);
    });
    if(!any){
      var e2=document.createElement('div');
      e2.className='selpane-empty';
      e2.textContent=isStarboard()?'The board looks the same.'
        :'No slide is different. Tick "every slide" to see '
        +'them all anyway.';
      body.appendChild(e2);
    }
  }
  var histAsks=0;
  function histCompare(ov,ent){
    var body=ov.querySelector('#dh-body'),ask=++histAsks;
    /* a version is read as its text and each of its pictures, which can
       take a moment for a presentation with many, so a message is shown
       while it lasts */
    body.innerHTML='<div class="selpane-empty" role="status">Reading this '
      +'version and the pictures in this version\u2026</div>';
    var wantB=histAgainst?snapRead(histAgainst):Promise.resolve(null);
    Promise.all([snapRead(ent.id),wantB,ent.id===histHead
        ?histLiveIs(ent.id):false]).then(function(got){
      /* versions come at their own speed: one that arrives after another
         was chosen is not drawn under that one's name */
      if(ask!==histAsks||histSel!==ent.id) return;
      /* the live deck in the same form a version is stored in. Raw `pres`
         would be compared against a normPres text, and slideSig is a
         JSON.stringify, so a slide whose keys were merely written in
         another order (`lay` after `annots`) would read as "changed" in
         Pictures, with a "Use the old one" button, while By slide listed
         nothing. */
      var then=got[0],now=histAgainst?got[1]:normPres(pres);
      body.innerHTML='';
      if(!then||(histAgainst&&!now)){
        body.innerHTML='<div class="selpane-empty">That version '
          +'could not be read.</div>';
        return;
      }
      /* The diff reads older to newer. `then` is the version you picked
         and `now` the one it is read against. The newest version opens
         against the one before it, so the pair can arrive newest-first and
         report every addition as a removal. Order the pair by time for
         the reading; the restore buttons below still restore `then`, the
         version you picked. */
      var aEnt=ent,bEnt=histAgainst?histAgainstEnt(ov):null;
      var older=then,newer=now,olderEnt=aEnt,newerEnt=bEnt;
      if(bEnt&&(bEnt.at||0)<(ent.at||0)){
        older=now;newer=then;olderEnt=bEnt;newerEnt=aEnt;}
      var d=deckDiff(older,newer),list=deckChanges(older,newer);
      /* a logbook is its running text, which is no box of any page: its
         two versions are read as their words too */
      var lbk=presKind(older)==='logbook'||presKind(newer)==='logbook',
        nts=presKind(newer)==='notes',
        wd=lbk?hwDiff(older,newer):null,wsay=wd?hwSay(wd):'',
        wordsOn=lbk&&histWords;
      /* the version the file is at, as it was kept: there is nothing in it
         to go back to or to bring over, and while it is the only one,
         nothing to read it against */
      var here=!!got[2];
      if(here&&histIxCache.length<2){
        body.innerHTML='<div class="selpane-empty">This is the only version '
          +'so far. Another is kept when you save, and after five minutes '
          +'of work.</div>';
        return;
      }
      /* ---- what this version is, and what it is being read against */
      var head=document.createElement('div');
      head.className='dh-head2';
      var ttl=document.createElement('span');
      ttl.className='dh-h2t';
      ttl.textContent=histLabel(olderEnt)+' \u2192 '
        +(newerEnt?histLabel(newerEnt):'now')
        +': '+(wsay?wsay+(list.length?', '+chSummary(list):'')
          :chSummary(list));
      head.appendChild(ttl);
      if(!d.byName){
        var warn=document.createElement('span');
        warn.className='dh-h2note';
        warn.textContent='Compared by position: in a version this old, '
          +'an added slide can shift the ones below.';
        head.appendChild(warn);
      }
      body.appendChild(head);
      /* ---- the two ways back, and the compare-with picker */
      var acts=document.createElement('div');
      acts.className='dh-tools';
      var restoreAll=document.createElement('button');
      restoreAll.className='dbtn dh-all';
      restoreAll.innerHTML=bic('reload')+' Go back to this version';
      restoreAll.addEventListener('click',function(){
        var nNow=(pres.slides||[]).length,nThen=(then.slides||[]).length;
        askYes({title:'Go back to this version?',
          what:(lbk||nts||isStarboard()
            ?'The '+(lbk?'logbook':nts?'notes page':'board')
            +' goes back to how it was at '+histLabel(ent)
            :(nNow===1?'This slide is':'These '+nNow+' slides are')
              +' replaced with '+(nThen===1?'the slide':'the '+nThen)
              +' from '+histLabel(ent))+'. This can be undone.',
          ok:'Go back',cancel:'Stay here'},function(y){
          if(y!==true) return;
          snapTake('before going back').then(function(){
            histRestoreDeck(then,ent.id,ent.br||'');histPanelClose();});
        });
      });
      if(!here) acts.appendChild(restoreAll);
      /* Same restore, plus a name, so the work you do next is recorded as
         descending from this version instead of whatever was latest. */
      var branch=document.createElement('button');
      branch.className='dbtn dh-all dh-branch';
      branch.innerHTML=bic('route')+' Branch from here';
      branch.title='Go back to this version on a branch of its own';
      branch.addEventListener('click',function(){
        var suggest=ent.br?(ent.br+' 2'):'alternative';
        askText({title:'Branch from '+histLabel(ent),label:'Name',
          value:suggest,ok:'Branch',blank:true,note:'Your next save builds on this '
            +'version'},function(nm){
        if(nm===null) return;
        nm=nm.trim()||suggest;
        snapTake('before branching').then(function(){
          histRestoreDeck(then,ent.id,nm);
          histPanelClose();
          /* the branch's first dot is where a redo of this lands the
             head, not the version it forked from */
          snapTake('branched: '+nm).then(histMarkHeadNow);
          toast('On branch \u201c'+nm+'\u201d');
        });
        });
      });
      acts.appendChild(branch);
      /* take a slide, objects of it, or one thing about an object, and
         stay where you are */
      if(mgCan()&&!here){
        var mrg=document.createElement('button');
        mrg.className='dbtn dh-all dh-mergefrom';
        mrg.innerHTML=bic('merge')+' Merge '
          +(isStarboard()?'the board':'slides')+' from here';
        mrg.title='Bring slides or objects from this version into '
          +mgBranchName(histBranch);
        mrg.addEventListener('click',function(){
          histPanelClose();
          mgOpen({vid:ent.id});
        });
        acts.appendChild(mrg);
      }
      acts.appendChild(histAgainstPicker(ov,ent));
      body.appendChild(acts);
      /* ---- the three readings; a notes page has the one, by note */
      var view=nts?'slide':histView,tabs=document.createElement('div');
      tabs.className='dh-tabs';
      if(lbk){
        var wb=document.createElement('button');
        wb.className='dbtn dh-tab'+(wordsOn?' on':'');
        wb.textContent='Words';
        wb.title='See what changed in the writing';
        wb.setAttribute('aria-pressed',String(wordsOn));
        wb.addEventListener('click',function(){
          histWords=true;histCompare(ov,ent);});
        tabs.appendChild(wb);
      }
      [['slide','By slide','Each changed slide and what changed'],
       ['type','By type','The same changes grouped by kind'],
       ['pic','Pictures','The two versions side by side']]
        .forEach(function(p){
          var b=document.createElement('button');
          var lit=histView===p[0]&&!wordsOn;
          b.className='dbtn dh-tab'+(lit?' on':'');
          b.textContent=p[1];b.title=p[2];
          /* a logbook has pages */
          if(lbk&&p[0]==='slide'){
            b.textContent='By page';
            b.title='See which pages changed';
          }
          /* a board is one */
          if(isStarboard()&&p[0]==='slide'){
            b.textContent='What changed';
            b.title='See what changed on the board';
          }
          b.setAttribute('aria-pressed',lit.toString());
          b.addEventListener('click',function(){
            histWords=false;histView=p[0];histCompare(ov,ent);});
          tabs.appendChild(b);
        });
      if(histView==='pic'&&!wordsOn&&!isStarboard()){
        var lab=document.createElement('label');
        lab.className='dh-every';
        var cb=document.createElement('input');
        cb.type='checkbox';cb.checked=histAllSlides;
        cb.addEventListener('change',function(){
          histAllSlides=cb.checked;histCompare(ov,ent);});
        lab.appendChild(cb);
        lab.appendChild(document.createTextNode(' every slide'));
        lab.title='Show the slides that did not change as well';
        tabs.appendChild(lab);
      }
      if(!nts) body.appendChild(tabs);
      var list2=document.createElement('div');
      list2.className='dh-chlist';
      if(wordsOn){
        if(!wd.ins&&!wd.del&&!wd.look) list2.innerHTML='<div class="selpane-empty">'
          +(histAgainst?'The words of these two versions are the same.'
            :'The words are as they were in this version.')+'</div>';
        /* (to a paragraph of the logbook on screen, when that is the
           newer of the two) */
        else hwDraw(list2,wd,histAgainst?null:function(key,at){
          histPanelClose();lbGoPara(at,key);});
      } else if(!list.length&&view!=='pic'){
        /* an empty answer must say which two versions were compared:
           "nothing is different between these two" on a screen whose two
           ends cannot be seen makes the panel feel broken */
        list2.innerHTML='<div class="selpane-empty">'
          +(wd&&(wd.ins||wd.del||wd.look)
            ?'Only the text changed. Words shows where.'
            :histAgainst
            ?'These two versions are the same.'
            :'No changes since. Pick an older version.')
          +'</div>';
      } else if(view==='slide') chBySlide(list2,list,lbk);
      else if(view==='type') chByType(list2,list,lbk);
      else chSlideRows(list2,d,older,newer);
      body.appendChild(list2);
    });
  }
  /* which version the selected one is being read against ('' = the deck
     you are editing, which is what you want nine times in ten) */
  /* ...but not for the newest version, which is the one this screen opens
     on. It is the deck you are editing, so reading it against "now" would
     always say "no difference". For the newest version the useful
     question is what it changed, so it is read against the one before it.
     Only applied when nothing has been picked by hand: a comparison
     chosen from the dropdown must stick. */
  /* ...and only while the newest version is the deck you are editing.
     After an edit following a checkpoint it no longer is, and reading a
     picked checkpoint against the version before it gives the wrong diff
     and no "Put it back" / "Use the old one", which render only against
     the live deck. So the newest version's stored text is read and
     compared with the deck as it stands, and the comparison is
     redirected only when they are the same. */
  function histAutoAgainst(ix,ent){
    if(histAgainstPicked) return Promise.resolve(histAgainst);
    if(!ix||ix.length<2||!ent) return Promise.resolve('');
    if(ent.id!==ix[ix.length-1].id) return Promise.resolve('');
    return histLiveIs(ent.id).then(function(same){
      return same?ix[ix.length-2].id:'';});
  }
  /* whether the deck you are editing is the version `id`: the text a save
     would write now, cut at its pictures and laid against the stored
     pieces and the pictures' names (vsIs), so no stored text is read to
     find out */
  function histLiveIs(id){
    if(!id||!pres||!pres.slides) return Promise.resolve(false);
    var K=vsKey(pres.name),txt;
    try{txt=histText();}catch(e){return Promise.resolve(false);}
    return histOps.then(function(){return vsTake(K);}).then(function(){
      return vsPack(txt);
    }).then(function(pk){return vsIs(K,id,pk,txt);})
      .catch(function(){return false;});
  }
  /* The head row says "you are here" only while the deck is still that
     version; on a checkpoint the deck has moved past, the label would be
     wrong. Read once per open (and again after a checkpoint); until it is
     known the row carries no label. */
  var histLiveAtHead=null;
  function histLiveLabel(ov,ix){
    histLiveIs(histHead).then(function(same){
      histLiveAtHead=!!same;
      if(ov&&document.body.contains(ov)) histRows(ov,ix);
    });
  }
  var histIxCache=[];
  function histAgainstEnt(){
    var hit=null;
    histIxCache.forEach(function(e){if(e.id===histAgainst) hit=e;});
    return hit||{at:Date.now()};
  }
  function histAgainstPicker(ov,ent){
    var wrap=document.createElement('label');
    wrap.className='dh-vs';
    var cap=document.createElement('span');
    cap.className='dh-vslab';cap.textContent='Compare with';
    wrap.appendChild(cap);
    var sel=document.createElement('select');
    sel.className='etm dh-vssel';
    sel.title='Compare with now or another version';
    var o0=document.createElement('option');
    o0.value='';o0.textContent='Now';
    sel.appendChild(o0);
    /* a version names its branch only when there is more than one */
    var brs={};
    histIxCache.forEach(function(e){brs[e.br||'']=1;});
    var manyBr=Object.keys(brs).length>1;
    histIxCache.slice().reverse().forEach(function(e){
      if(e.id===ent.id) return;
      var o=document.createElement('option');
      o.value=e.id;
      o.textContent=histLabel(e)+(manyBr?', branch '+(e.br||'main'):'');
      sel.appendChild(o);
    });
    sel.value=histAgainst;
    sel.addEventListener('change',function(){
      /* the one place a comparison is chosen by hand. Picking "now (the
         deck you are editing)" is a choice too and has to stick, or the
         default would reinstate itself on the next click. */
      histAgainst=sel.value;histAgainstPicked=true;
      histCompare(ov,ent);});
    wrap.appendChild(sel);
    return wrap;
  }
  /* One slide back, from the version `then`. In place when the deck still
     has it, otherwise at the index it used to hold; under the heading that
     is there now. What it uses that has been deleted since comes back with
     it (mgCarry). */
  function histRestoreSlide(r,then){
    var copy=JSON.parse(JSON.stringify(r.a));
    var at;
    if(r.bi>=0){
      at=r.bi;
      if(pres.slides[at].sec) copy.sec=pres.slides[at].sec;
      else delete copy.sec;
      pres.slides[at]=copy;
    } else {
      at=Math.min(Math.max(r.ai,0),(pres.slides||[]).length);
      if(typeof partSafeAt==='function') at=partSafeAt(at);
      slideUnder(copy,at);
      pres.slides.splice(at,0,copy);
    }
    mgCarry({base:then,theirs:then},pres,copy);
    syncCustomTypes();
    normSections();
    cur=at;selAnnot=null;selSet=[];
    /* what comes back to a board is where it was, not a new thing on it */
    if(isStarboard()) sbKnowAll();
    markDirty();refresh();
    toast(isStarboard()?'The board is back to the older version'
      :r.bi>=0?'Slide '+slideNo(at)+' put back to the older version'
      :'Slide '+slideNo(at)+' is back');
  }
  function histRestoreDeck(then,fromId,branch){
    /* Where you now are in the tree. Restoring puts the live deck at that
       snapshot, so the next save descends from it, which makes carrying
       on from an old version a fork. */
    /* settle first, so the undo entry pushed below is the deck as it
       stood (a nudge inside its 300 ms, words still in a box) */
    histSettle();
    var headWas={h:histHead,br:histBranch};
    if(fromId!==undefined) histHead=fromId||null;
    if(branch!==undefined) histBranch=branch||'';
    if(fromId!==undefined||branch!==undefined) histPtrSave(pres.name);
    histBrChip();
    var pageWas=pres.page||null,zoomWas=lbZoomHeld();
    var copy=JSON.parse(JSON.stringify(then));
    /* its name, and where it is filed, are where you are, not where it
       was: going back does not move the file */
    copy.name=pres.name;
    ['folder','group'].forEach(function(k){
      if(pres[k]) copy[k]=pres[k]; else delete copy[k];});
    pres=copy;              /* replace/delete every normPres key together */
    /* only another size of page is fitted again */
    if((pres.page||null)!==pageWas) lbZoomPut(zoomWas);
    cur=0;activePane=-1;selAnnot=null;selSet=[];
    /* Installs this version's custom type registry. The undo stack is
       kept: its entries are JSON text, not references into the replaced
       deck, and histRestore reads back every key histState writes, so the
       entry markDirty pushes here is the deck you had. The mark lets that
       undo move the head pointer back with it (10-decks.js). */
    syncCustomTypes();
    /* the linked presentations as they are now, as when a file is opened:
       going back changes this file and none of theirs, so one whose slides
       are edited here is taken as it is */
    if(pres.sections&&partsRefresh(partEditable).length) cur=0;
    var stepWas=histSnap;   /* the undo stack holds at most 50 steps */
    markDirty();
    if(histSnap!==stepWas)
      histMarkHead(headWas,{h:histHead,br:histBranch});
    refresh();renderFilm();renderPresTabs();renderPresRow();
    /* a version that names pictures of the project gets them */
    if(typeof projHydrateHere==='function') projHydrateHere();
    toast('Back to the older version. Ctrl+Z undoes it');
  }
  /* An ordinary snapshot with a name and a mark, so going back to it and
     branching from it use the buttons that already exist. */
  function histCheckpoint(ov){
    askText({title:'Save a checkpoint',label:'Name',
      value:'',ok:'Save',note:'History never clears a checkpoint',
      blank:true},
      function(nm){
    if(nm===null) return;
    nm=nm.trim()||'checkpoint';
    snapTake('checkpoint',undefined,undefined,1).then(function(){
      /* the name you gave it is the version's name: a checkpoint is
         the one version you definitely meant to be able to find */
      return histSetName(histHead,nm);
    }).then(function(){
      toast('Checkpoint \u201c'+nm+'\u201d saved');
      histLiveAtHead=true;   /* the deck is the checkpoint, just taken */
      if(ov&&document.body.contains(ov))
        histIndex().then(function(ix){
          histIxCache=ix;
          /* the checkpoint is the one shown, against the one before it */
          var e=ix.filter(function(x){return x.id===histHead;})[0];
          if(e) histSel=e.id;
          histRows(ov,ix);histIdle(ov,ix);
          if(e) histAutoAgainst(ix,e).then(function(ag){
            if(histSel!==e.id) return;
            histAgainst=ag;histCompare(ov,e);});
        });
    });
    });
  }
  /* the open panel's heading says the branch you are on, once the file has
     more than the one */
  function histBrChip(ix){
    var c=$('#deck-history .dh-onbr'); if(!c) return;
    c.innerHTML=bic('route')+' Branch: '+esc(histBranch||'main');
    c.hidden=!histBranch
      &&!(ix||histIxCache||[]).some(function(e){return !!e.br;});
  }
  /* what the right side says before a version is picked */
  function histIdle(ov,ix){
    if(ix.some(function(e){return e.id===histSel;})) return;
    ov.querySelector('#dh-body').innerHTML='<div class="selpane-empty">'
      +(ix.length?'Pick a version on the left.'
        :'A version is kept when you save, and after five minutes of work.')
      +'</div>';
  }
  /* openHistory(wantId) opens on that version (the open-items bar's rows
     ask for the one they name); without it the newest is shown */
  function openHistory(wantId){
    histPanelClose();
    flushTextEdits();   /* what was typed just now is part of "now" */
    histAgainst='';
    var ov=document.createElement('div');
    ov.className='deck-history';ov.id='deck-history';
    ov.setAttribute('role','dialog');ov.setAttribute('aria-label','History');
    ov.innerHTML='<div class="dh-head">'
      +'<span class="dh-t">History of \u201c'+esc(pres.name||'Untitled')
      +'\u201d</span>'
      +'<span class="dh-onbr" hidden></span>'
      +'<span class="deck-spring"></span>'
      +'<button class="dbtn primary" id="dh-check">'+bic('flag')
      +' Save a checkpoint</button>'
      +'<button class="dbtn" id="dh-close">'+bic('exit')+' Close</button>'
      +'</div><div class="dh-where" id="dh-where">'+esc(histWhereLine())
      +'</div><div class="dh-main">'
      +'<div class="dh-rail" id="dh-list"></div>'
      +'<div class="dh-body" id="dh-body"></div></div>';
    /* Where git is. A deck is not a file on disk (it lives inside the
       notebook or the project file), so its own history is this local
       store, and the repository's history of the file it is saved into is
       the notebook's, which server/vcs.py already lists and opens. The
       two histories answer different questions. */
    /* when a version is kept, and (in the app) where git is, behind the
       title's "?" */
    var dht=ov.querySelector('.dh-t');
    if(dht) dht.parentNode.insertBefore(qBtn('A version is kept when you '
      +'open, save or take a checkpoint, and after five '
      +'minutes of work. A session of work is one dot, not one per change.'
      +'\n\n'+histWhere()
      +(APP.mode==='app'?'\n\nThis is the file\u2019s own history. Git '
        +'commits of the file are in the notebook\u2019s '
        +'Info \u25be \u203a Version history.':''),'History'),
      dht.nextSibling);
    document.body.appendChild(ov);
    ov.querySelector('#dh-close').addEventListener('click',histPanelClose);
    ov.querySelector('#dh-check')
      .addEventListener('click',function(){histCheckpoint(ov);});
    document.addEventListener('keydown',histPanelKey,true);
    /* the list may wait for the versions an older Junoview kept under
       this name to be taken in (vsTake): once for a presentation, and a
       while for a large one. Shown where it is more than a blink. */
    var rail0=ov.querySelector('#dh-list');
    rail0.innerHTML='<div class="selpane-empty" role="status">Reading '
      +'the versions\u2026</div>';
    setTimeout(function(){
      var b=rail0.querySelector('[role="status"]');
      if(b&&document.body.contains(ov)&&pres&&vsTaking[vsKey(pres.name)])
        b.textContent='Making the old versions smaller…';
    },500);
    histIndex().then(function(ix){
      histIxCache=ix;
      histRows(ov,ix);histBrChip(ix);histIdle(ov,ix);
      /* the most recent one is the one you meant, unless the caller
         named one that exists */
      var want=null;
      if(wantId) ix.forEach(function(e){if(e.id===wantId) want=e;});
      if(!want&&ix.length) want=ix[ix.length-1];
      if(want){histSel=want.id;histRows(ov,ix);
        histAutoAgainst(ix,want).then(function(ag){
          if(histSel!==want.id) return;
          histAgainst=ag;histCompare(ov,want);});}
      histLiveLabel(ov,ix);
    });
  }
