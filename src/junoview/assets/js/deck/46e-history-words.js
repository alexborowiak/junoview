/* 46e-history-words.js: what changed in a logbook's words between two
   versions. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- The words of two versions ----
     History reads two versions of a presentation slide by slide and box by
     box. A logbook is its running text, which is no box of any page, so two
     versions of one are read as their paragraphs: which are the same, which
     were put in or taken out, and inside a paragraph that was rewritten,
     which words. Paragraphs are paired by the longest run of whole
     paragraphs the two versions share, then the words of a rewritten
     paragraph the same way. History's Words tab draws the result, and its
     heading counts the words put in and taken out. */
  var HW_BIG=4000000;   /* more pairs than this: only the two ends are matched */
  /* the places two lists share, in order: [[i, j]] */
  function hwLcs(a,b){
    var n=a.length,m=b.length,pre=0,suf=0,out=[],i,j;
    while(pre<n&&pre<m&&a[pre]===b[pre]){out.push([pre,pre]);pre++;}
    while(suf<n-pre&&suf<m-pre&&a[n-1-suf]===b[m-1-suf]) suf++;
    var N=n-pre-suf,M=m-pre-suf;
    if(N&&M&&N*M<=HW_BIG){
      var w=M+1,T=new Uint16Array((N+1)*w);
      for(i=N-1;i>=0;i--) for(j=M-1;j>=0;j--)
        T[i*w+j]=a[pre+i]===b[pre+j]?T[(i+1)*w+j+1]+1
          :Math.max(T[(i+1)*w+j],T[i*w+j+1]);
      i=0;j=0;
      while(i<N&&j<M){
        if(a[pre+i]===b[pre+j]){out.push([pre+i,pre+j]);i++;j++;}
        else if(T[(i+1)*w+j]>=T[i*w+j+1]) i++;
        else j++;
      }
    }
    for(i=0;i<suf;i++) out.push([n-suf+i,m-suf+i]);
    return out;
  }
  /* words, and the spaces between them */
  function hwTokens(t){
    return String(t==null?'':t).match(/\s+|[^\s]+/g)||[];
  }
  function hwWordsIn(t){
    return (String(t==null?'':t).match(/[^\s]+/g)||[]).length;
  }
  /* a rewritten paragraph as runs: [[kind, words]], '=' kept, '-' taken
     out, '+' put in */
  function hwWords(a,b){
    var A=hwTokens(a),B=hwTokens(b),out=[],i=0,j=0;
    function put(k,s){
      if(!s) return;
      var last=out[out.length-1];
      if(last&&last[0]===k) last[1]+=s; else out.push([k,s]);
    }
    hwLcs(A,B).concat([[A.length,B.length]]).forEach(function(p){
      put('-',A.slice(i,p[0]).join(''));
      put('+',B.slice(j,p[1]).join(''));
      if(p[0]<A.length) put('=',A[p[0]]);
      i=p[0]+1;j=p[1]+1;
    });
    return out;
  }
  /* is one paragraph the other rewritten? Half the words of the shorter
     are still there, in order */
  function hwAlike(a,b){
    var A=String(a).match(/[^\s]+/g)||[],B=String(b).match(/[^\s]+/g)||[];
    if(!A.length||!B.length) return false;
    return hwLcs(A,B).length*2>=Math.min(A.length,B.length);
  }
  /* Two lists of paragraphs ([{t, i}], their words and their place) as
     rows, in the newer one's order: {k:'=', t, at}, {k:'+', t, at},
     {k:'-', t} and {k:'~', runs, at} for one rewritten. `at` is the
     paragraph's place in the newer list. */
  function hwParas(A,B){
    var ta=A.map(function(p){return p.t;}),tb=B.map(function(p){return p.t;});
    var rows=[],i=0,j=0;
    hwLcs(ta,tb).concat([[A.length,B.length]]).forEach(function(p){
      var del=A.slice(i,p[0]),ins=B.slice(j,p[1]),x=0;
      /* between two paragraphs that stayed: each one put in is paired with
         the first one taken out that it is a rewriting of */
      ins.forEach(function(nb){
        var hit=-1,k;
        for(k=x;k<del.length&&hit<0;k++) if(hwAlike(del[k].t,nb.t)) hit=k;
        if(hit<0){rows.push({k:'+',t:nb.t,at:nb.i});return;}
        for(k=x;k<hit;k++) rows.push({k:'-',t:del[k].t});
        rows.push({k:'~',runs:hwWords(del[hit].t,nb.t),at:nb.i});
        x=hit+1;
      });
      for(;x<del.length;x++) rows.push({k:'-',t:del[x].t});
      if(p[0]<A.length) rows.push({k:'=',t:A[p[0]].t,at:B[p[1]].i,
        look:A[p[0]].f===B[p[1]].f?0:1});
      i=p[0]+1;j=p[1]+1;
    });
    return rows;
  }
  /* how many words the rows put in and took out, and how many paragraphs
     have the same words with another look: {ins, del, look} */
  function hwCount(rows){
    var c={ins:0,del:0,look:0};
    rows.forEach(function(r){
      if(r.look) c.look++;
      if(r.k==='+') c.ins+=hwWordsIn(r.t);
      else if(r.k==='-') c.del+=hwWordsIn(r.t);
      else if(r.k==='~') r.runs.forEach(function(x){
        if(x[0]==='+') c.ins+=hwWordsIn(x[1]);
        else if(x[0]==='-') c.del+=hwWordsIn(x[1]);
      });
    });
    return c;
  }
  /* "12 words put in, 3 taken out"; '' when the words are the same */
  function hwSay(c){
    var bits=[];
    if(c.ins) bits.push(c.ins+(c.ins===1?' word':' words')+' put in');
    if(c.del) bits.push(c.del+(bits.length?'':(c.del===1?' word':' words'))
      +' taken out');
    if(c.look) bits.push('the look of '+c.look
      +(c.look===1?' paragraph':' paragraphs')+' changed');
    return bits.join(', ');
  }
  /* a version's running text, a section at a time: [{key, paras: [{t,
     i}]}], a paragraph with no words left out */
  function hwSections(d){
    return refLbSections(d).map(function(s){
      var f=s.key?(d.flows&&d.flows[s.key]):d.flow,ps=[];
      try{ps=f?parasFrom(f,f.text||'',f.html||''):[];}catch(e){ps=[];}
      var out=[];
      ps.forEach(function(p,i){
        var t=paraPlain(p.h).split(LB_WC_ZW).join('').replace(/\s+/g,' ').trim();
        if(t) out.push({t:t,i:i,f:JSON.stringify(p,function(k,v){
          return k==='lbl'?undefined
            :typeof v==='string'?v.split(LB_WC_ZW).join(''):v;})});
      });
      return {key:s.key,paras:out};
    });
  }
  /* the words of two versions of a logbook: {secs: [{key, gone, rows}],
     ins, del}, the sections in the newer one's order and then the ones it
     no longer has */
  function hwDiff(older,newer){
    var A=hwSections(older),B=hwSections(newer),seen={},D={secs:[],ins:0,del:0,look:0};
    function add(key,rows,gone){
      var c=hwCount(rows);
      D.ins+=c.ins;D.del+=c.del;D.look+=c.look;
      D.secs.push({key:key,gone:gone,rows:rows,ins:c.ins,del:c.del,look:c.look});
    }
    B.forEach(function(s){
      var was=null;
      A.forEach(function(x){if(x.key===s.key) was=x;});
      seen['$'+s.key]=1;
      add(s.key,hwParas(was?was.paras:[],s.paras),0);
    });
    A.forEach(function(s){
      if(!seen['$'+s.key]) add(s.key,hwParas(s.paras,[]),1);
    });
    return D;
  }
  /* History's Words tab: each paragraph that is different, what was put
     in underlined and what was taken out struck through, with how many
     paragraphs between them are the same. `go(key, at)` goes to a
     paragraph of the logbook on screen (when that is what is compared). */
  function hwDraw(host,D,go){
    var many=D.secs.length>1;
    D.secs.forEach(function(S){
      if(!S.ins&&!S.del&&!S.look) return;
      if(many){
        var h=document.createElement('div');h.className='hw-sec';
        h.textContent=(S.key?(typeof secName==='function'?secName(S.key):S.key)
          :'The first section')+(S.gone?', no longer there':'');
        host.appendChild(h);
      }
      var same=0;
      function gap(){
        if(!same) return;
        var g=document.createElement('div');g.className='hw-same';
        g.textContent=same+(same===1?' paragraph':' paragraphs')+' the same';
        host.appendChild(g);
        same=0;
      }
      S.rows.forEach(function(r){
        if(r.k==='='&&!r.look){same++;return;}
        gap();
        var p=document.createElement('p');p.className='hw-p';
        if(r.look){
          var lk=document.createElement('span');lk.className='hw-same';
          lk.textContent='New look: ';
          p.appendChild(lk);
        }
        (r.k==='~'?r.runs:[[r.k,r.t]]).forEach(function(x){
          var e=document.createElement(x[0]==='+'?'ins':x[0]==='-'?'del':'span');
          e.textContent=x[1];
          p.appendChild(e);
        });
        if(go&&r.k!=='-'&&!S.gone){
          var b=document.createElement('button');b.type='button';
          b.className='cmt-link hw-go';b.textContent='Go to';
          b.title='Closes History with the caret at this paragraph';
          b.addEventListener('click',function(){go(S.key,r.at);});
          p.appendChild(document.createTextNode(' '));
          p.appendChild(b);
        }
        host.appendChild(p);
      });
      gap();
    });
  }
