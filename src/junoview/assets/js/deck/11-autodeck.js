  /* ================================================================
     11-autodeck.js: slides from the notebook

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     The viewer (app.js) decides what is in scope and hands over a plan:
     {name, sections:[{title, items:[{ref, kind}]}]}. This file turns it
     into slides: one section heading per slide as its title, the
     section's markdown and figures placed beneath, short prose blocks
     sharing a slide, and figures sharing only when the prose still fits
     at the presentation's 21pt body size. Items are notebook cell frames
     with their provenance, captured at once (embedIfAbsent) so the deck
     keeps its pixels when the notebook closes. autoDeckBuild is pure so a
     test can run it; autoDeckBoot() is called from the boot sequence.

     Collections come through here too (64b-collection-slides.js). An item
     of kind 'md' carries its own Markdown and is placed as a Markdown text
     box, laid out by the same rules as prose. A section or an item may
     name the collection item it shows (`ci`); everything made from it
     carries that name and what it shows of it (`cr`: 'title', 'text' or
     'cell'), which keeps the deck linked to the boxes underneath. */

  /* a table (dataset) and a code cell (code, or its printed text) are
     placed as frames, like a figure, when the plan carries them */
  var AUTO_KINDS={note:1,figure:1,diagnostic:1,md:1,dataset:1,code:1,text:1};
  function autoDeckBuild(plan){
    var pr={name:String((plan&&plan.name)||'slides'),slides:[]};
    ((plan&&plan.sections)||[]).forEach(function(sec){
      var title=String((sec&&sec.title)||'').trim();
      var items=((sec&&sec.items)||[]).filter(function(it){
        return it&&(it.ref||it.kind==='md')&&AUTO_KINDS[it.kind];})
        .map(function(it,n){return {it:it,seq:n};});
      /* a section with nothing to show is not a slide: twelve code-only
         sections would be twelve empty headings */
      if(!items.length) return;
      function titleBox(){
        var t={k:'text',x:5,y:4,w:90,h:11,text:title,size:5,b:1,style:'h1'};
        if(sec.ci){t.ci=sec.ci;t.cr='title';}
        return t;
      }
      /* prose: a notebook's markdown cell, or a collection's own note */
      function prose(e){
        return !!e&&(e.it.kind==='note'||e.it.kind==='md');
      }
      function wordsOf(e){
        var it=e.it;
        return typeof it.words==='number'&&it.words>0?it.words:0;
      }
      /* The height the text really takes. The estimate below scales the
         notebook's measurement to the deck's 21pt body and can come up
         short, clipping a note. The import passes plan.measure, which
         renders the note at the slide width and reads it; the estimate
         stays for a plan without one (and for tests that run this builder
         on its own). */
      function noteNeed(e,width){
        var m=(plan&&typeof plan.measure==='function')
          ?+plan.measure(e.it,Math.max(1,+width||84)):0;
        return m>0?m:noteEstimate(e,width);
      }
      function noteHeight(e,width){
        return Math.max(9,Math.min(88,noteNeed(e,width)));
      }
      /* ...and how much wider than its column it is drawn: a display
         equation or a table does not wrap, so beside a figure it was
         cut off at the column's edge (slide 9 of the example). 1 when it
         fits, or when nothing measured it. */
      function noteWide(e,width){
        var m=(plan&&typeof plan.measureWide==='function')
          ?+plan.measureWide(e.it,Math.max(1,+width||84)):1;
        return m>1?m:1;
      }
      function noteEstimate(e,width){
        var it=e.it,px=+it.sourceHeight||0,lines=+it.lines||0;
        var w=Math.max(1,+width||84),srcW=+it.sourceWidth||0;
        /* 28 CSS px at the deck's 1280x720 reference is 21pt. Scale the
           browser-measured notebook block by line height, then account
           for reflow when it is put beside a figure. This is deliberately
           allowed past one-slide height: the caller then gives the prose
           its own slide rather than manufacturing a scrollbar. */
        var srcFont=+it.sourceFontSize||15;
        var srcLine=+it.sourceLineHeight||srcFont*1.45;
        var typeScale=(28*1.35)/srcLine;
        /* Larger glyphs also consume more horizontal space. Without this
           second scale a two-line notebook paragraph became five lines on
           the slide while its frame was only made two lines tall. */
        var glyphScale=28/srcFont;
        var wrapScale=srcW?Math.max(1,
          srcW*glyphScale/(w*12.8)):1;
        if(px) return (px*typeScale*wrapScale+8)/7.2;
        var n=wordsOf(e),perLine=Math.max(6,Math.floor(w/4.5));
        var rows=Math.max(lines||0,n?Math.ceil(n/perLine):0);
        return rows?4+rows*5.25:14;
      }
      function noteWidth(e){
        var it=e.it,px=+it.sourceWidth||0;
        /* Keep approximately the same line breaks after moving from the
           notebook's body size to the deck's 21pt body size, within the
           slide's ordinary 8% margins. */
        var scale=28/(+it.sourceFontSize||15);
        return px?Math.max(48,Math.min(84,px*scale/12.8)):84;
      }
      /* more than its box holds even at 60%: reported, not hidden. A plan
         that asks (plan.overflow) is told which items were cut */
      function overflowed(it){
        if(plan&&Array.isArray(plan.overflow))
          plan.overflow.push(it.ci||it.ref||'');
      }
      function cell(e,box){
        var it=e.it,a;
        if(it.kind==='md'){
          /* a note of your own is a Markdown text box at the deck's 21pt
             body, its words shrunk (never below 60%) as a note frame's
             are when they need more room than they were given */
          var mneed=noteNeed(e,box.w),ms=1;
          if(mneed>box.h+0.5) ms=Math.max(0.6,box.h/mneed);
          if(mneed*0.6>box.h+0.5) overflowed(it);
          a={k:'text',x:box.x,y:box.y,w:box.w,text:String(it.md||''),
            size:+(3.9*ms).toFixed(2),bg:0,align:'left',md:1,style:'body'};
          if(it.ci){a.ci=it.ci;a.cr='text';}
          return {a:a,seq:e.seq};
        }
        a={k:'cell',ref:it.ref,part:it.part
          ||(it.kind==='note'?'output':'figure')};
        Object.keys(box).forEach(function(k){a[k]=box[k];});
        if(it.nbpath) a.nbpath=it.nbpath;
        if(it.ci){a.ci=it.ci;a.cr='cell';}
        if(it.kind==='note'){
          a.autoNote=1;
          /* a note longer than its room is not clipped: its words shrink
             until they fit, as in an AutoFit box, never below 60% */
          var need=noteNeed(e,box.w),wide=noteWide(e,box.w),ts=1;
          if(need>box.h+0.5) ts=box.h/need;
          if(wide>1) ts=Math.min(ts,1/wide);
          if(ts<1) a.ts=Math.max(0.6,+ts.toFixed(3));
          if(ts<0.6) overflowed(it);
        }
        return {a:a,seq:e.seq};
      }
      function addCells(annots,cells){
        cells.sort(function(a,b){return a.seq-b.seq;});
        cells.forEach(function(p,n){
          if(plan&&plan.animations) p.a.anim={type:'fade',order:n};
          annots.push(p.a);
        });
      }
      var i=0;
      while(i<items.length){
        var md=null,fig=null;
        var first=items[i],next=items[i+1];
        if(prose(first)){
          md=first;i++;
          if(next&&!prose(next)){fig=next;i++;}
        } else {
          fig=first;i++;
          if(prose(next)){md=next;i++;}
        }
        var annots=title?[titleBox()]:[];
        var top=title?18:6,h=title?76:88;
        var tall=!!(fig&&typeof fig.it.aspect==='number'
          &&fig.it.aspect<0.82);
        if(md&&fig){
          var pairH=noteHeight(md,tall?84:42);
          /* A portrait figure below prose needs a real picture area. A
             side-by-side pair only needs the prose to fit its column.
             If it does not, put the first item on this slide and revisit
             the second next time; decrementing i preserves source order. */
          var pairFits=(tall?pairH<=h-35:pairH<=h)
            &&noteWide(md,tall?84:42)<=1;
          if(!pairFits){
            if(md.seq<fig.seq) fig=null;
            else md=null;
            i--;
            tall=false;
          }
        }
        var notes=md?[md]:[],usedH=0;
        if(md&&!fig){
          var firstW=noteWidth(md);
          usedH=noteHeight(md,firstW);
          while(i<items.length&&prose(items[i])){
            var nw2=noteWidth(items[i]);
            var nh2=noteHeight(items[i],nw2);
            if(usedH+2+nh2>h) break;
            notes.push(items[i]);usedH+=2+nh2;i++;
          }
        }
        var placed=[];
        if(md&&fig&&tall){
          var mh=noteHeight(md,84);
          placed.push(cell(md,{x:8,y:top,w:84,h:mh}));
          placed.push(cell(fig,{x:14,y:top+mh+3,w:72,h:h-mh-3}));
        } else if(md&&fig){
          placed.push(cell(md,{x:5,y:top,w:42,h:noteHeight(md,42)}));
          placed.push(cell(fig,{x:50,y:top,w:45,h:h}));
        } else if(fig){
          var asp=+fig.it.aspect||1.4,fh=asp>1.9?Math.min(h,54):h;
          placed.push(cell(fig,{x:tall?20:10,y:top+(h-fh)/2,
            w:tall?60:80,h:fh}));
        } else if(notes.length){
          var y=top;
          notes.forEach(function(e){
            var nw=noteWidth(e),nh=Math.min(h,noteHeight(e,nw));
            placed.push(cell(e,{x:(100-nw)/2,y:y,w:nw,h:nh}));
            y+=nh+2;
          });
        }
        addCells(annots,placed);
        pr.slides.push({layout:'blank',panes:[],annots:annots});
      }
    });
    return pr;
  }
  /* the plan, into a new presentation that opens in the editor. Never
     replaces the deck you had. */
  /* Measures a note the way the canvas will draw it (the frame's own
     classes, the deck's 1280x720 reference, zoom 1) in an off-screen host,
     and gives the builder its height as a page percentage. Memoised per
     note and width, since the builder asks the same question when it tries
     a note beside a figure and then on its own. */
  function autoNoteMeasurer(){
    var host=document.createElement('div');
    host.setAttribute('aria-hidden','true');
    host.style.cssText='position:fixed;left:-30000px;top:0;width:1280px;'
      +'visibility:hidden;pointer-events:none;';
    document.body.appendChild(host);
    var memo={},memoW={};
    function mkey(it,w){
      return (it.kind==='md'?('md:'+(it.ci||it.md)):String(it.ref))
        +'|'+(+w).toFixed(2);
    }
    function measure(it,w){
      var key=mkey(it,w);
      if(memo[key]!=null) return memo[key];
      memoW[key]=1;
      var b=null;
      if(it.kind==='md'){
        /* a collection's note, drawn as the deck draws Markdown */
        b=document.createElement('div');b.className='cardbody';
        var nn=document.createElement('div');nn.className='note';
        nn.innerHTML=notesHtml(String(it.md||''));
        b.appendChild(nn);
      } else if(typeof framePart==='function')
        b=framePart(it.ref,it.part||'output');
      if(!b) return (memo[key]=0);
      $$('[id]',b).forEach(function(n){n.removeAttribute('id');});
      var c=document.createElement('div');
      c.className='an-cell an-auto-note';
      c.style.cssText='position:relative;height:auto;width:'
        +(1280*w/100).toFixed(2)+'px;';
      c.appendChild(b);host.appendChild(c);
      var n=c.querySelector('.note')||b;
      /* + the frame's two 1.5px borders, then a hair of slack for the
         rounding between this and the zoomed canvas */
      var px=Math.max(n.scrollHeight||0,b.scrollHeight||0);
      /* the right-most edge of anything inside, against the column */
      var nr=n.getBoundingClientRect(),maxR=nr.right;
      $$('*',n).forEach(function(el){
        var r=el.getBoundingClientRect();
        if(r.width&&r.right>maxR) maxR=r.right;});
      var wide=nr.width?(maxR-nr.left)/nr.width:1;
      memoW[key]=wide>1.02?wide:1;
      host.removeChild(c);
      return (memo[key]=px?(px+3)/7.2+0.8:0);
    }
    measure.wide=function(it,w){
      var key=mkey(it,w);
      if(memoW[key]==null) measure(it,w);
      return memoW[key]||1;
    };
    measure.done=function(){
      if(host.parentNode) host.parentNode.removeChild(host);};
    return measure;
  }
  /* the plan, measured and built but not yet a presentation anywhere.
     Collections take this half and add their links before the deck is kept
     (64b-collection-slides.js). */
  function autoDeckMake(plan){
    var measure=autoNoteMeasurer(),pr;
    try{
      if(plan){plan.measure=measure;plan.measureWide=measure.wide;}
      pr=autoDeckBuild(plan);
    } finally {
      measure.done();
      if(plan){delete plan.measure;delete plan.measureWide;}
    }
    return pr;
  }
  function autoDeckImport(plan){
    var pr=autoDeckMake(plan);
    var where=(plan&&plan.scopeLabel)||'the notebook';
    if(!pr.slides.length){
      toast('No markdown or figures in '+where,5000);
      return 0;
    }
    pr.slides.forEach(function(s){
      (s.annots||[]).forEach(function(a){
        if(a.k==='cell'&&typeof embedIfAbsent==='function') embedIfAbsent(a);
      });
    });
    /* animations asked for by a rule the dialog named (a presentation that
       keeps one for new slides), in place of the plain one per click. Never
       the rule of whichever deck the editor had last, as nothing on screen
       says which that is. */
    var ruleFrom=(plan&&plan.animations&&plan.animRuleFrom)||'';
    var ruled=(ruleFrom&&typeof animRuleForNew==='function')
      ?animRuleForNew(pr,animRuleOfDeck(ruleFrom)):0;
    /* 'keep': a deck made from the notebook is always a new deck, so a
       name that is taken gets the next free one */
    var n=importDeckText(JSON.stringify({presentations:[pr]}),false,'keep');
    /* a new deck is written to the project soon, as an edit is, rather
       than relying on ensureSids to mint its slide ids */
    if(n) deckMadeNew();
    /* what was made; how (headings as titles, a new deck every time) is
       explained by the dialog's "?" */
    if(n) toast(pr.slides.length+' slide'+(pr.slides.length===1?'':'s')
      +' from '+where
      +(ruled?', animated by \u201c'+ruleFrom+'\u201d\u2019s rule':'')+'.',
      5000);
    return n;
  }
  function autoDeckBoot(){
    window.SemApp.deckAuto=autoDeckImport;
    /* the decks whose animation rule Create slides may name. Set here, at
       load, with deckAuto: the editor's tools boot only when first entered,
       so a reader that had not opened a deck would be offered no rule. */
    window.SemApp.deckAnimRules=animRuleNames;
    window.SemDeckAutoBuild=autoDeckBuild;    /* browser-verification hook */
  }
