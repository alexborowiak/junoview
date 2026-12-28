/* 57h2-logbook-breaks.js: where a page of a logbook ends.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Where a page ends ----
     The browser fills a page with the lines that fit and goes on to the
     next (57h: the floats at a page's foot). Where that breaks a rule, the
     page ends earlier: a band is put in from the line it ends before down
     to its foot, and the line and what follows start the next page. The
     rules, in order:
       a page break starts its paragraph on a new page (data-pb);
       lines kept together (data-kl, and every heading): the paragraph goes
         whole to the next page;
       widows and orphans (every paragraph, unless data-nw says not): never
         one line of a paragraph alone at a page's foot or at its head;
       kept with the next (data-kn, and every heading): the paragraph's
         last lines are on the page the next one starts on. A run of them
         goes together. When the run fills the page, the rule is let go,
         as Word lets it go: nothing would fit anywhere.
     Speed: a band changes where every line below it is, and laying a
     hundred pages out again for each band would be felt at every pause in
     the typing. So the column is read once (where each paragraph is, and
     its lines, worked out from its height where it is plain text) and the
     pages are gone through in order. A page that is already right is
     left; one that is not is given its band, and the pages after it are
     worked out from the lines' heights, laid out only when one cannot be
     (a picture its words go round, a line a hair from the foot). Then the
     column is laid out once and read again, to check that the browser
     agrees. Typing that adds no line costs the reading and nothing
     else. */
  var LB_KEEP_ST=/^(title|subtitle|h[123]|toch|bibh|enh|lofh|loth|abbh|tcap)$/;
  var LB_BRK_EPS=0.15;           /* px: nearer the foot, the browser says */
  var LB_BRK_MAX=24;             /* layouts one settle may make */
  /* the rules a paragraph is under */
  function lbBrkRules(el){
    var head=LB_KEEP_ST.test(el.getAttribute('data-st')||'');
    return {pb:el.getAttribute('data-pb')==='1',
      /* a table's header with its first row, the rows of a cell merged
         down (lbTblDress says which) */
      kn:head||el.getAttribute('data-kn')==='1'
        ||(el.__tj===true&&el.hasAttribute('data-tbl')),
      kl:head||el.getAttribute('data-kl')==='1',
      w:el.getAttribute('data-nw')!=='1'};
  }
  /* a paragraph that is one block, never cut by a page's foot: a table's
     row, a picture's line, a line of code, an empty line (deck.css) */
  function lbBrkAtom(el){
    return el.hasAttribute('data-tbl')||el.hasAttribute('data-obj')
      ||el.getAttribute('data-st')==='pre'
      ||((el.hasAttribute('data-pbe')||el.hasAttribute('data-emp'))
        &&!el.hasAttribute('data-list'));
  }
  function lbBrkPx(v){v=parseFloat(v);return v>0?v:0;}
  /* the lines of a paragraph as they are drawn, {t, b} in the column's px:
     a line's runs, an equation in it and a drop cap over the first lines
     are one line */
  function lbBrkRects(el,rg,top,sc){
    rg.selectNodeContents(el);
    lbDcSkip(el,rg);
    var rs=rg.getClientRects(),out=[],cur=null;
    for(var j=0;j<rs.length;j++){
      if(!rs[j].height) continue;
      var t=(rs[j].top-top)/sc,b=(rs[j].bottom-top)/sc,m=(t+b)/2;
      if(cur){
        var cm=(cur.t+cur.b)/2;
        if((m>cur.t&&m<cur.b)||(cm>t&&cm<b)){
          if(t<cur.t) cur.t=t;
          if(b>cur.b) cur.b=b;
          continue;
        }
        if(m<cur.t) continue;     /* a run that wraps, seen again */
      }
      out.push(cur={t:t,b:b});
    }
    return out;
  }
  /* The column as it is laid out. P has a record per paragraph, {i, u, n,
     top, bot, gap, rules}: its first line among all the lines, how many it
     has, its own room above its first and below its last, and the room
     between it and the paragraph before. U has a record per line, {i, k,
     t, b, pg}: its paragraph, its place in it, its box's edges and the
     page it is on. */
  function lbBrkRead(tx,ps,c){
    var T=tx.getBoundingClientRect().top,sc=c.k||1,pitch=c.pitch,
      P=[],U=[],kinds={},rg=document.createRange(),was=null;
    ps.forEach(function(el,i){
      var r=el.getBoundingClientRect(),bt=(r.top-T)/sc,bb=(r.bottom-T)/sc;
      var atom=lbBrkAtom(el),st=el.getAttribute('data-st')||'',
        list=el.getAttribute('data-list')||'';
      /* what its style says is the same for every paragraph alike */
      var key=[st,el.getAttribute('style')||'',list,el.className,atom?1:0,
        was?(was.list?'l':'p')+(was.st==='pre'?'c':'')+(was.atom?'a':''):''].join('|');
      var s=kinds[key];
      if(!s){
        var cs=getComputedStyle(el);
        s=kinds[key]={pt:lbBrkPx(cs.paddingTop),pb:lbBrkPx(cs.paddingBottom),
          mt:lbBrkPx(cs.marginTop),mb:lbBrkPx(cs.marginBottom),
          lh:lbBrkPx(cs.lineHeight),fs:lbBrkPx(cs.fontSize)};
      }
      var p=lbBrkRules(el);
      p.el=el;p.i=i;p.u=U.length;p.atom=atom;
      /* a row taller than a page runs on from one page to the next */
      var rsp=atom&&el.hasAttribute('data-rsp');
      if(rsp){p.w=false;p.kl=false;}
      /* what a line's number asks */
      p.fs=s.fs;p.nl=el.getAttribute('data-nl')==='1';
      p.ob=atom&&el.hasAttribute('data-obj');
      if(atom) p.tb=el.getAttribute('data-tbl')||'';
      p.top=atom?0:s.pt;p.bot=atom?0:s.pb;p.mb=s.mb;p.bb=bb;p.list=list;p.st=st;
      p.gap=0;
      if(was){
        /* a block pushed down by a band is not where it would be */
        p.gap=bt-was.bb;
        if(atom&&(p.gap>Math.max(was.mb,s.mt)+1||p.gap<0))
          p.gap=Math.max(was.mb,s.mt);
      }
      var lines;
      if(rsp) lines=lbRspLines(bt,bb,c);
      else if(atom) lines=[{t:bt,b:bb}];
      else {
        var a=bt+s.pt,z=bb-s.pb,q=s.lh?(z-a)/s.lh:0,nq=Math.round(q),
          pa=Math.floor((a+0.5)/pitch);
        /* plain text on one page with nothing across it: its lines from
           its height */
        if(nq>=1&&Math.abs(q-nq)*s.lh<0.3&&!el.hasAttribute('data-dc')
           &&pa===Math.floor((z-0.5)/pitch)&&z-pa*pitch<=c.bh+0.5
           &&!(c.across||[]).some(function(e){return e.t<z-1&&e.b>a+1;})){
          lines=[];
          for(var k=0;k<nq;k++)
            lines.push({t:a+(z-a)*k/nq,b:a+(z-a)*(k+1)/nq});
        } else {
          var rs=lbBrkRects(el,rg,T,sc);
          if(!rs.length) rs=[{t:a,b:z}];
          lines=rs.map(function(x,k2){
            var m=(x.t+x.b)/2,pg=Math.floor(m/pitch),h=x.b-x.t,half=h/2;
            /* a line of text is as tall as its line spacing says */
            if(s.lh&&h<s.lh*1.5) half=s.lh/2;
            var up=rs[k2-1],dn=rs[k2+1],t=m-half,b=m+half;
            /* two lines meet half-way, but for what stands between them */
            if(up&&Math.floor((up.t+up.b)/2/pitch)===pg){
              if(x.t-up.b<h) t=(up.b+x.t)/2;
            } else if(!up&&Math.floor(a/pitch)===pg&&x.t-a<h) t=a;
            if(dn&&Math.floor((dn.t+dn.b)/2/pitch)===pg){
              if(dn.t-x.b<h) b=(x.b+dn.t)/2;
            } else if(!dn&&Math.floor(z/pitch)===pg&&z-x.b<h) b=z;
            return {t:t,b:b};
          });
          lines=lbDcLines(el,lines);
        }
      }
      p.n=lines.length;
      lines.forEach(function(x,k3){
        U.push({i:i,k:k3,t:x.t,b:x.b,pg:Math.floor((x.t+x.b)/2/pitch)});});
      P.push(p);was=p;
    });
    return {P:P,U:U};
  }
  /* the room between line u and the one before it, on one page */
  function lbBrkSpace(M,u){
    var x=M.U[u];
    if(x.k>0) return 0;
    var p=M.P[x.i],w=M.P[x.i-1];
    return (w?w.bot:0)+p.gap+p.top;
  }
  /* the page whose lines start at `s`, with no band: the line it ends
     before, from the lines' heights. The lines before `from` are on it
     already, where they are. `sure` is false when a line is too near the
     foot to say; y[u] where each line looked at starts. */
  function lbBrkFill(M,s,from,foot,top){
    var U=M.U,u=Math.max(from,s),y=from>s?U[from-1].b-top:0,sure=true,ys={};
    for(;u<U.length;u++){
      var h=U[u].b-U[u].t,t=u===s?0:y+lbBrkSpace(M,u);
      ys[u]=t;
      if(t+h>foot-LB_BRK_EPS&&t+h<foot+LB_BRK_EPS) sure=false;
      if(t+h>foot&&u>s) break;
      y=t+h;
    }
    return {e:u,sure:sure,y:ys};
  }
  /* The rules: the page that starts at line `s` and has room up to line
     `e0` (which starts the next) ends before the line this says */
  function lbBrkDecide(M,s,e0){
    var U=M.U,P=M.P,N=U.length,u,e=e0;
    for(u=s+1;u<=e0&&u<N;u++)
      if(U[u].k===0&&P[U[u].i].pb) return u;
    if(e0>=N||e0<=s) return e0;
    var q=P[U[e].i],k=U[e].k,first=e-k,least=2;
    if(k>0){
      if(q.kl&&first>s){e=first;k=0;}
      /* k lines on this page, n-k on the next */
      if(k>0&&q.w&&(k<least||q.n-k<2)){
        var k2=k<least?0:q.n-2;
        if(k2<least) k2=0;
        if(k2>0&&first+k2>s){e=first+k2;k=k2;}
        else if(k2<=0&&first>s){e=first;k=0;}
      }
      if(k>0) return e;
    }
    /* the page ends between two paragraphs: the one before may have to go
       along, whole or its last lines */
    var e1=e;
    while(e>s){
      var j=P[U[e-1].i],t=j.u;
      if(!j.kn) return e;
      if(!j.kl){
        var take=j.w?2:1;
        if(j.n>=take*2) t=j.u+j.n-take;
      }
      if(t<=s) return e1;
      e=t;
      if(t>j.u) return e;
    }
    return e1;
  }
  /* the pages with something their words go round: a page is worked out
     from its lines' heights only where they are as wide as everywhere */
  function lbBrkObjects(c){
    var out={};
    for(var j=0;j<c.n;j++){
      /* (in columns, a page of the layout is a column of page j / cols) */
      var s=pres.slides[c.at0+Math.floor(j/(c.cols||1))],o='';
      ((s&&s.annots)||[]).forEach(function(a){
        var w=lbWrapOf(a);
        if(w==='square'||w==='tb')
          o+=JSON.stringify([lbClear(s,a),w,a.wside])+';';
      });
      if(o) out[j]=o;
    }
    return out;
  }
  /* a page as it is, in a word: the same the next time, and what was found
     of it then is so now. `z` is the line past the last looked at */
  function lbBrkSig(M,s,e,z,foot,o){
    var h=5381;
    for(var u=s;u<Math.min(M.U.length,z+2);u++){
      var x=M.U[u],p=M.P[x.i];
      h=((h<<5)+h+Math.round((x.b-x.t)*50)+(u>s?Math.round(lbBrkSpace(M,u)*50)*7:0)
        +(x.k===0?p.n*1009:0)+(p.kn?1:0)+(p.kl?2:0)+(p.w?4:0)+(p.pb?8:0))|0;
    }
    return h+':'+(e-s)+':'+Math.round(foot*50)+':'+(o||'');
  }
  /* The bands that end the pages of a column, put in c.forced beside the
     notes' own (`notes`). Returns the column as it then is (lbBrkRead).
     Pages go in order. `real` while the lines on page p are where the
     layout has them; a page given another end makes every one after it a
     page worked out from heights, until it is laid out again. A page the
     heights cannot settle -- a line a hair from the foot, or an end the
     browser did not agree with -- is laid out without its band, and what
     it then shows is the answer (`sure`). */
  function lbBreaks(d2,tx,ps,c,notes){
    var bands={},foot={},objs=lbBrkObjects(c),sure={},tried={},
      memo=tx._lbBrk||{},keep={},laid=0,M=null,last=c.n+LB_EXTRA-1,
      heads={},T=null;   /* a header row again, at a page's top */
    (c.forced||[]).forEach(function(f){
      if(f.th!=null) heads[f.p]={h:f.th,id:f.id};
      else if(!f.fn) bands[f.p]=f.f;});
    notes.forEach(function(f){foot[f.p]=f.f*c.bh;});
    function lay(){
      c.forced.length=0;
      notes.forEach(function(f){c.forced.push(f);});
      Object.keys(heads).map(Number).sort(function(a,b){return a-b;})
        .forEach(function(p){
          c.forced.push({p:p,th:heads[p].h,id:heads[p].id});});
      Object.keys(bands).map(Number).sort(function(a,b){return a-b;})
        .forEach(function(p){c.forced.push({p:p,f:bands[p]});});
      lbFloat(d2);
      M=lbBrkRead(tx,ps,c);
      T=lbThMap(M,c.bh);
      laid++;
    }
    lay();
    for(var pass=0;pass<LB_BRK_MAX;pass++){
      var s=0,p=0,real=true,changed=false,bare=false;
      keep={};
      while(p<last&&s<M.U.length){
        var F=foot[p]!=null?foot[p]:c.bh,top=p*c.pitch,band=bands[p],
          eA=s,fill=null,e0,sig='';
        if(real){
          while(eA<M.U.length&&M.U[eA].pg<=p) eA++;
          if(eA===s){                      /* a page with no words on it */
            if(heads[p]){delete heads[p];changed=true;}
            p++;continue;
          }
        }
        /* what is above the page's first line: the header of the table
           that line is in, with what is under it as far down */
        var hw=lbThWant(M,T,s,c.bh),H=hw?hw.h:0,hd=heads[p];
        if((hd?hd.id:'')!==(hw?hw.id:'')||Math.abs((hd?hd.h:0)-H)>0.4){
          if(hw) heads[p]=hw; else delete heads[p];
          real=false;changed=true;
        } else if(hd) H=hd.h;
        F-=H;top+=H;
        if(real&&band==null) e0=eA;
        else {
          fill=lbBrkFill(M,s,real?eA:s,F,top);
          e0=fill.e;
        }
        if(real&&band!=null){
          sig=lbBrkSig(M,s,eA,e0,F,objs[p]);
          if(sure[p]===s||memo[p]===sig){keep[p]=sig;s=eA;p++;continue;}
        }
        var e=lbBrkDecide(M,s,e0);
        if(real&&band!=null&&laid<LB_BRK_MAX
           &&(!fill.sure||(e!==eA&&tried[p]===s))){
          delete bands[p];bare=true;break;
        }
        if(real&&e===eA){
          /* as it should be; a band that does nothing goes */
          if(band!=null){
            if(e<e0) keep[p]=sig;
            else {delete bands[p];changed=true;}
          }
        } else {
          if(e<e0){
            var x=M.U[e],y=(real&&x.pg===p)?x.t-top:fill?fill.y[e]:null;
            if(y==null) y=F;
            /* from a quarter down the line that is to go: past the line
               before it, and in this one's way */
            bands[p]=Math.max(0,H+y+(x.b-x.t)*0.25)/c.bh;
            if(real&&band==null) sure[p]=s; else tried[p]=s;
          } else delete bands[p];
          real=false;changed=true;
        }
        s=Math.max(e,s+1);p++;
      }
      /* a band on a page past the last line */
      if(!bare&&s>=M.U.length) [bands,heads].forEach(function(of){
        Object.keys(of).forEach(function(q){
          if(+q>=p){delete of[q];changed=true;}});});
      if(!bare&&!changed) break;
      if(laid>=LB_BRK_MAX) break;
      lay();
    }
    tx._lbBrk=keep;
    return M;
  }
  /* ---- The doors: Layout › Keep together, and the right-click menu ------ */
  var LB_KEEPS=[['kn','Keep with next','Keep on the same page as the next paragraph'],
    ['kl','Keep lines together','Never split the paragraph across pages'],
    ['w','Widow and orphan control','No single line left alone at the top or foot '
      +'of a page']];
  /* the paragraphs the caret is in: each rule on for all of them, and
     whether it is theirs to take off (a heading's are not) */
  function lbKeepState(){
    var tx=lbEditor(),ps=tx?paraTouched(tx,true):[],out={kn:false,kl:false,w:true,
      head:ps.length>0,any:ps.length>0};
    if(!ps.length) return out;
    out.kn=out.kl=true;
    ps.forEach(function(p){
      var r=lbBrkRules(p);
      if(!r.kn) out.kn=false;
      if(!r.kl) out.kl=false;
      if(!r.w) out.w=false;
      if(!LB_KEEP_ST.test(p.getAttribute('data-st')||'')) out.head=false;
    });
    return out;
  }
  function lbKeepSet(k,on){
    if(!lbEnsureEditor()) return;
    paraCmd(function(p){
      var key=k==='w'?'nw':k;
      if(k==='w'?!on:on) p[key]=1; else delete p[key];
    });
    lbSettleSoon(0);
  }
  function lbKeepToggle(k){lbKeepSet(k,!lbKeepState()[k]);}
  function lbKeepSync(m){
    var st=lbKeepState();
    $$('.dc-mi[data-keep]',m).forEach(function(b){
      var k=b.dataset.keep,def=LB_KEEPS.filter(function(x){return x[0]===k;})[0];
      b.setAttribute('aria-checked',String(st[k]));
      b.disabled=st.head&&k!=='w';
      b.title=b.disabled?'A heading always stays with the words after it'
        :def[2];
    });
  }
  function lbKeepBoot(){
    var b=$('#lb-keep'),m=$('#lb-keep-menu');
    if(!b||!m) return;
    LB_KEEPS.forEach(function(k){
      var it=document.createElement('button');it.type='button';
      it.className='dc-mi lb-tickmi';it.dataset.keep=k[0];
      it.setAttribute('role','menuitemcheckbox');
      it.textContent=k[1];it.title=k[2];
      it.addEventListener('mousedown',function(e){e.preventDefault();});
      it.addEventListener('click',function(){
        overlayHide(m);b.setAttribute('aria-expanded','false');
        lbKeepToggle(k[0]);});
      m.appendChild(it);
    });
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(e){
      e.stopPropagation();
      lbKeepSync(m);
      if(m.hidden){overlayShow(b,m);floatMenu(b,m);b.setAttribute('aria-expanded','true');}
      else{overlayHide(m);b.setAttribute('aria-expanded','false');}
    });
  }
