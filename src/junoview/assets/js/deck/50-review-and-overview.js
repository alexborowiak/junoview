/* 50-review-and-overview.js: the deck as words, the overview map, cuts, and the builder's sidebar.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- What the deck says, in words ----
     Two halves: write the deck out as text that a person or a language
     model can read, and report what looks wrong with it.

     This is not preflight. Preflight is per slide and physical (mm, dpi,
     contrast). This is deck-wide and editorial: words, figures, and
     whether one thing is called two names. The two share no question and
     no unit, so they stay separate lists.

     The export is Markdown text, because it pastes anywhere and reads
     well as it stands. Nothing leaves the machine except the words. It
     says where a figure came from by notebook anchor ("the toe map, from
     demo::toe_map" rather than "[image]").

     The four lints each report what they counted rather than a verdict:
       - a figure nobody mentions: on the slide, no caption, and no text or
         note on that slide that names it.
       - a caption with no figure: `capOf` pointing at nothing, or text
         that reads like a caption and is tied to nothing.
       - two spellings of one thing: terms that are the same once hyphens,
         spaces and case are removed, so "sea-level"/"sea level" and "Toe
         Map"/"toe map" group together. "The"/"the" deliberately do not,
         since they differ only in a sentence-initial capital.
       - a slide with a lot on it: words and items, both counted. */
  var DENSE_WORDS=55, DENSE_ITEMS=12;
  function revText(a){
    if(!a) return '';
    if(a.k==='text') return String(a.text||'');
    if(a.k==='table'&&Array.isArray(a.rows))
      return a.rows.map(function(r){
        return (r||[]).map(function(c){
          return typeof c==='string'?c:((c&&c.t)||'');}).join(' | ');
      }).join('\n');
    return '';
  }
  function slideWordCount(sl){
    var n=0;
    (sl.annots||[]).forEach(function(a){
      if(!a||a.hide||a.priv) return;
      var t=revText(a).trim();
      if(t) n+=t.split(/\s+/).length;
    });
    if(sl.layout==='title')
      n+=String((sl.title||'')+' '+(sl.sub||'')).trim()
        .split(/\s+/).filter(Boolean).length;
    return n;
  }
  /* capOfFig answers the editor's MODEL question and must see every tied
     caption. A review asks the narrower audience question instead. */
  function reviewCaption(sl,a){
    var ci=capOfFig(sl,a);
    var ca=ci>=0?(sl.annots||[])[ci]:null;
    return ca&&!ca.hide&&!ca.priv?ca:null;
  }
  /* Where a figure came from, in one line. */
  function revFigLine(sl,a,map){
    var bits=[];
    var nm=a.ref?refCell(a.ref).split('::').pop():'';
    bits.push(nm||(a.k==='image'?'a placed picture'
      :a.k==='flip'?'a flip book':'a frame'));
    var num=(a.cap&&map[a.cap])?map[a.cap].n:0;
    /* a table is Table N, as its caption and references say */
    if(num) bits[0]=capWord(a)+' '+num+', '+bits[0];
    var ca=reviewCaption(sl,a);
    /* A caption normally travels with its figure, which would bypass
       deckReview's private/hidden guard. Apply the same audience
       boundary before borrowing its words. */
    var cap=ca?revText(ca).trim():'';
    if(cap) bits.push('“'+figSubst(cap,ca,map)+'”');
    if(a.ref) bits.push('from '+a.ref);
    else if(a.k==='image') bits.push('pasted in, not from a notebook');
    if(a.k==='flip'&&Array.isArray(a.frames))
      bits.push(a.frames.length+' frames');
    return bits.join(', ');
  }
  /* What to call a slide in an export that travels. `filmText` names a
     slide by the first thing written on it, which suits the strip where
     private items are visible. Here a slide whose only text is a private
     note would be headed with that note, which must not leave. So the
     heading comes from the same reading order with private items already
     dropped. */
  function revHeading(sl){
    if(!sl) return '';
    if(sl.label) return String(sl.label);
    /* a title's references read as on the slide */
    if(sl.layout==='title'&&sl.title) return figSubst(String(sl.title),null);
    var out='';
    orderedIdx(sl).forEach(function(j){
      if(out) return;
      var a=(sl.annots||[])[j];
      if(!a||a.hide||a.priv||a.capOf) return;
      var t=revText(a).trim();
      /* a table by its first words, not by its Markdown rule "| |" */
      if(a.k==='table') t=[].concat.apply([],a.rows||[]).map(function(c){
        return String(c||'').trim();}).filter(Boolean)[0]||'';
      if(t) out=t.split(/[\r\n]/)[0];
    });
    return out;
  }
  /* code as Markdown has it: in its language, between two runs of
     backticks longer than any its own lines start with */
  function mdFenced(lang,src){
    var f='```';
    src=String(src).replace(/\s+$/,'');
    (src.match(/^\s*`{3,}/gm)||[]).forEach(function(r){
      while(f.length<=r.trim().length) f+='`';});
    return f+lang+'\n'+src+'\n'+f;
  }
  function deckReview(){
    /* a logbook is its running text, written as the document it is */
    if(typeof isLogbook==='function'&&isLogbook()) return lbMarkdown();
    var L=[],map=figNumbers();
    var runs=sectionRuns();
    var n=slideCount();
    var mins=goalTotal();
    L.push('# '+(pres.name||'Untitled presentation'));
    L.push('');
    L.push(n+' slide'+(n===1?'':'s')
      +(runs.filter(function(r){return r.id;}).length
        ?(' in '+runs.filter(function(r){return r.id;}).length
          +(runs.filter(function(r){return r.id;}).length===1?' section'
            :' sections')):'')
      +(mins?(', '+fmtMins(mins)+' planned'):'')
      +(pres.talkMins?(', '+pres.talkMins+'-minute slot'):''));
    if(pres.notes){
      L.push('');
      L.push('## About the whole talk');
      L.push('');
      L.push(String(pres.notes).trim());
    }
    runs.forEach(function(run){
      L.push('');
      L.push('## '+(run.id?(run.name||'Section')
        :(runs.length>1?(typeof partTalkHeads==='function'&&partTalkHeads()?partOwnBase():'(no section)'):'The slides')));
      for(var k=0;k<run.n;k++){
        (function(i){
          var sl=pres.slides[i];
          if(!sl) return;
          L.push('');
          L.push('### '+slideNo(i)+'. '+(revHeading(sl)||'(untitled)'));
          var tags=[];
          if(sl.opt) tags.push('optional');
          if(sl.cuts&&sl.cuts.length)
            tags.push(sl.cuts[0]===CUT_NONE?'in no custom show'
              :'only in: '+sl.cuts.map(function(c){
                return (cutMap()[c]||{}).name||c;}).join(', '));
          if(slideGoal(sl)) tags.push(fmtMins(slideGoal(sl))+' planned');
          if(tags.length) L.push('*'+tags.join(', ')+'*');
          if(sl.layout==='title'){
            if(sl.title) L.push('');
            if(sl.title) L.push('**'+figSubst(sl.title,null)+'**');
            if(sl.sub) L.push(figSubst(sl.sub,null));
          }
          /* in reading order, not storage order, so the slide is said as
             somebody looking at it would read it */
          var words=[],figs=[];
          orderedIdx(sl).forEach(function(j){
            var a=(sl.annots||[])[j];
            /* a private note is not part of the talk, and this export
               travels */
            if(!a||a.hide||a.priv) return;
            /* an empty box's hint was never written by anyone */
            if(a.ph) return;
            if(isFigure(a)){figs.push(revFigLine(sl,a,map));return;}
            if(a.capOf) return;         /* said with its figure */
            /* code, fenced in its language, as Markdown has it */
            if(a.k==='code'){
              if(String(a.text||'').trim())
                words.push(mdFenced(cbLangOr(a.lang).id,a.text));
              return;
            }
            /* an HTML box as its source, fenced as HTML */
            if(a.k==='html'){
              if(String(a.html||'').trim())
                words.push(mdFenced('html',a.html));
              return;
            }
            var t=figSubst(revText(a),a,map).trim();
            if(t) words.push(t);
          });
          if(words.length){
            L.push('');
            words.forEach(function(t){
              L.push(t.split('\n').map(function(ln,li){
                return (li?'  ':'- ')+ln;}).join('\n'));
            });
          }
          if(figs.length){
            L.push('');
            L.push('Figures:');
            figs.forEach(function(f){L.push('- '+f);});
          }
          if(sl.notes){
            L.push('');
            L.push('Speaker notes:');
            String(sl.notes).trim().split('\n').forEach(function(ln){
              L.push('> '+ln);});
          }
          /* the comments, open first, with who wrote them and their
             replies */
          var cms=(Array.isArray(sl.comments)?sl.comments:[]).slice()
            .sort(function(x,y){return (x.done?1:0)-(y.done?1:0);});
          if(cms.length){
            L.push('');
            L.push('Comments:');
            cms.forEach(function(c){
              var who=c.by?(c.by+': '):'';
              L.push('- '+(c.done?'(resolved) ':'')+who
                +String(c.text||'').replace(/\n+/g,' '));
              (Array.isArray(c.re)?c.re:[]).forEach(function(rp){
                L.push('  - '+(rp.by?rp.by+': ':'')
                  +String(rp.text||'').replace(/\n+/g,' '));
              });
            });
          }
        })(run.at+k);
      }
    });
    L.push('');
    return L.join('\n');
  }
  /* the terms, normalised: hyphens, spaces and case out, so the
     variants of one thing land in one bucket */
  function termKey(w){
    return String(w||'').toLowerCase().replace(/[^a-z0-9]+/g,'');
  }
  function reviewLints(){
    /* ...and what is found in a logbook is what Proofread finds */
    if(typeof isLogbook==='function'&&isLogbook()) return lbReviewLints();
    var out=[],map=figNumbers();
    var surfaces={};
    (pres.slides||[]).forEach(function(sl,si){
      var texts=[];
      (sl.annots||[]).forEach(function(a){
        if(!a||a.hide||a.priv) return;
        var t=revText(a); if(t) texts.push(t);
      });
      if(sl.notes) texts.push(String(sl.notes));
      if(sl.layout==='title') texts.push((sl.title||'')+' '+(sl.sub||''));
      var all=texts.join(' ');
      /* --- 1. a figure nobody mentions --- */
      (sl.annots||[]).forEach(function(a,i){
        if(!isFigure(a)||a.hide||a.priv) return;
        if(reviewCaption(sl,a)) return;       /* a PUBLIC caption */
        var num=(a.cap&&map[a.cap])?map[a.cap].n:0;
        var nm=a.ref?refCell(a.ref).split('::').pop():'';
        var named=(num&&new RegExp('\\bfig(?:ure)?\\.?\\s*'+num+'\\b','i')
          .test(all))
          ||(nm&&all.toLowerCase().indexOf(nm.toLowerCase().replace(
            /[_-]+/g,' '))>=0)
          ||(nm&&all.toLowerCase().indexOf(nm.toLowerCase())>=0);
        if(named) return;
        out.push({sev:'warn',si:si,i:i,
          head:'Slide '+slideNo(si)+': a figure with no caption',
          why:'Nothing on the slide says what the figure is.'});
      });
      /* --- 2. a caption with no figure --- */
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.hide||a.priv||a.k!=='text') return;
        var t=revText(a).trim();
        var looks=/^\s*(fig(ure)?\.?\s*\d|table\s*\d)/i.test(t);
        if(a.capOf){
          if(figOfCap(sl,a)>=0) return;
          out.push({sev:'err',si:si,i:i,
            head:'Slide '+slideNo(si)+': a caption with no figure',
            why:'The figure of “'+t.slice(0,60)+'” was deleted.'});
        } else if(looks){
          out.push({sev:'warn',si:si,i:i,
            head:'Slide '+slideNo(si)+': a caption that is not attached to '
              +'anything',
            why:'“'+t.slice(0,60)+'” is not attached to a figure.'});
        }
      });
      /* --- 4. a slide with a lot on it --- */
      var wc=slideWordCount(sl);
      var ic=(sl.annots||[]).filter(function(a){
        return a&&!a.hide&&!a.priv&&!a.capOf;}).length;
      if(wc>DENSE_WORDS||ic>DENSE_ITEMS)
        out.push({sev:'warn',si:si,i:null,
          head:'Slide '+slideNo(si)+': a lot on one slide',
          why:wc+' words, '+ic+' thing'+(ic===1?'':'s')+'.'});
      /* Collect the surfaces for lint 3: single words and adjacent pairs.
         "sea-level" is one token and "sea level" is two, so looking only
         at single tokens would never put the two in one bucket. */
      var toks=all.match(/[A-Za-z][A-Za-z0-9'-]*/g)||[];
      function surf(w){
        var k=termKey(w);
        if(k.length<4) return;
        (surfaces[k]=surfaces[k]||{})[w]=(surfaces[k][w]||0)+1;
      }
      toks.forEach(function(w,i){
        if(w.length>=4) surf(w);
        if(i+1<toks.length){
          var pair=w+' '+toks[i+1];
          if(termKey(pair).length>=6) surf(pair);
        }
      });
    });
    /* --- 3. two spellings of one thing --- */
    Object.keys(surfaces).forEach(function(k){
      var forms=Object.keys(surfaces[k]);
      if(forms.length<2) return;
      /* forms differing only in the first letter's case are a sentence
         beginning, not an inconsistency */
      var real=forms.some(function(a){
        return forms.some(function(b){
          return a!==b&&a.slice(1)!==b.slice(1);});});
      if(!real) return;
      /* No minimum count. Requiring several occurrences would hide the
         commonest case, a term written once each way. Two surfaces that
         normalise to the same string and differ by more than a capital are
         signal enough, and the count is shown. */
      var total=forms.reduce(function(t,f){return t+surfaces[k][f];},0);
      out.push({sev:'warn',si:null,i:null,
        head:'Two spellings of one thing',
        why:forms.map(function(f){
          return '“'+f+'” ×'+surfaces[k][f];}).join(', ')+'.'});
    });
    /* --- 4. a picture nobody has described ---
       This is not "has no alt text": a picture may deliberately carry
       nothing. It reports the picture nobody has decided about, which is
       an omission rather than a choice. It reads the same field the
       renderer does. */
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.priv) return;
        /* a chart is a picture of numbers, and is asked the same */
        if(a.k!=='image'&&a.k!=='flip'&&a.k!=='chart') return;
        if(a.dec||(a.alt&&String(a.alt).trim())) return;
        var what=a.k==='chart'?'chart':'picture';
        out.push({sev:'warn',si:si,i:i,
          head:'Slide '+slideNo(si)+': a '+what+' with no alt text',
          why:'It is read aloud as “'+(annotLabel(a)||what)+'”.'});
      });
    });
    /* --- 5. the talk does not fit the time it has ---
       This restates what slideGoal and goalTotal (the goals added up) and
       rehStats (what each slide took) already know, so the review can
       flag it while there is still time to cut a slide. */
    var goal=goalTotal();
    var st=rehStats(),runs=(st.runs||[]).length;
    if(goal&&runs){
      var real=0,timed=0;
      (pres.slides||[]).forEach(function(sl){
        var a=sl&&sl.sid?st.by[sl.sid]:null;
        if(a&&a.n){real+=a.mean/60;timed++;}
      });
      /* only worth saying when most of the deck has actually been
         rehearsed -- half a run extrapolated to a whole talk is a
         number that looks like evidence and is not */
      if(timed>=Math.ceil((pres.slides||[]).length/2)&&real){
        var over=real-goal;
        if(Math.abs(over)>=Math.max(1,goal*0.1))
          out.push({sev:over>0?'err':'warn',si:null,i:null,
            head:over>0?'This runs long':'This runs short',
            why:'The goals add up to '+fmtMins(goal)+' and '+timed
              +' rehearsed slide'+(timed===1?'':'s')+' averaged '
              +fmtMins(real)+', '+fmtMins(Math.abs(over))
              +(over>0?' over. Cut a slide, or move the goal.'
                :' under. There is time for more.')});
      }
    }
    /* --- 6. a link that goes nowhere ---
       An internal jump is stored by `sid` so reordering cannot repoint it,
       but deleting the target can, silently. This lint reports a broken
       thing rather than a debatable one. */
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,i){
        var l=a&&a.link;
        /* a button whose script was deleted runs nothing */
        if(l&&l.to==='script'&&typeof scrById==='function'&&!scrById(l.id)){
          out.push({sev:'err',si:si,i:i,
            head:'This button runs nothing',
            why:'The script it ran is no longer in this presentation.'});
          return;
        }
        if(!l||l.to!=='slide') return;
        if(linkSlideIdx(l.sid)>=0) return;
        out.push({sev:'err',si:si,i:i,
          head:'This link is broken',
          why:'The slide it goes to was deleted.'});
      });
    });
    /* --- 7. two slides that are the same slide --- */
    var seen={};
    (pres.slides||[]).forEach(function(sl,si){
      var key=(sl.annots||[]).filter(function(a){
        return a&&!a.hide&&!a.priv;
      }).map(function(a){
        return a.k+':'+(revText(a)||a.src||'').slice(0,80);
      }).sort().join('|');
      if(!key||key.length<20) return;    /* an empty slide is not a copy */
      if(seen[key]!=null){
        out.push({sev:'warn',si:si,i:null,
          head:'This slide is a copy of an earlier one',
          why:'Same as slide '+slideNo(seen[key])+'.'});
      } else seen[key]=si;
    });
    /* --- 8. steps that are not what their code says now ---
       A chart's table was read again, or the code was changed, and the code
       was not run after: the show has the old ones. */
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.hide||a.priv||!a.gen||!chcStale(a)) return;
        out.push({sev:'warn',si:si,i:i,
          head:'The steps of this '+chcKind(a).one+' are out of date',
          why:chcStaleSays(a)});
      });
    });
    return out;
  }
  /* The whole review as one export. The .md carries both the lints and the
     readable text, and a JSON export serves anything that is not a person
     (a pre-submission check in CI, for example). Neither recomputes: both
     read reviewLints(), so an export always matches what the panel
     showed. */
  function reviewMarkdown(text,lints){
    if(!lints.length) return text;
    var head='## What this review found\n\n';
    var body=lints.map(function(l){
      var where=(l.si!=null)?('Slide '+slideNo(l.si)+': '):'';
      return '- **'+(l.sev==='err'?'':'')+where+l.head+'.** '+l.why;
    }).join('\n');
    return head+body+'\n\n---\n\n'+text;
  }
  function reviewJson(lints){
    return JSON.stringify({
      deck:pres.name||'',
      slides:(pres.slides||[]).length,
      findings:lints.map(function(l){
        return {severity:l.sev,slide:(l.si==null?null:slideNo(l.si)),
          object:(l.i==null?null:l.i),title:l.head,detail:l.why};
      })
    },null,2);
  }
  /* The panel. The lints first, because they are the reason to open it
     twice; the text below them, because it is the reason to open it at
     all. Both at once rather than two doors: what a lint says and what
     the reviewer will read are the same deck, and having to switch
     between them to check one against the other is the whole problem
     with a separate report. */
  function reviewClose(){
    var ov=$('#deck-review');
    if(ov) ov.remove();
    document.removeEventListener('keydown',reviewKey,true);
  }
  function reviewKey(e){
    if(!$('#deck-review')) return;
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();reviewClose();}
  }
  function openReview(){
    /* copies off for a live presentation (66-live.js) */
    if(typeof liveNoCopy==='function'&&liveNoCopy()) return;
    reviewClose();
    var text=deckReview(),lints=reviewLints();
    var ov=document.createElement('div');
    ov.className='deck-review';ov.id='deck-review';
    ov.setAttribute('role','dialog');ov.setAttribute('aria-label','Review');
    ov.innerHTML='<div class="rv-head">'
      +'<span class="rv-t">Words for review</span>'
      +'<span class="deck-spring"></span>'
      +'<button class="dbtn" id="rv-copy">'+bic('copy')+' Copy</button>'
      +'<button class="dbtn" id="rv-dl">'+bic('markdown')
      +' Save as .md</button>'
      +'<button class="dbtn" id="rv-json" title="The same findings as JSON, for a script">'+bic('code')
      +' Save as .json</button>'
      +'<button class="dbtn" id="rv-close">'+bic('exit')
      +' Close</button></div>'
      +'<div class="rv-main">'
      +'<div class="rv-lints" id="rv-lints"></div>'
      +'<div class="rv-textwrap"><span class="rv-lab">'
      +'Markdown</span>'
      +'<textarea class="rv-text" id="rv-text" readonly '
      +'spellcheck="false"></textarea></div></div>';
    /* why each finding matters, given once behind the title's "?" */
    var rvt=ov.querySelector('.rv-t');
    var rvLb=typeof isLogbook==='function'&&isLogbook();
    if(rvt) rvt.parentNode.insertBefore(qBtn(rvLb?LB_REVIEW_WHY
      :'A figure with no caption leaves the audience guessing.'
      +'\nA caption with no figure will not renumber.'
      +'\nAbove about '+DENSE_WORDS+' words a slide gets read, not heard.'
      +'\nTwo spellings of one thing read as two things.'
      +'\nA picture needs alt text: Object › Alt text. Empty marks it '
      +'decorative.\nA link to a deleted slide is broken.'
      +'\nThe same slide twice is usually a mistake.',
      'Words for review'),rvt.nextSibling);
    document.body.appendChild(ov);
    ov.querySelector('#rv-text').value=text;
    var host=ov.querySelector('#rv-lints');
    var hd=document.createElement('div');
    hd.className='rv-lhead';
    var errs=lints.filter(function(l){return l.sev==='err';}).length;
    hd.textContent=lints.length
      ?(lints.length+' thing'+(lints.length===1?'':'s')+' to look at'
        +(errs?(', '+errs+' serious'):''))
      :'Nothing looks wrong with the content';
    host.appendChild(hd);
    lints.forEach(function(l){
      var b=document.createElement('button');
      b.className='rv-lint sev-'+l.sev;
      var h=document.createElement('span');
      h.className='rv-lh';h.textContent=l.head;
      var w=document.createElement('span');
      w.className='rv-lw';w.textContent=l.why;
      b.appendChild(h);b.appendChild(w);
      if(l.si!=null){
        b.title='Go to slide '+slideNo(l.si);
        b.addEventListener('click',function(){
          reviewClose();
          cur=l.si;selAnnot=(l.i==null?null:l.i);
          selSet=(l.i==null?[]:[l.i]);
          refresh();
        });
      } else b.classList.add('nogo');
      /* a logbook's finding goes to its words */
      if(l.go){
        b.classList.remove('nogo');
        b.title='Go to these words';
        b.addEventListener('click',function(){reviewClose();l.go();});
      }
      host.appendChild(b);
    });
    ov.querySelector('#rv-close').addEventListener('click',reviewClose);
    ov.querySelector('#rv-copy').addEventListener('click',function(){
      var ta=ov.querySelector('#rv-text');
      ta.select();
      var done=false;
      try{done=document.execCommand('copy');}catch(e){}
      if(!done&&navigator.clipboard)
        navigator.clipboard.writeText(text).then(function(){
          toast('Copied');});
      else toast(done?'Copied'
        :'Select the text and copy it');
    });
    ov.querySelector('#rv-dl').addEventListener('click',function(){
      /* the findings and the readable text together */
      var blob=new Blob([reviewMarkdown(text,lints)],
        {type:'text/markdown'});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      a.download=spBase('deck')+'.review.md';
      a.click();
      setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
      toast('Saved .md');
    });
    ov.querySelector('#rv-json').addEventListener('click',function(){
      var blob=new Blob([reviewJson(lints)],{type:'application/json'});
      var a=document.createElement('a');
      a.href=URL.createObjectURL(blob);
      a.download=spBase('deck')+'.review.json';
      a.click();
      setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
      toast(lints.length+' finding'+(lints.length===1?'':'s')
        +' saved as JSON');
    });
    document.addEventListener('keydown',reviewKey,true);
  }
  /* ---- The overview: the whole talk at once ----
     The overview navigates but does not author. It is an overlay over the
     existing model rather than a second editor.

     It is an overlay and not a pane because a pane docks beside the stage
     and takes width, whereas this needs all the room while it is open and
     none afterwards. The spotlight and the presenter view have the same
     shape.

     It draws what already exists: sectionRuns() for the clusters,
     miniDiagram() for the tiles, and the same optional/cut membership the
     playback filter reads. It computes no facts of its own, so it cannot
     disagree with the strip it zooms out from. */
  function overviewClose(){
    var ov=$('#deck-overview');
    if(ov) ov.remove();
    if(ovwIO){ovwIO.disconnect();ovwIO=null;}
    document.removeEventListener('keydown',overviewKey,true);
    ovwKeys=ovwDrawSoon=null;
  }
  /* ...and drawn again whenever the strip is (renderFilm), so what a slide's
     menu does over it shows, whether at once or after a name is given */
  var ovwDrawSoon=null;
  /* while the map is a sorter, its keys are the sorter's; set by
     openOverview, cleared on close */
  var ovwKeys=null;
  /* ---- The sorter's tiles ----
     A tile copies the strip's thumbnail of its slide when the strip holds
     one drawn from exactly the slide's current state (filmThumbSource).
     Otherwise it is drawn only when needed: at once within OVW_NEAR slides
     of the current one, and as it scrolls into view (ovwIO) beyond that,
     in a placeholder box of the same size and the slide's colour. This
     avoids drawing every miniDiagram on each open, pick-up, duplicate and
     delete. Copied or drawn, it is the strip's size shown to scale
     (ovwToScale), so one slide has one picture. */
  var ovwIO=null,OVW_NEAR=32;
  var OVW_H=76;       /* mirrors .ovw-tile .mini-diagram in deck.css */
  /* the strip's drawing in a tile: smaller as a whole, words and all */
  function ovwToScale(c,sl){
    var h=miniHOf(sl),box=document.createElement('span');
    box.className='ovw-pic';
    if(c.style.aspectRatio){
      box.style.aspectRatio=c.style.aspectRatio;c.style.aspectRatio='';}
    c.style.width=c.style.height=(100*h/OVW_H).toFixed(3)+'%';
    c.style.transform='scale('+(OVW_H/h).toFixed(5)+')';
    box.appendChild(c);
    return box;
  }
  function ovwThumb(sl,i,copyOf,body){
    /* in the show the room sees the map, without what only you may see: the
       strip's copy has it, a slide drawn now has not (miniDiagram) */
    var c=(mode==='view'&&sl&&(sl.annots||[]).some(function(a){
      return a&&a.priv;}))?null:copyOf(sl);
    if(c||Math.abs(i-cur)<=OVW_NEAR||!window.IntersectionObserver)
      return ovwToScale(c||miniOf(sl),sl);
    if(!ovwIO) ovwIO=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(!e.isIntersecting) return;
        ovwIO.unobserve(e.target);
        var t=e.target.closest('.ovw-tile'),s2=t&&pres.slides[+t.dataset.i];
        if(!s2||!e.target.parentNode) return;
        var paintWas=paintSlide;
        try{e.target.parentNode.replaceChild(ovwToScale(miniOf(s2),s2),
          e.target);}
        finally{paintSlide=paintWas;}
      });
    },{root:body,rootMargin:'300px'});
    var ph=document.createElement('span');
    ph.className='mini-diagram free mini-lazy';
    if(typeof pageBgOf==='function') ph.style.background=pageBgOf(sl);
    /* the defaults a drawing fills in, filled in now (filmLazyBox) */
    if(sl&&sl.layout==='title'){titleProps(sl,'t');titleProps(sl,'s');}
    filmPrime(sl);   /* ...and the trail a drawing leaves (filmPrime) */
    ovwIO.observe(ph);
    return ph;
  }
  function overviewKey(e){
    if(!$('#deck-overview')) return;
    /* a menu or a question over it has the keys */
    var ask=$('#ask-dlg');
    if($('.film-menu')||(ask&&!ask.hidden)) return;
    if(e.key==='Escape'){
      e.preventDefault();e.stopPropagation();
      /* a search still typed is cleared first, as in the ribbon gallery;
         the map closes on the next Escape */
      var fi=$('#ovw-find');
      if(fi&&document.activeElement===fi&&fi.value){
        fi.value='';fi.dispatchEvent(new Event('input',{bubbles:true}));
        fi.focus();return;
      }
      overviewClose();
      return;
    }
    if(ovwKeys) ovwKeys(e);
  }
  /* ---- The slide sorter ----
     While editing, the map is also a slide sorter. A click picks a slide
     (Ctrl adds or removes one, Shift takes a run), a double-click or Enter
     opens it, and the picked slides drag as one block to anywhere in the
     deck, landing in the section of the slide they are dropped beside, as
     the strip's drop does. Duplicate, New section and Delete act on the
     picked slides, from the buttons and from Ctrl+D and Delete. Ctrl+A
     picks everything and Ctrl+Z undoes, redrawing the sorter. The picked
     set holds slide objects, not their numbers, so it survives every
     reorder. While presenting it stays a plain map: a click goes to the
     slide. */
  var ovwPicks=null;
  function openOverview(){
    overviewClose();
    var sorting=(mode!=='view');
    var picked=[],anchor=null;
    if(sorting&&pres.slides[cur]){picked=[pres.slides[cur]];anchor=picked[0];}
    var ov=document.createElement('div');
    ov.className='deck-overview'+(sorting?' sorting':'');
    ov.id='deck-overview';
    ov.setAttribute('role','dialog');
    ov.setAttribute('aria-label',sorting?'Slide sorter':'Overview map');
    var head=document.createElement('div');
    head.className='ovw-head';
    var t=document.createElement('span');
    t.className='ovw-t';
    head.appendChild(t);
    var tools=null,tb={};
    if(sorting){
      tools=document.createElement('span');tools.className='ovw-tools';
      [['open','play','Open','Go to this slide (Enter, or a double-click)'],
       ['dup','copy','Duplicate','A copy of each picked slide, after it '
         +'(Ctrl+D)'],
       ['sec','plus','New section','Start a section at the first picked '
         +'slide'],
       /* a button to make a section or selection of slides a new
          presentation within this folder */
       ['file','export','New presentation','Move the picked slides to a new '
         +'presentation'],
       /* the picked slides are the "some slides" of the animation rule */
       ['anim','stagger','Animate','Give the picked slides an '
         +'animation rule'],
       /* the strip's per-slide verbs, applied to every picked slide;
          right-click a tile for the rest */
       ['pic','image','Pictures','Save the picked slides as PNG or SVG '
         +'pictures'],
       ['hide','hideslide','Hide','Hide the picked slides when presenting. '
         +'Press again to show them'],
       ['opt','flag','Optional','Mark the picked slides optional for Running late. '
         +'Again to undo'],
       ['del','exit','Delete','Delete the picked slides (Delete)']].forEach(function(b){
        var x=document.createElement('button');
        x.type='button';x.className='dbtn'+(b[0]==='del'?' dbtn-warn':'');
        x.innerHTML=bic(b[1])+' '+b[2];x.title=b[3];
        x.addEventListener('click',function(e){
          e.stopPropagation();act(b[0]);});
        tools.appendChild(x);tb[b[0]]=x;
      });
      head.appendChild(tools);
    }
    var sp=document.createElement('span');
    sp.className='deck-spring';head.appendChild(sp);
    /* The search box filters the map itself instead of showing a separate
       results list. */
    var find=document.createElement('input');
    find.className='ovw-find';find.id='ovw-find';find.type='search';
    find.placeholder='Find a slide';
    find.setAttribute('aria-label','Find a slide by its words or notes');
    /* how many it found, before the box and only while there is a count:
       room kept for it beside Close would be room the title is cut for */
    var cnt=document.createElement('span');
    cnt.className='ovw-fn';head.appendChild(cnt);
    head.appendChild(find);
    var cl=document.createElement('button');
    cl.className='dbtn';cl.innerHTML=bic('exit')+' Close';
    cl.title='Esc';
    cl.addEventListener('click',overviewClose);
    head.appendChild(cl);
    ov.appendChild(head);
    var body=document.createElement('div');
    body.className='ovw-body';
    ov.appendChild(body);
    var dragging=false;
    function pickedIdx(){
      return picked.map(function(s){return pres.slides.indexOf(s);})
        .filter(function(i){return i>=0;}).sort(function(a,b){return a-b;});
    }
    ovwPicks=sorting?pickedIdx:null;
    function openAt(i){
      overviewClose();
      /* While presenting, use go() so the transition plays, the rehearsal
         clock attributes the time and the presenter view follows. Setting
         cur by hand would skip all three. */
      if(mode==='view'){goFresh(i);return;}
      cur=i;activePane=-1;selAnnot=null;selSet=[];
      refresh();
    }
    var drawT=0;
    if(sorting) ovwDrawSoon=function(){
      clearTimeout(drawT);drawT=setTimeout(function(){
        if(ov.isConnected) draw();},60);};
    function draw(){
      clearTimeout(drawT);
      /* the slide you are on is picked when nothing else is left, so the
         keys go on working */
      if(sorting&&!pickedIdx().length&&pres.slides[cur]){
        picked=[pres.slides[cur]];anchor=picked[0];}
      body.innerHTML='';
      if(ovwIO){ovwIO.disconnect();ovwIO=null;}
      var copyOf=filmThumbSource();
      var runs=sectionRuns();
      var n=slideCount();
      /* the name and the count; the sections are the groups below, each
         with its own heading */
      t.textContent=(pres.name||'This presentation')+', '+n+' slide'
        +(n===1?'':'s');
      runs.forEach(function(r){
        var grp=document.createElement('div');
        grp.className='ovw-grp';
        grp.dataset.at=String(r.at);grp.dataset.n=String(r.n);
        grp.dataset.sec=r.id||'';
        var gh=document.createElement('div');
        gh.className='ovw-gh';
        gh.textContent=r.id?(r.name||'Section')
          :(runs.length>1?(typeof partTalkHeads==='function'&&partTalkHeads()?partOwnBase():'(no section)'):'');
        if(gh.textContent) grp.appendChild(gh);
        var tiles=document.createElement('div');
        tiles.className='ovw-tiles';
        for(var k=0;k<r.n;k++){
          (function(i){
            var sl=pres.slides[i];
            var tile=document.createElement('button');
            tile.className='ovw-tile'+(i===cur?' cur':'')
              +(sl&&sl.opt?' opt':'')
              +(sl&&sl.hide?' hid':'')
              +(slideSkipped(i)?' cut':'');
            var num=document.createElement('span');
            num.className='ovw-n';num.textContent=String(slideNo(i));
            tile.appendChild(num);
            tile.dataset.i=String(i);
            tile.appendChild(ovwThumb(sl,i,copyOf,body));
            var lab=document.createElement('span');
            lab.className='ovw-lab';
            lab.textContent=filmText(sl)||'';
            tile.appendChild(lab);
            tile.dataset.i=String(i);
            /* (the words under it are cut at two lines) */
            tile.title=(lab.textContent?lab.textContent+'\n':'')
              +(sorting?'Double-click to open. Drag to move'
                :((sl&&sl.opt?'Optional. ':'')+'Go to slide '+slideNo(i)));
            /* the strip's whole slide menu, over the sorter */
            tile.addEventListener('contextmenu',function(e){
              if(!sorting) return;
              e.preventDefault();e.stopPropagation();
              if(picked.indexOf(sl)<0){picked=[sl];anchor=sl;paint();}
              openFilmMenu(i,e);
            });
            tile.addEventListener('click',function(e){
              if(!sorting){openAt(i);return;}
              if(e.shiftKey&&anchor&&pres.slides.indexOf(anchor)>=0){
                var a0=pres.slides.indexOf(anchor);
                var lo=Math.min(a0,i),hi=Math.max(a0,i);
                picked=shown(pres.slides.slice(lo,hi+1));
              } else if(e.ctrlKey||e.metaKey){
                var at=picked.indexOf(sl);
                if(at>=0) picked.splice(at,1); else picked.push(sl);
                anchor=sl;
              } else {picked=[sl];anchor=sl;}
              paint();
            });
            if(sorting){
              tile.addEventListener('dblclick',function(){openAt(i);});
              tile.draggable=true;
              tile.addEventListener('dragstart',function(e){
                if(picked.indexOf(sl)<0){picked=[sl];anchor=sl;paint();}
                dragging=true;
                try{e.dataTransfer.setData('text/plain','slides');
                  e.dataTransfer.effectAllowed='move';}catch(err){}
              });
              tile.addEventListener('dragend',function(){
                dragging=false;clearMarks();});
            }
            tiles.appendChild(tile);
          })(r.at+k);
        }
        grp.appendChild(tiles);
        body.appendChild(grp);
      });
      paint();
      if(find.value) applyFind();
    }
    function paint(){
      $$('.ovw-tile',body).forEach(function(tl){
        var on=picked.indexOf(pres.slides[+tl.dataset.i])>=0;
        tl.classList.toggle('pick',on);
        if(sorting) tl.setAttribute('aria-pressed',on?'true':'false');
      });
      if(!sorting) return;
      var k=pickedIdx().length,many=k>1?(' '+k):'';
      tb.open.disabled=k!==1;
      tb.dup.disabled=!k;tb.sec.disabled=!k;tb.del.disabled=!k;
      tb.anim.disabled=!k;
      tb.file.disabled=!k||k>=pres.slides.length||isBinderPres(pres);
      tb.dup.innerHTML=bic('copy')+' Duplicate'+many;
      tb.del.innerHTML=bic('exit')+' Delete'+many;
    }
    /* the ones of `list` the search has left on screen. Only those are ever
       picked: Delete would take a slide out of sight. */
    function shown(list){
      return list.filter(function(s){
        var t=body.querySelector(
          '.ovw-tile[data-i="'+pres.slides.indexOf(s)+'"]');
        return !!t&&!t.hidden;});
    }
    function clearMarks(){
      $$('.ovw-tile.drop-before,.ovw-tile.drop-after',body)
        .forEach(function(x){
          x.classList.remove('drop-before');x.classList.remove('drop-after');});
    }
    /* where a drop lands: before or after the tile under the pointer, and
       in that tile's section */
    function dropAt(e){
      var tl=e.target.closest&&e.target.closest('.ovw-tile');
      if(tl&&body.contains(tl)){
        var r=tl.getBoundingClientRect(),i=+tl.dataset.i;
        var after=e.clientX>r.left+r.width/2;
        var s0=pres.slides[i];
        return {tile:tl,after:after,to:after?i+1:i,sec:(s0&&s0.sec)||''};
      }
      var g=e.target.closest&&e.target.closest('.ovw-grp');
      if(g&&body.contains(g))
        return {tile:null,to:+g.dataset.at+(+g.dataset.n),
          sec:g.dataset.sec||''};
      return null;
    }
    if(sorting){
      body.addEventListener('dragover',function(e){
        if(!dragging) return;
        e.preventDefault();
        clearMarks();
        var d=dropAt(e);
        if(d&&d.tile) d.tile.classList.add(d.after?'drop-after':'drop-before');
      });
      body.addEventListener('drop',function(e){
        if(!dragging) return;
        e.preventDefault();dragging=false;clearMarks();
        var d=dropAt(e); if(!d) return;
        moveBlock(d.to,d.sec);
      });
    }
    function moveBlock(to,sec){
      var idxs=pickedIdx(); if(!idxs.length) return;
      /* a part keeps its own order and takes in no slide */
      if(typeof partGuardMove==='function'){
        for(var q=0;q<idxs.length;q++)
          if(partGuardMove(idxs[q],sec)) return;
      }
      var block=idxs.map(function(i){return pres.slides[i];});
      var curSl=pres.slides[cur];
      var before=idxs.filter(function(i){return i<to;}).length;
      idxs.slice().reverse().forEach(function(i){pres.slides.splice(i,1);});
      var at=Math.max(0,Math.min(pres.slides.length,to-before));
      Array.prototype.splice.apply(pres.slides,[at,0].concat(block));
      /* the slides join the section they landed in, as a strip drop does
         -- a section is one contiguous run, and normSections would drag
         a stray straight back */
      block.forEach(function(s2){if(sec) s2.sec=sec; else delete s2.sec;});
      var ci=pres.slides.indexOf(curSl); if(ci>=0) cur=ci;
      normSections();markDirty();refresh();draw();
      toast(block.length===1?'Slide moved':block.length+' slides moved');
    }
    function act(what){
      var idxs=pickedIdx(); if(!idxs.length&&what!=='all') return;
      if(what==='open'){openAt(idxs[0]);return;}
      /* applies one way to all of them: on, unless every one is on
         already */
      if(what==='hide'||what==='opt'){
        var key=(what==='hide')?'hide':'opt';
        var allOn=idxs.every(function(i){return !!pres.slides[i][key];});
        histSettle();
        idxs.forEach(function(i){
          if(allOn) delete pres.slides[i][key]; else pres.slides[i][key]=1;});
        markDirty();renderFilm();draw();
        if(typeof syncHomeDoors==='function') syncHomeDoors();
        var n=idxs.length;
        toast(key==='hide'?(allOn?'Shown again when presenting'
            :'Hidden when presenting')
          :(allOn?'No longer optional':'Optional. Running late skips '
            +(n===1?'it':'them')));
        return;
      }
      if(what==='anim'){
        overviewClose();
        if(typeof animRuleOpen==='function') animRuleOpen(idxs);
        return;
      }
      if(what==='pic'){
        overviewClose();
        spOpen(idxs[0],idxs);
        return;
      }
      if(what==='dup'){
        var copies=[];
        /* last first, so each copy lands after its own slide and the
           numbers of the ones still to copy do not move -- and one undo
           step for the lot */
        idxs.slice().reverse().forEach(function(i){
          var at=slideCopyAt(pres.slides[i],i);
          if(at>=0) copies.unshift(pres.slides[at]);});
        if(copies.length) cur=pres.slides.indexOf(copies[0]);
        activePane=-1;selAnnot=null;selSet=[];
        normSections();markDirty();refresh();
        picked=copies;anchor=copies[0]||null;draw();
        toast(copies.length===1?'Slide duplicated'
          :copies.length+' slides duplicated');
        return;
      }
      if(what==='file'){
        overviewClose();
        if(typeof folderMakeFrom==='function') folderMakeFrom(idxs,'','');
        return;
      }
      if(what==='sec'){
        var first=pres.slides[idxs[0]];
        newSection(idxs[0],'New section');
        var id=first&&first.sec;
        draw();
        if(id&&typeof renameSection==='function')
          renameSection(id,function(){draw();});
        return;
      }
      if(what==='del'){
        var n=idxs.length;
        /* a part's slides are deleted in the part */
        if(typeof partOfSlide==='function'&&idxs.some(function(i){
            return partOfSlide(pres.slides[i]);})){
          toast(partSays(partOfSlide(pres.slides[idxs.filter(function(i){
            return partOfSlide(pres.slides[i]);})[0]])),7000);
          return;
        }
        posterWipeGuard('Delete',n===1?'this poster page':'these poster pages',
          pageOf().poster,function(){
            /* one undo step for the lot, from the exact state before it */
            histSettle();
            idxs.slice().reverse().forEach(function(i){pres.slides.splice(i,1);});
            cur=Math.max(0,Math.min(idxs[0],pres.slides.length-1));
            activePane=-1;selAnnot=null;selSet=[];
            normSections();markDirty();refresh();
            picked=pres.slides[cur]?[pres.slides[cur]]:[];
            anchor=picked[0]||null;draw();
            toast(n===1?'Slide deleted. Ctrl+Z brings it back'
              :n+' slides deleted. Ctrl+Z brings them back');
          });
      }
    }
    ovwKeys=!sorting?null:function(e){
      if(e.target===find) return;
      var ctrl=e.ctrlKey||e.metaKey,k=e.key;
      var stop=function(){e.preventDefault();e.stopPropagation();};
      if(k==='Delete'||k==='Backspace'){stop();act('del');return;}
      /* (on a button at the top it is that button's) */
      if(k==='Enter'&&!head.contains(e.target)){stop();act('open');return;}
      if(ctrl&&!e.altKey&&!e.shiftKey&&/^f$/i.test(k)){
        stop();find.focus();find.select();return;}
      if(ctrl&&(k==='a'||k==='A')){
        stop();picked=shown(pres.slides);anchor=picked[0]||null;paint();
        return;}
      if(ctrl&&(k==='d'||k==='D')){stop();act('dup');return;}
      var p0=pickedIdx();
      if(ctrl&&p0.length&&!e.shiftKey&&/^[cxv]$/i.test(k)){
        stop();
        if(/x/i.test(k)) slideCut(p0[0]);
        else if(/c/i.test(k)){if(slideCopy(p0[0])) slideClipSaid('copied');}
        else if(!slideClip) toast('Copy or cut a slide first');
        else if(slidePaste(p0[p0.length-1])) slideClipSaid('pasted');
        return;
      }
      if(ctrl&&(k==='z'||k==='Z'||k==='y'||k==='Y')){
        stop();
        if(k==='y'||k==='Y'||e.shiftKey) redo(); else undo();
        /* undo hands back new slide objects: the current one stays
           picked, so the keys go on working */
        picked=picked.filter(function(s2){
          return pres.slides.indexOf(s2)>=0;});
        draw();return;
      }
      /* the arrows go from slide to slide and from row to row, Home and End
         to the first and the last, past those a search has put away */
      if(!ctrl&&!e.altKey&&!e.shiftKey&&/^(Arrow|Home$|End$)/.test(k)){
        var tl=$$('.ovw-tile',body).filter(function(x){
            return x.getClientRects().length>0;}),
          at=pickedIdx(),i=at.length?at[at.length-1]:cur,
          to=tl[fdpGridNext(tl.map(function(x){
            var r=x.getBoundingClientRect();return {l:r.left,t:r.top};}),
            tl.findIndex(function(x){return +x.dataset.i===i;}),k)];
        stop();
        if(!to) return;
        picked=[pres.slides[+to.dataset.i]];anchor=picked[0];paint();
        to.focus();
      }
    };
    /* Typing narrows the map. Tiles that do not match are hidden rather
       than the map rebuilt, so slides do not jump under the pointer. */
    function applyFind(){
      var q=find.value.trim();
      if(!q){
        $$('.ovw-tile',ov).forEach(function(t){t.hidden=false;
          t.classList.remove('hit');
          var w=t.querySelector('.ovw-why'); if(w) w.remove();});
        $$('.ovw-grp',ov).forEach(function(g){g.hidden=false;});
        cnt.textContent='';
        if(sorting&&!picked.length&&pres.slides[cur])
          picked=[anchor=pres.slides[cur]];
        paint();
        return;
      }
      var hits={},n=0;
      slideHits(q).forEach(function(h){hits[h.i]=h;n++;});
      $$('.ovw-tile',ov).forEach(function(t){
        var i=+t.dataset.i;
        var h=hits[i];
        t.hidden=!h;
        t.classList.toggle('hit',!!h);
        var w=t.querySelector('.ovw-why');
        if(w) w.remove();
        if(h){
          var e=document.createElement('span');
          e.className='ovw-why';
          e.textContent=(h.where?(h.where+': '):'')+h.snip;
          t.appendChild(e);
        }
      });
      /* a section with nothing left in it stops taking up a heading */
      $$('.ovw-grp',ov).forEach(function(g){
        g.hidden=!$$('.ovw-tile',g).some(function(t){return !t.hidden;});
      });
      cnt.textContent=n?(n+' slide'+(n===1?'':'s')):'nothing';
      picked=shown(picked);paint();
    }
    find.addEventListener('input',applyFind);
    find.addEventListener('keydown',function(e){
      keysHeld(e,true);
      if(e.key==='Escape'){
        if(find.value){find.value='';applyFind();e.preventDefault();}
        return;
      }
      /* Enter goes to the first one, which is what you meant */
      if(e.key==='Enter'){
        var first=$$('.ovw-tile',ov).filter(function(t){
          return !t.hidden;})[0];
        if(first){e.preventDefault();openAt(+first.dataset.i);}
      }
    });
    draw();
    document.body.appendChild(ov);
    /* the picked tile in view, so a long deck opens where you are */
    var curT=body.querySelector('.ovw-tile.cur');
    if(curT&&curT.scrollIntoView) curT.scrollIntoView({block:'center'});
    if(sorting&&curT) curT.focus();
    /* Capture, so Esc closes the map before the editor's own Esc ladder
       reads it as "drop the tool" — the innermost state wins, which is
       the rule that ladder already follows */
    document.addEventListener('keydown',overviewKey,true);
  }
  /* ---- Optional slides, named cuts and running late ----
     A slide carries `opt:1` when it is optional, and a set of cut names in
     `cuts`; a slide is in a cut when it names it. Both live on the slide,
     as sections do: membership stored on the slide survives every splice,
     drag, duplicate and undo, whereas a stored list of indexes has to be
     repaired after each.

     `pres.cuts` holds only the names, as `pres.sections` holds only
     section names. Order and membership are read back off the slide list.

     A slide with no `cuts` is in every cut, so an existing deck is already
     a complete "everything" cut, and naming cuts on a slide narrows it.

     Running late is a live filter that also drops anything marked
     optional. It is not a cut: it is chosen mid-talk rather than before,
     and applies from the current slide onward, since slides already shown
     are not the problem. */
  function cutMap(){
    /* Reads must not recreate an empty map after the last version is
       deleted. newCut is the one lifecycle verb allowed to create it. */
    return (pres&&pres.cuts)||{};
  }
  function hasCut(id){
    return Object.prototype.hasOwnProperty.call(cutMap(),id);
  }
  function cutList(){
    var m=cutMap();
    return Object.keys(m).map(function(id){
      return {id:id,name:String((m[id]&&m[id].name)||id)};
    }).sort(function(a,b){return nameCmp(a.name,b.name);});
  }
  function cutId(){
    var m=cutMap(),n=1;
    while(Object.prototype.hasOwnProperty.call(m,'k'+n)) n++;
    return 'k'+n;
  }
  function cutNameTaken(name,except){
    var want=String(name||'').toLowerCase();
    return cutList().some(function(c){
      return c.id!==except&&c.name.toLowerCase()===want;});
  }
  /* the name a new custom show is offered: Custom show 1, 2... */
  function cutFreeName(){
    var n=cutList().length+1;
    while(cutNameTaken('Custom show '+n,'')) n++;
    return 'Custom show '+n;
  }
  function newCut(name){
    name=String(name||'').trim()||'Short talk';
    if(cutNameTaken(name,'')){
      toast('There is already a custom show called “'+name+'”');return '';
    }
    var id=cutId();
    if(!pres.cuts) pres.cuts={};
    pres.cuts[id]={name:name};
    /* a new show starts with every slide: one that names its shows already
       names this one too (one naming none is in it anyway) */
    (pres.slides||[]).forEach(function(sl){
      if(sl&&Array.isArray(sl.cuts)&&sl.cuts.length&&sl.cuts.indexOf(id)<0)
        sl.cuts.push(id);
    });
    markDirty();
    return id;
  }
  /* the cut currently being SHOWN, or '' for the whole deck. Session
     state, not deck state: which version you are rehearsing today is
     not a property of the document, and sending someone a deck must not
     send them your rehearsal. Same argument matchPick makes. */
  var showCut='',lateFrom=-1;
  var runFilterPres=null;
  /* A cut and Running late belong to one open deck, not to the next deck
     that happens to reuse k1. A deleted or stale active id is also
     repaired at this one read boundary rather than in every caller. */
  /* the show you chose, remembered in this browser for this deck (never in
     the deck, so sending it does not send your rehearsal) */
  function showKey(){return 'jv-show:'+SCOPE+':'+((pres&&pres.name)||'');}
  function activeCut(){
    if(runFilterPres!==pres){
      runFilterPres=pres;lateFrom=-1;
      showCut=lsGet(showKey())||'';
    }
    if(showCut&&!hasCut(showCut)) showCut='';
    return showCut;
  }
  function renameCut(id){
    if(!hasCut(id)) return false;
    var d=cutMap()[id]; if(!d) return false;
    var old=d.name||id;
    /* The editor asks the question itself. The menu re-syncs once the
       answer lands, so this returns false to its caller. */
    askText({title:'Name this custom show',value:old,ok:'Rename'},function(v){
    if(v==null) return;
    v=v.trim(); if(!v||v===old) return;
    if(cutNameTaken(v,id)){
      toast('There is already a custom show called “'+v+'”');return;
    }
    d.name=v;
    markDirty();renderFilm();presenterSync&&presenterSync();
    toast('Custom show renamed to “'+v+'”');
    cutsSync();
    });
    return false;
  }
  function delCut(id){
    if(!hasCut(id)) return false;
    var d=cutMap()[id]; if(!d) return false;
    var name=d.name||id;
    var universal=(pres.slides||[]).filter(function(sl){
      return sl&&Array.isArray(sl.cuts)&&sl.cuts.length
        &&sl.cuts.every(function(c){return c===id;});}).length;
    /* As with renameCut, the editor asks the question itself and the menu
       re-syncs when the answer lands, so this returns false. */
    askYes({title:'Delete the custom show \u201c'+name+'\u201d?',
      what:'No slide is deleted.'
        +(universal?(' '+(universal===1?'1 slide was':universal+' slides were')
          +' only in this custom show. '+(universal===1?'It':'They')
          +' will now be in every custom show.'):''),
      ok:'Delete custom show',cancel:'Keep custom show',danger:true},function(y){
      if(y===true) delCutNow(id);});
    return false;
  }
  function delCutNow(id){
    var d=cutMap()[id]; if(!d) return;
    var name=d.name||id;
    var wasActive=activeCut()===id;
    delete pres.cuts[id];
    (pres.slides||[]).forEach(function(sl){
      if(!sl||!Array.isArray(sl.cuts)) return;
      var keep=sl.cuts.filter(function(c){return c!==id;});
      if(keep.length) sl.cuts=keep; else delete sl.cuts;
    });
    if(!Object.keys(pres.cuts).length) delete pres.cuts;
    if(wasActive) showCut='';
    markDirty();renderFilm();presenterSync&&presenterSync();
    toast('Deleted “'+name+'”. Its slides are still here');
    cutsSync();   /* the menu and the tab's strip, as renameCut does */
  }
  /* a slide is in a cut when it names it — and a slide that names no
     cuts is in all of them, which is what makes an existing deck a
     complete "everything" version on the day this ships. */
  /* A show's own length: its slides, and its minutes where the slides have
     targets (Talk > per-slide time) */
  function cutLength(id){
    var n=0,mins=0,any=false;
    (pres.slides||[]).forEach(function(sl,i){
      if(!sl||sl.hide||slideIsAlt(i)||!inCut(sl,id)) return;
      n++;
      var g=(typeof slideGoal==='function')?slideGoal(sl):0;
      if(g){mins+=g;any=true;}
    });
    return n+' slide'+(n===1?'':'s')
      +(any?', '+(typeof fmtMins==='function'?fmtMins(mins)
        :Math.round(mins)+' min'):'');
  }
  /* a slide in no custom show names only this: an empty list would mean
     every show */
  var CUT_NONE='none';
  function inCut(sl,cut){
    if(!cut) return true;
    var c=sl&&sl.cuts;
    if(!c||!c.length) return true;
    return c.indexOf(cut)>=0;
  }
  /* Skipped, for playback only. Never for the editor: a slide you have
     cut is still a slide you are editing, and hiding it from the strip
     would be how you lose it. */
  function slideSkipped(i){
    var sl=(pres.slides||[])[i];
    if(!sl) return false;
    /* an unstarred alternative is never part of the show; the presenter,
       the arrows, the counter, the overview dimming and the strip's mark
       all read this one predicate */
    if(slideIsAlt(i)) return true;
    /* a hidden slide never plays, whatever the show */
    if(sl.hide) return true;
    if(!(typeof folderPicks==='function'&&folderPicks())
       &&!inCut(sl,activeCut())) return true;
    /* just enough skips only the slides it named */
    if(lateFrom>=0&&i>lateFrom&&sl.opt&&(!lateOnly||lateOnly[i]))
      return true;
    /* a folder's custom show plays one run of this file */
    if(typeof folderSkip==='function'&&folderSkip(i)) return true;
    return false;
  }
  /* the next slide playback should land on, in a direction. Returns -1
     when there is nothing left that way. */
  function nextShown(from,dir){
    var n=(pres.slides||[]).length;
    for(var i=from+dir;i>=0&&i<n;i+=dir)
      if(!slideSkipped(i)) return i;
    return -1;
  }
  /* where a show that is sent to slide `i` lands: there, or on the next
     slide it shows, or on the one before */
  function shownAt(i){
    if(!slideSkipped(i)) return i;
    var to=nextShown(i,1);
    if(to<0) to=nextShown(i,-1);
    return to<0?i:to;
  }
  /* One ordered answer for presenter numbering as well as playback. Raw
     deck indexes are wrong once a named cut or Running late removes
     anything between two shown slides. */
  function shownSlides(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,i){
      if(!slideSkipped(i)) out.push(i);
    });
    return out;
  }
  function setCut(id){
    activeCut();
    if(id&&!hasCut(id)) id='';
    showCut=id||'';
    lsSet(showKey(),showCut);
    /* landing on a slide the cut excludes would be a talk that starts
       on a slide it is not showing */
    if(mode==='view'&&slideSkipped(cur)){
      var to=nextShown(cur,1);
      if(to<0) to=nextShown(cur,-1);
      if(to>=0) go(to);
    }
    presenterSync&&presenterSync();
    renderFilm();
    toast(id?('Showing \u201c'+(cutMap()[id]||{}).name+'\u201d')
      :'Showing every slide');
  }
  /* One control, mid-talk, that drops the rest of the optional slides from
     here onward. Slides already shown are left alone. */
  /* Running late says what it saves and suggests which optional slides to
     drop. A slide's time is the mean of this show's rehearsals, else its
     target. A slide with neither is counted apart, and "saves" then says
     "at least". Behind is the presenter view's own sum: the clock against
     the plan by this slide (planSoFar). Just enough is the fewest optional
     slides ahead, longest first, whose times cover how far behind you are,
     and it skips only those (lateOnly). Running late itself still skips
     every optional slide. */
  var lateOnly=null;    /* the slides "just enough" skips, or null */
  var lateTick=0;       /* the Talk panel's note, while it is open */
  function lateAhead(from){
    var out=[],cut=activeCut();
    var by=(typeof rehStats==='function')?rehStats().by:{};
    (pres.slides||[]).forEach(function(sl,i){
      if(i<=from||!sl||!sl.opt||sl.hide||slideIsAlt(i)||!inCut(sl,cut))
        return;
      if(typeof folderSkip==='function'&&folderSkip(i)) return;
      var r=sl.sid&&by[sl.sid],sec=0;
      if(r&&r.n&&r.mean>0) sec=Math.round(r.mean);
      else {
        var g=(typeof slideGoal==='function')?slideGoal(sl):0;
        if(g) sec=Math.round(g*60);
      }
      out.push({i:i,sec:sec});
    });
    return out;
  }
  /* the seconds the plan expects on the clock by the slide on screen --
     the targets so far, else the talk's minutes shared out evenly -- or
     null with no plan */
  function planSoFar(){
    var shown=shownSlides(),at=shown.indexOf(cur);
    if(at<0) return null;
    var goals=0,any=false;
    shown.slice(0,at+1).forEach(function(ix){
      var g=(typeof slideGoal==='function')?slideGoal(pres.slides[ix]):0;
      if(g){goals+=g;any=true;}
    });
    if(any) return Math.round(goals*60);
    if(pres.talkMins&&shown.length)
      return Math.round(pres.talkMins*60*(at+1)/shown.length);
    return null;
  }
  /* how far behind the plan the talk is, in seconds (less than nothing:
     ahead), or null before a talk or with no plan */
  function lateBehind(){
    if(mode!=='view'||typeof presStart!=='number'||!presStart) return null;
    var plan=planSoFar();
    if(plan==null) return null;
    return presNow()-presFrom-plan;
  }
  /* the fewest slides whose times cover `need` seconds, longest first;
     null when every one would be needed (that is Running late itself)
     or when nothing is known */
  function lateEnough(list,need){
    if(!(need>=30)) return null;
    var timed=list.filter(function(x){return x.sec>0;})
      .sort(function(a,b){return b.sec-a.sec||a.i-b.i;});
    var pick=[],sum=0;
    for(var k=0;k<timed.length&&sum<need;k++){pick.push(timed[k]);sum+=timed[k].sec;}
    if(!pick.length||sum<need||pick.length>=list.length) return null;
    pick.sort(function(a,b){return a.i-b.i;});
    return {pick:pick,sec:sum};
  }
  function lateClock(sec){
    sec=Math.max(0,Math.round(sec));
    return Math.floor(sec/60)+':'+('0'+(sec%60)).slice(-2);
  }
  /* "slides 7 and 9", by the numbers the strip shows */
  function lateNames(pick){
    var n=pick.map(function(x){return String(slideNo(x.i));});
    return (n.length===1?'slide ':'slides ')
      +(n.length<3?n.join(' and ')
        :n.slice(0,-1).join(', ')+' and '+n[n.length-1]);
  }
  /* what Running late would do (or did) from here, in words:
     {saves, sec, n, behind, enough} */
  function lateSays(){
    var from=lateFrom>=0?lateFrom:cur;
    var list=lateAhead(from),sec=0,unknown=0;
    if(lateFrom>=0&&lateOnly)
      list=list.filter(function(x){return lateOnly[x.i];});
    list.forEach(function(x){if(x.sec) sec+=x.sec; else unknown++;});
    var n=list.length,words='';
    if(lateFrom>=0){
      /* on: what it saved, of the slides it skips */
      if(sec) words='saved '+(unknown?'at least ':'')+lateClock(sec);
    } else if(n){
      words=n+' optional slide'+(n===1?'':'s')+' ahead';
      if(sec) words+=', saves '+(unknown?'at least ':'')
        +lateClock(sec);
    }
    var b=lateBehind(),bw='';
    if(b!=null&&Math.abs(b)>=30)
      bw='you’re '+lateClock(Math.abs(b))+(b>0?' behind':' ahead');
    var en=(lateFrom<0&&b!=null)?lateEnough(list,b):null;
    return {saves:words,sec:sec,n:n,behind:bw,enough:en};
  }
  /* Running late skips the optional slides: with none it has nothing to
     do, and its buttons stay away */
  function lateCan(){
    return lateFrom>=0||(pres.slides||[]).some(function(s){return s&&s.opt;});
  }
  function syncLateButton(){
    var b=$('#deck-late'); if(!b) return;
    var on=lateFrom>=0;
    var say=(mode==='view')?lateSays():{saves:'',behind:'',enough:null};
    b.hidden=(mode!=='view')||!lateCan();
    b.setAttribute('aria-pressed',on?'true':'false');
    b.innerHTML=bic('flag')+(on?' Running late: on':' Running late');
    b.title=(on?'Show the optional slides again (L)'
      :'Skip the optional slides that are left (L)')
      +(say.saves?'\n'+say.saves.charAt(0).toUpperCase()+say.saves.slice(1):'')
      +(say.behind?'\n'+say.behind.charAt(0).toUpperCase()+say.behind.slice(1):'');
    /* and the Talk panel's, which says its state in a word */
    var tb=$('#talk-late');
    if(tb){
      tb.setAttribute('aria-pressed',on?'true':'false');
      tb.parentNode.hidden=!lateCan();
      var st=tb.querySelector('.tk-state');
      if(st) st.textContent=on
        ?(lateOnly?'On, skipping '+Object.keys(lateOnly).length
          +' optional slide'+(Object.keys(lateOnly).length===1?'':'s')
          :'On, skipping optional slides'):'Off';
      tb.title=b.title;
    }
    /* what it saves and how far behind, under the row, and the fewest
       slides that would catch you up */
    var nt=$('#talk-late-note');
    if(nt){
      var bits=[say.saves,say.behind].filter(Boolean);
      nt.textContent=bits.join(', ');
      nt.hidden=!bits.length;
    }
    var je=$('#talk-late-enough');
    if(je){
      je.hidden=!say.enough;
      if(say.enough){
        var lab=je.querySelector('.tk-state');
        var t='Skip just '+lateNames(say.enough.pick)+', saves '
          +lateClock(say.enough.sec);
        if(lab) lab.textContent=t;
        je.title='Skip just enough to catch up: '+lateNames(say.enough.pick);
        je.dataset.only=say.enough.pick.map(function(x){return x.i;}).join(',');
      }
    }
  }
  function initPresenterControls(){
    var b=$('#deck-late');
    if(b) b.addEventListener('click',function(){
      runLate(lateFrom<0);
    });
    var tb=$('#talk-late');
    if(tb) tb.addEventListener('click',function(e){
      e.stopPropagation();runLate(lateFrom<0);});
    /* just enough */
    var je=$('#talk-late-enough');
    if(je) je.addEventListener('click',function(e){
      e.stopPropagation();
      runLate(true,(je.dataset.only||'').split(',').filter(Boolean)
        .map(Number));
    });
    syncLateButton();
  }
  /* `only` is the slides to skip (just enough); without it, every optional
     slide ahead */
  function runLate(on,only){
    var say=on?lateSays():null;
    lateFrom=on?cur:-1;
    lateOnly=null;
    if(on&&only&&only.length){
      lateOnly={};
      only.forEach(function(i){lateOnly[i]=1;});
    }
    syncLateButton();
    renderFilm();
    updateVNav();     /* how many slides the show has now */
    presenterSync&&presenterSync();
    if(!on){toast('Running late is off: every slide will show');return 0;}
    var sec=0,n=lateAhead(cur).filter(function(x){
      return !lateOnly||lateOnly[x.i];}).length;
    if(lateOnly&&say){
      (lateAhead(cur)).forEach(function(x){if(lateOnly[x.i]) sec+=x.sec;});
      toast(n?('Skipping '+lateNames(lateAhead(cur).filter(function(x){
        return lateOnly[x.i];}))+', to save '+lateClock(sec))
        :'No optional slides left');
      return n;
    }
    toast(n?('Skipping '+n+' optional slide'+(n===1?'':'s')
      +(say&&say.sec?', to save '+lateClock(say.sec):'')
      +(say&&say.behind?' ('+say.behind+')':''))
      :'No optional slides left');
    return n;
  }
  function toggleOptional(i){
    var sl=(pres.slides||[])[i],ix=filmMeant(i); if(!sl) return;
    if(ix.length>1){optSlides(ix);return;}
    if(sl.opt) delete sl.opt; else sl.opt=1;
    markDirty();renderFilm();
    toast(sl.opt?'Optional. Running late skips it':'No longer optional');
  }
  /* Hide slide, as in PowerPoint: the slide stays in the deck, in its place
     and with its number, and the show goes straight past it. This differs
     from Optional, which plays unless you are running late. */
  function toggleSlideHidden(i){
    var sl=(pres.slides||[])[i],ix=filmMeant(i); if(!sl) return;
    if(ix.length>1){hideSlides(ix);return;}
    if(sl.hide) delete sl.hide; else sl.hide=1;
    markDirty();renderFilm();
    if(typeof syncHomeDoors==='function') syncHomeDoors();
    /* no toast: the strip marks the slide hidden and the button stays
       pressed */
  }
  /* In one show, out of one show. A slide naming no shows is in every one,
     and the menu ticks every one. The toggle therefore starts from every
     show the slide is in, so clicking a ticked show removes it from that
     show only. Several picked slides all go in, or, when every one is in
     already, all come out. */
  function toggleSlideCut(i,id){
    if(!id||!hasCut(id)) return;
    var ss=filmMeant(i).map(function(k){return (pres.slides||[])[k];})
      .filter(Boolean);
    var out=ss.every(function(sl){return inCut(sl,id);});
    ss.forEach(function(sl){
      if(inCut(sl,id)!==out) return;
      var c=(sl.cuts&&sl.cuts.length)
        ?sl.cuts.filter(function(x){return x!==CUT_NONE;})
        :cutList().map(function(x){return x.id;});
      var at=c.indexOf(id);
      if(at>=0) c.splice(at,1); else c.push(id);
      /* in every show again: back to naming none */
      if(cutList().every(function(x){return c.indexOf(x.id)>=0;})) c=[];
      /* in none of them (the only show, say): said so, since naming none
         means every show */
      else if(!c.length) c=[CUT_NONE];
      /* an empty list means "every cut", so it is dropped rather than
         stored — the same empty-is-absent rule sections and styles use */
      if(c.length) sl.cuts=c; else delete sl.cuts;
    });
    markDirty();renderFilm();
  }
  /* A jump in the show (its number, the map, Home, a link): the slide from
     its start, with nothing shown that a click brings in, even when it is
     an earlier slide or the one already there. */
  function goFresh(n){
    if(mode!=='view'){go(n);return;}
    if(n===cur){
      showEndSet(false);
      if(!revealCount) return;
      revealCount=0;renderSlide();presenterSync();autoArm();
      return;
    }
    advFresh=true;
    try{go(n);}finally{advFresh=false;}
  }
  /* The show goes on in another file (a project's show, the Talk panel's
     File): what go() does round a change of slide, round one of file.
     `open` puts the file on screen and sets `cur`. `back`: it is the file
     before, whose slide is shown as it was left, fully built. */
  function goFile(open,back){
    autoStop();
    showEndSet(false);
    toastAway();
    /* while the file being left is still the open one */
    captureFlip(cur);
    rehFileOff();presFileOff();
    open();
    cur=shownAt(cur);
    revealCount=back?buildsForSlide(cur):0;
    selAnnot=null;selSet=[];
    mediaForget();
    rehFileOn();presFileOn();
    partShowNote();
    refresh();
    playFlip();
    narrSlideChanged();
    setTimeout(autoArm,0);
    presenterSync();
  }
  function go(n){
    var prev=cur;
    if(typeof showEndSet==='function') showEndSet(false);
    /* a pending self-advance belongs to the slide that armed it */
    autoStop();
    cur=Math.max(0,Math.min(pres.slides.length-1,n));
    /* clamped no-op: keep build + selection state, and the slide's own time
       starts again */
    if(cur===prev){autoArm();return;}
    /* what a message said of the last slide does not follow the show */
    if(mode==='view') toastAway();
    /* presenting: where the show now stands in this slide's part */
    if(typeof partShowNote==='function') partShowNote();
    /* and, into another presentation, the talk's way across */
    if(typeof pzCross==='function') pzCross(prev);
    /* stepping back into a slide shows it fully built; forward starts fresh */
    /* unless the show has gone round to its start, or jumped (goFresh) */
    revealCount=(mode==='view'&&cur<prev&&!advFresh)?buildsForSlide(cur):0;
    /* Arm on arrival too, so a slide whose first build is delayed starts
       counting when you land on it, not on a click. Deferred so it arms
       against the slide that is actually on screen. */
    setTimeout(autoArm,0);
    selAnnot=null;selSet=[];   /* never carry a selection across slides */
    mediaForget();             /* the next slide's clips start afresh */
    /* Measure before the rebuild: renderSlide empties the stage, so the
       outgoing geometry has to be taken here. */
    captureFlip(prev);
    /* The time so far belongs to the slide being left, which is why this
       is here rather than after the render. */
    rehSlideChanged();
    refreshNav();
    playFlip();
    /* a recording run starts the next slide's take; otherwise the slide
       that arrived speaks, if it has narration */
    if(typeof narrSlideChanged==='function') narrSlideChanged();
    presenterSync();
    /* The transition buttons describe the slide, so they follow it.
       animRibbonSync is driven by the selection, and go() clears the
       selection without going through it, so the ribbon would keep showing
       the previous slide's answer. */
    if(typeof transRibbonSync==='function') transRibbonSync();
    routeSync();   /* a talk's address is written when its clicks pause */
  }
  /* advance: reveal the next build, else move to the next slide (no-op at the
     very end, so the final slide never collapses back to its pre-build state) */
  /* ---- The Talk panel ----
     Present mode has no ribbon or rail, so the settings you may want to
     change mid-talk live in one small panel opened from a button beside
     the slide count. Both settings also have keys, since reaching for a
     panel in front of a room is best avoided. */
  function syncTalk(){
    var p=$('#talkpane'); if(!p) return;
    var b=$('#talk-builds');
    if(b){
      b.setAttribute('aria-pressed',talkNoBuilds?'true':'false');
      b.title=talkNoBuilds?'Play the animations (A)':'Skip the animations (A)';
      var lab=b.querySelector('.tk-state');
      if(lab) lab.textContent=talkNoBuilds?'Skipped':'Playing';
    }
    /* the reset button is the readout: it shows the current size, and a
       click puts it back */
    var r=$('#talk-reset');
    if(r){
      r.textContent=Math.round(talkText*100)+'%';
      r.disabled=(talkText===1);
    }
    [['h','head'],['b','body'],['c','cap']].forEach(function(t){
      var v=$('#talk-'+t[0]+'-val');
      if(v){
        v.textContent=Math.round(talkType[t[1]]*100)+'%';
        v.disabled=(talkType[t[1]]===1);
      }
    });
    /* the parts, where the talk has them */
    if(typeof partTalkSync==='function') partTalkSync();
    /* and the recorded clicks' row, where a recording has them */
    if(typeof narrTalkSync==='function') narrTalkSync();
    /* Running late's note (what it saves, how far behind), kept current
       while the panel is open */
    syncLateButton();
    if(!lateTick&&!p.hidden&&mode==='view')
      lateTick=setInterval(function(){
        var q=$('#talkpane');
        if(!q||q.hidden||mode!=='view'){clearInterval(lateTick);lateTick=0;
          return;}
        syncLateButton();
      },1000);
  }
  function talkBuilds(on){
    talkNoBuilds=on?1:0;
    /* a slide part-way through its builds must not be left showing
       fewer things than it now claims to have */
    if(talkNoBuilds) revealCount=0;
    /* no toast: the button beside it says Skipped or Playing */
    syncTalk();renderSlide();presenterSync();
    advStepped();
  }
  /* bucket===undefined scales everything; a bucket name scales that kind
     of text on top of the global size. 0 always means "put it back", and
     the global reset puts the types back too, because "the size the deck
     was made at" is one state, not four. */
  function talkZoom(mult,bucket){
    if(bucket){
      var w=talkType[bucket];
      talkType[bucket]=Math.max(0.6,Math.min(2.2,
        mult===0?1:Math.round(w*mult*100)/100));
      if(talkType[bucket]===w) return;
      syncTalk();renderSlide();
      return;
    }
    var was=talkText;
    talkText=Math.max(0.6,Math.min(2.2,
      mult===0?1:Math.round(talkText*mult*100)/100));
    if(mult===0) talkType={head:1,body:1,cap:1};
    if(talkText===was&&mult!==0) return;
    syncTalk();renderSlide();
  }
  (function(){
    var btn=$('#talkbtn'),pane=$('#talkpane');
    if(!btn||!pane) return;
    function open(on){
      pane.hidden=!on;
      btn.setAttribute('aria-expanded',on?'true':'false');
      if(on) syncTalk();
    }
    btn.addEventListener('click',function(e){
      e.stopPropagation();open(pane.hidden);});
    var cl=$('#talkpane-close');
    if(cl) cl.addEventListener('click',function(){open(false);});
    var b=$('#talk-builds');
    if(b) b.addEventListener('click',function(){
      talkBuilds(!talkNoBuilds);});
    var sm=$('#talk-smaller');
    if(sm) sm.addEventListener('click',function(){talkZoom(1/1.12);});
    var bg=$('#talk-bigger');
    if(bg) bg.addEventListener('click',function(){talkZoom(1.12);});
    var rs=$('#talk-reset');
    if(rs) rs.addEventListener('click',function(){talkZoom(0);});
    [['h','head'],['b','body'],['c','cap']].forEach(function(t){
      var mi=$('#talk-'+t[0]+'-minus'),pl=$('#talk-'+t[0]+'-plus'),
        vl=$('#talk-'+t[0]+'-val');
      if(mi) mi.addEventListener('click',function(){
        talkZoom(1/1.12,t[1]);});
      if(pl) pl.addEventListener('click',function(){
        talkZoom(1.12,t[1]);});
      if(vl) vl.addEventListener('click',function(){talkZoom(0,t[1]);});
    });
    window.SemDeckTalk={open:open,builds:talkBuilds,zoom:talkZoom,
      sync:syncTalk};
  })();
  /* The one timer. A stop with `after` runs on a clock instead of a click,
     so exactly one may be pending at a time, and any other movement
     cancels it. A presenter who presses the space bar or jumps a slide has
     taken control back, and the talk must not advance a second time. */
  var autoT=null;
  function autoStop(){
    if(autoT){clearTimeout(autoT);autoT=null;}
    advOff();
  }
  function autoArm(){
    autoStop();
    if(mode!=='view') return;
    /* somebody following along sees the presenter's slides, and takes none
       by themselves (66) */
    if(typeof LIVE!=='undefined'&&LIVE&&LIVE.follow) return;
    var s=pres.slides[cur]; if(!s) return;
    /* a build's own wait, the slide's, the show's, and after the last click
       the slide's own move on (48d) */
    var at=revealCount,last=at>=slideStops(s),secs=advWait(s,at);
    /* after the last word of a flow on the stop just taken */
    var tail=(typeof cascTail==='number')?cascTail:0;
    if(typeof cascTail==='number') cascTail=0;
    if(!secs) return;
    secs+=tail;
    advGo(function(){
      autoT=null;
      if(mode!=='view'||pres.slides[cur]!==s) return;
      /* ...not over a voice or a film (48d) */
      if(advBusy(last)){advAgain(500);return;}
      advOff();
      /* a step the show takes by itself, which does not take a slide back
         from its recording */
      if(typeof narrBy==='function') narrBy(advance); else advance();
    },secs*1000);
  }
  function advance(){
    autoStop();
    var s=pres.slides[cur];
    /* A flip book's frames are stops in this same sequence, so the space
       bar walks the figure through its steps as it walks a build. */
    if(mode==='view'&&s&&revealCount<slideStops(s)){
      if(typeof cascTail==='number') cascTail=0;
      revealCount++;renderSlide(true);presenterSync();autoArm();
      /* recorded, when narration is; the presenter's own */
      if(typeof narrStepped==='function') narrStepped();
    } else {
      /* The filter lives here, in the two verbs the whole talk runs on,
         rather than in every caller. A cut or a running-late skip is a fact
         about what to show next, which is what advance asks. */
      var nx=nextShown(cur,1);
      if(nx>=0) go(nx);
      /* a project's own show goes on into its next file */
      else if(typeof folderPlayOn==='function'&&folderPlayOn(1)){}
      /* a board is one place, looked over until Esc: it has no end to come
         to, so a click on it is not one */
      else if(mode==='view'&&typeof isStarboard==='function'&&isStarboard()){}
      /* and a show that runs by itself goes round to its start */
      else if(!advLoop()&&mode==='view'&&typeof showEndIs==='function'){
        /* past the end: the end screen, and one more Next leaves */
        if(showEndIs()){showEndSet(false);setUIMode('edit');}
        else showEndSet(true);
      }
    }
  }
  /* ---- The end of the show ----
     Past the last slide the show goes black and says it is over, as
     PowerPoint's does. Next or a click leaves; Back is the last slide
     again. */
  function showEndIs(){var e=$('#show-end');return !!e&&!e.hidden;}
  function showEndSet(on){
    var e=$('#show-end'),was=showEndIs();
    if(!e){
      if(!on) return;
      e=document.createElement('div');e.id='show-end';e.className='show-end';
      e.setAttribute('role','status');
      e.textContent='End of the show. Click to leave.';
      e.addEventListener('click',function(){
        showEndSet(false);setUIMode('edit');});
      deckEl.appendChild(e);
    }
    e.hidden=!on;
    /* the presenter window says so too, after a move that follows */
    if(was!==!!on) setTimeout(presenterSync,0);
  }
  function backStep(){
    autoStop();
    if(showEndIs()){showEndSet(false);return;}
    if(mode==='view'&&revealCount>0){revealCount--;renderSlide(true);
      presenterSync();
      advStepped();
      if(typeof narrStepped==='function') narrStepped();}
    else {
      var pv=nextShown(cur,-1);
      /* ...and, in a project's own show, into the file before, at its end */
      if(pv<0&&typeof folderPlayOn==='function'&&folderPlayOn(-1)) return;
      /* At the first slide in a cut, Back does nothing, because raw cur-1
         can be a slide this version leaves out. */
      go(pv>=0?pv:cur);
    }
  }

  /* ---------- create mode: sidebar UI ---------- */
  /* ---------- presentations rail (vertical, left edge) ----------
     One item is active at any time: the "Notebooks" button (builder
     closed) or a presentation (builder open editing it). */
  var presstrip=document.getElementById('presstrip');
  var FOLDERSKEY='sempresfolders:'+SCOPE;
  /* Folders exist on their own (created empty, dragged into). The library
     dialog shows them; the rail lists only what is open. */
  function explicitFolders(){
    try{
      var l=JSON.parse(lsGet(FOLDERSKEY)||'[]');
      return Array.isArray(l)?l:[];
    }catch(e){return [];}
  }
  function saveFolders(list){lsSet(FOLDERSKEY,JSON.stringify(list));}
  /* move any presentation (current, saved, draft, embedded) */
  function setPresFolder(nm,folder){
    var f=(folder||'').trim();
    function apply(p){
      if(f) p.folder=f; else delete p.folder;
    }
    if(nm===pres.name){apply(pres);markDirty();renderPresRow();}
    var hit=false;
    if(nm!==pres.name){
      nbAdopt(nm);
      projectPres.forEach(function(p){
        if(p.name===nm){apply(p);hit=true;}});
      nbPres.forEach(function(p){
        if(p.name===nm){apply(p);hit=true;}});
      var raw=draftGet(nm);   /* the draft store */
      if(raw){
        try{
          var d=JSON.parse(raw);apply(d);
          draftSet(nm,JSON.stringify(d));hit=true;
          fileStale(nm);
        }catch(e){}
      }
      if(hit&&APP.mode==='app') scheduleAutosave();
    }
    renderPresTabs();
    renderPresentationHub();
  }
  function newFolder(wanted){
    var supplied=typeof wanted==='string'&&wanted.trim();
    /* no name yet: ask for one where folders are shown */
    if(!supplied){
      if(window.SemApp&&window.SemApp.deckNewFolder)
        window.SemApp.deckNewFolder();
      return null;
    }
    var list=explicitFolders();
    var name=wanted.trim();
    var taken=list.indexOf(name)>=0
      ||allSaved().some(function(p){return p.folder===name;});
    if(taken){
      toast('There is already a folder called “'+name+'”');
      return null;
    }
    list.push(name);saveFolders(list);
    renderPresentationHub();
    return name;
  }
  function renameFolder(oldName,newName){
    newName=(newName||'').trim();
    if(!newName||newName===oldName) return;
    var list=explicitFolders().map(function(x){
      return x===oldName?newName:x;});
    if(list.indexOf(newName)<0) list.push(newName);
    saveFolders(list.filter(function(x,i){
      return list.indexOf(x)===i;}));
    allSaved().concat([pres]).forEach(function(p){
      if(p.folder===oldName) setPresFolder(p.name,newName);
    });
    draftNames().forEach(function(nm){
      var d=loadDraft(nm);
      if(d&&d.folder===oldName) setPresFolder(nm,newName);
    });
    renderPresentationHub();
  }
  function deleteFolder(f){
    saveFolders(explicitFolders().filter(function(x){return x!==f;}));
    allSaved().concat([pres]).forEach(function(p){
      if(p.folder===f) setPresFolder(p.name,'');
    });
    draftNames().forEach(function(nm){
      var d=loadDraft(nm);
      if(d&&d.folder===f) setPresFolder(nm,'');
    });
    renderPresentationHub();
  }
  /* ---- The rail is a tab list, not the library ----
     It lists what is open (openPresentationNames, 10-decks.js), as the
     notebook strip above it lists open notebooks, with two buttons under
     it leading to Recents and to the whole library. Folders and filing
     belong to the library dialog (renderPresentationHub). */
  function presentationTabNames(editing){
    /* a visited project (57z3) has its tabs in its own row */
    if(typeof visitOn==='function'&&visitOn()) return openPresentationNames();
    /* in a project its open files are its tabs; every other project and
       file left open keeps its own tab beside them */
    var pb=(typeof projOn==='function')?projOn():'';
    if(pb){
      var mine=projTabDecks(pb);
      return mine.concat(openPresentationNames().filter(function(n){
        return n!==pb&&mine.indexOf(n)<0&&!binderHas(pb,n);}));
    }
    var names=openPresentationNames();
    /* The deck on screen is open whatever the list says: a brand-new,
       never-saved presentation is not yet anywhere the list can find it.
       So is a custom view while its bar is open over the notebook. */
    var viewing=isViewPres(pres)&&document.body.classList.contains('styling');
    if((editing||viewing)&&pres&&pres.name&&names.indexOf(pres.name)<0
       /* a binder's member is shown under the binder's tab */
       &&!(typeof binderOn==='function'&&binderOn()))
      names.push(pres.name);
    return names;
  }
  function presItem(nm,savedNames,editing,top){
    var p=presFacts(nm)||{name:nm};   /* its kind and page, not the deck */
    /* A binder's tab is lit while its member is on screen, and only that
       tab: the member's own tab, open beside it, must not also be lit. */
    var isBinder=p.kind==='binder';
    var bOn=(typeof binderOn==='function')?binderOn():'';
    /* a project's file is a tab of its own, lit while it is the one on
       screen and no page of the project (a picture, its references) is
       over it */
    var pb=(typeof projOn==='function')?projOn():'';
    /* another project, or a file of none, open beside the project in hand
       is a tab of its own: it opens and closes as itself */
    if(pb&&!binderHas(pb,nm)) pb='';
    var isCur=pb?(nm===pres.name&&!projPageKey&&!projUp())
      :bOn?nm===bOn:nm===pres.name;
    var t=document.createElement(top?'div':'button');
    if(!top) t.type='button';
    /* The same item has a rail and a regular-tab skin. Both call the same
       switch and close paths, so opening a deck cannot drift by location. */
    /* The dot means "changes not where this deck lives yet", judged by the
       deck's own home, not the destination of whichever deck is on
       screen. */
    var sum=presentationSummary(nm);
    t.className=(top?'tab top-pres-tab':'pr-item ptab')
      +(isCur&&editing?' current editing':'')
      +((sum&&sum.draft)?' draftonly':'');
    t.dataset.pres=nm;
    var pKind=presKind(p);   /* checked before poster, since A4 is not one */
    var isPoster=!pKind&&/^a\d/.test(String(p.page||''));
    var isView=isViewPres(p);
    /* A custom view lights up while its styling bar is open, not while
       the slide stage is (it never opens the slide stage). */
    var vwOpen=isView&&isCur
      &&document.body.classList.contains('styling');
    /* a collection while its feed is the tab on screen (the notebook
       side's last tab is still it while the slide editor is up) */
    var isCol=isColPres(p);
    if(isCol&&(window.SemApp||{}).active===colKey(nm)&&deckEl.hidden
       &&!document.body.classList.contains('welcoming')) vwOpen=true;
    if(vwOpen) t.className+=' current editing';
    var selected=isCur&&(editing||vwOpen);
    /* a project's file goes by its name there, in its project or by
       itself */
    var said=pb?binderShort(pb,{deck:nm}):deckShownName(nm);
    /* On the editor's title row the tab is the name, so it is also where
       the rename is; the centred name steps aside while the tabs are
       there. */
    var title=selected&&top&&!isView?'Double-click to rename':'';
    var action=top?document.createElement('button'):t;
    if(top){
      /* A regular tab has its own focusable button; the close button is
         its sibling, never a button nested inside a tab. */
      action.type='button';action.className='top-pres-main';
      action.setAttribute('role','tab');
      action.setAttribute('aria-selected',selected?'true':'false');
      action.dataset.pres=nm;action.title=title;
    } else {
      t.setAttribute('role','tab');t.title=title;
    }
    var ic=document.createElement('span');
    ic.className=top?'tab-ico':'pr-ico';
    ic.innerHTML=isBinder?bic('folder'):pKind?kindIconOf(pKind)
      :bic(isCol?'newcol':isView?'newview'
      :isPoster?'newposter':'newdeck');
    action.appendChild(ic);
    var lbl=document.createElement('span');lbl.className=top?'tab-t':'pr-t';
    lbl.textContent=said||'(unnamed)';
    action.appendChild(lbl);
    /* The × closes only this open tab; deletion remains in File where its
       confirmation can guard saved work. */
    var del=document.createElement('button');
    del.type='button';
    del.className=top?'tab-b':'pr-del';
    /* named as its tab names it (a project's file without the project) */
    del.title='Close “'+lbl.textContent+'”';
    del.setAttribute('aria-label','Close “'+lbl.textContent+'”');
    del.innerHTML=bic('exit')||'&#10005;';
    del.addEventListener('click',function(e){
      e.stopPropagation();e.preventDefault();
      /* a project's tab closes in the project; the file stays in it */
      if(pb){projTabClose(pb,'d:'+nm);return;}
      var go=(isCur&&typeof closeGuard==='function')
        ?closeGuard(nm):Promise.resolve(true);
      go.then(function(ok){
        if(!ok) return;
        if(isCur&&!deckEl.hidden) closeDeck();
        if(vwOpen) closeCustomView();
        closeOpenPresentation(nm);
        renderPresTabs();
        if(typeof renderDeckPresentationDrawer==='function')
          renderDeckPresentationDrawer();
      });
    });
    if(top) t.appendChild(action);
    t.appendChild(del);
    action.addEventListener('click',function(){
      if(isCur&&!deckEl.hidden) return;
      if(vwOpen&&(!isView||viewShown())) return;   /* already on screen */
      if(pb){projTabShow(pb,'d:'+nm);return;}
      choosePresentation(nm);
    });
    /* the tab being edited renames the deck on double-click, as a file's
       name does elsewhere */
    if(top&&!isView&&!isCol) action.addEventListener('dblclick',function(e){
      if(!(isCur&&!deckEl.hidden&&mode==='edit')) return;
      e.preventDefault();startQatRename();
    });
    /* ...and a collection on screen renames it, as its heading does */
    if(top&&isCol) action.addEventListener('dblclick',function(e){
      if(!vwOpen||typeof colRename!=='function'
         ||typeof colModel!=='function') return;
      var m=colModel(nm);
      if(!m) return;
      e.preventDefault();colRename(m);
    });
    return t;
  }
  function renderTopPresTabs(){
    var top=$('#top-tabstrip'); if(!top) return;
    presTabsSaveKey=null;   /* only a build of both lists sets it */
    /* Switching notebooks does not redraw the decks' tabs. renderTabs asks
       for them on every notebook tab switch, and when what they are drawn
       from (presTabsInputs) and the tabs themselves are unchanged, they
       stay. */
    if(presTabsTopSame(top)){
      if(APP.refreshOpenTabsRow) APP.refreshOpenTabsRow();
      return;
    }
    $$('.top-pres-tab',top).forEach(function(t){t.remove();});
    var savedNames=savedNameList();   /* the names, nothing copied */
    var editing=!deckEl.hidden;
    presentationTabNames(editing).forEach(function(nm){
      top.appendChild(presItem(nm,savedNames,editing,true));});
    /* the project's open pictures and references, beside them */
    if(typeof projAssetTabs==='function') projAssetTabs(top,true);
    var bn=typeof projOn==='function'&&projOn();
    if(bn&&typeof visitIs==='function'&&visitIs(bn)) bn='';
    if(bn&&APP.tabsProject){
      /* the project's own tabs only: another project's or a loose file's
         tab beside them stays out of its group */
      var keys=$$('.top-pres-tab',top).filter(function(t){
        return !t.dataset.pres||binderHas(bn,t.dataset.pres)
          ||t.classList.contains('project-empty-lead')
          ||!presFacts(t.dataset.pres);})
        .map(function(t){return 'pres:'+t.dataset.pres;});
      var order=projTabs(bn).map(function(k){
        return 'pres:'+projTabPres(bn,k);});
      keys.sort(function(x,y){
        var i=order.indexOf(x),j=order.indexOf(y);
        return (i<0?1e4:i)-(j<0?1e4:j);});
      APP.tabsProject(bn,keys);
    }
    /* the talk's group of tabs, with Top tabs on */
    if(typeof pzTopDoor==='function') pzTopDoor(top);
    presTabsTop=$$('.top-pres-tab',top);presTabsTopKey=presTabsInputs();
    if(APP.refreshOpenTabsRow) APP.refreshOpenTabsRow();
  }
  /* One side list. The decks' rows go in the open files' list (#tabstrip)
     beside the notebooks', so they can be ordered and grouped with a
     notebook as the tabs along the top can. #presstrip under
     "Presentations" keeps only its "nothing open" message. */
  function presSideList(){return document.getElementById('tabstrip')||presstrip;}
  function presTabsSideHere(){
    var side=presSideList();
    return presTabsSide.every(function(t){
      return t.parentNode===side||t.parentNode===presstrip;})
      &&$$('.ptab',side).length+presstrip.childNodes.length
        ===presTabsSide.length;
  }
  function renderPresTabs(){
    if(!presstrip) return;
    /* The rail's filter is re-applied at the end: the strip is rebuilt
       from scratch here, so a deck created while filtering stays filtered. */
    var side=presSideList();
    /* whether a project's file is on screen, first, since the names below
       are its tabs then */
    if(typeof projSync==='function') projSync();
    /* and whether this window edits the file on screen */
    if(typeof winSync==='function') winSync();
    presstrip.innerHTML='';
    $$('.ptab',side).forEach(function(t){t.remove();});
    var savedNames=savedNameList();   /* the names, nothing copied */
    var editing=!deckEl.hidden;
    var names=presentationTabNames(editing);
    names.forEach(function(nm){
      side.appendChild(presItem(nm,savedNames,editing,false));});
    if(typeof projAssetTabs==='function') projAssetTabs(side,false);
    if(!names.length){
      var none=document.createElement('div');
      none.className='pr-none';
      none.textContent='nothing open';
      presstrip.appendChild(none);
    }
    presTabsSide=$$('.ptab',side).concat([].slice.call(presstrip.childNodes));
    presTabsSideKey=presTabsInputs();
    renderTopPresTabs();
    presTabsSaveKey=presTabsInputs(true);
    /* a collection's feed closes with its tab */
    if(typeof colSync==='function') colSync();
    /* ...and re-applied, now the rail rows are back */
    var A2=window.SemApp;
    if(A2&&typeof A2.railFilter==='function') A2.railFilter();
    /* the presentations' list marks the open one and the one on screen */
    if(typeof pjRender==='function') pjRender();
  }
  /* ---- A slide change does not rebuild the tabs ----
     renderCreate runs on every slide change, and renderPresRow with it.
     Rebuilding the side list and top tabs each time (re-parsing every open
     deck's draft, deep-copying notebook decks, forcing a layout in
     keepTabInView) is wasted work, since no tab depends on the slide. So
     renderPresRow(true), called from renderCreate, first compares what the
     tabs are built from (the stores themselves, read raw, with a draft or
     record parsed only once it has changed) with what each list's last
     build saw, and the built nodes with where it left them. It rebuilds
     only when something differs. Every other caller still rebuilds
     outright.
     The key covers everything presItem and presentationTabNames read: the
     deck on screen (and its page and kind), whether the editor is up, the
     open list, each open deck's draft and file, the saved decks' names,
     homes and kinds, the deck records, the default home, and what a custom
     view or collection lights its tab by. */
  var presTabsSideKey=null,presTabsTopKey=null,presTabsSide=[],presTabsTop=[];
  /* the deck on screen's draft is rewritten after every edit, and its
     tab only asks whether there is one that loads -- asked once per
     write, not once per change */
  function presTabsDraftOk(name){
    return draftOk(name);   /* 10-decks.js, memoised the same way */
  }
  /* ...and the deck records are rewritten with an `edited` time on every
     draft write; a tab reads only a record's file and home (deckWhere) */
  var presTabsMeta={raw:null,all:{}};
  /* `afterSave` leaves out the two things a finished project save
     changes without changing what a tab draws from them: which list
     object projectPres is, and whether the deck on screen still has a
     draft (that one is its tab's mark, which presTabsAfterSave sets) */
  function presTabsInputs(afterSave){
    var A=window.SemApp||{},cl=document.body.classList;
    var on=pres&&pres.name,metaRaw=lsGet(DECK_META_KEY);
    if(presTabsMeta.raw!==metaRaw)
      presTabsMeta={raw:metaRaw,all:deckMetaAll()};
    var k=[pres,on,pres&&pres.page,pres&&pres.kind,deckEl.hidden,
      ssGet(OPEN_PRES_KEY),cl.contains('styling'),cl.contains('welcoming'),
      /* the talk's group: Contents and a tab for each presentation in it */
      (typeof pzCfg==='function'&&pzCfg().tabs&&pres&&!deckEl.hidden)
        ?JSON.stringify(shtList().map(function(t){
          return [t.key,t.name,t.color||''];})):'',
      /* the binder whose tab stands for the deck on screen */
      (typeof binderCtx!=='undefined'&&binderCtx)?binderCtx.name:'',
      /* a project's open tabs and the page over its file */
      (typeof projTabsSig==='function')?projTabsSig():'',
      /* the tab on screen matters to these tabs only when it is a
         collection's (presItem lights that one): a notebook switch
         changes nothing here */
      presTabsColActive(A.active),(A.cols||[]).join('\n'),
      (typeof defaultSaveTarget==='function')?defaultSaveTarget():'',
      afterSave?0:projectPres,nbPres,projectPres.concat(nbPres).map(function(p){
        return [p.name,p.origin||'',p.page||'',p.kind||''].join('\u0001');
      }).join('\u0002')];
    rawOpenNames().concat(on?[on]:[]).forEach(function(n){
      var h=(typeof fileHandles!=='undefined'&&fileHandles)
        ?fileHandles[n]:null;
      var m=presTabsMeta.all[n]||{};
      k.push(n,n===on?(afterSave?0:presTabsDraftOk(n)):draftGet(n),h,
        h&&h.name,m.file,m.home);
    });
    return k;
  }
  /* ---- A finished save moves one mark ----
     Every autosave, idle consolidation and Save used to end in a full
     rebuild of the side list and top tabs plus a forced layout. Routing it
     through the slide-change gate does not help, because the draft mark is
     in that key and a save is exactly what changes it. A save changes
     nothing else a tab draws, so when everything else is unchanged the
     deck's mark is set in place and the tab kept in view at the next
     frame. Anything else (a rename, another home, a tab holding the
     keyboard) is a full rebuild. */
  var presTabsSaveKey=null;
  function presTabsAfterSave(){
    var top=$('#top-tabstrip');
    var ae=document.activeElement;
    if(!presstrip||!top||!presTabsSaveKey
       ||(ae&&ae.closest&&ae.closest('.top-pres-tab,#presstrip'))
       ||!presTabsKeyIs(presTabsSaveKey,presTabsInputs(true))
       ||!presTabsSideHere()
       ||!presTabsTop.every(function(t){return t.parentNode===top;})
       ||$$('.top-pres-tab',top).length!==presTabsTop.length){
      renderPresTabs();return;
    }
    var on=pres&&pres.name;
    if(on){
      var sum=presentationSummary(on),d=!!(sum&&sum.draft);
      presTabsSide.concat(presTabsTop).forEach(function(t){
        if(t.dataset&&t.dataset.pres===on) t.classList.toggle('draftonly',d);
      });
    }
    presTabsSideKey=presTabsTopKey=presTabsInputs();
    presTabsKeepInView();
  }
  function presTabsColActive(active){
    var pfx=(typeof colKey==='function')?colKey(''):'col::';
    return (active&&String(active).indexOf(pfx)===0)?active:'';
  }
  function presTabsKeyIs(a,b){
    if(!a||a.length!==b.length) return false;
    for(var i=0;i<a.length;i++) if(a[i]!==b[i]) return false;
    return true;
  }
  function presTabsTopSame(top){
    var ae=document.activeElement;
    if(ae&&ae.closest&&ae.closest('.top-pres-tab')) return false;
    if(!presTabsKeyIs(presTabsTopKey,presTabsInputs())) return false;
    return presTabsTop.every(function(t){return t.parentNode===top;})
      &&$$('.top-pres-tab',top).length===presTabsTop.length;
  }
  function presTabsSame(){
    var top=$('#top-tabstrip');
    if(!presstrip||!top) return false;
    /* a deck tab holding the keyboard is rebuilt as it always was, which
       hands the keyboard back to the slide (Tab, Enter work there) */
    var ae=document.activeElement;
    if(ae&&ae.closest&&ae.closest('.top-pres-tab,#presstrip')) return false;
    var k=presTabsInputs();
    if(!presTabsKeyIs(presTabsSideKey,k)||!presTabsKeyIs(presTabsTopKey,k))
      return false;
    if(!presTabsSideHere()) return false;
    return presTabsTop.every(function(t){return t.parentNode===top;})
      &&$$('.top-pres-tab',top).length===presTabsTop.length;
  }
  /* the rebuild kept the tab on screen in view (keepTabInView); so does
     a skipped one, measured with the frame instead of forcing a layout
     in the middle of the change */
  var presTabsViewFrame=0;
  function presTabsKeepInView(){
    if(presTabsViewFrame||!APP.keepTabInView) return;
    presTabsViewFrame=requestAnimationFrame(function(){
      presTabsViewFrame=0;APP.keepTabInView();});
  }
  /* the rail's Folder row opens the library's folder form: a folder is
     made where folders are shown */
  var newFoldBtn=document.getElementById('pr-newfold');
  if(newFoldBtn) newFoldBtn.addEventListener('click',function(){
    if(window.SemApp&&window.SemApp.deckNewFolder)
      window.SemApp.deckNewFolder();
  });

  /* ---- Presentation library + presenting drawer ----------------------
     The side rail is behind the full-screen deck on purpose: a visible
     but inert rail traps focus and cannot be clicked.  The deck therefore
     owns a small drawer for the presentations open in this session, and
     both it and Home share a complete library dialog for recent work,
     folders, new decks and files. */
  function presentationKind(p){
    if(p.kind) return kindWord(p.kind);
    return p.binder?'project':p.col?'collection':p.view?'custom view'
      :p.poster?'poster':'presentation';
  }
  function presentationIcon(p){
    if(p.binder) return bic('folder');
    if(p.kind) return kindIconOf(p.kind);
    return bic(p.col?'newcol':p.view?'newview'
      :p.poster?'newposter':'newdeck');
  }
  /* ---- Previewing a presentation before opening it ----
     Shows the strip's own thumbnails (miniDiagram) of a deck that is not
     the one on screen. The renderer reads `pres` for the palette, the page
     and the masters, so for one synchronous paint `pres` is that deck, and
     everything the paint touches is restored in a finally. Nothing is
     written: the deck is the library's parsed copy, cached while the
     dialog is open, and no slide is selected, dirtied or staged. The same
     paint serves Home's recent rows (app.js, APP.deckPreview). */
  var PV_LIMIT=60,pvDecks={},pvText={};
  function pvDeck(name){
    if(pres&&pres.name===name) return pres;
    if(!pvDecks.hasOwnProperty(name))
      pvDecks[name]=presentationByName(name)||null;
    return pvDecks[name];
  }
  function pvForget(){pvDecks={};pvText={};}
  /* every word one slide shows, lower-cased, for Find */
  function pvSlideWords(s){
    var bits=[s.title||'',s.sub||'',s.label||'',s.notes||''];
    (s.annots||[]).forEach(function(a){
      if(!a||a.ph) return;
      /* a code box's source is text Find should reach, since a function
         name is what you would search a talk for */
      if(a.k==='text'||a.k==='code') bits.push(a.text||'');
      /* a PDF page's words, a Mermaid diagram's */
      else if(a.k==='image'&&!a.dec)
        bits.push(a.mmd&&a.mmd.t?String(a.mmd.t):String(a.alt||''));
      /* an HTML box by the words it shows, not its tags */
      else if(a.k==='html') bits.push(hbWords(a.html));
      else if(a.k==='table'){
        try{tableRows(a).forEach(function(r){bits.push(r.join(' '));});}
        catch(e){}
      }
    });
    return bits.join(' ').toLowerCase();
  }
  function pvWords(name){
    if(!pvText.hasOwnProperty(name)){
      var d=pvDeck(name);
      /* a notes page's words are its notes' */
      pvText[name]=d&&d.kind==='notes'
        ?(d.cards||[]).filter(function(n){return !n.bin;}).map(function(n){
          return ((n.title||'')+' '+jnWords(n)).toLowerCase();})
        :((d&&d.slides)||[]).map(pvSlideWords);
    }
    return pvText[name];
  }
  /* the slides (by index) that hold every word of the query */
  function pvMatchWords(words,q){
    var terms=String(q||'').toLowerCase().split(/\s+/).filter(Boolean);
    if(!terms.length) return [];
    var out=[];
    (words||[]).forEach(function(w,i){
      if(terms.every(function(t){return w.indexOf(t)>=0;})) out.push(i);
    });
    return out;
  }
  function pvMatches(name,q){return pvMatchWords(pvWords(name),q);}
  /* a preview's heading: whose it is, what that is, and its buttons.
     opts.open: Open; opts.pin: Pin below (File control's card) */
  function pvHead(name,said,opts){
    var head=document.createElement('div');head.className='pv-head';
    var nm=document.createElement('div');nm.className='pv-name';
    nm.textContent=name;nm.title=name;
    var sub=document.createElement('div');sub.className='pv-sub';
    sub.textContent=said;
    var tx=document.createElement('div');tx.className='pv-txt';
    tx.appendChild(nm);tx.appendChild(sub);head.appendChild(tx);
    function btn(cls,icon,label,title,fn){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn '+cls;
      b.innerHTML=icon+' '+label;
      b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      head.appendChild(b);
    }
    if(opts.pin) btn('pv-pin',bic('pin'),'Pin below',
      'Keep the preview under the files',opts.pin);
    var verb=opts.verb||'Open';
    if(opts.open) btn('primary pv-open',bic('open'),verb,
      verb+' \u201c'+name+'\u201d',opts.open);
    return head;
  }
  /* paint `name`'s slides into host. opts.w: thumbnail width; opts.q:
     a query whose slides are lit; opts.open: a button that opens it;
     opts.pin: one that pins the preview; opts.title: the name shown */
  function renderDeckPreview(host,name,opts){
    opts=opts||{};
    host.innerHTML='';
    var d=pvDeck(name);
    function note(t){
      var e=document.createElement('div');e.className='pv-note';
      e.textContent=t;host.appendChild(e);
    }
    if(opts.deck!==undefined) d=opts.deck;   /* a file's, not the library's */
    /* a file with no slides to draw (a .pptx) says what it is */
    if(!d&&!opts.about){note('Nothing to show for \u201c'+name+'\u201d.');return 0;}
    var sm=opts.sub==null?presentationSummary(name):null;
    if(sm&&sm.binder) sm.files=((binderRec(name)||{}).files||[]).length;
    host.appendChild(pvHead(opts.title||deckShownName(name),
      sm?deckRowWords(sm):opts.sub||'',
      {pin:opts.pin,verb:opts.verb,
        open:opts.open&&function(){opts.open(name);}}));
    if(!d){note(opts.about);return 0;}
    if(isViewPres(d)){
      note('A custom view has no slides.');
      return 0;
    }
    /* a notes page: its first notes, as cards */
    if(d.kind==='notes'){
      host.appendChild(jnMini(d,14));
      return 1;
    }
    /* a binder has no slides of its own: it previews its presentations */
    if(d.kind==='binder'&&typeof binderPreviewInto==='function')
      return binderPreviewInto(host,d);
    if(isColPres(d)){
      var ni=(d.items||[]).length;
      note(ni?('A collection of '+ni+' item'+(ni===1?'':'s')
        +': '+(d.items||[]).slice(0,6).map(function(x){
          return colTitleOf(x,true);}).join(', ')
        +(ni>6?' \u2026':'')):'An empty collection.');
      return 0;
    }
    var slides=Array.isArray(d.slides)?d.slides:[];
    if(!slides.length){note('No slides yet.');return 0;}
    var hits=!opts.q?[]:(opts.deck!==undefined)
      ?pvMatchWords((d.slides||[]).map(pvSlideWords),opts.q)
      :pvMatches(name,opts.q);
    var list=document.createElement('div');list.className='pv-list';
    host.appendChild(list);
    var W=opts.w||164,n=0,first=null;
    var keep={p:pres,paint:paintSlide,h:miniHNow};
    /* Draw the slides on screen first. The first PV_EAGER slides and every
       slide the query lit are drawn at once, and the rest are boxes of the
       same size, each drawn as it scrolls near view (pvLazyWatch). Their
       numbers and headings are there from the start. This avoids drawing
       all sixty thumbnails for a column that shows about six. */
    if(host._pvIO){host._pvIO.disconnect();host._pvIO=null;}
    var lazy=[],H=0;
    try{
      pres=d;
      var pg=pageOf((d.slides||[])[0]);
      H=Math.max(24,Math.round(W*pg.mm[1]/pg.mm[0]));
      miniHNow=H;
      /* The deck's own ink for text with no colour of its own: each
         thumbnail carries this deck's --tk-* and is lit for its own page
         (miniDiagram -> slideContext). Applying it to the list instead
         would draw a white slide in a dark deck with dark-page text. */
      slides.forEach(function(s,i){
        if(i>=PV_LIMIT) return;
        var fig=document.createElement('figure');fig.className='pv-slide';
        var m;
        if(i>=PV_EAGER&&hits.indexOf(i)<0&&window.IntersectionObserver){
          m=document.createElement('span');
          m.className='mini-diagram free pv-lazy';
          lazy.push({ph:m,s:s});
        } else
        try{m=miniDiagram(s);}
        catch(err){m=document.createElement('span');
          m.className='mini-diagram free';}
        m.style.width=W+'px';m.style.height=H+'px';
        fig.appendChild(m);
        var cap=document.createElement('figcaption');
        var t='';
        try{t=slideHeading(s)||slideTitle(s)||'';}catch(err){t='';}
        /* a logbook's words run through its pages, and a board is one
           page, so neither has an "empty slide" */
        var board=typeof isStarboard==='function'&&isStarboard();
        if(t==='empty slide'&&(board
           ||typeof isLogbook==='function'&&isLogbook())) t='';
        var num=document.createElement('b');
        num.textContent=board?'':String(slideNo(i));
        cap.appendChild(num);
        cap.appendChild(document.createTextNode(' '+t));
        cap.title=t;
        fig.appendChild(cap);
        if(hits.indexOf(i)>=0){
          fig.classList.add('pv-hit');
          if(!first) first=fig;
        }
        list.appendChild(fig);n++;
      });
    } finally {
      pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;
    }
    if(slides.length>PV_LIMIT)
      note('\u2026and '+(slides.length-PV_LIMIT)+' more slide'
        +(slides.length-PV_LIMIT===1?'':'s')+'.');
    if(first) try{first.scrollIntoView({block:'nearest'});}catch(err){}
    if(lazy.length) pvLazyWatch(host,d,lazy,W,H);
    return n;
  }
  var PV_EAGER=8;
  /* a preview's waiting thumbnails, each drawn the way renderDeckPreview
     draws one -- against its deck, at its size -- once it comes within a
     screen's reach of view (the observer's root is the viewport, and the
     scrolling column clips what it reports) */
  function pvLazyWatch(host,d,lazy,W,H){
    var io=new IntersectionObserver(function(es){
      es.forEach(function(e){
        if(!e.isIntersecting) return;
        io.unobserve(e.target);
        var it=null;
        for(var k=0;k<lazy.length;k++) if(lazy[k].ph===e.target) it=lazy[k];
        if(!it||!it.ph.parentNode) return;
        var keep={p:pres,paint:paintSlide,h:miniHNow},m;
        try{
          pres=d;miniHNow=H;
          m=miniDiagram(it.s);
        }catch(err){m=null;}
        finally{pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
        if(!m) return;   /* left as the empty box a failed one always was */
        m.style.width=W+'px';m.style.height=H+'px';
        it.ph.parentNode.replaceChild(m,it.ph);
      });
    },{rootMargin:'300px'});
    host._pvIO=io;
    lazy.forEach(function(it){io.observe(it.ph);});
  }
  window.SemApp.deckPreview=renderDeckPreview;
  window.SemApp.deckPreviewForget=pvForget;
  /* A row's picture (10 presPic): the first slide of `name` drawn to fit
     w by h, in that deck's colours, or null where there is none to draw.
     The same borrowed moment as the preview's: `pres` is that deck for
     one synchronous paint and is put back. */
  function deckRowPic(name,w,h){
    var d=presPic(name); if(!d) return null;
    var keep={p:pres,paint:paintSlide,h:miniHNow},m=null;
    try{
      pres=d;
      var pg=pageOf(d.slides[0]),k=Math.min(w/pg.aw,h/pg.ah);
      miniHNow=Math.max(8,Math.round(pg.ah*k));
      m=miniDiagram(d.slides[0]);
      m.style.width=Math.max(8,Math.round(pg.aw*k))+'px';
      m.style.height=miniHNow+'px';
      m.setAttribute('aria-hidden','true');
    }catch(e){m=null;}
    finally{pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
    return m;
  }
  window.SemApp.deckRowPic=deckRowPic;
  /* the Open dialog's query, lower-cased */
  function hubQuery(){
    var f=$('#presentation-hub-find');
    return f?String(f.value||'').trim().toLowerCase():'';
  }
  /* how well a file's name answers what is typed, as Go to note has it: 0
     the name itself, 1 it starts so, 2 every word is in it, 3 it is not
     the name that answers */
  function hubRank(name,q){
    var v=String(name||'').replace(/\s+/g,' ').trim().toLowerCase();
    q=String(q||'').replace(/\s+/g,' ').trim();
    if(v===q) return 0;
    if(v.indexOf(q)===0) return 1;
    return q.split(' ').every(function(w){return v.indexOf(w)>=0;})?2:3;
  }
  /* a row the query keeps: by name, or by words on its slides -- which it
     then carries, so the row can say how many slides matched. `rank` is how
     well it answers, for hubSort. */
  function hubMatch(p,q){
    p.rank=0;
    if(!q) return true;
    p.rank=hubRank(p.name,q);
    if(p.rank<3) return true;
    p.hits=pvMatches(p.name,q);
    return p.hits.length>0;
  }
  /* the best answers first; those as good keep their order */
  function hubSort(list){
    return list.map(function(p,i){return [p,i];}).sort(function(a,b){
      return a[0].rank-b[0].rank||a[1]-b[1];}).map(function(x){
        return x[0];});
  }
  /* the rows on screen (Recent, hidden while finding, has its rows all the
     same) */
  function hubRows(){
    return $$('#presentation-hub .presentation-hub-row').filter(function(r){
      return r.getClientRects().length>0;});
  }
  /* The row Enter opens and the preview begins with: the best answer, the
     first of those as good */
  function hubTopRow(){
    var top=null;
    hubRows().forEach(function(r){
      if(!top||r.__rank<top.__rank) top=r;});
    return top;
  }
  /* pointing at a row, or reaching it with the keyboard, shows what is in
     it (each row's own __show) */
  var hubOver=null;
  function hubPoint(t){
    var r=t&&t.closest?t.closest('.presentation-hub-row'):null;
    if(r===hubOver) return;
    hubOver=r;
    if(r) r.__show();
  }
  /* Up and Down go from row to row, Home and End to the first and the last,
     and Up from the first back to Find */
  function hubArrow(e){
    /* Ctrl+F is its own Find's, not the page's behind it */
    if((e.ctrlKey||e.metaKey)&&!e.altKey&&/^f$/i.test(e.key)){
      var fi=$('#presentation-hub-find');
      e.preventDefault();e.stopPropagation();
      if(fi){fi.focus();fi.select();}
      return;
    }
    if(e.ctrlKey||e.metaKey||e.altKey||e.shiftKey) return;
    var r=e.target.closest&&e.target.closest('.presentation-hub-row');
    if(!r) return;
    var rows=hubRows(),i=rows.indexOf(r),
      to={ArrowDown:rows[i+1]||r,Home:rows[0],End:rows[rows.length-1],
        ArrowUp:rows[i-1]||$('#presentation-hub-find')}[e.key];
    if(!to) return;
    e.preventDefault();
    to.focus();
  }
  /* ---- Notebooks and repositories, found by name ----
     The library's lists are the files made here; what is typed also finds
     the notebooks and repositories open now, and the ones remembered, by
     their names or their titles (app.js nbFinds). Not from a show, behind
     which a notebook would open out of sight. */
  function hubFinds(q){
    if(!q||!APP.nbFinds||(!deckEl.hidden&&mode==='view')) return [];
    return APP.nbFinds().filter(function(o){
      o.rank=Math.min(hubRank(o.name,q),hubRank(o.title,q));
      return o.rank<3;});
  }
  function hubFindRow(o){
    var b=document.createElement('button');
    b.type='button';b.className='presentation-hub-row';
    b.title=(o.open?'Go to “':'Open “')+o.name+'”\n'+o.path;
    function span(cls,txt){
      var s=document.createElement('span');s.className=cls;
      s.textContent=txt;return s;}
    var ic=document.createElement('span');
    ic.innerHTML=bic(o.repo?'repo':o.kind?'doc':'nb');
    var tx=span('presentation-hub-row-txt','');
    tx.appendChild(span('presentation-hub-row-name',o.name));
    var said=[o.title,o.open?'open now':o.path].filter(Boolean).join(', ');
    tx.appendChild(span('presentation-hub-row-sub',said));
    b.appendChild(ic);b.appendChild(tx);
    var word=o.repo?'repository':o.kind||'notebook';
    b.appendChild(span('presentation-hub-row-kind',word));
    function go(){closePresentationHub();o.go();}
    function show(){
      hubPvStop();
      var host=$('#presentation-hub-pv'); if(!host) return;
      hubPvName='nb:'+o.path;
      host.innerHTML='';
      host.appendChild(pvHead(o.name,said,{open:go}));
    }
    b.__rank=o.rank;b.__show=show;
    b.addEventListener('click',go);
    return b;
  }
  var hubPvName='',hubPvT=null;
  /* what was about to be shown is not wanted any more */
  function hubPvStop(){clearTimeout(hubPvT);hubPvT=null;}
  function hubPreview(name,now){
    hubPvStop();
    function go(){
      var host=$('#presentation-hub-pv'); if(!host) return;
      hubPvName=name;
      if(!name){host.innerHTML='';return;}
      renderDeckPreview(host,name,{w:164,q:hubQuery(),open:function(nm){
        closePresentationHub();choosePresentation(nm);}});
    }
    if(now) go(); else hubPvT=setTimeout(go,90);
  }
  /* ---- The presentation files in a folder ----
     The library only knows decks this browser has opened. The ones on disk
     (the folder Junoview saves into, or any folder you point it at) are
     listed here too, newest first, each previewed on pointing and
     searched by its words like any other row. They are read only when
     pointed at or searched. Opening one goes through File > Open's handle
     path, so Save writes back to that file.
     A folder's PowerPoint files are listed too, and a click imports one
     (Home's button here is Open/Import). They are not previewed, because
     reading a .pptx needs Python. */
  var hubDirH=null,hubDirRows=null,hubDirReading=false;
  /* the dialog shows the folder alone (Home's Open/Import) */
  var hubDirOnly=false;
  var PPTX_NAME=/\.(pptx|potx|ppsx|pptm)$/i;
  /* and its Word files, each opened as a new logbook */
  var DOCX_NAME=/\.docx$/i;
  /* and its PDFs, after everything else, since a folder can hold many */
  var PDF_NAME=/\.pdf$/i;
  function hubDirList(dir){
    var hs=[],it;
    try{it=dir.values();}catch(e){return Promise.resolve([]);}
    function step(){
      return it.next().then(function(r){
        if(r.done) return hs;
        var h=r.value;
        if(h&&h.kind==='file'&&(/\.junoview(\.html)?$/i.test(h.name||'')
           ||PPTX_NAME.test(h.name||'')||DOCX_NAME.test(h.name||'')
           ||PDF_NAME.test(h.name||'')))
          hs.push(h);
        return step();
      });
    }
    return step().then(function(list){
      return Promise.all(list.map(function(h){
        return h.getFile().then(function(f){
          var pp=PPTX_NAME.test(h.name),dx=DOCX_NAME.test(h.name);
          var pd=PDF_NAME.test(h.name),in_=pp||dx||pd;
          return {h:h,name:h.name,at:f.lastModified||0,file:f,pptx:pp,
            docx:dx,pdf:pd,deck:in_?null:undefined,words:in_?[]:undefined};
        }).catch(function(){return null;});
      }));
    }).then(function(rows){
      return rows.filter(Boolean).sort(function(a,b){
        return (a.pdf?1:0)-(b.pdf?1:0)||b.at-a.at;});
    });
  }
  function hubDirShow(dir){
    return hubDirList(dir).then(function(rows){
      hubDirH=dir;hubDirRows=rows;
      renderPresentationHub();
      return rows.length;
    }).catch(function(e){
      toast('Could not read that folder: '+((e&&e.message)||e),8000);
      return 0;
    });
  }
  /* the one deck a file holds, parsed once and kept on its row */
  function hubDirDeck(r){
    if(r.deck!==undefined) return Promise.resolve(r.deck);
    return r.file.text().then(function(txt){
      var obj=parseDeckText(txt);
      var list=(obj&&Array.isArray(obj.presentations))?obj.presentations
        :Array.isArray(obj)?obj:(obj&&Array.isArray(obj.slides))?[obj]:[];
      var one=list.filter(function(p){
        return p&&Array.isArray(p.slides);})[0];
      r.deck=one?normPres(one):null;
      r.words=r.deck?r.deck.slides.map(pvSlideWords):[];
      return r.deck;
    }).catch(function(){r.deck=null;r.words=[];return null;});
  }
  function hubDirWords(r){
    var slides=r.deck&&r.deck.slides?r.deck.slides.length:null;
    return [r.name,r.at&&typeof histWhen==='function'?histWhen(r.at):'',
      slides!=null?(slides+' slide'+(slides===1?'':'s')):'']
      .filter(Boolean).join(', ');
  }
  /* a file's name without its extension: "Seminar", "Old talk" */
  function hubDirName(r){
    return (r.pptx?r.name.replace(PPTX_NAME,'')
      :r.docx?r.name.replace(DOCX_NAME,'')
      :r.pdf?r.name.replace(PDF_NAME,''):fileStem(r.name))||r.name;
  }
  function hubDirOpen(r){
    closePresentationHub();
    /* a PowerPoint file comes in as a new presentation */
    if(r.pptx){
      r.h.getFile().then(importPptxFile).catch(function(e){
        toast('Could not read '+r.name+': '+((e&&e.message)||e),8000);});
      return;
    }
    /* a Word file comes in as a new logbook */
    if(r.docx){
      r.h.getFile().then(lbDocxImport).catch(function(e){
        toast('Could not read '+r.name+': '+((e&&e.message)||e),8000);});
      return;
    }
    /* a PDF's pages are chosen from */
    if(r.pdf){
      r.h.getFile().then(function(f){return pdfImport(f);}).catch(function(e){
        toast('Could not read '+r.name+': '+((e&&e.message)||e),8000);});
      return;
    }
    openDeckHandles([r.h]);
  }
  function hubDirPreview(r){
    hubPvStop();
    var mine=hubPvT=setTimeout(function(){
      hubDirDeck(r).then(function(d){
        var host=$('#presentation-hub-pv');
        /* (another row was pointed at while the file was read) */
        if(!host||hubPvT!==mine) return;
        hubPvName='file:'+r.name;
        renderDeckPreview(host,hubDirName(r),{deck:d,w:164,
          q:hubQuery(),sub:hubDirWords(r),open:function(){hubDirOpen(r);},
          verb:r.pptx||r.pdf?'Import':r.docx?'Open':'',
          about:r.pptx?'A PowerPoint file. Import makes a new presentation'
            +' from its slides. The .pptx file is not changed.'
            :r.docx?'A Word document. Open makes a new logbook from it.'
            +' The .docx file is not changed.'
            :r.pdf?'A PDF. Import brings in the pages you choose. The PDF is'
            +' not changed.':''});
      });
    },90);
  }
  function hubDirRow(r){
    var b=document.createElement('button');
    b.type='button';b.className='presentation-hub-row is-file';
    b.title=r.docx?'Open '+r.name+' as a logbook'
      :r.pptx?'Open '+r.name+' as a presentation'
      :r.pdf?'Choose which pages of '+r.name+' to bring in'
      :'Open '+r.name;
    var ic=document.createElement('span');
    ic.innerHTML=r.docx?bic('logbook'):bic(r.pptx||r.pdf?'present':'doc');
    var nm=document.createElement('span');nm.className='presentation-hub-row-name';
    nm.textContent=hubDirName(r);
    var sub=document.createElement('span');sub.className='presentation-hub-row-sub';
    var hits=hubQuery()&&r.words?pvMatchWords(r.words,hubQuery()).length:0;
    sub.textContent=hubDirWords(r)+(hits?(', '+hits+' slide'
      +(hits===1?'':'s')+' match'):'');
    var tx=document.createElement('span');tx.className='presentation-hub-row-txt';
    tx.appendChild(nm);tx.appendChild(sub);
    b.appendChild(ic);b.appendChild(tx);
    if(r.pptx||r.docx||r.pdf){
      var kind=document.createElement('span');
      kind.className='presentation-hub-row-kind';
      kind.textContent=r.docx?'Word':r.pdf?'PDF':'PowerPoint';
      b.appendChild(kind);
    }
    b.__rank=r.rank||0;b.__show=function(){hubDirPreview(r);};
    b.addEventListener('click',function(){hubDirOpen(r);});
    return b;
  }
  /* a folder row the query keeps -- by name, or, once every file has
     been read, by its words */
  function hubDirMatch(r,q){
    r.rank=0;
    if(!q) return true;
    r.rank=Math.min(hubRank(r.name,q),hubRank(hubDirName(r),q));
    return r.rank<3||!!(r.words&&pvMatchWords(r.words,q).length);
  }
  function hubDirRender(q){
    var host=$('#presentation-hub-dir'),head=$('#presentation-hub-dirhead');
    var btn=$('#presentation-hub-dirbtn');
    if(btn){
      var can=!!window.showDirectoryPicker||!!deckDir;
      btn.hidden=!can;
      btn.innerHTML=bic('open')+' '+((deckDir&&!hubDirRows)
        ?('Files in '+esc(deckDirName||'your folder'))
        :'Browse folder');
    }
    if(!host||!head) return [];
    host.innerHTML='';
    var on=!!hubDirRows;
    host.hidden=head.hidden=!on;
    if(!on) return [];
    head.textContent='In '+((hubDirH&&hubDirH.name)||'the folder');
    /* searching reads the files once, then draws again */
    if(q&&!hubDirReading&&hubDirRows.some(function(r){return !r.words;})){
      hubDirReading=true;
      Promise.all(hubDirRows.map(hubDirDeck)).then(function(){
        hubDirReading=false;renderPresentationHub();});
    }
    var rows=hubSort(hubDirRows.filter(function(r){
      return hubDirMatch(r,q);}));
    if(!rows.length) emptyPresentationList(host,
      q?'No match':'No presentations or PowerPoint files in this folder');
    rows.forEach(function(r){host.appendChild(hubDirRow(r));});
    return rows;
  }
  function hubDirDoor(){
    /* the remembered folder, once the browser lets it be read -- the
       click is what lets it */
    if(deckDir&&!hubDirRows){
      var ask=deckDir.requestPermission
        ?deckDir.requestPermission({mode:'read'}):Promise.resolve('granted');
      return Promise.resolve(ask).then(function(st){
        if(st==='granted') return hubDirShow(deckDir);
        toast('Junoview was not allowed to read '+deckDirName,6000);
      }).catch(function(){});
    }
    if(!window.showDirectoryPicker) return Promise.resolve();
    return window.showDirectoryPicker({id:'junoview-decks',mode:'read'})
      .then(hubDirShow).catch(function(e){
        if(!e||e.name!=='AbortError')
          toast('Could not open that folder: '+((e&&e.message)||e),8000);
      });
  }
  /* Home's Open/Import. app.js opens the folder picker in the click (it
     must happen in the click) and hands the folder here. The dialog then
     shows that folder alone (its presentations and PowerPoint files, each
     previewed, with Find over them), because Recent and All are already
     on Home. Browse folder in it chooses another folder. */
  function hubOpenFolder(dir){
    if(!dir) return Promise.resolve();
    return hubDirShow(dir).then(function(){
      if(hubDirH===dir) openPresentationHub({folder:true});
    });
  }
  function libraryRows(){
    var names=[],seen={};
    function add(name){
      if(!name||seen[name]) return;
      seen[name]=1;names.push(name);
    }
    /* (the presentations the example notebook demonstrates with are the
       example's: not among your files unless one is open) */
    var ex=APP.exampleDecks?APP.exampleDecks():[],open=rawOpenNames();
    savedNameList().forEach(function(n){
      if(ex.indexOf(n)<0||open.indexOf(n)>=0) add(n);});
    draftNames().forEach(add);
    /* (with the editor shut, or a project's own page over it, a file
       nothing keeps is no file; nor is one of a project somebody shared) */
    if(pres&&!deckEl.hidden&&!projPageKey&&!visitHeld()) add(pres.name);
    return names.map(presentationSummary).filter(Boolean);
  }
  /* A modifier click on a library row puts the presentation on the open
     list without leaving the dialog, so several can be opened in one
     visit; a plain click opens it. */
  /* one verb on a library row: the pin's shape, so all four match */
  function hubRowAct(row,icon,label,run){
    var s=document.createElement('span');
    s.className='presentation-hub-act';
    s.setAttribute('role','button');s.tabIndex=0;
    s.innerHTML=bic(icon);
    s.title=label;s.setAttribute('aria-label',label);
    function go(e){e.stopPropagation();e.preventDefault();run();}
    s.addEventListener('click',go);
    s.addEventListener('keydown',function(e){
      if(e.key==='Enter'||e.key===' ') go(e);});
    row.appendChild(s);
    return s;
  }
  function presentationLibraryRow(p,click){
    var b=document.createElement('button');
    b.type='button';b.className='presentation-hub-row';
    b.title='Open “'+p.name+'” (Ctrl+click to stay here)';
    var ic=document.createElement('span');ic.innerHTML=presentationIcon(p);
    var name=document.createElement('span');name.className='presentation-hub-row-name';
    name.textContent=p.name;
    var kind=document.createElement('span');kind.className='presentation-hub-row-kind';
    /* only when it says something, so rows do not all read PRESENTATION
       and squeeze the line that tells two rows apart */
    var kw=presentationKind(p);
    kind.textContent=(kw==='presentation'?'':kw)
      +(p.folder?((kw==='presentation'?'':', ')+p.folder):'');
    /* where it lives and when it was touched, under its name, so two decks
       with the same name can be told apart */
    var sub=document.createElement('span');
    sub.className='presentation-hub-row-sub';
    sub.textContent=deckRowWords(p)
      +((p.hits&&p.hits.length)?(', '+p.hits.length+' slide'
        +(p.hits.length===1?'':'s')+' match'):'');
    var txt=document.createElement('span');
    txt.className='presentation-hub-row-txt';
    txt.appendChild(name);txt.appendChild(sub);
    b.appendChild(ic);b.appendChild(txt);b.appendChild(kind);
    if(sub.textContent) b.title+='\n'+sub.textContent;
    /* the pin: a pinned row heads Recent and never drops off it */
    var pinned=isPinnedPresentation(p.name);
    if(pinned) b.classList.add('pinned');
    var pin=document.createElement('span');
    pin.className='presentation-hub-pin'+(pinned?' on':'');
    pin.setAttribute('role','button');pin.tabIndex=0;
    pin.innerHTML=bic('pin');
    pin.title=pinned?'Unpin this file':'Keep this file at the top of Recent';
    pin.setAttribute('aria-label',pin.title);
    function flip(e){
      e.stopPropagation();e.preventDefault();
      /* no toast: the row moves, and its pin lights */
      togglePinPresentation(p.name);
    }
    pin.addEventListener('click',flip);
    pin.addEventListener('keydown',function(e){
      if(e.key==='Enter'||e.key===' ') flip(e);});
    /* ---- The verbs, here too ----
       The library lists everything you own, so its rows carry Duplicate
       and Delete as well as Open. They are spans with role="button", not
       buttons, because the row itself is a button and a button inside a
       button is invalid. */
    hubRowAct(b,'copy','Duplicate \u201c'+p.name+'\u201d',function(){
      var made=duplicatePresentation(p.name);
      if(made) renderPresentationHub();
    });
    hubRowAct(b,'text','Rename \u201c'+p.name+'\u201d',function(){
      askText({title:'Rename this presentation',value:p.name,ok:'Rename'},
      function(v){
      if(!v||!v.trim()) return;
      if(typeof renamePresByName==='function') renamePresByName(p.name,v.trim());
      renderPresentationHub();
      if(typeof renderDeckPresentationDrawer==='function')
        renderDeckPresentationDrawer();
      });
    });
    hubRowAct(b,'minus','Delete \u201c'+p.name+'\u201d for good',function(){
      if(fdpDeleteOwned(p.name,renderPresentationHub)) return;
      askDeleteDeck(p.name,function(){
        if(typeof deletePresByName==='function') deletePresByName(p.name);
        renderPresentationHub();
        if(typeof renderDeckPresentationDrawer==='function')
          renderDeckPresentationDrawer();
      });
    });
    b.appendChild(pin);
    b.__rank=p.rank||0;b.__show=function(now){hubPreview(p.name,now);};
    b.addEventListener('click',function(e){
      if(e&&(e.ctrlKey||e.metaKey||e.shiftKey)){
        noteSessionOpen(p.name);
        renderPresTabs();
        toast('\u201c'+p.name+'\u201d added to open tabs',5000);
        return;
      }
      click(e);
    });
    return b;
  }
  function emptyPresentationList(host,text){
    var e=document.createElement('div');e.className='presentation-hub-empty';
    e.textContent=text;host.appendChild(e);
  }
  /* The hub sits above the full-screen deck as a real modal, rather than
     merely looking like one.  Keep its keyboard focus out of the deck
     until it closes; Home has no visible deck, so remember only the
     inertness this dialog itself introduced. */
  /* Kept out, not made inert. `inert` on the editor is a style of its own,
     so opening the library restyled all of the editor's 2,000-odd elements
     and closing it did it again, for a dialog that already covers the
     window. Instead the deck is hidden from assistive technology
     (aria-hidden, and the hub is aria-modal) and the keyboard is kept in
     the dialog by hand: Tab and Shift+Tab go round its own controls, and
     anything that still lands in the deck (a script, a stray focus()) is
     sent back to where it came from in the dialog. The backdrop takes the
     pointer. */
  var presentationHubInertedDeck=false,presentationHubLast=null;
  function hubFocusables(){
    var hub=$('#presentation-hub'); if(!hub) return [];
    return $$('button:not([disabled]),[href],input:not([disabled]),'
      +'select:not([disabled]),textarea:not([disabled]),'
      +'[tabindex]:not([tabindex="-1"])',hub).filter(function(el){
        return !el.hidden&&el.getClientRects().length>0;});
  }
  function hubTrapFocusIn(e){
    var hub=$('#presentation-hub');
    if(!presentationHubInertedDeck||!hub||hub.hidden) return;
    if(hub.contains(e.target)){presentationHubLast=e.target;return;}
    if(!deckEl.contains(e.target)) return;
    var back=(presentationHubLast&&presentationHubLast.isConnected
      &&hub.contains(presentationHubLast))?presentationHubLast
      :hubFocusables()[0];
    if(back) try{back.focus();}catch(err){}
  }
  function hubTrapKey(e){
    var hub=$('#presentation-hub');
    if(e.key!=='Tab'||!presentationHubInertedDeck||!hub||hub.hidden) return;
    /* ...nor is anything while such a dialog stands open: a Tab that has
       left it for the library has to be able to come back to it */
    if(document.querySelector('#ask-dlg:not([hidden]),#opendlg:not([hidden])'))
      return;
    var fs=hubFocusables(); if(!fs.length) return;
    var ae=document.activeElement,at=fs.indexOf(ae),to=null;
    /* a dialog opened over the library (a folder's name, a question)
       keeps its own keyboard: only the library's edges, and a keyboard
       that has somehow reached the editor, are this trap's business */
    if(at<0){if(ae&&deckEl.contains(ae)) to=fs[0];}
    else if(e.shiftKey){if(at===0) to=fs[fs.length-1];}
    else if(at===fs.length-1) to=fs[0];
    if(!to) return;
    e.preventDefault();
    try{to.focus();}catch(err){}
  }
  function presentationHubDeckInert(on){
    if(!deckEl) return;
    if(on){
      if(!deckEl.hidden&&!deckEl.hasAttribute('inert')
         &&!presentationHubInertedDeck){
        deckEl.setAttribute('aria-hidden','true');
        presentationHubInertedDeck=true;presentationHubLast=null;
        document.addEventListener('focusin',hubTrapFocusIn,true);
        document.addEventListener('keydown',hubTrapKey,true);
      }
      return;
    }
    if(!presentationHubInertedDeck) return;
    deckEl.removeAttribute('aria-hidden');
    presentationHubInertedDeck=false;presentationHubLast=null;
    document.removeEventListener('focusin',hubTrapFocusIn,true);
    document.removeEventListener('keydown',hubTrapKey,true);
  }
  /* The All column is the library proper: grouped by folder, with the
     folder verbs (rename, delete) on the heading and drag-and-drop filing
     between them. */
  var draggingPres=null;
  function hubFolderHead(f,count){
    var h=document.createElement('div');
    h.className='presentation-hub-folder';
    h.dataset.folder=f;
    h.title='Drag presentations here to move them in';
    var ic=document.createElement('span');ic.innerHTML=bic('open');
    var t=document.createElement('span');t.className='presentation-hub-folder-name';
    t.textContent=f;
    var n=document.createElement('span');n.className='presentation-hub-folder-count';
    n.textContent=count;
    h.appendChild(ic);h.appendChild(t);h.appendChild(n);
    [[bic('pen'),'Rename folder',function(){
        askText({title:'Rename this folder',value:f,ok:'Rename'},function(v){
          if(v==null) return;
          renameFolder(f,v);
        });
      }],
     [bic('exit'),'Delete folder (its presentations move out)',function(){
        deleteFolder(f);}]].forEach(function(b){
      var btn=document.createElement('button');
      btn.type='button';btn.className='presentation-hub-folder-btn';
      btn.innerHTML=b[0];btn.title=b[1];btn.setAttribute('aria-label',b[1]);
      btn.addEventListener('click',function(e){e.stopPropagation();b[2]();});
      h.appendChild(btn);
    });
    h.addEventListener('dragover',function(e){
      if(!draggingPres) return;
      e.preventDefault();e.dataTransfer.dropEffect='move';
      h.classList.add('dropping');
    });
    h.addEventListener('dragleave',function(){h.classList.remove('dropping');});
    h.addEventListener('drop',function(e){
      if(!draggingPres) return;
      e.preventDefault();e.stopPropagation();
      var nm=draggingPres;draggingPres=null;
      setPresFolder(nm,f);
    });
    return h;
  }
  function renderPresentationHub(){
    var root=$('#presentation-hub');
    var recentHost=$('#presentation-hub-recent'),allHost=$('#presentation-hub-all');
    /* every change the library is redrawn for (a rename, a delete, a
       folder, a save) is one the presentations' list shows */
    if(typeof pjRender==='function') pjRender();
    if(!root||!recentHost||!allHost) return;
    /* A closed library is not drawn. openPresentationHub draws it as it
       opens, and every change made while it is open still redraws it
       here. */
    if(root.hidden) return;
    recentHost.innerHTML='';allHost.innerHTML='';
    var q=hubQuery();
    /* a search has one list of results, not the same files twice */
    root.classList.toggle('finding',!!q);
    /* the copies kept in a binder are its, not loose here, but a search
       still finds them */
    var kept=(!q&&typeof binderOwnNames==='function')?binderOwnNames():{};
    var recent=savedRecentPresentationNames().filter(function(p){
      return hubMatch(p,q)&&!kept[p.name];});
    var all=libraryRows().filter(function(p){
      return hubMatch(p,q)&&!kept[p.name];});
    if(!recent.length) emptyPresentationList(recentHost,
      q?'No match':'None yet');
    recent.forEach(function(p){
      recentHost.appendChild(presentationLibraryRow(p,function(){
        closePresentationHub();choosePresentation(p.name);
      }));
    });
    /* loose presentations first, then every folder (an explicitly made
       folder shows even while empty, so there is something to drag onto) */
    var folders={},order=[];
    explicitFolders().forEach(function(f){folders[f]=[];order.push(f);});
    var loose=[];
    all.forEach(function(p){
      var f=p.folder||'';
      if(!f){loose.push(p);return;}
      if(!folders[f]){folders[f]=[];order.push(f);}
      folders[f].push(p);
    });
    loose=loose.concat(hubDirOnly?[]:hubFinds(q));
    function rowFor(p){
      if(p.go) return hubFindRow(p);
      var b=presentationLibraryRow(p,function(){
        closePresentationHub();choosePresentation(p.name);
      });
      b.draggable=true;
      b.addEventListener('dragstart',function(e){
        draggingPres=p.name;b.classList.add('dragging');
        try{e.dataTransfer.setData('text/plain',p.name);}catch(err){}
        e.dataTransfer.effectAllowed='move';
      });
      b.addEventListener('dragend',function(){
        draggingPres=null;b.classList.remove('dragging');
        allHost.classList.remove('dropping-root');
        $$('.presentation-hub-folder.dropping',allHost).forEach(function(el){
          el.classList.remove('dropping');});
      });
      return b;
    }
    if(!all.length&&!order.length&&!q) emptyPresentationList(allHost,
      'None yet');
    order.sort();
    /* While finding, the best answer is on top: a folder whose file
       answers better than any loose one comes before those, and a folder
       with nothing matching is not listed */
    if(q){
      loose=hubSort(loose);
      order=hubSort(order.filter(function(f){return folders[f].length;})
        .map(function(f){
          folders[f]=hubSort(folders[f]);
          return {f:f,rank:folders[f][0].rank};
        })).map(function(x){return x.f;});
    }
    function looseRows(){
      loose.forEach(function(p){allHost.appendChild(rowFor(p));});
      loose=null;
    }
    order.forEach(function(f){
      if(loose&&!(q&&loose.length&&folders[f][0].rank<loose[0].rank))
        looseRows();
      allHost.appendChild(hubFolderHead(f,folders[f].length));
      folders[f].forEach(function(p){
        var r=rowFor(p);r.classList.add('infolder');allHost.appendChild(r);
      });
    });
    if(loose) looseRows();
    /* the preview follows the rows: the one it showed if it is still
       listed, else the first that is */
    var dirRows=hubDirRender(q);
    /* found nowhere at all: said once, where the eye starts */
    if(q&&!allHost.firstChild&&!dirRows.length){
      emptyPresentationList(allHost,'No match');
    }
    /* Recent already shows every file, and there is no folder to sort them
       into: the second list would be the first again */
    root.classList.toggle('few',!q&&!order.length
      &&all.length<=recent.length);
    var names=recent.concat(all).map(function(p){return p.name;});
    if(!root.hidden){  /* a list re-drawn behind a closed dialog paints none */
      if(/^file:/.test(hubPvName)){
        var still=dirRows.filter(function(r){
          return 'file:'+r.name===hubPvName;})[0];
        if(still) return;
      }
      /* (the folder alone previews only the folder's files) */
      var top=hubTopRow();
      if(!hubDirOnly&&hubPvName&&names.indexOf(hubPvName)>=0)
        hubPreview(hubPvName,true);
      else if(top) top.__show(true);
      else hubPreview('',true);
    }
  }
  /* dropping on the column's own background takes a presentation OUT of
     its folder; wired once, the column survives every re-render */
  function hubDropBoot(){
    var allHost=$('#presentation-hub-all');if(!allHost) return;
    allHost.addEventListener('dragover',function(e){
      if(!draggingPres) return;
      e.preventDefault();e.dataTransfer.dropEffect='move';
      if(!(e.target.closest&&e.target.closest('.presentation-hub-folder')))
        allHost.classList.add('dropping-root');
    });
    allHost.addEventListener('dragleave',function(e){
      if(e.target===allHost) allHost.classList.remove('dropping-root');
    });
    allHost.addEventListener('drop',function(e){
      if(!draggingPres) return;
      e.preventDefault();
      var nm=draggingPres;draggingPres=null;
      allHost.classList.remove('dropping-root');
      setPresFolder(nm,'');
    });
  }
  /* Where the keyboard goes back to. Closing the dialog hides the control
     the keyboard was on, which would drop it to the page. With the editor
     up it goes to the editor (its stage: deckFocusTake); over a notebook
     or Home, to whatever opened the dialog, if that can still take it.
     This applies only when focus was in the dialog: a closer that hands
     it on (a file picker, the notebook dialog) moves it after this. */
  var hubOpener=null;
  function closePresentationHub(){
    var root=$('#presentation-hub');
    var ae=document.activeElement;
    /* ...or on something no longer drawn. If Escape is pressed before the
       hub's own focus (a timer) has run, the keyboard is still on File's
       Open row, hidden with its menu, and the browser lets go of it only
       later. */
    var had=!!(root&&!root.hidden
      &&(!ae||ae===document.body||root.contains(ae)
         ||(ae.getClientRects&&!ae.getClientRects().length)));
    if(root){root.hidden=true;root.classList.remove('is-folder');}
    presentationHubDeckInert(false);
    pvForget();   /* parsed copies are for one visit */
    hubPvStop();hubPvName='';hubOver=null;
    hubDirRows=null;hubDirH=null;hubDirOnly=false;
    var back=hubOpener;hubOpener=null;
    if(!had) return;
    if(!deckEl.hidden&&mode!=='create'){deckFocusTake();return;}
    if(back&&back.isConnected&&!back.closest('[inert],[hidden]')
       &&back.getClientRects().length){
      try{back.focus({preventScroll:true});}catch(err){}
    }
  }
  /* Open means open. Every entry into this dialog is an Open action except
     the folder one, so the create row shows only when asked for
     ({create:true}); otherwise the dialog is the library, with "Open a
     file" first. A handler wired straight as a click listener passes an
     event, which is not an options object. */
  function openPresentationHub(opts){
    var root=$('#presentation-hub');if(!root) return;
    var create=!!(opts&&opts.create===true);
    /* the folder alone, from Home's Open/Import (hubOpenFolder) */
    var folder=!!(opts&&opts.folder===true);
    hubDirOnly=folder;root.classList.toggle('is-folder',folder);
    closeDeckPresentationDrawer();
    if(APP.topShut) APP.topShut();
    overShut();
    pvForget();   /* what was saved since the last visit shows */
    var fq=$('#presentation-hub-find'); if(fq) fq.value='';
    if(root.hidden){   /* closePresentationHub gives the keyboard back */
      var from=document.activeElement;
      /* a menu's row (File > Open a presentation...) is hidden with its
         menu by the pick, so it cannot take the keyboard back; the menu's
         own button does */
      var fm=from&&from.closest?from.closest('.dc-menu'):null;
      var fb=fm&&fm.parentNode
        ?fm.parentNode.querySelector('[aria-haspopup="true"]'):null;
      if(fb) from=fb;
      hubOpener=(from&&from!==document.body&&!root.contains(from))
        ?from:null;
    }
    root.hidden=false;renderPresentationHub();
    /* the folder Junoview saves into lists itself when the browser already
       lets it be read; otherwise its button asks */
    if(deckDir) permReadOK(deckDir).then(function(ok){
      if(ok&&!root.hidden&&!hubDirRows) hubDirShow(deckDir);});
    ['#presentation-hub-new','#presentation-hub-poster',
     '#presentation-hub-logbook','#presentation-hub-starboard',
     '#presentation-hub-notes',
     '#presentation-hub-folder'].forEach(function(id){
      var b=$(id); if(b) b.hidden=!create;});
    /* the notebook button is for the editor and Home, never a talk: a
       notebook opened from the show's drawer would mount out of sight
       behind the slides */
    var hn=$('#presentation-hub-nb');
    if(hn) hn.hidden=!(APP.mode==='app'||APP.mode==='web')
      ||(!deckEl.hidden&&mode==='view')||folder;
    var ttl=$('#presentation-hub-title');
    /* Ctrl+K with nothing selected comes here to find a file: it says so */
    if(ttl) ttl.textContent=folder?'Open/Import'
      :(opts&&opts.find)?'Find a file to open'
      :create?'Open or create':'Open a file';
    var form=$('#presentation-hub-folderform');
    if(form&&!create) form.hidden=true;
    presentationHubDeckInert(true);
    function keys(){
      if(root.hidden||root.contains(document.activeElement)) return;
      /* Find is focused when finding is what was asked for; the folder's
         first file when the folder is the dialog */
      var b=$(create?'#presentation-hub-new'
        :folder?'#presentation-hub-dir .presentation-hub-row'
        :(opts&&opts.find)?'#presentation-hub-find':'#presentation-hub-file');
      if(folder&&!b) b=$('#presentation-hub-find');
      if(b) b.focus();
    }
    /* now, or a name typed right after Ctrl+K loses its first letters; and
       once the press is over, for what that gave the keyboard to */
    keys();setTimeout(keys,0);
  }
  /* The audience view owns one compact open-items drawer. The editor uses
     the real app rail instead, so its logo, tabs and rows cannot drift. */
  function drawerDoors(){
    return [$('#deck-pres-open')].filter(Boolean);
  }
  /* A docked bar does not close. Its purpose is to stay there, and the
     pointer wanders off it constantly, so the peek's leave rule and the
     hub's tidy-up would both shut it. The X in its head un-docks it (back
     to a pop-up) rather than hiding a rail the layout has made room for. */
  function closeDeckPresentationDrawer(force){
    var d=$('#deck-pres-drawer');
    if(barDocked()&&!force) return;
    if(d){
      if(typeof overlayHide==='function') overlayHide(d);
      d.hidden=true;
    }
    drawerDoors().forEach(function(b){b.setAttribute('aria-expanded','false');});
  }
  /* ---- The drawer lists what is open now ----
     Open items are the presentation you are showing and the notebooks open
     in the app: the things a click can put on screen without opening
     anything. A notebook row stops the talk and shows that notebook. */
  function openNotebookRows(){
    var out=[];
    var A=window.SemApp||{};
    (A.order||[]).forEach(function(stem){
      var sh=A.shells&&A.shells[stem]; if(!sh) return;
      out.push({stem:stem,label:sh.label||stem,path:sh.path||'',
        kind:sh.kind||'notebook'});
    });
    return out;
  }
  /* ---- The open-items bar ----
     It can live in three places, and the choice is remembered: a pop-up
     that peeks from the left edge and closes when you leave it, a rail
     down the left that stays open and that the stage makes room for, or a
     strip across the top. It can list three sections, each switchable: the
     presentations open in this tab, the notebooks, and this deck's saved
     versions. Every row carries its verbs: switch, duplicate, rename, pin,
     close, delete. */
  var OPENBAR_KEY='semopts:'+SCOPE+':openbar';
  var BAR_DEF={dock:'pop',pres:1,nb:1,vers:1};
  function barCfg(){
    var o={};
    try{o=JSON.parse(lsGet(OPENBAR_KEY)||'{}')||{};}catch(e){}
    return {dock:(o.dock==='left'||o.dock==='top')?o.dock:'pop',
      pres:o.pres===0?0:1,nb:o.nb===0?0:1,vers:o.vers===0?0:1};
  }
  function barSet(k,v){
    var c=barCfg();c[k]=v;
    lsSet(OPENBAR_KEY,JSON.stringify(c));
    barApply();
    renderDeckPresentationDrawer();
  }
  function barDocked(){return barCfg().dock!=='pop';}
  /* the deck gives up the room a docked bar takes, the way it does for
     an inspector pane (syncPaneDock) -- and the page is re-fitted,
     because the stage just changed size */
  function barApply(){
    var d=$('#deck-pres-drawer'); if(!d||!deckEl) return;
    var c=barCfg();
    /* The editor has the shared app rail; this configurable drawer is
       reserved for the audience view where the app rail is deliberately
       absent. */
    var audience=mode==='view';
    d.classList.toggle('dock-left',audience&&c.dock==='left');
    d.classList.toggle('dock-top',audience&&c.dock==='top');
    deckEl.classList.toggle('openbar-left',audience&&c.dock==='left');
    deckEl.classList.toggle('openbar-top',audience&&c.dock==='top');
    if(!audience){
      d.hidden=true;
      drawerDoors().forEach(function(b){b.setAttribute('aria-expanded','false');});
      return;
    }
    if(c.dock!=='pop'&&d.hidden){d.hidden=false;renderDeckPresentationDrawer();}
    drawerDoors().forEach(function(b){
      b.setAttribute('aria-expanded',(!d.hidden).toString());});
    /* the button shows the choice: its icon and word are the menu's own
       row for where the bar is now */
    var db=$('#deck-pres-dock');
    if(db){
      var w=BAR_DOCK_WORDS[c.dock]||BAR_DOCK_WORDS.pop;
      db.innerHTML=bic(w[0])+' <span id="deck-pres-dock-say">'+w[1]
        +'</span>\u00a0\u25be';
      db.title='Choose where this bar goes and what it lists';
      db.setAttribute('aria-label',db.title);
    }
    if(typeof applyZoom==='function') applyZoom();
  }
  var BAR_DOCK_WORDS={pop:['objects','Pop-up','a pop-up'],
    left:['dockright','Rail','a rail down the left'],
    top:['docktop','Strip','a strip across the top']};
  /* ---- A copy of a presentation ----
     One deep copy under a free name, into the draft store, open beside the
     original. */
  function duplicatePresentation(nm){
    /* a copy outlives the link that copies off takes away (liveForget):
       not made, from any door (66-live.js liveNoCopy) */
    if(typeof liveNoCopy==='function'&&liveNoCopy(nm)) return '';
    var src=(pres&&pres.name===nm)?pres:(loadDraft(nm)||savedByName(nm));
    if(!src){toast('“'+nm+'” is not here to copy');return '';}
    var base=nm+' copy',name=base,n2=1;
    while(savedByName(name)||loadDraft(name)){n2++;name=base+' '+n2;}
    var cp=deep(src);cp.name=name;
    if(!draftSet(name,JSON.stringify(cp),true)){
      toast('Not copied: this browser is full',8000);
      return '';
    }
    noteSessionOpen(name);
    renderPresTabs();renderDeckPresentationDrawer();
    if(typeof renderPresentationHub==='function') renderPresentationHub();
    toast('Copied to “'+name+'”');
    return name;
  }
  function barRowActs(host,acts){
    var w=document.createElement('span');
    w.className='deck-pres-acts';
    acts.forEach(function(a){
      if(!a) return;
      var b=document.createElement('button');
      b.type='button';b.className='deck-pres-act'+(a[3]?' on':'');
      b.innerHTML=a[0];b.title=a[1];
      b.setAttribute('aria-label',a[1]);
      b.addEventListener('click',function(e){
        e.stopPropagation();e.preventDefault();a[2]();});
      w.appendChild(b);
    });
    host.appendChild(w);
    return w;
  }
  /* A closed drawer is not drawn. Redrawing it on every deck opened and
     talk started (each open deck's summary, and the version list read from
     IndexedDB and formatted) is wasted work. A hidden drawer is drawn when
     it opens (openDeckPresentationDrawer, and barApply's docked bar). */
  function renderDeckPresentationDrawer(){
    var host=$('#deck-pres-list');if(!host) return;
    var dr=$('#deck-pres-drawer');
    if(dr&&dr.hidden) return;
    var c=barCfg();
    host.innerHTML='';
    function row(cls,icon,name,kind,title,click){
      var b=document.createElement('div');
      b.className='deck-pres-row'+(cls?' '+cls:'');
      b.title=title;
      if(click){
        b.tabIndex=0;b.setAttribute('role','button');
        b.addEventListener('click',click);
        b.addEventListener('keydown',function(e){
          if(e.key==='Enter'||e.key===' '){e.preventDefault();click(e);}});
      }
      var ic=document.createElement('span');ic.innerHTML=icon;
      var nm=document.createElement('span');nm.className='deck-pres-row-name';
      nm.textContent=name;
      b.appendChild(ic);b.appendChild(nm);
      /* "presentation" under Presentations and "notebook" under Notebooks
         say nothing; a poster or a custom view still says so */
      if(kind&&kind!=='presentation'&&kind!=='notebook'){
        var kd=document.createElement('span');kd.className='deck-pres-row-kind';
        kd.textContent=kind;
        b.appendChild(kd);
      }
      host.appendChild(b);
      return b;
    }
    function head(txt){
      var h=document.createElement('div');
      h.className='deck-pres-sec';h.textContent=txt;
      host.appendChild(h);
    }
    /* ---- the presentations open in this tab ---- */
    if(c.pres){
      head('presentations');
      var names=openPresentationNames().slice();
      if(pres&&pres.name&&names.indexOf(pres.name)<0) names.unshift(pres.name);
      names.forEach(function(nm){
        var mine=(nm===pres.name);
        var q=presentationSummary(nm)||{name:nm};
        var r=row(mine?'current':'',presentationIcon(q),nm,
          presentationKind(q),
          mine?'You are in this file':'Switch to “'+nm+'”',
          mine?null:function(){
            if(!barDocked()) closeDeckPresentationDrawer();
            choosePresentation(nm);
          });
        var pinned=(typeof isPinnedPresentation==='function')
          &&isPinnedPresentation(nm);
        barRowActs(r,[
          [bic('copy'),'Duplicate “'+nm+'”',function(){
            duplicatePresentation(nm);}],
          mine?[bic('text'),'Rename “'+nm+'”',function(){
            askText({title:'Rename this presentation',value:nm,ok:'Rename'},
            function(v){
            if(v&&v.trim()&&typeof renamePresentation==='function')
              renamePresentation(v.trim());
            renderDeckPresentationDrawer();
            });
          }]:null,
          [bic('pin'),pinned?('Unpin “'+nm+'”')
            :('Pin “'+nm+'” to the top of Recent'),function(){
            if(typeof togglePinPresentation==='function')
              togglePinPresentation(nm);
            renderDeckPresentationDrawer();
          },pinned],
          [bic('exit'),'Close “'+nm+'” (it stays saved)',
           function(){
            if(mine&&typeof closeGuard==='function'){
              closeGuard(nm).then(function(ok){
                if(!ok) return;
                closeOpenPresentation(nm);closeDeck();
                renderPresTabs();renderDeckPresentationDrawer();
              });
              return;
            }
            closeOpenPresentation(nm);
            renderPresTabs();renderDeckPresentationDrawer();
          }],
          [bic('minus'),'Delete “'+nm+'” for good',function(){
            if(fdpDeleteOwned(nm,renderDeckPresentationDrawer)) return;
            askDeleteDeck(nm,function(){
              if(typeof deletePresByName==='function') deletePresByName(nm);
              renderDeckPresentationDrawer();
            });
          }]]);
      });
      if(!names.length){
        var e0=document.createElement('div');e0.className='deck-pres-empty';
        e0.textContent='No presentation is open.';
        host.appendChild(e0);
      }
    }
    /* ---- the notebooks ---- */
    if(c.nb){
      head('notebooks');
      var nbs=openNotebookRows();
      nbs.forEach(function(n){
        var r=row('',bic('doc'),n.label,n.kind,
          'End the show and go to this notebook',
          function(){
            if(!barDocked()) closeDeckPresentationDrawer();
            closeDeck();
            var A=window.SemApp||{};
            if(A.activate) A.activate(n.stem);
          });
        barRowActs(r,[[bic('exit'),'Close this notebook',function(){
          var A=window.SemApp||{};
          if(A.closeNotebook) A.closeNotebook(n.stem);
          renderDeckPresentationDrawer();
        }]]);
      });
      if(!nbs.length){
        var e=document.createElement('div');e.className='deck-pres-empty';
        e.textContent='No notebook is open.';
        host.appendChild(e);
      }
    }
    /* ---- this deck's saved versions ---- */
    if(c.vers&&typeof histIndex==='function'){
      head('versions');
      var vh=document.createElement('div');
      vh.className='deck-pres-empty';vh.textContent='Looking';
      host.appendChild(vh);
      var want=pres&&pres.name;
      histIndex().then(function(ix){
        /* the deck may have changed under the promise */
        if(!pres||pres.name!==want||!vh.parentNode) return;
        var rows=(ix||[]).slice(-6).reverse();
        if(!rows.length){
          vh.textContent='No versions yet';
          return;
        }
        vh.remove();
        rows.forEach(function(v){
          /* The index's fields are `nm` (a checkpoint's name), `why`
             (opened / saved / checkpoint) and `at` (ms). The History rail's
             helpers name a version the same way. */
          var lab=(typeof histLabel==='function')?histLabel(v)
            :(v.nm||v.why||'version');
          /* the right-hand word is why (opened / saved / checkpoint), so an
             unnamed version does not print its time twice */
          var kind=v.why||'';
          var r=row('',bic('history'),lab,
            kind||((typeof histClock==='function'&&v.at&&v.nm)?histClock(v.at):''),
            'See this version',function(){
              if(!barDocked()) closeDeckPresentationDrawer();
              if(typeof openHistory==='function') openHistory(v.id||'');
            });
          if(v.at&&typeof histClock==='function')
            r.title=lab+', '+histClock(v.at)+(v.why?(', '+v.why):'');
          r.classList.add('deck-pres-ver');
        });
      }).catch(function(){
        if(vh.parentNode) vh.textContent='Versions could not be read.';
      });
    }
  }
  /* the dock menu: where it sits, and what it lists */
  function barDockMenu(btn){
    var old=$('#openbar-menu'); if(old){overlayDrop(old);return;}
    var m=document.createElement('div');
    m.className='sh-menu vw-menu';m.id='openbar-menu';
    var c=barCfg();
    menuHead(m,'position');
    [['pop','Pop-up',
      (APP.filesAt&&APP.filesAt()==='top')
        ?'Opens from Open now'
        :'Opens from the chevron beside Home or the left edge'],
     ['left','Left rail',
      'Stays open beside the slide'],
     ['top','Top strip',
      'Stays open above the slide']].forEach(function(o){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';b.type='button';
      b.innerHTML=bic(o[0]==='top'?'docktop':(o[0]==='left'?'dockright'
        :'objects'))+' '+esc(o[1]);
      b.title=o[2];
      b.setAttribute('aria-pressed',(c.dock===o[0]).toString());
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);barSet('dock',o[0]);});
      m.appendChild(b);
    });
    menuHead(m,'show');
    [['pres','Presentations'],['nb','Notebooks'],
     ['vers','Versions']].forEach(function(o){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';b.type='button';
      b.innerHTML=bic(c[o[0]]?'eye':'none')+' '+esc(o[1]);
      b.setAttribute('aria-pressed',(!!c[o[0]]).toString());
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);barSet(o[0],c[o[0]]?0:1);
      });
      m.appendChild(b);
    });
    overlayMount(btn,m);
  }
  function openDeckPresentationDrawer(){
    var d=$('#deck-pres-drawer');
    if(!d||mode!=='view') return;
    /* A pop-up is on the overlay owner's stack, like every menu, so
       opening File closes it, and Escape and an outside click work. A
       docked bar is part of the frame, not an overlay. */
    if(!barDocked()&&typeof overlayShow==='function')
      overlayShow($('#deck-pres-open')||null,d);
    else d.hidden=false;
    /* drawn as it opens: a closed drawer is never kept up to date */
    renderDeckPresentationDrawer();
    drawerDoors().forEach(function(b){b.setAttribute('aria-expanded','true');});
  }
  /* The drawer slides out at the left edge, while presenting and while
     editing, as the presentations rail does outside the deck. The rail's
     own peek handler returns early under body.deck-open, and deckIsolate
     makes the rail inert, so nothing else answers the edge. It uses the
     same 14px hit zone as the rail and closes when the pointer leaves the
     drawer by the same 40px margin the column and the present bar use.
     The exception is a slide column set to hide itself, which already
     owns the left edge (initFilmAuto); the chevron beside Home opens the
     drawer there. */
  function initDrawerPeek(){
    document.addEventListener('mousemove',function(e){
      var d=$('#deck-pres-drawer'); if(!d) return;
      /* a docked bar is already open and stays open */
      if(barDocked()) return;
      /* while the open files are tabs across the top, nothing pops out of
         the left edge; "Open now" on the presenting bar is the way to the
         list during a talk */
      if(APP.filesAt&&APP.filesAt()==='top'&&d.hidden) return;
      if(deckEl.hidden||mode!=='view') return;
      var hub=$('#presentation-hub');
      if(hub&&!hub.hidden) return;
      if(d.hidden){
        if(e.clientX<=14) openDeckPresentationDrawer();
        return;
      }
      var r=d.getBoundingClientRect();
      if(e.clientX>r.right+40||e.clientY>r.bottom+40)
        closeDeckPresentationDrawer();
    });
  }
  function presentationHubBoot(){
    var hub=$('#presentation-hub'),drawer=$('#deck-pres-drawer');
    var drawerBrowse=$('#deck-pres-browse'),drawerRecent=$('#deck-pres-recent');
    drawerDoors().forEach(function(b){
      b.addEventListener('click',function(e){
        e.stopPropagation();
        if(!drawer) return;
        if(drawer.hidden) openDeckPresentationDrawer();
        else closeDeckPresentationDrawer(true);
      });
    });
    /* the bar's own head: where it sits, a new presentation, and an X that
       un-docks rather than hides */
    var dock=$('#deck-pres-dock');
    if(dock) dock.addEventListener('click',function(e){
      e.stopPropagation();barDockMenu(dock);});
    var dnew=$('#deck-pres-new');
    if(dnew) dnew.addEventListener('click',function(){
      if(!barDocked()) closeDeckPresentationDrawer();
      newPresentation();
    });
    /* An X closes. The bar goes back to a pop-up, the only kind that can
       be shut, and shuts. The button beside it docks it again. */
    var dclose=$('#deck-pres-close');
    if(dclose) dclose.addEventListener('click',function(e){
      e.stopPropagation();
      if(barDocked()) barSet('dock','pop');
      closeDeckPresentationDrawer(true);
    });
    barApply();
    if(drawerBrowse) drawerBrowse.addEventListener('click',openPresentationHub);
    /* the separate Recents door: the same library dialog, opened on its
       Recent column */
    if(drawerRecent) drawerRecent.addEventListener('click',function(){
      openPresentationHub();
      setTimeout(function(){
        var first=$('#presentation-hub-recent .presentation-hub-row');
        if(first) first.focus();},0);
    });
    initDrawerPeek();
    hubDropBoot();
    /* the rail's two buttons under its open list */
    var railRecent=$('#pr-recent'),railAll=$('#pr-library');
    if(railRecent) railRecent.addEventListener('click',function(){
      openPresentationHub();
      setTimeout(function(){
        var first=$('#presentation-hub-recent .presentation-hub-row');
        if(first) first.focus();},0);
    });
    if(railAll) railAll.addEventListener('click',openPresentationHub);
    var close=$('#presentation-hub-close');
    if(close) close.addEventListener('click',closePresentationHub);
    if(hub) hub.addEventListener('click',function(e){
      if(e.target===hub) closePresentationHub();
    });
    if(hub){
      /* Only a pointer that moved points at a row. One at rest is told of
         the rows too, as they are drawn again under it, and the preview is
         then the row Enter opens. */
      hub.addEventListener('mousemove',function(e){
        if(e.movementX||e.movementY) hubPoint(e.target);});
      hub.addEventListener('focusin',function(e){hubPoint(e.target);});
      hub.addEventListener('keydown',hubArrow);
    }
    var newer=$('#presentation-hub-new');
    if(newer) newer.addEventListener('click',function(){
      closePresentationHub();newPresentation();
    });
    var poster=$('#presentation-hub-poster');
    if(poster) poster.addEventListener('click',function(){
      closePresentationHub();newPoster();
    });
    var hubLog=$('#presentation-hub-logbook');
    if(hubLog) hubLog.addEventListener('click',function(){
      closePresentationHub();newLogbook();
    });
    var hubStar=$('#presentation-hub-starboard');
    if(hubStar) hubStar.addEventListener('click',function(){
      closePresentationHub();newStarboard();
    });
    var hubNotes=$('#presentation-hub-notes');
    if(hubNotes) hubNotes.addEventListener('click',function(){
      closePresentationHub();newNotes();
    });
    var folder=$('#presentation-hub-folder');
    var form=$('#presentation-hub-folderform');
    var field=$('#presentation-hub-foldername');
    if(folder) folder.addEventListener('click',function(){
      if(!form) return;
      form.hidden=!form.hidden;
      if(!form.hidden&&field){field.focus();field.select();}
    });
    if(form) form.addEventListener('submit',function(e){
      e.preventDefault();
      var name=field&&field.value.trim();
      if(!name) return;
      if(newFolder(name)){
        field.value='';form.hidden=true;renderPresentationHub();
      }
    });
    /* Find filters as you type, and the preview shows what Enter would
       open (hubTopRow); Escape clears it before it closes the dialog */
    var find=$('#presentation-hub-find');
    if(find){
      find.addEventListener('input',function(){
        hubPvName='';renderPresentationHub();});
      find.addEventListener('keydown',function(e){
        if(e.key==='Escape'&&find.value){
          e.preventDefault();e.stopPropagation();
          find.value='';renderPresentationHub();
        } else if(e.key==='Enter'||e.key==='ArrowDown'){
          var top=hubTopRow();
          if(!top) return;
          e.preventDefault();
          if(e.key==='Enter') top.click(); else top.focus();
        }
      });
    }
    var dirb=$('#presentation-hub-dirbtn');
    if(dirb) dirb.addEventListener('click',function(){hubDirDoor();});
    var file=$('#presentation-hub-file');
    if(file) file.addEventListener('click',function(){
      /* the same path the rail's row uses: a real file handle where the
         browser has one, so Save writes back to the file you opened, and
         the bare <input> only where it does not */
      closePresentationHub();openDeckFile();
    });
    /* a notebook, through the one real button */
    var hubNb=$('#presentation-hub-nb');
    if(hubNb) hubNb.addEventListener('click',function(){
      closePresentationHub();var t=$('#tab-open');if(t) t.click();});
    var pptx=$('#presentation-hub-pptx');
    if(pptx) pptx.addEventListener('click',function(){
      closePresentationHub();var input=$('#pptxfile');if(input) input.click();
    });
    /* a PDF's pages */
    var pdfb=$('#presentation-hub-pdf');
    if(pdfb) pdfb.addEventListener('click',function(){
      closePresentationHub();openPdfFile('new');
    });
    /* a Word file, opened as a logbook */
    var docx=$('#presentation-hub-docx');
    if(docx) docx.addEventListener('click',function(){
      closePresentationHub();openDocxFile();
    });
    document.addEventListener('keydown',function(e){
      if(e.key!=='Escape') return;
      if(hub&&!hub.hidden){e.preventDefault();e.stopPropagation();
        closePresentationHub();return;}
      if(drawer&&!drawer.hidden){e.preventDefault();e.stopPropagation();
        closeDeckPresentationDrawer();}
    },true);
    window.SemApp.deckHub=openPresentationHub;
    window.SemApp.deckOpenFolder=hubOpenFolder;
    window.SemApp.deckNewFolder=function(){
      openPresentationHub({create:true});
      if(form){form.hidden=false;if(field) field.focus();}
    };
    window.SemApp.deckRecentNames=savedRecentPresentationNames;
    window.SemApp.deckRowWords=deckRowWords;
    window.SemApp.deckPinToggle=togglePinPresentation;
    window.SemApp.deckRecentDrop=dropRecentPresentation;
    /* a Home row's bin: the one delete question, as the File menu asks */
    window.SemApp.deckDelete=function(nm,then){
      if(fdpDeleteOwned(nm,then)) return;
      askDeleteDeck(nm,function(){deletePresByName(nm);if(then) then();});
    };
    renderPresentationHub();renderDeckPresentationDrawer();
    if(APP.refreshChrome) APP.refreshChrome();
  }
  /* ---- New and Open, under File ----
     The side panel's buttons: New (the same four things the side panel's
     New made; each row presses the one real button, so there is one
     implementation of each) and Open (the library, which has Recents,
     every saved presentation and a file from this computer). They are rows
     of File in both views, since the tab row is part of the title row. */
  function tabRowBoot(){
    ['#app-file-menu','#dc-menu'].forEach(function(sel){
      var menu=$(sel); if(!menu) return;
      $$('.dc-mi[data-for]',menu).forEach(function(b){
        b.addEventListener('click',function(e){
          e.stopPropagation();overlayHide(menu);
          var real=$('#'+b.dataset.for);
          if(real) real.click();
        });
      });
    });
    [['#ot-open','#app-file-menu'],['#mi-open','#dc-menu']].forEach(function(p){
      var o=$(p[0]),menu=$(p[1]);
      if(o) o.addEventListener('click',function(){
        if(menu) overlayHide(menu);openPresentationHub();});
    });
    /* a browser that cannot open a folder cannot open a project's */
    var mop=$('#mi-openproj');
    if(mop&&!window.showDirectoryPicker) mop.hidden=true;
    /* Open's Logbook, Starboard and Notes: the Open pop-up (app.js) at
       that kind's list. It shuts on a click outside it, this one too. */
    var dm=$('#dc-menu');
    if(dm) $$('.dc-mi[data-op]',dm).forEach(function(b){
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayHide(dm);
        var A=window.SemApp||{};
        if(A.openPop) A.openPop(null,b.dataset.op);
      });
    });
  }
  function choosePresentation(nm){
    /* a binder opens its member; a deck opened on its own leaves the
       binder it was shown in (57d-binders.js) */
    if(typeof binderOpenIf==='function'&&binderOpenIf(nm)) return;
    var A=window.SemApp||{};
    /* Going back to a deck is not opening it again. If the deck on screen
       a moment ago is still open in its tab and only hidden behind a
       notebook or Home, reopening it from scratch would lose the undo
       history and rebuild the strip and slide. So it resumes the same
       editing session with the undo stack kept, as the picker's way back
       does. A deck closed with its X has left the open list and comes
       back fresh, and a pick still running is dropped as openDeck's fresh
       path drops one. */
    var back=(nm===pres.name)&&deckEl.hidden&&mode==='edit'
      &&rawOpenNames().indexOf(nm)>=0;
    if(nm!==pres.name){
      if(A.exitStyling) A.exitStyling();   /* leave any open custom view */
      /* the deck being left keeps its slide, and the one switched to comes
         back on its own (10-decks.js, beside the open list) */
      if(pres&&pres.name) noteOpenSlide(pres.name,cur);
      /* a row opened from the ribbon (Shapes, Icons) belongs to the file
         it was opened in */
      if(typeof rbnShelfDismiss==='function') rbnShelfDismiss();
      lsSet(PFX+'last',nm);
      loadPresentation(nm);
      cur=openSlideOf(nm,(pres.slides||[]).length);activePane=-1;
    } else setTimeout(fileLook,0);   /* its file may be newer */
    noteSessionOpen(nm);   /* it is open now, whichever kind it is */
    /* a custom view is edited in the document; a deck on the slide stage */
    if(isViewPres(pres)){openCustomView();return;}
    if(isColPres(pres)){openCollection(nm);return;}
    if(back){dropPick();openDeck('edit',true);return;}
    openDeck('edit');   /* land straight in the slide editor */
  }
  function newBlankPresentation(){
    tplWas='blank';
    var n2=1,name='presentation';
    while(savedByName(name)||loadDraft(name)||draftUnread(name)){
      n2++;name='presentation-'+n2;}
    /* deliberately not persisted yet: a new presentation only starts
       saving (draft + autosave) once you actually edit it, so clicking
       "New" never litters the project with empty decks */
    deckLeaving();   /* the deck left settles what it owes first */
    pres={name:name,slides:[emptySlide()]};
    source='auto';
    cur=0;activePane=0;
    deckZoom=0;   /* a new page fits the window, whatever was open before */
    openDeck('edit');   /* land straight in the slide editor */
    /* its name, what it starts as and, the first time only, where it is
       going to live */
    askNewFileName();
  }
  /* ---- Start from a template ----
     The question a new presentation asks (57g askNewFileName) has what it
     starts as under its name: Blank is the default (and Enter); beside it
     are decks already in the order that kind of talk runs, and a poster
     (57g2 tplStrip). A starting deck is data: each slide names a layout from
     the catalogue and what goes in that layout's text slots, in order. A
     string is real words (a section's own name, "Conclusions"), and
     {ph:...} is a placeholder prompt: faint while editing, never shown or
     printed, gone on the first key. The slides are made by the applyLayout
     that New slide uses, so every box wears the type its slot names, and a
     slot redirected to a variation or a style set reaches them as it
     reaches any slide. `secs` are [name, first slide] pairs. `theme` is
     the colour theme it is made in (15 COLOUR_THEMES), so the kinds of talk
     are told apart at a glance where they are offered; with none it is the
     page and the ink a blank presentation has. */
  var DECK_TEMPLATES=[
    {id:'talk',label:'Conference talk',stem:'talk',
     blurb:'Question, method, results, take-home',
     secs:[['Introduction',0],['Methods',2],['Results',3],
       ['Conclusions',5]],
     slides:[
      ['title',[{ph:'Talk title: the finding in one line'},
        {ph:'Your name, Institution, Meeting, date'}]],
      ['title-body',['Why this matters',{ph:'The question, why this '
        +'room should care, and what was already known.'}]],
      ['text-cell',['Data and method',{ph:'The data, the method in '
        +'brief, and what is new about it.'}]],
      ['title-full',[{ph:'Result 1, as a sentence'}]],
      ['title-halves',[{ph:'Result 2, as a sentence'}]],
      ['title-body',['Conclusions',{ph:'Three take-home points, one '
        +'line each.'}]],
      ['section',['Thank you. Questions?']]]},
    {id:'lab',label:'Lab meeting',stem:'lab meeting',theme:'paper',
     blurb:'Progress, results, blockers, next steps',
     slides:[
      ['title',[{ph:'What I have been working on'},
        {ph:'Your name, Lab meeting, date'}]],
      ['title-body',['Since last time',{ph:'What you set out to do, '
        +'and what got done.'}]],
      ['cell-text',[{ph:'The result, as a sentence'},
        {ph:'What it shows, and how sure you are.'}]],
      ['title-halves',[{ph:'A comparison, as a sentence'}]],
      ['title-body',['Where I\u2019m stuck',{ph:'The problems, and '
        +'what you want the room\u2019s help with.'}]],
      ['title-body',['Next steps',{ph:'What you will do before the '
        +'next meeting.'}]]]},
    {id:'defence',label:'Thesis defence',stem:'defence',theme:'business',
     blurb:'A section per chapter, then contributions',
     secs:[['Introduction',0],['Chapter 1',4],['Chapter 2',6],
       ['Chapter 3',8],['Conclusions',10]],
     slides:[
      ['title',[{ph:'Thesis title'},{ph:'Your name, Department, '
        +'Date, Supervisors'}]],
      ['title-body',['Outline',{ph:'The chapters, and the question '
        +'that ties them together.'}]],
      ['title-body',['Background',{ph:'What is known, and the gap '
        +'this thesis fills.'}]],
      ['title-body',['The question',{ph:'The question in one '
        +'sentence, and why it matters.'}]],
      ['section',['Chapter 1']],
      ['title-full',[{ph:'Chapter 1\u2019s main result, '
        +'as a sentence'}]],
      ['section',['Chapter 2']],
      ['title-full',[{ph:'Chapter 2\u2019s main result, '
        +'as a sentence'}]],
      ['section',['Chapter 3']],
      ['title-full',[{ph:'Chapter 3\u2019s main result, '
        +'as a sentence'}]],
      ['title-body',['Contributions',{ph:'What the thesis adds, '
        +'one line per chapter.'}]],
      ['title-body',['Future work',{ph:'The questions this opens, and '
        +'what you would do next.'}]],
      ['title-body',['Acknowledgements',{ph:'Supervisors, '
        +'collaborators, funders, family.'}]],
      ['section',['Thank you. Questions?']]]},
    /* the conference poster hall's classic: the A0 three-column
       template from Layouts, on the white page a new poster gets */
    {id:'poster',label:'Poster',stem:'poster',page:'a0p',
     tokens:{c:{page:'#ffffff'}},
     blurb:'A0 poster in three columns',
     slides:[['poster-3col',[]]]}
  ];
  function tplSlide(spec){
    var s=emptySlide();
    applyLayout(s,layoutById(spec[0]));
    var words=spec[1]||[],ti=0;
    (s.annots||[]).forEach(function(a){
      if(!a||a.k!=='text') return;
      var w=words[ti++];
      if(w==null) return;
      if(typeof w==='string'){a.text=w;delete a.ph;}
      else if(w.ph){a.text=w.ph;a.ph=2;}   /* a prompt: drawn faint (phOf) */
    });
    return s;
  }
  /* A colour theme on the deck in hand before it has a slide: the theme's
     palette, and its colours on the styles the boxes are then made in.
     Data alone. (applyColourTheme is for the deck on screen: it redraws,
     and keeps what its boxes said for themselves.) */
  function tplWear(id){
    var t=colourThemeById(id); if(!t) return;
    pres.tokens=deep(t.tokens||{});
    var st=deckStyles();
    Object.keys(t.styles||{}).forEach(function(k){
      var src=t.styles[k],rec=st[k]||(st[k]={});
      if(STYLE_DEFAULTS[k]&&!rec.label) rec.label=STYLE_DEFAULTS[k].label;
      ['color','bg','bdc'].forEach(function(p){if(src[p]) rec[p]=src[p];});
    });
  }
  /* the deck a template makes; built with `pres` pointing at it, since
     applyLayout and the section registry read the deck in hand */
  function tplBuild(t){
    if(t.own) return tplDeck(t);   /* a user's own template */
    var keep=pres,d={name:'',slides:[]};
    if(t.page) d.page=t.page;
    if(t.tokens) d.tokens=deep(t.tokens);
    pres=d;
    try{
      if(t.theme) tplWear(t.theme);
      (t.slides||[]).forEach(function(spec){d.slides.push(tplSlide(spec));});
      var secs=t.secs||[];
      secs.forEach(function(sc,k){
        var id=secId();
        secMap()[id]={name:sc[0]};
        var end=k+1<secs.length?secs[k+1][1]:d.slides.length;
        for(var i=sc[1];i<end&&i<d.slides.length;i++) d.slides[i].sec=id;
      });
    } finally {pres=keep;}
    return d;
  }
  /* a card draws the deck it makes: its first four slides as a contact
     sheet, or the one page of a one-page template at the sheet's height,
     with the deck's own ink and page (renderDeckPreview's swap) */
  var NT_W=80,NT_H=45;
  function ntSheet(d){
    var sh=document.createElement('span');sh.className='nt-sheet';
    var keep={p:pres,paint:paintSlide,h:miniHNow};
    try{
      pres=d;
      var pg=pageOf(d.slides[0]),one=d.slides.length<4;
      var H=one?(NT_H*2+4):NT_H;
      var W=one?Math.round(H*pg.aw/pg.ah):NT_W;
      if(one&&W>NT_W*2+4){W=NT_W*2+4;H=Math.round(W*pg.ah/pg.aw);}
      miniHNow=H;
      /* each page carries the template's tokens and its own lighting
         (miniDiagram -> slideContext) */
      sh.classList.toggle('nt-one',one);
      d.slides.slice(0,one?1:4).forEach(function(s){
        /* A prompt says what its box is for. On the card its words are
           drawn at full strength as the sample of that slide, where a
           thumbnail of the deck draws them faint. */
        var m,show=deep(s);
        (show.annots||[]).forEach(function(a){if(a&&a.ph) delete a.ph;});
        try{m=miniDiagram(show);}
        catch(err){m=document.createElement('span');
          m.className='mini-diagram free';}
        m.style.width=W+'px';m.style.height=H+'px';
        m.setAttribute('aria-hidden','true');
        sh.appendChild(m);
      });
    } finally {pres=keep.p;paintSlide=keep.paint;miniHNow=keep.h;}
    return sh;
  }
  /* New presentation: a blank one, with the one question a new file asks
     over it (57g askNewFileName), where what it starts as is chosen. */
  function newPresentation(){newBlankPresentation();}
  /* ---- Custom view: a third kind of saved thing ----
     A custom view is not slides. It remembers how the notebook looks: the
     styling of its markdown cells and headings, plus the whole filter /
     hidden-cell / figure-size state. It opens in the document, not on the
     slide stage, so the styling bar edits what you are looking at. ---- */
  function isViewPres(p){return !!(p&&p.kind==='view');}
  /* rail row icons come from SemIcons (newdeck/newposter/newview) in
     presItem, so branding.py stays the only place artwork lives */
  function newCustomView(){
    var A=window.SemApp||{};
    var stem=A.active;
    if(!stem||!A.enterStyling||!A.nbOwn(stem)){
      toast('Open a notebook first');
      return;
    }
    var n2=1,first='custom view';
    while(savedByName(first)||loadDraft(first)){
      n2++;first='custom view '+n2;}
    /* its name first, as a collection's is: a view is found again by its
       name, on Home and under All presentations */
    askText({title:'Save as view',label:'Name',value:first,ok:'Save',
      help:'Keeps the notebook with these filters, hidden cells and '
        +'styles. Home lists it.',
      check:function(v){
        var n=String(v||'').trim();
        return (n&&(savedByName(n)||loadDraft(n)))
          ?'There is already a file called \u201c'+n+'\u201d':'';}},
      function(v){
        var name=v==null?'':String(v).trim();
        if(!name) return;
        /* Seeded from what you are looking at, so a new view keeps the
           filters already set up. It is made by normPres, the one place a
           view's shape is written: built by hand it would lack `slides`,
           and its first change would reach the size readout and the
           strip's thumbnail, which read pres.slides[cur] and would
           throw. */
        deckLeaving();
        pres=normPres({name:name,kind:'view',nb:stem,style:{},
          view:(A.layoutSnapshot&&A.layoutSnapshot(stem))||{}});
        source='auto';
        cur=0;activePane=-1;
        openCustomView();
        /* first among the recent files, so Home lists it */
        if(typeof noteRecentPresentation==='function')
          noteRecentPresentation(name);
      });
  }
  /* the view is what is on screen: its bar is up, and neither Home nor a
     group's page is over it */
  function viewShown(){
    var c=document.body.classList;
    return c.contains('styling')&&!c.contains('welcoming')
      &&!c.contains('group-viewing');
  }
  /* A view shows its notebook, so with that one closed there is nothing to
     show: the message says which notebook, and opens it where it is known.
     The view follows once the notebook is open (viewNbOpened). */
  var viewWaits='';
  function viewNbShut(){
    var A=window.SemApp||{},nm=pres.name,nb=pres.nb;
    var go=typeof A.nbAgain==='function'?A.nbAgain(nb):null;
    var msg='\u201c'+nm+'\u201d is a view of the notebook '+nb
      +', which is not open';
    if(!go){toast(msg+': open the notebook first',8000);return;}
    toastActs(msg,[['Open '+nb,function(){viewWaits=nm;go();}]]);
  }
  /* Nothing on screen shows such a view, so this is said after anything a
     file that has just opened has to say of itself. */
  function viewNbSay(){
    if(isViewPres(pres)&&!viewShown()) viewNbShut();
  }
  function viewNbOpened(stem){
    if(!viewWaits||!pres||pres.name!==viewWaits||pres.nb!==stem) return;
    viewWaits='';
    /* after its tab is wired and wearing its own layout */
    setTimeout(function(){
      if(isViewPres(pres)&&pres.nb===stem) openCustomView();},0);
  }
  function openCustomView(){
    var A=window.SemApp||{};
    closeDeck();                     /* the document, not the slide stage */
    if(pres.nb&&!(A.shells&&A.shells[pres.nb])){
      renderPresTabs();status();viewNbShut();return;}
    if(pres.nb&&A.shells&&A.shells[pres.nb]&&A.activate)
      A.activate(pres.nb);
    if(pres.view&&A.applySnapshot)
      A.applySnapshot(pres.nb||A.active,pres.view);
    A.enterStyling(pres,function(){markDirty();});
    renderPresTabs();
    status();
  }
  function closeCustomView(){
    var A=window.SemApp||{};
    if(A.exitStyling) A.exitStyling();
    renderPresTabs();
  }
  window.SemApp.viewClose=closeCustomView;
  /* the bar goes and the tab stays, as any other tab does when it is left */
  window.SemApp.viewAside=function(){
    if(isViewPres(pres)) noteSessionOpen(pres.name);
    closeCustomView();
  };
  function newPoster(){
    tplWas='blank';
    var n2=1,name='poster';
    while(savedByName(name)||loadDraft(name)){
      n2++;name='poster-'+n2;}
    /* like a new presentation, nothing persists until the first edit.
       Posters start white because they exist to be printed. */
    var s=emptySlide();
    /* Blank, not pre-filled. The templates are one click away in Layouts,
       which is where choosing one belongs. Even the blank slide's
       full-page ghost frame goes: on a deck it is the "click to fill"
       idiom, but stretched over an A0 sheet it is one more thing nobody
       put there. */
    s.annots=[];
    deckLeaving();
    pres={name:name,slides:[s],page:'a0p',scale:posterScale(),
      tokens:{c:{page:'#ffffff'}}};
    source='auto';
    cur=0;activePane=-1;
    openDeck('edit');
    askNewFileName();
  }

  function renderPresRow(slideOnly){
    var lbl=$('#pres-current'),nm=pres.name||'(unnamed)';
    if(lbl&&lbl.textContent!==nm) lbl.textContent=nm;
    var inp=$('#pres-name');
    if(document.activeElement!==inp&&inp.value!==pres.name)
      inp.value=pres.name;
    /* a finished project save: its mark in place (presTabsAfterSave) */
    if(slideOnly==='save'){presTabsAfterSave();return;}
    /* renderCreate's call: skipped when no tab would change (above) */
    if(slideOnly&&presTabsSame()){presTabsKeepInView();return;}
    renderPresTabs();
  }
  function renderControls(){
    syncFurnBtns();updateCropLabel();
    var s=pres.slides[cur];
    /* each grid by its id: a selector LIST misses the id fast path and
       walked the whole page, notebook and all, on every slide change */
    var lays=['#layout-row','#layout-menu-grid'].map(function(id){
      var g=$(id);return g?$$('.lay',g):[];});
    lays[0].concat(lays[1])
      .forEach(function(b){
      /* highlight the template last applied to this slide (if any) */
      b.setAttribute('aria-pressed',
        (!!s&&s.lay===b.dataset.lay).toString());
      b.disabled=!s;
    });
    /* The button shows which layout this slide has, beside its word, as
       New slide shows the next one. The pressed tile alone is hidden
       inside a pop-up. */
    doorVal('#lay-btn',(function(){
      var on=$('#layout-menu-grid .lay[aria-pressed="true"] .lay-lb');
      return on?on.textContent.trim():'';
    })(),function(word){
      return 'Change how this slide is laid out'
        +(word?'. It is '+word+' now':'');
    });
    /* Home's strip lights the layout the next slide takes */
    if(typeof syncNewSlideMarks==='function') syncNewSlideMarks();
    var te=$('#title-editor'), eb=$('#dc-edit');
    var isTitle=!!s&&s.layout==='title';
    if(te){
      te.hidden=!isTitle;
      if(isTitle){
        var ti=$('#ts-title'),su=$('#ts-sub');
        if(ti&&document.activeElement!==ti) ti.value=s.title||'';
        if(su&&document.activeElement!==su) su.value=s.sub||'';
      }
    }
    if(eb){
      eb.disabled=!s;
      /* Only "get me into the editor" is kept here. Going the other way is
         already the Notebooks button on the rail. */
      eb.hidden=(mode==='edit');
      eb.innerHTML=bic('pen')+' Open the editor';
    }
  }
  /* the current slide's interactive frame editor — embedded inline as
     the big view in the merged slides list (one view, not two) */
  function buildSlideEditor(s){
    var ed=document.createElement('div');
    ed.className='pane-editor freeform';ed.id='pane-editor';
    if(!s){
      ed.innerHTML='<div class="pane empty">'
        +'<span class="pane-t">no slide</span></div>';
      return ed;
    }
    var cells=slideCells(s);
    if(!cells.length){
      ed.innerHTML='<div class="pane empty"><span class="pane-t">'
        +'Pick a layout or a notebook output'
        +'</span></div>';
      return ed;
    }
    /* The slide is drawn behind its frames by the renderer the strip uses,
       at this view's own height, and the frames are the outlines over it
       that you click to fill. Drawing only the frames would show bare
       cells without the canvas's frame classes. */
    var back=slideBackdrop(s);
    if(back){ed.appendChild(back);ed.classList.add('has-back');}
    cells.forEach(function(pair){
      var a=pair.a, ai=pair.i;
      var it=a.ref?resolveRef(a.ref):null;
      var p=document.createElement('div');
      p.className='pane slot'+(it?' filled':' empty')
        +(ai===activePane?' active':'');
      var ap7=anchorPos(a,a.w,a.h);
      p.style.left=ap7.x+'%';p.style.top=ap7.y+'%';
      p.style.width=(a.w||10)+'%';p.style.height=(a.h||10)+'%';
      if(it){
        /* render the frame exactly as it appears on the slide: the real
           card content for the chosen part (code / figure / output) */
        var frame=document.createElement('div');frame.className='an-cell';
        var ch=document.createElement('div');ch.className='an-cellhead';
        var chT=document.createElement('span');
        chT.className='an-cellhead-t';chT.textContent=it.title;
        ch.appendChild(chT);
        var pt0=partOf(a),facs0=facetList(it.ns);
        if(facs0.length>1||pt0==='code'){
          var pl=document.createElement('span');
          pl.className='an-cellpart';pl.textContent=pt0;
          ch.appendChild(pl);
        }
        if(multiNb()) ch.appendChild(nbChip('spane-nb',it.nb));
        frame.appendChild(ch);
        /* drawn by the backdrop when there is one; the frame keeps its
           head (shown while chosen) and its hit area */
        var b=back?null:framePart(it.ns,a.part);
        if(b){if(a.ts) b.style.zoom=a.ts;applyCrop(b,a);frame.appendChild(b);}
        applyCellColor(frame,a);
        p.title=it.nb+': '+it.title;
        p.appendChild(frame);
        var pc=buildPartChooser(s,ai);
        if(pc) p.appendChild(pc);
      } else {
        var t=document.createElement('span');t.className='pane-t';
        t.textContent=a.ref?('missing: '+a.ref)
          :(ai===activePane?'Now click an output in the notebook'
            :'Empty. Click to select this frame');
        p.appendChild(t);
      }
      if(a.ref){
        var x=document.createElement('button');x.className='pane-x';
        x.innerHTML=bic('exit')||'&#10005;';x.title='Clear this frame';
        x.addEventListener('click',function(e){e.stopPropagation();
          a.ref=null;activePane=ai;markDirty();refresh();});
        p.appendChild(x);
      }
      p.addEventListener('click',function(e){
        e.stopPropagation();activePane=ai;refresh();});
      ed.appendChild(p);
    });
    return ed;
  }
  /* the whole slide as the strip draws it, sized for the big view: the
     view is the list's width less its row gutters (it is built before it
     is attached, so it cannot measure itself) and the page's own shape */
  function slideBackdrop(s){
    var l=$('#film-list'),w=l?l.clientWidth-20:0;
    if(w<=0) return null;
    var pg=pageOf(s),H=Math.round(w*pg.ah/pg.aw);
    var mh=miniHNow,d;miniHNow=H;
    try{d=miniDiagram(s);}finally{miniHNow=mh;}
    d.classList.add('pe-back');
    d.setAttribute('aria-hidden','true');
    return d;
  }
  /* The index has to match the deck, so this prefers the kept copy of a
     figure over the live card. This is miniDiagram's cell branch, so the
     film strip, the slide overview, the outline sheet, the history rows,
     the layout-card previews, the saved-arrangement thumbnails and the
     trace overview all go through it. The flip branch already uses
     framePart (kept). */
  function paneImgSrc(ref){
    var kept=(!ref||refIsLive(ref))?null:embBody(ref);
    var card=ref?(kept||cardEl(ref)||embBody(ref)):null;
    var img=card?$('.figframe img',card):null;
    return img?img.getAttribute('src'):null;
  }
  function paneThumb(ref){
    var w=document.createElement('span');w.className='mini-pane';
    var it=ref?resolveRef(ref):null;
    if(!it){w.className+=' empty';return w;}
    var src=paneImgSrc(ref);
    if(src){
      var m=document.createElement('img');
      m.src=src;m.alt='';m.loading='lazy';
      m.setAttribute('aria-hidden','true');   /* decorative */
      w.appendChild(m);
    } else if(it.kind==='note'){
      w.className+=' is-note';
    } else if(it.kind==='figure'||it.kind==='diagnostic'){
      w.className+=' is-fig';
    } else {
      w.className+=' is-code';
      w.textContent='</>';
    }
    return w;
  }
  /* ---- Slide thumbnails ----
     A thumbnail is a scale model of the slide, not a picture of the
     notebook cells on it, so a slide made of text, arrows, shapes or
     images is drawn too. Everything is placed in the same page
     percentages the canvas uses, so positions are right at any size. Type
     and stroke width cannot scale linearly and get a floor instead,
     because 0.3px of either is nothing. This is the opposite of the rule
     fontPx follows on the real page: the page must stay true to itself,
     but a thumbnail is an index and has to be legible. */
  var MINI_H=66;      /* mirrors --mini-h in deck.css */
  /* MINI_H is the floor, not the height. The column is draggable, so a
     thumbnail grows with the room it is given and its type and strokes
     grow with it. The height is measured off the list rather than a
     thumbnail, because renderFilm sizes type before the node is in the
     document and an unattached node has no height. It is computed once per
     render, not once per item. */
  var MINI_AR=116/66,miniHNow=MINI_H;
  function miniH(){
    var l=$('#film-list');
    var w=l?l.clientWidth:0;
    if(!w) return MINI_H;
    /* in a row along the bottom it is the height that is given: the list's,
       less the current one's ring, the scroll bar and a caption */
    if(filmFlat()){
      w=Math.max(36,l.offsetHeight-16-(filmMode()==='both'?17:0));
      l.style.setProperty('--film-mh',w+'px');
      return w;
    }
    /* the padding and the row's own gutters the CSS spends before the
       thumbnail gets the rest */
    return Math.max(MINI_H,Math.round((w-46)/MINI_AR));
  }
  /* svg ids (gradients) must be unique across every thumbnail in the
     strip, not just within one — a repeated id would silently paint every
     later slide's gradient with the first slide's */
  var miniSeq=0;
  /* a thumbnail's words as the slide reads them: a caption's number, a
     citation, a reference (figSubst), not their tokens */
  function miniTok(a){
    var t=String(a.text||'');
    return ((a.role==='num'||(typeof tokHas==='function'&&tokHas(t)))
      &&typeof figSubst==='function')?figSubst(t,a):t;
  }
  function miniText(d,a,txt,cls,centred,share){
    if(!String(txt||'').trim()) return;
    var t=document.createElement('span');
    /* a title slide's title and subtitle, and a box wearing a heading
       style, take the deck's Heading text as the canvas does (.an-title,
       .an-head) */
    var head=cls==='is-t'||cls==='is-s'
      ||(a.style&&typeof isHeadingStyle==='function'&&isHeadingStyle(a.style));
    t.className='mini-tx'+(cls?' '+cls:'')+(head?' is-head':'');
    t.style.left=(a.x||0)+'%';t.style.top=(a.y||0)+'%';
    if(a.w!=null) t.style.width=a.w+'%';
    t.style.fontSize=Math.max(2,miniHNow*(a.size||2.6)/100).toFixed(2)+'px';
    if(a.color) t.style.color=tokVal(a.color);
    if(a.b) t.style.fontWeight='700';
    if(a.i) t.style.fontStyle='italic';
    if(a.align) t.style.textAlign=a.align;
    if(a.font) t.style.fontFamily=fontCss(a.font);
    /* Words in a shape or a gradient have an element of their own: the
       gradient is cut to what it is on, and the shape is made from them.
       Both are measured where they stand, once the page has a moment. So
       do the words of a panel with soft edges or a reflection (45f). */
    var w=t,shaped=!cls&&twpOn(a),
      box=a.k==='text'&&!cls&&!centred&&!isShapeText(a);
    if(a.tgr||shaped||(box&&(olkSoft(a)||olkRefl(a)))){
      w=document.createElement('span');w.className='mini-wd';t.appendChild(w);}
    if(tfxHas(a)) tfxCss(w,tfxOf(a),miniHNow/SW_REF_H);
    /* A text box as the canvas draws it (.an-text, renderAnnots in 20):
       its panel's fill and edge, its inset, its width limit and its line
       spacing, at the thumbnail's scale, so its words break where the
       slide's do */
    if(box){
      var edge=!!a.bdc&&a.bdc!=='none';
      t.classList.add(a.bg===0?'is-bare':'is-box');
      if(a.bg===0&&edge) t.classList.add('is-edge');
      /* the corners, in the canvas's pixels, at the thumbnail's size */
      t.style.setProperty('--mini-k',(miniHNow/SW_REF_H).toFixed(4));
      if(a.w==null) t.style.maxWidth='60%';
      if(a.bg!==0&&a.bgc){
        t.style.setProperty('--an-box-bg',tokVal(a.bgc));
        if(a.bgop==null) t.style.setProperty('--an-bg-op','100%');
        t.style.setProperty('--mini-edge','transparent');
      }
      if(a.bgop!=null) t.style.setProperty('--an-bg-op',(a.bgop*100)+'%');
      if(fpOf(a)) t.style.setProperty('--mini-edge','transparent');
      if(a.bdc) t.style.setProperty('--mini-edge',
        edge?tokVal(a.bdc):'transparent');
      /* words with nothing round them: the canvas's one inset (.an-inset) */
      if(a.bg===0&&!edge){
        var inK=miniHNow*(pageOf().poster?0.5:1)/100;
        t.style.padding=(inK*0.6).toFixed(2)+'px '+inK.toFixed(2)+'px';
      }
      /* a box's own insets, in percent of the page's height (a.ins) */
      if(Array.isArray(a.ins)&&a.ins.length===4){
        t.style.padding=[a.ins[1],a.ins[2],a.ins[3],a.ins[0]].map(function(v){
          return ((+v||0)*miniHNow/100).toFixed(2)+'px';}).join(' ');
        if(!edge) t.style.setProperty('--mini-edge','transparent');
      }
      /* a box that keeps a height: drawn that tall, its words where the
         canvas puts them in it */
      if(a.fh){
        t.style.minHeight=a.fh+'%';
        if(a.va==='m'||a.va==='b') t.classList.add('is-va-'+a.va);
      }
    } else if(a.bg!==0&&a.bgc) t.style.background=tokVal(a.bgc);
    if(fpOf(a)&&!isShapeText(a)) fpPut(t,fpOf(a),miniHNow/SW_REF_H,a.bgop);
    else if(box&&olkGrad(a)){
      t.style.background=cssFill(a,defaultLine(a,paintSlide));
      if(!a.bdc) t.style.setProperty('--mini-edge','transparent');
    }
    if(blendOf(a)) t.style.mixBlendMode=blendOf(a);
    /* a title is anchored on its centre, the way the canvas anchors it */
    var tr=centred?'translate(-50%,-50%)':'';
    /* A box pinned to an edge is measured from it, as on the canvas
       (anchorPos). Its height is its words', known only once drawn, so
       the far edges are the CSS's own right and bottom. */
    var A=!centred&&a.anch&&ANCHORS[a.anch];
    if(A&&A[1]===100){t.style.left='auto';t.style.right=(a.x||0)+'%';}
    else if(A&&A[1]===50){
      t.style.left='calc(50% + '+(a.x||0)+'%)';tr='translateX(-50%)';}
    if(A&&A[2]===100){t.style.top='auto';t.style.bottom=(a.y||0)+'%';}
    else if(A&&A[2]===50){
      t.style.top='calc(50% + '+(a.y||0)+'%)';
      tr+=(tr?' ':'')+'translateY(-50%)';}
    /* turned about its middle, as the canvas turns a box */
    if(a.rot&&!centred) t.style.transformOrigin='50% 50%';
    if(a.rot) tr+=(tr?' ':'')+'rotate('+a.rot+'deg)';
    if(tr) t.style.transform=tr;
    if(a.op!=null&&a.op<1) t.style.opacity=a.op;
    /* A text box's paragraphs, markers and levels included, drawn as lines
       of words (parasLines). It stays one text node. A box whose
       paragraphs have been read already draws them at once. One not yet
       read draws its lines now and its markers when the page is idle
       (miniLater), so scrolling the strip parses nothing. A box with no
       marker and no level is just its lines. A title, its subtitle and a
       placeholder's hint are their words. */
    var mk=a.k==='text'&&!a.md&&!a.ph&&!a.bib
      &&(listOf(a)||/data-l(?:ist|vl)|<li\b/i.test(a.html||''));
    /* some of its words have effects of their own, or a highlight (a
       logbook's page is handed its share of the paragraphs) */
    var fxed=share?share.some(function(p){
        return /data-(tfx|hl)/.test(p.h||'');})
      :a.k==='text'&&!a.md&&!a.ph&&!a.bib&&/data-(tfx|hl)/.test(a.html||'');
    if(fxed||w!==t){w._tfx=tfxOf(a);w._tfxK=miniHNow/SW_REF_H;}
    if(fxed){
      parasLinesFx(w,share||parasFrom(a,figSubst(a.text,a),
        figSubst(a.html,a,null,true)));
    } else if(mk){
      var tt=figSubst(a.text,a),hh=a.html?figSubst(a.html,a,null,true):'';
      var ps=parasKnown(a,tt,hh)||(w!==t&&parasFrom(a,tt,hh));
      if(ps) w.textContent=parasLines(ps);
      else {w.textContent=String(txt);miniLater(w,a,tt,hh);}
    } else w.textContent=String(txt);
    d.appendChild(t);
    if(box) olkMini(t,a,paintSlide);
    if(a.tgr||shaped) miniLater(w,a,null,null,function(){
      if(!shaped){tfxFit(w);return;}
      twpDraw(t,w,a,w._tfxK);
      if(box&&olkRefl(a)) olkMirror(t,a,olkRefl(a),w._tfxK);
    });
  }
  /* the thumbnails' markers, drawn when the page has a moment: a few
     boxes an idle slice (a thumbnail may be waiting off the page, in the
     strip's kept rows, and is drawn all the same) */
  var miniQ=[],miniQOn=false;
  /* (`draw`: what to do with them in place of that, if they are on the
     page) */
  function miniLater(t,a,tt,hh,draw){
    miniQ.push([t,a,tt,hh,draw]);
    if(miniQOn) return;
    miniQOn=true;
    var ric=window.requestIdleCallback||function(f){
      return setTimeout(function(){f({timeRemaining:function(){return 8;}});},60);};
    ric(function run(dl){
      while(miniQ.length&&dl.timeRemaining()>2){
        var q=miniQ.shift();
        if(!q[4]) q[0].textContent=parasLines(parasFrom(q[1],q[2],q[3]));
        else if(q[0].isConnected) q[4]();
      }
      if(miniQ.length) ric(run); else miniQOn=false;
    });
  }
  /* ---- A logbook page's words ----
     The open logbook's words are drawn as its page draws them: the live
     column, laid out at the paper's size round the page's pictures and
     lines held for pictures (57h), copied for the lines this page holds
     and scaled to the thumbnail. A page first draws its share of the
     words, as words, and takes the copy once it is on the page and the
     column has settled (miniLbSoon, called again after every settle).
     Another section, or a logbook that is not open, keeps its words. */
  function miniLbPage(d,a,s){
    var b=document.createElement('span');
    b.className='mini-it mini-lb';
    b.style.left=(a.x||0)+'%';b.style.top=(a.y||0)+'%';
    b.style.width=(a.w||76)+'%';b.style.height=(a.fh||80)+'%';
    d.appendChild(b);
    d._lbFlow=b;   /* what Behind text goes under (miniBox) */
    miniText(b,Object.assign({},a,{x:0,y:0,w:100}),lbShareText(s),
      'is-flow',false,lbShareParas(s));
    b._lbS=s;b._lbP=pres;b._lbH=miniHNow;b._lbPic=miniLbPics(s);
    miniLbSoon();
  }
  /* Where a page's objects are. The layout moves a picture in line with
     its line, onto another page too (lbObjPlace), and that is no edit of
     the page on screen, so no thumbnail is drawn again for it. */
  function miniLbPics(s){
    return (s.annots||[]).map(function(a){
      return a&&!a.flow?[a.k,a.oid,a.x,a.y,a.w,a.h].join():'';}).join('|');
  }
  /* a page's thumbnail drawn again where it stands, at the size it was
     drawn at; its words follow in the next frame */
  function miniLbRedraw(b){
    var old=b.parentNode,s=b._lbS;
    if(!old||!old.parentNode||!old.classList.contains('mini-diagram')) return;
    var keep={paint:paintSlide,h:miniHNow},nd=null;
    miniHNow=b._lbH||miniHNow;
    try{nd=miniDiagram(s);}
    catch(err){b._lbPic=miniLbPics(s);return;}
    finally{paintSlide=keep.paint;miniHNow=keep.h;}
    nd.className=old.className;
    if(old.style.aspectRatio) nd.style.aspectRatio=old.style.aspectRatio;
    old.parentNode.replaceChild(nd,old);
    /* the strip files a row under what it drew, which this no longer is */
    var row=nd.closest('.film-row');
    if(row){row._key=null;row._fk=null;row._pj=null;}
  }
  var miniLbF=0;
  function miniLbSoon(){
    if(miniLbF) return;
    miniLbF=requestAnimationFrame(function(){miniLbF=0;miniLbFill();});
  }
  /* the look the column's box inherits on its page, which a thumbnail in
     the strip would otherwise take from the strip */
  var MINI_LB_INHERIT=['color','fontFamily','fontWeight','fontStyle',
    'letterSpacing','wordSpacing','textTransform'];
  function miniLbFill(){
    var d2=(typeof lbLive==='function')?lbLive():null,c=d2&&d2._lb;
    if(!c||d2._lbPres!==pres) return;
    var wrap=d2.firstElementChild,tx=wrap&&wrap.querySelector('.lb-tx');
    if(!tx||tx.__lbDead) return;
    var boxes=$$('.mini-lb').filter(function(b){
      return b._lbP===pres&&b._lbS&&lbKey(b._lbS)===c.key
        &&pres.slides.indexOf(b._lbS)>=0;});
    if(!boxes.length) return;
    var wr=wrap.getBoundingClientRect(),k=c.k;
    if(!wr.width||!k) return;
    /* each block of the column, its top and foot in the paper's px */
    var kids=[];
    for(var e=tx.firstElementChild;e;e=e.nextElementSibling){
      var r=e.getBoundingClientRect();
      kids.push({e:e,t:(r.top-wr.top)/k,b:(r.bottom-wr.top)/k,h:null});
    }
    var cs=getComputedStyle(d2),look={};
    MINI_LB_INHERIT.forEach(function(p){if(!d2.style[p]) look[p]=cs[p];});
    /* everything measured first, then everything drawn, so the page is
       laid out once */
    var jobs=boxes.map(function(b){
      /* the strip's own rows; the rail and the File control draw again
         from their own signatures */
      if(b._lbPic!==miniLbPics(b._lbS)&&b.closest('.film-row'))
        return {b:b,redo:true};
      var bw=b.clientWidth;
      if(!bw) return null;     /* not laid out: its words stay */
      /* (a section in columns, 57h7: the margins' width is bwAll, and the
         whole column is copied, its columns laid out as the page's are) */
      var multi=c.cols>1&&!c.flat;
      var kt=bw/(c.bwAll||c.bw),kk=pres.slides.indexOf(b._lbS)-c.at0;
      var lo=kk*c.pitch,hi=lo+c.bh;
      var keep=multi?kids:kids.filter(function(q){
        return q.t<hi-0.5&&(q.b>lo+0.5||(q.b<=q.t&&q.t>=lo));});
      var sig=[kt.toFixed(4),lo.toFixed(1),wrap._fl||'',
        keep.length?keep[0].t.toFixed(1):''].concat(keep.map(function(q){
          return q.h||(q.h=q.e.outerHTML);})).join('\u0001');
      if(b._lbSig===sig) return null;
      /* the lines above this page are one block as tall as they were,
         so the page's own lines lie where they lay */
      var gap=(!multi&&keep.length&&keep[0].e!==tx.firstElementChild)
        ?Math.max(0,keep[0].t-(parseFloat(
          getComputedStyle(keep[0].e).marginTop)||0)):-1;
      return {b:b,kt:kt,lo:lo,keep:keep,sig:sig,gap:gap};
    });
    jobs.forEach(function(j){
      if(!j) return;
      var b=j.b;
      if(j.redo){miniLbRedraw(b);return;}
      var kt=j.kt,lo=j.lo,keep=j.keep;
      b._lbSig=j.sig;
      var box=d2.cloneNode(false);
      box.classList.remove('lb-live','sel');
      box.removeAttribute('data-idx');
      /* the page's own box, at the margins (b), with the canvas layer's
         reset of a text box (.annot-layer>.lb-body) */
      box.style.cssText+=';left:0;top:0;width:100%;height:100%;display:block;'
        +'padding:0;border:0;border-radius:0;background:none;max-width:none;'
        +'min-height:0;box-shadow:none;overflow:visible;z-index:auto;';
      Object.keys(look).forEach(function(p){box.style[p]=look[p];});
      var wc=wrap.cloneNode(false);
      /* the column moved up to this page's lines, at the thumbnail's
         scale (lbFloat moves the live one the same way) */
      wc.style.transform='scale('+kt.toFixed(5)+') translateY('
        +(-lo).toFixed(2)+'px)';
      for(var ch=wrap.firstElementChild;ch;ch=ch.nextElementSibling){
        /* a table's line being dragged is not on the page */
        if(/^lb-(col|row)line$/.test(ch.className)) continue;
        if(ch!==tx){wc.appendChild(ch.cloneNode(true));continue;}
        var tc=tx.cloneNode(false);
        if(j.gap>=0){
          var gap=document.createElement('div');
          gap.style.height=j.gap.toFixed(2)+'px';
          tc.appendChild(gap);
        }
        keep.forEach(function(q){tc.appendChild(q.e.cloneNode(true));});
        wc.appendChild(tc);
      }
      box.appendChild(wc);
      [box].concat($$('[contenteditable],[id],[tabindex]',box))
        .forEach(function(n){
          n.removeAttribute('contenteditable');n.removeAttribute('id');
          n.removeAttribute('tabindex');});
      b.textContent='';
      b.setAttribute('inert','');
      b.appendChild(box);
    });
  }
  /* A placed note or code cell is drawn as itself. The canvas already has
     the rendered body (framePart, cached, a clone per call), and the
     thumbnail takes the same clone at the canvas's zoom rule (a.ts x page
     height / SW_REF_H) inside a box wearing the canvas's own frame
     classes, so the page's ink, a recoloured note and a light deck all come
     through the same rules. A figure keeps its picture (paneThumb), since
     its body is megabytes and an <img> of it is equivalent. Returns false
     when there is nothing to draw, and the caller falls back. */
  function miniCell(d,a){
    if(!a.ref||(a.lockver&&a.lockver.commit)) return false;
    if(paneImgSrc(a.ref)) return false;
    var it=resolveRef(a.ref); if(!it) return false;
    var b=framePart(it.ns,a.part); if(!b) return false;
    var box=miniBox(d,a,'is-cell an-cell'+(a.autoNote?' an-auto-note':''));
    applyCellColor(box,a);
    b.style.zoom=((a.ts||1)*miniHNow/SW_REF_H).toFixed(4);
    b.setAttribute('aria-hidden','true');   /* decorative */
    b.removeAttribute('id');
    $$('[id]',b).forEach(function(n){n.removeAttribute('id');});
    /* cut as the canvas cuts it */
    applyCrop(b,a);
    if(a.crop) box.classList.add('an-cropped');
    box.appendChild(b);
    /* a Plotly figure nobody has drawn yet, as a picture */
    $$('.plotly-embed[data-plotly]',b).forEach(function(d){
      if(!d.firstElementChild&&!d.closest('.figpage:not(.current)'))
        plotStill(d).then(function(u){if(u) plotStillPut(d,u);});});
    /* a cell's corrections on its pictures alone */
    var pfc=pfxCss(a);
    if(pfc) $$('img',box).forEach(function(m){m.style.filter=pfc;});
    if(pfxHeavy(a.pfx)) $$('img',box).forEach(function(m){pfxMini(m,a);});
    olkMini(box,a,paintSlide);
    return true;
  }
  /* a box-shaped item (shape, image, cell frame) at its page rect */
  function miniBox(d,a,cls){
    var b=document.createElement('span');
    b.className='mini-it'+(cls?' '+cls:'');
    /* measured from the corner it is pinned to, as on the canvas */
    var ap=anchorPos(a,a.w,a.h);
    b.style.left=ap.x+'%';b.style.top=ap.y+'%';
    b.style.width=(a.w||10)+'%';b.style.height=(a.h||10)+'%';
    /* a thumbnail has no handles, so the whole box mirrors */
    var mtr=(a.rot?'rotate('+a.rot+'deg)':'')
      +((a.flipH||a.flipV)?' scale('+(a.flipH?-1:1)+','+(a.flipV?-1:1)+')':'');
    if(mtr) b.style.transform=mtr.trim();
    if(a.op!=null&&a.op<1) b.style.opacity=a.op;
    /* a picture's corrections, as the canvas draws them (on the box, so the
       picture inside wears them). A cell's are on its pictures alone, as
       picPaint draws them (miniCell and the figure's paneThumb below), so
       a note's words do not go grey. */
    if(a.k==='image'||a.k==='flip'){var pfm=pfxCss(a);if(pfm) b.style.filter=pfm;}
    if(blendOf(a)) b.style.mixBlendMode=blendOf(a);
    /* Behind text goes under a logbook page's words, as on the page */
    var under=a.wrap==='behind'&&d._lbFlow&&d._lbFlow.parentNode===d;
    if(under) d.insertBefore(b,d._lbFlow); else d.appendChild(b);
    return b;
  }
  /* the stroke a thumbnail draws: the page weight scaled down, floored so
     a hairline is still a line */
  /* a shape, drawn for its box on its own slide's page, and its words in
     their rectangle */
  function miniShape(d,a,s){
    var was=paintSlide,tall=isShapeText(a);
    paintSlide=s;
    try{
      var bs=miniBox(d,tall?Object.assign({},a,{h:a.fh}):a,'is-shape');
      bs.appendChild(drawShapeSvg(a.shape||'rect',strokeCol(a,s),
        miniSw(a),a,'m'+(miniSeq++),null));
      miniStroke(bs,a);
      olkMini(bs,a,s);
      if(!tall||a.ph||!String(a.text||'').trim()) return;
      var r=shpRect(a),w=document.createElement('span');
      w.className='mini-it mini-shw'+(a.va==='m'?' is-mid':a.va==='b'?' is-end':'');
      var rw=Math.max(0.02,r[2]-r[0]),rh=Math.max(0.02,r[3]-r[1]);
      var sp=anchorPos(a,a.w,a.fh);   /* where miniBox put the shape */
      w.style.left=(sp.x+r[0]*(a.w||10))+'%';
      w.style.top=(sp.y+r[1]*(a.fh||10))+'%';
      w.style.width=rw*(a.w||10)+'%';w.style.height=rh*(a.fh||10)+'%';
      if(a.rot){
        /* turned about the shape's middle, not the rectangle's */
        w.style.transformOrigin=((0.5-r[0])/rw*100)+'% '+((0.5-r[1])/rh*100)+'%';
        w.style.transform='rotate('+a.rot+'deg)';
      }
      d.appendChild(w);
      var ink=a.color||shpInk(a,s);
      miniText(w,Object.assign({},a,{x:0,y:0,w:100,rot:0,anch:null,
        color:ink||undefined}),
        a.text||'','');
      if(a.fit==='shrink') miniShrink(w);
    } finally {paintSlide=was;}
  }
  /* Words that shrink to fit their shape do so in its thumbnail too, as
     far as the slide lets them (FIT_MIN, shpFit). Measured once the
     thumbnail is on the page. */
  function miniShrink(w){
    function go(){
      var t=w.lastElementChild,room=w.clientHeight;
      if(!t||!w.isConnected||!room) return false;
      var f0=parseFloat(t.style.fontSize)||0;
      if(!f0||t.offsetHeight<=room+0.5) return true;
      var lo=FIT_MIN,hi=1,k;
      for(var j=0;j<7;j++){
        k=(lo+hi)/2;
        t.style.fontSize=(f0*k).toFixed(2)+'px';
        if(t.offsetHeight>room+0.5) hi=k; else lo=k;
      }
      t.style.fontSize=(f0*lo).toFixed(2)+'px';
      return true;
    }
    if(!go()) requestAnimationFrame(function(){go();});
  }
  function miniSw(a){
    return Math.max(0.6,swOf(a)*miniHNow/SW_REF_H).toFixed(2);
  }
  /* re-weight a borrowed shape/freehand svg for thumbnail scale, and drop
     its dash: dashes are measured in the stroke's own units, so a pattern
     sized for an A0 poster is one long dash across a 116px thumbnail */
  function miniStroke(host,a){
    /* a drawing is drawn in pieces (pressure) at its brush's width. Every
       piece scales by the same factor, so they keep their proportions at
       thumbnail size. */
    if(a&&a.k==='draw'){
      var f=miniSw(a)/Math.max(0.5,swOf(a)*pageScale(null));
      $$('path',host).forEach(function(q){
        q.setAttribute('stroke-width',Math.max(0.4,
          (+q.getAttribute('stroke-width')||1)*f).toFixed(2));
        q.removeAttribute('stroke-dasharray');});
      return;
    }
    var p=host.querySelector('path'); if(!p) return;
    $$('path',host).forEach(function(q){   /* a shape may be several */
      q.setAttribute('stroke-width',miniSw(a));
      q.removeAttribute('stroke-dasharray');});
    p.removeAttribute('stroke-dasharray');
  }
  /* ---- The design surface ----
     The Style system screen puts a deck's type in one place and lets you
     change it, and shows every object on every slide as an outline. It
     builds on what already exists: the style registry (pres.styles)
     decides what a Heading looks like, the Standardise pane finds type that
     has drifted from it, the Apply dialog pushes a look across a deck, and
     the selection criteria find every box of a kind.

       * It writes pres.styles, the same registry styleDef reads, so a
         change here is the same change the Styles menu makes.
       * It re-stamps through applyStyleTo, the one function that puts a
         style onto a box, rather than writing size, weight or colour
         itself.
       * The outline sheet is miniDiagram, the renderer the film strip and
         the overview map already use.

     It is not a second Apply dialog. Apply answers "which slides, which
     properties, which type"; this answers "what does a Heading look like
     in this deck". A default position for a named type is the one thing
     Apply cannot express. It is a button you press, never something
     applyStyleTo does on its own, because a style stamp that moved boxes
     across the page would be unusable. */
  var dgSel='title', dgView='look', dgSheetOpen=false,
    dgOutline=false;
  /* the smallest a drag proxy in the outline sheet may be, in page
     percent. A horizontal or vertical line's bounding box is
     zero-thickness and there is nothing to grab; the canvas answers the
     same question with a 12px tolerance round the segment (arrowAt).
     6% of a 116x66px miniature is ~7x4px, and the fallback box proxy
     below is already only 8% tall, so this is no outlier. */
  var DG_HIT=6;
  /* Which slides. One selector builder with two independent scopes (the
     outline sheet's and the put's), because "move the headings in section
     2" and "show me outlines of slides 4-9" are different questions asked
     at different moments. */
  /* The put button's own scope is gone: it reads the selection, so a
     second answer to "which slides" would only be a way to disagree with
     itself. The sheet keeps one, because it says which slides the column
     shows. */
  var dgSheetScope={kind:'all'};
  function dgInScope(sc,si){
    if(!sc||sc.kind==='all') return true;
    if(sc.kind==='sec')
      return ((pres.slides||[])[si]||{}).sec===sc.sec;
    var no=slideNo(si);
    return no>=sc.from&&no<=sc.to;
  }
  function dgScopeLabel(sc){
    if(!sc||sc.kind==='all') return 'on every slide';
    if(sc.kind==='sec'){
      var meta=(pres.sections||{})[sc.sec];
      return 'in \u00a7'+((meta&&meta.name)||'section');
    }
    return 'slides '+sc.from+'\u2013'+sc.to;
  }
  /* a typed range, made safe (JVR-05). Sort first, then clamp both
     ends: clamping the first endpoint only upward and the second only
     downward and swapping afterwards let a reversed out-of-range input
     like 999-1 store from=1,to=999 on a twelve-slide deck. dgInScope
     compares against real slide numbers, so the selection was never
     wrong -- but dgScopeLabel is the only place a user can read back
     which slides are in scope, and it read those numbers out. An empty
     deck yields 1..1 rather than the degenerate 1..0. */
  function dgRange(a,b,total){
    var last=Math.max(1,total);
    function fit(n){return Math.min(last,Math.max(1,n));}
    return {from:fit(Math.min(a,b)),to:fit(Math.max(a,b))};
  }
  function dgScopeSelect(sc,onchange){
    var sel=document.createElement('select');
    sel.className='dg-scope';
    sel.title='Which slides this applies to';
    function opt(v,label){
      var o=document.createElement('option');
      o.value=v;o.textContent=label;sel.appendChild(o);return o;
    }
    opt('all','on every slide');
    /* only sections actually in use: an empty registry entry is not a
       place a slide can be */
    var used={};
    (pres.slides||[]).forEach(function(sl){
      if(sl&&sl.sec) used[sl.sec]=1;});
    Object.keys(used).forEach(function(id){
      var meta=(pres.sections||{})[id];
      opt('sec:'+id,'in \u00a7'+((meta&&meta.name)||'section'));
    });
    opt('range','slides');
    sel.value=sc.kind==='all'?'all'
      :sc.kind==='sec'?('sec:'+sc.sec):'range';
    sel.addEventListener('change',function(){
      var v=sel.value;
      if(v==='all'){sc.kind='all';}
      else if(v.indexOf('sec:')===0){sc.kind='sec';sc.sec=v.slice(4);}
      else {
        var total=(pres.slides||[]).length;
        /* the editor asks the question itself; the change lands in its
           answer */
        askText({title:'Which slides?',label:'Slide numbers, such as 4-9',
          value:'1-'+total,ok:'Use these slides'},function(got){
          var mm=got&&got.match(/^\s*(\d+)\s*(?:[-\u2013]\s*(\d+))?\s*$/);
          if(!mm){sel.value=sc.kind==='all'?'all'
            :sc.kind==='sec'?('sec:'+sc.sec):'range';return;}
          sc.kind='range';
          var r=dgRange(parseInt(mm[1],10),
            parseInt(mm[2]||mm[1],10),total);
          sc.from=r.from;sc.to=r.to;
          onchange();
        });
        return;
      }
      onchange();
    });
    return sel;
  }
  /* re-render the body without losing where you were in it: a drop in the
     sheet redraws everything, and snapping back to the top of a long panel
     would make a second drag a scroll hunt */
  /* ...and the table's own scroll too, so ticking a box forty rows down
     does not jump the table back to its first row. Both are put back in
     the frame that draws the new body, before it is painted, rather than
     by a write that lays the new body out inside the click. A second
     redraw before that frame keeps the place the first one was keeping. */
  var dgKeepOwed=null;
  function dgBodyKeep(ov){
    var b=ov&&ov.querySelector('#dg-body');
    var g=ov&&ov.querySelector('.dgt-grid');
    /* the table's place is kept for the same table only: another kind
       or view opens at its top, as it always has */
    var keep=dgKeepOwed||{at:b?b.scrollTop:0,
      gat:(g&&g._dgWhat===dgTableWhat())?g.scrollTop:0};
    dgKeepOwed=keep;
    dgtKeepTop=keep.gat;
    try{dgBody(ov);}finally{dgtKeepTop=0;}
    requestAnimationFrame(function(){
      if(dgKeepOwed!==keep) return;
      dgKeepOwed=null;
      var b2=ov&&ov.querySelector('#dg-body');
      if(b2) b2.scrollTop=keep.at;
      var g2=ov&&ov.querySelector('.dgt-grid');
      if(g2&&keep.gat) g2.scrollTop=keep.gat;
    });
  }

  /* `rec` as what this deck changes of style `id`. With nothing in it there
     is no record: looking at a style leaves the deck as it was */
  function dgStylePut(id,rec){
    var st=deckStyles();
    if(Object.keys(rec).length) st[id]=rec; else delete st[id];
  }
  /* every box wearing a named type, as {s, i, a} across the whole deck */
  function dgWearers(id){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,ai){
        if(a&&a.k==='text'&&a.style===id) out.push({s:si,i:ai,a:a});});
    });
    return out;
  }
  /* A change to `id`'s definition, made by `edit`, reaching everything
     wearing it. That is the point of a standardise surface: a definition
     nobody is wearing is a preference, not a standard. What a box was given
     by hand stays (styleHold). */
  /* a look of a type is still that type */
  function dgInFamily(style,id){
    return !!style&&(style===id
      ||(typeof isVariantOf==='function'&&isVariantOf(style,id)));
  }
  function dgFamilyWearers(id){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      (sl.annots||[]).forEach(function(a,ai){
        if(a&&a.k==='text'&&dgInFamily(a.style,id))
          out.push({s:si,i:ai,a:a});});
    });
    return out;
  }
  function dgRestamp(id,edit){
    var held=styleHold([id]);
    if(edit) edit();
    return held.apply().n;
  }
  function dgClose(){
    var ov=$('#deck-design');
    if(ov) ov.remove();
    document.removeEventListener('keydown',dgKey,true);
  }
  function dgKey(e){
    if(!$('#deck-design')) return;
    if(e.key==='Escape'){
      /* the Style sets picker may be open over this screen; its Escape is
         its own */
      var sd=$('#ss-dlg'); if(sd&&!sd.hidden) return;
      e.preventDefault();e.stopPropagation();
      /* an armed match is let go of first */
      if(dgMatchArm){dgMatchArm=false;dgBodyKeep($('#deck-design'));return;}
      dgClose();}
  }
  /* whether a row of the side list still has anything to show */
  function dgListed(key){
    if(/^obj:/.test(key)){
      var was=dgSel;dgSel=key;
      var n=dgRows().length;dgSel=was;
      return n>0;
    }
    if(/^(ws|ps):/.test(key)) return tstyleWearers(key.slice(3))>0;
    return !!styleDef(key)&&dgFamilyWearers(key).length>0;
  }
  function dgFirst(){
    var usedStyles=styleOrder().filter(function(id){
      return !parentOf(id)&&dgFamilyWearers(id).length>0;});
    if(usedStyles.length) return usedStyles[0];
    var kind=DG_OBJ_KINDS.filter(function(pr){
      return dgListed('obj:'+pr[0]);})[0];
    return kind?('obj:'+kind[0]):'obj:image';
  }
  /* undo and redo with the screen open: the boxes it shows were replaced,
     so a change typed into the old ones would go nowhere */
  function dgHistSync(){
    var ov=$('#deck-design'); if(!ov) return;
    dgMarked={};dgSheetPick={};dgMatchArm=false;
    if(!dgDoor&&!dgListed(dgSel)) dgSel=dgFirst();
    dgRail(ov);dgBodyKeep(ov);
  }
  function dgSpecimen(el,id){
    var d=styleDef(id); if(!d) return;
    el.style.fontWeight=d.b?'700':'400';
    el.style.fontStyle=d.i?'italic':'normal';
    el.style.fontFamily=d.font?fontCss(d.font):'';
    el.style.color=d.color?tokVal(d.color):'';
    /* the LADDER has to read as a ladder, so sizes are shown in
       proportion to each other rather than at their page size -- 7.2% of
       an A0 sheet does not fit in a rail */
    el.style.fontSize=(11+(d.size||2.6)*1.9)+'px';
  }
  /* ---- Every box of a kind, in a table ----
     The screen can change what a kind looks like. The table adds the boxes
     themselves, side by side, so the odd one can be pulled into line. It
     is the same annots the canvas renders, with no copy and no import
     step, so an edit here is an edit there. */
  var dgMarked={},dgMatchArm=false,dgMatchWhat='all';
  /* the table showing only what differs; the screen opened by Change
     styles (and the row it asked for) */
  var dgOnlyOdd=false,dgDoor=false,dgWant='';
  /* The slides picked in the strip are a set, and the table is what they
     narrow. Empty means every slide. */
  var dgSheetPick={};
  function dgPickedAny(){
    for(var k in dgSheetPick) if(dgSheetPick[k]) return true;
    return false;
  }
  function dgPickedCount(){
    var n=0;
    for(var k in dgSheetPick) if(dgSheetPick[k]) n++;
    return n;
  }
  /* `text` is every text box whatever style it wears, or none: a box
     that has never been given a named style appeared in no table at
     all, and an unstyled box is exactly the thing you go looking for */
  var DG_OBJ_KINDS=[['text','All text boxes','text'],
    ['cell','Figures','cellcard'],
    ['image','Pictures','image'],['rect','Shapes','shapes'],
    ['table','Tables','table'],['flip','Flip books','flipbook'],
    ['arrow','Arrows and lines','arrow']];
  function dgIsObj(){return /^obj:/.test(dgSel);}
  /* ---- A word or paragraph style, on the Style system ----
     ('ws:term', 'ps:h1') what it looks like, every field one control,
     each change drawn at once on every word or paragraph wearing it */
  function dgIsTs(){
    return /^(ws|ps):/.test(dgSel)&&!!tstyleBase(dgSel.slice(3));}
  var DG_TS_COLS=[['','The text’s'],['@accent','Accent'],
    ['@warm','Warm'],['@lift','Lift'],['@calm','Calm'],['@quiet','Muted'],
    ['@ink','Ink'],['@heading','Heading'],['@surface','Surface']];
  function dgTsBody(body,ov){
    var id=dgSel.slice(3),word=dgSel.charAt(0)==='w';
    var base=tstyleBase(id),d=tstyleDef(id);
    var own=(pres.tstyles&&pres.tstyles[id])||{};
    function put(k,v){
      tstyleSet(id,k,v);
      tstylesApply();markDirty();
      dgRail(ov);dgBody(ov);
    }
    var head=document.createElement('div');head.className='dg-viewhead';
    var n=tstyleWearers(id);
    dgSectionHead(head,base.label+': '+(word?'a word style':
      'a paragraph style')+', '+(n?(n+' '+(word?'run':'paragraph')
      +(n===1?'':'s')+' in this file'):'not used yet'));
    body.appendChild(head);
    /* Opened by Change styles, the word styles are all here to choose
       from, used or not. The side list holds only what is used. */
    if(dgDoor){
      var pick=document.createElement('div');pick.className='dg-tabs dg-wspick';
      Object.keys(TSTYLE_WORD).concat(Object.keys(TSTYLE_PARA).filter(
        function(p){return pres.tstyles&&pres.tstyles[p]&&!tstyleWearers(p);}))
      .forEach(function(w){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn dg-tab';
        b.textContent=tstyleBase(w).label;
        b.setAttribute('aria-selected',String(w===id));
        b.addEventListener('click',function(){
          dgSel=(TSTYLE_WORD[w]?'ws:':'ps:')+w;dgRail(ov);dgBody(ov);});
        pick.appendChild(b);
      });
      body.appendChild(pick);
    }
    /* the specimen, on the page's colour */
    var sp=document.createElement('div');sp.className='dg-tsspec';
    sp.style.background='var(--page-bg)';
    sp.style.color=tokVal('@ink');
    if(word){
      sp.innerHTML='<p>Plain words, then <span data-cs="'+id+'">'
        +esc(base.label.toLowerCase())+' words</span>, then plain again.</p>';
    } else {
      sp.innerHTML='<div class="an-p" data-st="'+id+'">'+esc(base.label)
        +'</div><div class="an-p">The paragraph after it.</div>';
    }
    body.appendChild(sp);
    var grid=document.createElement('div');grid.className='dg-tsgrid';
    body.appendChild(grid);
    function row(lab){
      var l=document.createElement('span');l.className='dg-tslab';
      l.textContent=lab;grid.appendChild(l);
      var c=document.createElement('span');c.className='dg-tsctl';
      grid.appendChild(c);
      return c;
    }
    /* bold, italic, underline: each on, off, or the text's own */
    var em=row('Emphasis');
    [['b','Bold'],['i','Italic'],['u','Underline']].forEach(function(p){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn';b.textContent=p[1];
      b.setAttribute('aria-pressed',String(!!d[p[0]]));
      b.title=p[1];
      b.addEventListener('click',function(){put(p[0],d[p[0]]?0:1);});
      em.appendChild(b);
    });
    function colours(lab,k){
      var c=row(lab);
      DG_TS_COLS.forEach(function(p){
        var b=document.createElement('button');
        b.type='button';b.className='dbtn dg-tscol';
        var on=(d[k]||'')===p[0];
        b.setAttribute('aria-pressed',String(on));
        if(p[0]){
          var sw=document.createElement('span');sw.className='dg-swatch';
          sw.style.background=tokVal(p[0]);b.appendChild(sw);
        }
        b.appendChild(document.createTextNode(k==='bg'&&!p[0]?'None':p[1]));
        b.title=p[0]?p[1]
          :k==='bg'?'No background':'The colour of the text around';
        b.addEventListener('click',function(){put(k,p[0]);});
        c.appendChild(b);
      });
      var w=document.createElement('input');w.type='color';
      w.className='dg-tswell';
      var v=d[k]&&d[k].charAt(0)!=='@'?d[k]:'';
      w.value=/^#[0-9a-f]{6}$/i.test(v)?v:'#39a9c0';
      w.title='Another colour';w.setAttribute('aria-label',lab+': another colour');
      w.addEventListener('change',function(){put(k,w.value);});
      c.appendChild(w);
    }
    colours('Colour','color');
    colours('Background','bg');
    var fr=row('Typeface');
    var fs=document.createElement('select');
    fs.setAttribute('aria-label','Typeface');
    var o0=document.createElement('option');o0.value='';
    o0.textContent='The text’s own';fs.appendChild(o0);
    FONTS.forEach(function(f){
      var o=document.createElement('option');o.value=f.id;o.textContent=f.label;
      fs.appendChild(o);});
    fs.value=d.font||'';
    fs.addEventListener('change',function(){put('font',fs.value);});
    fr.appendChild(fs);
    var sr=row('Size');
    var si=document.createElement('input');si.type='number';
    si.min='50';si.max='400';si.step='5';si.className='dg-tssize';
    si.value=String(Math.round((d.size||1)*100));
    si.setAttribute('aria-label','Size, as a percentage of the text around it');
    si.addEventListener('change',function(){
      var v=parseFloat(si.value);
      if(!(v>=50&&v<=400)) return;
      put('size',v===100?(word?undefined:1):Math.round(v)/100);
    });
    sr.appendChild(si);
    var su=document.createElement('span');su.textContent=' % of the text around it';
    sr.appendChild(su);
    var foot=document.createElement('div');foot.className='dg-tsfoot';
    var rs=document.createElement('button');rs.type='button';rs.className='dbtn';
    rs.innerHTML=bic('undo')+' Back to the default';
    rs.disabled=!Object.keys(own).length;
    rs.title='Back to how '+base.label+' looks in a new presentation';
    rs.addEventListener('click',function(){
      tstyleReset(id);tstylesApply();markDirty();dgRail(ov);dgBody(ov);});
    foot.appendChild(rs);
    if(word){
      var how=document.createElement('span');how.className='dg-tshow';
      how.textContent='Highlight words in a text box, then press '
        +base.label+' on the bar beside them.';
      foot.appendChild(how);
    }
    body.appendChild(foot);
  }
  function dgAnyStyleWorn(){
    return styleOrder().some(function(id){return dgWearers(id).length>0;});
  }
  function dgObjKind(){return dgSel.slice(4);}
  function dgKindLabel(){
    if(!dgIsObj()){
      var d=styleDef(dgSel);
      return (d&&d.label)||dgSel;
    }
    var k=dgObjKind(),out=k;
    DG_OBJ_KINDS.forEach(function(p){if(p[0]===k) out=p[1];});
    return out;
  }
  function dgAnnotMatches(a){
    if(!a) return false;
    if(dgIsObj()){
      var k=dgObjKind();
      if(k==='arrow') return a.k==='arrow'||a.k==='line'||a.k==='draw';
      return a.k===k;
    }
    return a.k==='text'&&dgInFamily(a.style,dgSel);
  }
  /* every box of the chosen kind, everywhere, in slide order */
  function dgRows(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      /* the slides picked in the strip narrow the table to them */
      if(dgPickedAny()&&!dgSheetPick[si]) return;
      (sl.annots||[]).forEach(function(a,ai){
        if(dgAnnotMatches(a)) out.push({si:si,ai:ai,a:a});
      });
    });
    return out;
  }
  function dgRowKey(r){return r.si+':'+r.ai;}
  function dgMarkedRows(rows){
    return rows.filter(function(r){return dgMarked[dgRowKey(r)];});
  }
  /* What travels when you match. Each answer is a list of annot fields;
     'all' is every field the others name, so the chooser cannot drift
     out of step with itself. */
  var DG_MATCH={
    pos:['x','y'],
    size:['w','h','size'],
    colour:['color','bg','bgc','bdc','fill','fillc','fp','grad',
      'txcol','bgcol'],
    font:['font','b','i','align','lh','pspace']
  };
  function dgMatchFields(){
    if(dgMatchWhat!=='all') return DG_MATCH[dgMatchWhat]||[];
    var out=[];
    Object.keys(DG_MATCH).forEach(function(k){
      DG_MATCH[k].forEach(function(f){
        if(out.indexOf(f)<0) out.push(f);});
    });
    return out;
  }
  function dgMatchTo(src,rows){
    var fields=dgMatchFields(),n=0;
    rows.forEach(function(r){
      if(r.a===src) return;
      fields.forEach(function(f){
        if(src[f]===undefined) delete r.a[f];
        else r.a[f]=(typeof src[f]==='object'&&src[f])
          ?deep(src[f]):src[f];
      });
      /* a matched box is no longer anchored to whatever it was, but to
         what the position it was given is measured from */
      if(fields.indexOf('x')>=0){
        if(src.anch) r.a.anch=src.anch; else delete r.a.anch;}
      n++;
    });
    return n;
  }
  function dgSwatch(v,fallback){
    var s=document.createElement('span');
    s.className='dgt-sw';
    if(!v||v==='none'){s.classList.add('dgt-none');s.title='none';}
    else {s.style.background=tokVal(v);s.title=v;}
    if(!v&&fallback) s.title='default';
    return s;
  }
  /* The table edits colour, fill and face too. A colour cell is the swatch
     as a picker, with a Default (or None, for the fill) button beside it,
     and the Face cell is the ribbon's typeface list. Every write goes the
     way dgNum's does: markDirty, refresh, the strip, the body kept. */
  function dgWrite(){
    markDirty();refresh();renderFilm();
    var ov=$('#deck-design'); if(ov){dgRail(ov);dgBodyKeep(ov);}
  }
  /* which of the two a box has at all: its words' or lines' colour, and a
     fill behind it. A picture and a figure have neither, and a control that
     changes nothing is not offered. */
  function dgCan(a){
    if(a.k==='text'||a.k==='rect'||a.k==='table') return {ink:1,fill:1};
    if(a.k==='arrow'||a.k==='line'||a.k==='draw') return {ink:1};
    if(a.k==='cell'&&a.ref){
      var ci=resolveRef(a.ref);
      if(ci&&ci.kind==='note') return {ink:1,fill:1};
    }
    return {};
  }
  /* a box's fill: 'none', a colour, or '' for what it has unsaid -- each
     kind keeps it in fields of its own, the ones fillMut writes */
  function dgFillOf(a){
    if(a.k==='cell') return a.bgcol||'';
    if(isShp(a)) return a.grad?gradStops(a.grad)[0].c
      :(a.fill?(a.fillc||''):'none');
    return a.bg===0?'none':(a.bgc||'');
  }
  function dgColCell(r,key,isFill){
    var wrap=document.createElement('span');
    wrap.className='dgt-colw';
    var a=r.a,isCell=a.k==='cell';
    var own=isFill?dgFillOf(a):((isCell?a.txcol:a.color)||'');
    var none=own==='none';
    var st=(a.style&&typeof styleDef==='function')?styleDef(a.style):null;
    var eff=none?'':(own||(!isFill&&st&&st.color)||'');
    var ci=document.createElement('input');
    ci.type='color';ci.className='dgt-col';
    var rv=eff?tokVal(eff):'';
    ci.value=/^#[0-9a-f]{6}$/i.test(rv)?rv:(isFill?'#16273a':'#e6eef5');
    ci.classList.toggle('dgt-unset',!own||none);
    ci.classList.toggle('dgt-nofill',none);
    ci.title=isFill?'Fill colour':'Colour';
    ci.addEventListener('click',function(e){e.stopPropagation();});
    wellHold(ci,a,['color','txcol','bg','bgc','bgcol','fill','fillc',
      'grad','fp'],dgWrite);
    ci.addEventListener('input',function(){
      (isFill?fillMut(ci.value):textMut(ci.value,inkOf(a)))(a);
      ci.classList.remove('dgt-unset','dgt-nofill');
      markDirty();refresh();
    });
    ci.addEventListener('change',function(){dgWrite();});
    wrap.appendChild(ci);
    var nb=document.createElement('button');
    nb.className='dbtn dgt-colb';nb.type='button';
    nb.textContent=isFill?'None':'Default';
    nb.title=!isFill?'Back to the style’s colour'
      :none?'Put the fill back':'Take the fill off';
    if(isFill){
      /* every box can have its fill taken or given back, so this one
         shows on the cell pointed at rather than down the whole column */
      nb.classList.add('dgt-hov');
      nb.setAttribute('aria-pressed',String(none));
    }
    nb.addEventListener('click',function(e){
      e.stopPropagation();
      if(!isFill){delete a.color;delete a.txcol;}
      else if(!none) fillMut('none')(a);
      else if(isCell) delete a.bgcol;
      else if(isShp(a)) a.fill=1;
      else delete a.bg;
      dgWrite();
    });
    /* Default with no colour of its own did nothing */
    if(isFill||own) wrap.appendChild(nb);
    return wrap;
  }
  /* One list of typefaces, copied into each row's menu. Building the
     seventeen options per row was a sixth of the table's cost. */
  var dgFaceTpl=null;
  function dgFaceList(){
    if(!dgFaceTpl){
      dgFaceTpl=document.createElement('select');
      var o0=document.createElement('option');
      o0.value='';o0.textContent='Default';dgFaceTpl.appendChild(o0);
      FONTS.forEach(function(f){
        var o=document.createElement('option');
        o.value=f.id;o.textContent=f.label;dgFaceTpl.appendChild(o);
      });
    }
    return dgFaceTpl;
  }
  function dgFaceCell(r){
    var sel=dgFaceList().cloneNode(true);
    sel.className='dgt-face dgt-facesel';
    var seen={};
    FONTS.forEach(function(f){seen[f.id]=1;});
    /* a typed family name is not in the table: offer it as itself */
    if(r.a.font&&!seen[r.a.font]){
      var ox=document.createElement('option');
      ox.value=r.a.font;ox.textContent=r.a.font;sel.appendChild(ox);
    }
    sel.value=r.a.font||'';
    sel.title='Font';
    sel.addEventListener('click',function(e){e.stopPropagation();});
    sel.addEventListener('keydown',keysHeld);
    sel.addEventListener('change',function(){
      if(sel.value) r.a.font=sel.value; else delete r.a.font;
      dgWrite();
    });
    return sel;
  }
  /* A box's place on the page, in per cent: one pinned to a corner is
     stored as its distance from it. A text box's height is measured on the
     slide on screen, and a guess off it. */
  function dgBox(a){
    var s=pres.slides[cur],i=(s&&s.annots||[]).indexOf(a),
      l=i>=0&&stage?stage.querySelector('.annot-layer'):null,
      b=l?annotBoxPct(l,s,i):null;
    var h=b?b.b-b.t:(a.h!=null?a.h:wordsTall(a.text,a.w||30));
    var p=anchorPos(a,a.w,h);
    return {x:p.x,y:p.y,h:h};
  }
  /* pt: the cell reads and writes points, the unit the ribbon's Text size
     box and the type screen use. A box that says nothing shows what it
     gets, greyed, rather than an empty cell. */
  function dgNum(r,key,step,pt){
    var inp=document.createElement('input');
    inp.type='number';inp.step=step||'0.5';inp.className='dgt-n';
    var v0=r.a[key],placed=!!r.a.anch&&(key==='x'||key==='y');
    if(placed) v0=dgBox(r.a)[key];
    if(pt){
      inp.value=(v0!=null)?Math.round(sizePt(v0)):'';
      /* what an empty size is drawn at: the slide's default (fontPx), not
         the type's size, which only applying the type writes onto a box */
      var eff=r.a.k==='table'?2.2:2.6;
      inp.placeholder=String(Math.round(sizePt(eff)));
      inp.title='Text size, in points';
    } else {
      inp.value=(v0!=null)?Math.round(v0*10)/10:'';
      inp.title=key.toUpperCase()+' of this box';
    }
    inp.addEventListener('click',function(e){e.stopPropagation();});
    inp.addEventListener('keydown',function(e){
      keysHeld(e,true);
      if(e.key==='Enter') inp.blur();
    });
    inp.addEventListener('change',function(){
      var v=parseFloat(inp.value);
      /* an emptied size is the style's again; a box cannot be without a
         place or a width, so those fields go back to what they were */
      if(!isFinite(v)){if(pt) delete r.a[key];}
      else if(placed){
        var q=dgBox(r.a);
        anchorSet(r.a,key==='x'?v:q.x,key==='y'?v:q.y,r.a.w,q.h);
      }
      else r.a[key]=pt?Math.round(ptSize(v)*100)/100:Math.round(v*10)/10;
      if(isFinite(v)&&pt) r.a[key]=sizeClamp(r.a[key]);
      if(isFinite(v)&&key==='w'&&r.a.w<1) r.a.w=1;
      markDirty();refresh();renderFilm();
      var ov=$('#deck-design'); if(ov){dgRail(ov);dgBodyKeep(ov);}
    });
    return inp;
  }
  /* a column's width, by its heading; the numbers share what is left */
  var DG_COLW={'':'26px','Slide':'40px','Contents':'minmax(150px,1.7fr)',
    'Differs from style':'minmax(190px,1.6fr)','Font':'minmax(86px,.7fr)',
    'Colour':'88px','Fill':'74px'};
  function dgOddRow(r){
    var d=r.a.k==='text'&&!r.a.hide&&r.a.style&&styleDef(r.a.style);
    return !!d&&!stdMatchesStyle(r.a,d);
  }
  /* what is not as the style says, in words, and the way back */
  function dgOddCell(r){
    if(!dgOddRow(r)) return null;
    var wrap=document.createElement('span');wrap.className='dgt-diff';
    var d=styleDef(r.a.style),says=stdSays(r.a,d);
    var t=document.createElement('span');t.className='dgt-says';
    t.textContent=says;t.title=says;wrap.appendChild(t);
    var b=document.createElement('button');
    b.type='button';b.className='dbtn dgt-colb dgt-reset';b.textContent='Reset';
    b.title='Put the '+d.label+' style back on this box';
    b.addEventListener('click',function(e){
      e.stopPropagation();styleReset(r.a,r.a.style);dgWrite();});
    wrap.appendChild(b);
    return wrap;
  }
  /* a box whose words fit the table's one-line field. A list, and words on
     several lines, are only read there: the field would join the lines. */
  function dgOneLine(a){
    return a.k==='text'&&!boxHasList(a)&&!/\n/.test(String(a.text||''));
  }
  function dgTable(body,ov){
    var rows=dgRows();
    var odd=rows.filter(dgOddRow);
    if(!odd.length) dgOnlyOdd=false;
    /* a match needs its source, which may well be one that does not */
    var shown=(dgOnlyOdd&&!dgMatchArm)?odd:rows;
    var wrap=document.createElement('div');wrap.className='dgt';
    var bar=document.createElement('div');bar.className='dgt-bar';
    function btn(label,title,fn,cls){
      var b=document.createElement('button');
      b.className='dbtn dg-b'+(cls?' '+cls:'');
      b.innerHTML=label;b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn(b);});
      bar.appendChild(b);
      return b;
    }
    btn('Select all','Tick all of this kind',
      function(){
        shown.forEach(function(r){dgMarked[dgRowKey(r)]=1;});
        dgBodyKeep(ov);
      }).disabled=!rows.length;
    if(odd.length){
      var ob=btn(bic('eye')+' Only the '+odd.length
          +(odd.length===1?' that differs':' that differ'),
        'Show only rows that differ from their style',
        function(){dgOnlyOdd=!dgOnlyOdd;dgBodyKeep(ov);});
      ob.setAttribute('aria-pressed',String(dgOnlyOdd));
    }
    var marked=dgMarkedRows(rows);
    /* the rest of the bar is about ticked rows: not there until some are */
    var picked=marked.length||dgMatchArm;
    if(picked) btn('Clear selection','',function(){
      dgMarked={};dgMatchArm=false;dgBodyKeep(ov);});
    if(picked) btn(dgMatchArm
        ?'Now click the row to match'
        :(bic('swap')+' Match style of'),
      dgMatchArm
        ?'Click the row that the ticked rows should look like'
        :'Make the ticked rows look like another row',
      function(){dgMatchArm=!dgMatchArm;dgBodyKeep(ov);},
      dgMatchArm?'primary':'');
    var what=document.createElement('select');
    what.className='dg-scope';
    [['all','everything'],['pos','only the position'],
     ['size','only the size'],['colour','only the colours'],
     ['font','only the type']].forEach(function(pr){
      var o=document.createElement('option');
      o.value=pr[0];o.textContent='match '+pr[1];
      if(dgMatchWhat===pr[0]) o.selected=true;
      what.appendChild(o);
    });
    what.title='Choose what is matched';
    what.addEventListener('change',function(){
      dgMatchWhat=what.value;dgBodyKeep(ov);});
    if(picked) bar.appendChild(what);
    /* The size for all of them at once. A named type has its size on the
       left, but the plain-text-boxes bucket had only a table with a blank
       Size cell per row. This is one box in points, applied to the ticked
       rows, or to every row when none is ticked. */
    var isTx=!dgIsObj()||dgObjKind()==='text';
    if(isTx&&rows.length){
      var szw=document.createElement('span');szw.className='dgt-szw';
      var szl=document.createElement('span');szl.className='dgt-szlab';
      szl.textContent='Text size';szw.appendChild(szl);
      var szi=document.createElement('input');
      szi.type='number';szi.className='dgt-n dgt-szin';
      szi.step='1';szi.min='4';szi.max='200';szi.placeholder='pt';
      szi.title='Text size, in points';
      var setSize=function(){
        var pt=parseFloat(szi.value);
        if(!isFinite(pt)||pt<=0){toast('Type a size in points first');
          return;}
        var to=marked.length?marked:shown;
        to.forEach(function(r){
          r.a.size=sizeClamp(Math.round(ptSize(pt)*100)/100);});
        dgWrite();
        toast(to.length+' box'+(to.length===1?'':'es')+' at '
          +Math.round(pt)+' pt');
      };
      szi.addEventListener('click',function(e){e.stopPropagation();});
      szi.addEventListener('keydown',function(e){
        keysHeld(e,true);
        if(e.key==='Enter'){e.preventDefault();setSize();}
      });
      szw.appendChild(szi);
      var szb=document.createElement('button');
      szb.className='dbtn dg-b';
      /* the button says how many boxes it will change */
      szb.textContent=marked.length?('Set '+marked.length+' ticked')
        :shown.length===1?'Set 1 box'
        :((shown.length<rows.length?'Set these ':'Set all ')+shown.length);
      szb.title='Change the text size of these boxes';
      szb.addEventListener('click',function(e){
        e.stopPropagation();setSize();});
      szw.appendChild(szb);
      bar.appendChild(szw);
    }
    var count=document.createElement('span');
    count.className='dgt-count';
    if(dgPickedAny()){
      var np=dgPickedCount();
      var only=document.createElement('button');
      only.className='dbtn dg-b primary';
      only.textContent=np+' slide'+(np===1?'':'s')+' picked. Show all';
      only.title='Show every slide again';
      only.addEventListener('click',function(e){
        e.stopPropagation();dgSheetPick={};dgBodyKeep(ov);});
      bar.appendChild(only);
    }
    count.textContent=marked.length+' of '+rows.length+' ticked';
    if(marked.length) bar.appendChild(count);
    wrap.appendChild(bar);

    if(!rows.length){
      var e=document.createElement('div');
      e.className='pf-ok';
      e.textContent='Nothing in this '
        +(kindWord(presKind(pres))||'presentation')+' is a '+dgKindLabel()
        +' yet.';
      wrap.appendChild(e);
      body.appendChild(wrap);
      return;
    }
    var tbl=document.createElement('div');tbl.className='dgt-grid';
    /* the size and the face are columns whenever the rows are text,
       whether they were chosen by style or as plain text boxes (isTx,
       decided above the bar) */
    /* The first column is the words, and for a plain text box you can type
       in it. A box with a list, and anything that is not text, shows its
       label, because a one-line input cannot show a three-level list. */
    /* (which slide, where there is more than one) */
    var many=pres.slides.length>1;
    var heads=['','Slide','Contents',' X',' Y',' Width'];
    if(isTx) heads=heads.concat(['Size','Font']);
    /* a column only where some box here has the thing it sets */
    var hasInk=rows.some(function(r){return dgCan(r.a).ink;});
    var hasFill=rows.some(function(r){return dgCan(r.a).fill;});
    if(hasInk) heads.push('Colour');   /* the format bar's words */
    if(hasFill) heads.push('Fill');
    if(odd.length) heads.splice(3,0,'Differs from style');
    if(!many) heads.splice(1,1);
    tbl.style.gridTemplateColumns=heads.map(function(h){
      return DG_COLW[h.trim()]||'minmax(52px,.5fr)';}).join(' ');
    tbl.classList.toggle('dgt-arming',dgMatchArm);
    heads.forEach(function(h){
      var c=document.createElement('div');
      c.className='dgt-h';c.textContent=h.trim();
      tbl.appendChild(c);
    });
    /* One row's cells, built when the row comes into view (dgtVirtual) */
    function rowCells(r){
      var on=!!dgMarked[dgRowKey(r)];
      /* clicking a box on the sheet highlights it in the table below. The
         table is a CSS grid, so a row is lit cell by cell. */
      var inPl=!!(dgPlacePick&&dgPlaceKey(r.a)===dgPlacePick);
      var cells=[];
      function cell(node,cls){
        var c=document.createElement('div');
        c.className='dgt-c'+(cls?' '+cls:'')+(on?' on':'')
          +(inPl?' dgt-inplace':'');
        if(typeof node==='string') c.textContent=node;
        else if(node) c.appendChild(node);
        cells.push(c);
        return c;
      }
      var ck=document.createElement('input');
      ck.type='checkbox';ck.checked=on;ck.className='dgt-ck';
      ck.title='Tick the boxes to change together';
      ck.addEventListener('click',function(e){e.stopPropagation();});
      ck.addEventListener('change',function(){
        if(ck.checked) dgMarked[dgRowKey(r)]=1;
        else delete dgMarked[dgRowKey(r)];
        dgBodyKeep(ov);
      });
      cell(ck,'dgt-ckc');
      if(many) cell(String(slideNo(r.si)),'dgt-si');
      if(dgOneLine(r.a)){
        var ti=document.createElement('input');
        ti.type='text';ti.className='dgt-tx';
        ti.value=String(r.a.text||'');
        ti.title='Change the words here';
        /* Each is a specimen of its own box, falling back to the style
           where the box says nothing itself, so a column of identical grey
           inputs does not hide which box is which. */
        (function(){
          var st=(r.a.style&&typeof styleDef==='function')
            ?styleDef(r.a.style):null;
          var col=r.a.color||(st&&st.color);
          var bg=(r.a.bg!==0)&&(r.a.bgc||(st&&st.bg));
          var fam=r.a.font||(st&&st.font);
          if(col) ti.style.color=tokVal(col);
          if(bg) ti.style.background=tokVal(bg);
          if(fam) ti.style.fontFamily=fontCss(fam);
          if(r.a.b||(st&&st.b)) ti.style.fontWeight='700';
          if(r.a.i||(st&&st.i)) ti.style.fontStyle='italic';
          if(r.a.align) ti.style.textAlign=r.a.align;
        })();
        ti.addEventListener('click',function(e){e.stopPropagation();});
        ti.addEventListener('keydown',function(e){
          keysHeld(e,true);
          if(e.key==='Enter') ti.blur();
        });
        ti.addEventListener('change',function(){
          var v=ti.value;
          /* the words, as the box's one paragraph */
          parasReplaceText(r.a,v);
          markDirty();refresh();renderFilm();
          var ov2=$('#deck-design'); if(ov2) dgBodyKeep(ov2);
        });
        cell(ti,'dgt-what');
      } else {
        var lb2=document.createElement('span');
        var isList=boxHasList(r.a),isTxt=r.a.k==='text';
        lb2.className='dgt-lab';
        lb2.textContent=isTxt&&!isList
          ?String(r.a.text).replace(/\s*\n\s*/g,' ').trim()
          :annotLabel(r.a);
        lb2.title=isList?'A list: change its words on the slide'
          :isTxt?'Several lines: change the words on the slide'
          :annotLabel(r.a);
        cell(lb2,'dgt-what');
      }
      if(odd.length) cell(dgOddCell(r),'dgt-oddc');
      cell(dgNum(r,'x'),'dgt-num');
      cell(dgNum(r,'y'),'dgt-num');
      cell(dgNum(r,'w'),'dgt-num');
      if(isTx){
        cell(dgNum(r,'size','1',true),'dgt-num');   /* in pt */
        cell(dgFaceCell(r),'dgt-face-c');           /* editable */
      }
      var can=dgCan(r.a);
      if(hasInk) cell(can.ink?dgColCell(r,'color',false):null,'dgt-swc');
      if(hasFill) cell(can.fill?dgColCell(r,'bgc',true):null,'dgt-swc');
      cells.forEach(function(c){
        /* the row is the click target: matching, and going to look at it */
        c.addEventListener('click',function(){
          if(dgMatchArm){
            var n=dgMatchTo(r.a,dgMarkedRows(dgRows()));
            dgMatchArm=false;
            if(n){dgWrite();
              toast(n+' box'+(n===1?'':'es')+' now match slide '
                +slideNo(r.si));}
            else dgBodyKeep(ov);
            return;
          }
          if(ck.checked){delete dgMarked[dgRowKey(r)];ck.checked=false;}
          else {dgMarked[dgRowKey(r)]=1;ck.checked=true;}
          dgBodyKeep(ov);
        });
      });
      return cells;
    }
    tbl._dgWhat=dgTableWhat();   /* which table it is (dgBodyKeep) */
    dgtVirtual(tbl,shown,rowCells);
    wrap.appendChild(tbl);
    body.appendChild(wrap);
  }
  /* ---- The table draws the rows you can see ----
     "All text boxes" on a 60-slide deck is 120 rows of ten editable cells
     (a text field, four number boxes, a typeface list, two colour
     pickers). Building them all on the click, and again on every tick and
     edit (each redraws the body), freezes the page. The table is its own
     scroller, ten rows tall, so rows are drawn as they come into view: the
     ones in sight and DGT_OVER either side, plus a spacer for the rest
     that is exactly as tall as the rows it stands for. The scrollbar, the
     scroll position and every row's place are therefore the table's own. A
     row that holds the focus is never removed, and tabbing to the edge of
     what is drawn draws the next rows, so the keyboard walks the whole
     table. */
  var DGT_OVER=12,dgtPitch=35,dgtHeadH=31,dgtKeepTop=0;
  function dgTableWhat(){return dgSel+'|'+dgView;}
  function dgtVirtual(tbl,rows,rowCells){
    var n=rows.length,drawn={},a=0,b=0;
    var pre=document.createElement('div');pre.className='dgt-spacer';
    var post=document.createElement('div');post.className='dgt-spacer';
    tbl.appendChild(pre);tbl.appendChild(post);
    function spacers(){
      /* a spacer is one grid row standing for k rows: their heights and
         the k-1 gaps between them (the grid adds its own gap after it) */
      pre.hidden=!a;
      if(a) pre.style.height=(a*dgtPitch-1)+'px';
      post.hidden=b>=n;
      if(b<n) post.style.height=((n-b)*dgtPitch-1)+'px';
    }
    function rowAt(el){
      var c=el&&el.closest&&el.closest('.dgt-c');
      return (c&&c.parentNode===tbl&&c.dataset.dgtRow!=null)?+c.dataset.dgtRow:-1;
    }
    function build(i){
      var cs=rowCells(rows[i]);
      cs.forEach(function(c){c.dataset.dgtRow=String(i);});
      return cs;
    }
    function frag(from,to){
      var f=document.createDocumentFragment();
      for(var i=from;i<to;i++){
        drawn[i]=build(i);
        drawn[i].forEach(function(c){f.appendChild(c);});
      }
      return f;
    }
    function show(na,nb){
      na=Math.max(0,Math.min(n,na));nb=Math.max(na,Math.min(n,nb));
      /* the row being typed in stays, and the range stays one run */
      var fi=rowAt(document.activeElement);
      if(fi>=a&&fi<b){na=Math.min(na,fi);nb=Math.max(nb,fi+1);}
      if(na===a&&nb===b) return;
      var i;
      if(nb<=a||na>=b){
        for(i=a;i<b;i++) drawn[i].forEach(function(c){c.remove();});
        drawn={};
        tbl.insertBefore(frag(na,nb),post);
      } else {
        for(i=a;i<na;i++){drawn[i].forEach(function(c){c.remove();});delete drawn[i];}
        for(i=nb;i<b;i++){drawn[i].forEach(function(c){c.remove();});delete drawn[i];}
        if(na<a) tbl.insertBefore(frag(na,a),pre.nextSibling);
        if(nb>b) tbl.insertBefore(frag(b,nb),post);
      }
      a=na;b=nb;
      spacers();
    }
    function wantAt(top,h){
      var first=Math.floor(Math.max(0,top-dgtHeadH)/dgtPitch);
      var vis=Math.ceil(h/dgtPitch)+1;
      return [first-DGT_OVER,first+vis+DGT_OVER];
    }
    /* first draw: the window the table will open at (its kept scroll),
       at most 52vh tall (the table's own max-height) */
    var w0=wantAt(dgtKeepTop,(window.innerHeight||700)*0.8);
    show(w0[0],w0[1]);
    var frame=null;
    function sync(){
      frame=null;
      if(!tbl.isConnected) return;
      var w=wantAt(tbl.scrollTop,tbl.clientHeight);
      show(w[0],w[1]);
    }
    tbl.addEventListener('scroll',function(){
      if(frame==null) frame=requestAnimationFrame(sync);
    },{passive:true});
    /* the keyboard: a field near either edge of what is drawn draws on */
    tbl.addEventListener('focusin',function(e){
      var i=rowAt(e.target); if(i<0) return;
      if(i>=b-2&&b<n) show(a,b+DGT_OVER);
      if(i<=a+1&&a>0) show(a-DGT_OVER,b);
    });
    /* the pitch is the grid's, measured once it is laid out (the frame
       that draws it lays it out anyway) and the spacers corrected */
    requestAnimationFrame(function(){
      if(!tbl.isConnected) return;
      var r0=drawn[a],r1=drawn[a+1];
      if(r0&&r1&&r0[0]&&r1[0]){
        var p=r1[0].getBoundingClientRect().top-r0[0].getBoundingClientRect().top;
        var h0=tbl.querySelector('.dgt-h');
        if(h0) dgtHeadH=h0.getBoundingClientRect().height+1;
        if(p>0&&Math.abs(p-dgtPitch)>0.01){dgtPitch=p;spacers();sync();}
      }
    });
  }
  /* the outline sheet, lifted out of dgBody so the object views can show
     it too, unchanged */
  function dgSheet(_unused,ov){
    var body=ov&&ov.querySelector('#dg-sheetcol');
    if(!body) return;
    body.innerHTML='';
    dgSectionHead(body,'Slides',
      'Choose slides to filter this view. Turn on outlines to move objects.');
    var tg=document.createElement('button');
    tg.className='dbtn dg-b';
    tg.setAttribute('aria-pressed',dgOutline?'true':'false');
    tg.innerHTML=bic('outline')+(dgOutline?' Outlines on':' Outlines off');
    tg.title='Draw a box round every object on every slide';
    tg.addEventListener('click',function(){
      dgOutline=!dgOutline;dgBody(ov);});
    body.appendChild(tg);
    var sheetScope=dgScopeSelect(dgSheetScope,function(){dgBodyKeep(ov);});
    sheetScope.title='Choose which slides to show';
    body.appendChild(sheetScope);
    /* The column picks slides, so it needs the same two buttons the table
       has. Select all takes the slides this column is actually showing,
       which is what the scope above says. */
    var picks=document.createElement('div');picks.className='dg-picks';
    function pickBtn(label,title,fn){
      var b=document.createElement('button');
      b.className='dbtn dg-b';b.textContent=label;b.title=title;
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      picks.appendChild(b);
      return b;
    }
    pickBtn('All slides','Pick every slide shown here',function(){
      (pres.slides||[]).forEach(function(_sl,i){
        if(dgInScope(dgSheetScope,i)) dgSheetPick[i]=1;});
      dgBodyKeep(ov);
    });
    pickBtn('Clear','Pick none',function(){
      dgSheetPick={};dgBodyKeep(ov);
    }).disabled=!dgPickedAny();
    var pc=document.createElement('span');
    pc.className='dg-pickn';
    /* with no slides picked, the table below covers all of them */
    pc.textContent=dgPickedAny()
      ?(dgPickedCount()+' of these slides')
      :'all slides';
    picks.appendChild(pc);
    body.appendChild(picks);
    var sheet=document.createElement('div');
    sheet.className='dg-sheet'+(dgOutline?' outlined':'');
    (pres.slides||[]).forEach(function(sl,i){
      if(!dgInScope(dgSheetScope,i)) return;
      var cell=document.createElement('button');
      cell.className='dg-cell';
      /* the slide's name, not just its number, since hovering is for
         finding out which slide you are looking at */
      var nm=slideTitle(sl);
      cell.title='Go to slide '+slideNo(i)+(nm?': '+nm:'');
      var mini=miniAt(MINI_H,sl);
      cell.appendChild(mini);
      /* Move it from here. One drag proxy per object, at the same page
         percentages inside the same relatively-positioned miniature, shown
         only while outlines are on. A drag writes the move through
         shiftAnnot, the one translate helper, so a tied caption travels
         and an arrow moves by its endpoints exactly as on the canvas. A
         plain click still navigates: nothing is claimed until the pointer
         has actually moved. */
      (sl.annots||[]).forEach(function(a){
        if(!a||a.hide) return;
        /* An arrow is its two ends, not a box. shiftAnnot already
           translates both endpoints and any dragged corners, as a canvas
           drag does, so only the handle is needed here. It is the bounding
           box of the line the miniature already draws. arrowEnds is the
           same call the renderer makes, so a tied end puts the handle where
           the line really is rather than on the stale stored endpoint. */
        var bx,by,bw,bh;
        if(a.k==='arrow'){
          var ae=arrowEnds(null,sl,a,0);
          var axs=[ae.x1,ae.x2],ays=[ae.y1,ae.y2];
          arrowMids(a).forEach(function(m){
            axs.push(m[0]);ays.push(m[1]);});
          bx=Math.min.apply(null,axs);by=Math.min.apply(null,ays);
          bw=Math.max.apply(null,axs)-bx;bh=Math.max.apply(null,ays)-by;
          if(!isFinite(bx)||!isFinite(by)||!isFinite(bw)||!isFinite(bh))
            return;
          /* grow the hit target about the line without moving the line */
          if(bw<DG_HIT){bx-=(DG_HIT-bw)/2;bw=DG_HIT;}
          if(bh<DG_HIT){by-=(DG_HIT-bh)/2;bh=DG_HIT;}
        } else {
          bx=(a.x||0);by=(a.y||0);bw=(a.w||10);bh=(a.h||8);
        }
        var px=document.createElement('span');
        px.className='dg-drag'+(a.k==='arrow'?' is-arrow':'');
        px.style.left=bx+'%';px.style.top=by+'%';
        px.style.width=bw+'%';px.style.height=bh+'%';
        px.title=(annotLabel(a)||a.k)+'. Drag to move it';
        px.addEventListener('pointerdown',function(e){
          var sx=e.clientX,sy=e.clientY,dragging=false;
          var mr=mini.getBoundingClientRect();
          if(!mr.width||!mr.height) return;
          try{px.setPointerCapture(e.pointerId);}catch(err){}
          function mv(ev){
            var dx=ev.clientX-sx,dy=ev.clientY-sy;
            if(!dragging&&Math.abs(dx)+Math.abs(dy)<3) return;
            dragging=true;
            ev.preventDefault();
            px.style.transform='translate('+dx+'px,'+dy+'px)';
          }
          function up(ev){
            px.removeEventListener('pointermove',mv);
            px.removeEventListener('pointerup',up);
            if(!dragging) return;   /* a plain click: the cell navigates */
            ev.preventDefault();ev.stopPropagation();
            px.style.transform='';
            /* pixels in the miniature are percent of the page, which is
               the whole reason the proxies live inside it */
            shiftAnnot(a,(ev.clientX-sx)/mr.width*100,
              (ev.clientY-sy)/mr.height*100);
            markDirty();
            if(i===cur) refresh();
            renderFilm();
            dgBodyKeep(ov);
            toast('Moved on slide '+slideNo(i));
          }
          px.addEventListener('pointermove',mv);
          px.addEventListener('pointerup',up);
        });
        /* a completed drag must not fall through as the cell's click */
        /* A click ticks this box in the table rather than closing the
           screen. A box of another kind switches the rail to its kind. */
        px.addEventListener('click',function(e){
          if(px.style.transform) return;
          e.stopPropagation();
          if(!dgAnnotMatches(a)){
            dgSel=(a.k==='text'&&a.style)?a.style:('obj:'+a.k);
            dgMarked={};dgMatchArm=false;
            dgRail(ov);dgBody(ov);
            return;
          }
          var ai=(sl.annots||[]).indexOf(a);
          var k2=i+':'+ai;
          if(dgMarked[k2]) delete dgMarked[k2]; else dgMarked[k2]=1;
          dgBodyKeep(ov);
        });
        mini.appendChild(px);
      });
      var n=document.createElement('span');
      n.className='dg-celln';n.textContent=slideNo(i);
      cell.appendChild(n);
      /* ...and the slide itself narrows the table to it rather than
         walking you out of the screen. Click it again for all of them. */
      cell.classList.toggle('dg-pick',!!dgSheetPick[i]);
      cell.addEventListener('click',function(){
        /* cumulative: each click adds or removes one */
        if(dgSheetPick[i]) delete dgSheetPick[i]; else dgSheetPick[i]=1;
        dgBodyKeep(ov);
      });
      sheet.appendChild(cell);
    });
    body.appendChild(sheet);
  }
  /* what each colour on the board means, and only for the kinds that
     are actually there */
  /* Where they actually are, grouped. The board draws one dashed rectangle
     (the default this type is given when you Apply) and a filled one per
     real box, and says which is which in words. The real boxes are grouped
     by the place they sit in, so "these nine are all in the same spot,
     these two are somewhere else" is readable without comparing rectangles
     by eye. Positions are rounded to the nearest 2%, since a box nudged by
     a pixel is in the same place for practical purposes. */
  function dgPlaceKey(a){
    function q(v){return Math.round((+v||0)/2)*2;}
    return q(a.x)+','+q(a.y)+','+q(a.w)+(a.anch?','+a.anch:'');
  }
  /* which place the others are matched to. A group key, not a rectangle:
     the standard is one of your own slides. */
  var dgPlacePick='';
  function dgPickedPlace(id){
    var hit=null;
    dgPlaceGroups(id).forEach(function(g){
      if(!hit&&g.key===dgPlacePick) hit=g;});
    return hit;
  }
  function dgPlaceGroups(id){
    var by={},order=[];
    dgFamilyWearers(id).forEach(function(w){
      if(dgPickedAny()&&!dgSheetPick[w.s]) return;
      var k=dgPlaceKey(w.a);
      if(!by[k]){by[k]={key:k,a:w.a,ws:[]};order.push(k);}
      by[k].ws.push(w);
    });
    /* the biggest group first: it is the one that is the standard */
    return order.map(function(k){return by[k];}).sort(function(x,y){
      return y.ws.length-x.ws.length;});
  }
  function dgKeyList(key,id){
    $$('.dg-keyit,.dg-place',key).forEach(function(n){n.remove();});
    var groups=dgPlaceGroups(id);
    groups.forEach(function(g,gi){
      var wrap=document.createElement('div');
      wrap.className='dg-place';
      /* The group is the choice. Clicking it lights its boxes in the table
         below and makes it the one the others are moved onto. */
      var head=document.createElement('button');
      head.type='button';
      head.className='dg-placehead'+(dgPlacePick===g.key?' on':'');
      head.textContent=g.ws.length+' box'+(g.ws.length===1?'':'es')+' here';
      head.title=dgPlacePick===g.key?'Unpick this place'
        :'Pick this place for the others';
      head.addEventListener('click',function(e){
        e.stopPropagation();
        dgPlacePick=(dgPlacePick===g.key)?'':g.key;
        dgBodyKeep($('#deck-design'));
      });
      wrap.appendChild(head);
      if(dgPlacePick===g.key) wrap.className='dg-place on';
      var list=document.createElement('span');
      list.className='dg-placeslides';
      var slidesLabel=document.createElement('span');
      slidesLabel.className='dg-placeslides-label';
      slidesLabel.textContent='Slides';list.appendChild(slidesLabel);
      g.ws.forEach(function(w){
        var s=document.createElement('button');
        s.className='dg-slidechip';
        s.textContent=(w.s+1);
        s.title='Go to slide '+slideNo(w.s);
        s.addEventListener('click',function(e){
          e.stopPropagation();dgClose();go(w.s);});
        list.appendChild(s);
      });
      wrap.appendChild(list);
      key.appendChild(wrap);
    });
    if(!groups.length){
      var none=document.createElement('span');
      none.className='dg-keyit';
      none.textContent='No box uses this style yet';
      key.appendChild(none);
    }
    if(!dgShowOthers) return;
    var seen={};
    dgBoardSlides().forEach(function(e){
      (e.sl.annots||[]).forEach(function(a){
        if(!a||a.hide) return;
        if(a.k==='text'&&dgInFamily(a.style,id)) return;
        seen[a.k]=1;
      });
    });
    Object.keys(seen).forEach(function(k){
      var it=document.createElement('span');
      it.className='dg-keyit';
      it.style.setProperty('--dg-kc',DG_KIND_COL[k]||'#8aa0b0');
      it.textContent=DG_KIND_WORD[k]||k;
      key.appendChild(it);
    });
  }
  /* ---- Who wears what ----
     One row per style the deck uses: how many boxes wear it, how many of
     those were changed by hand since, and the one click that puts the
     style back on them. Then the boxes wearing nothing, banded by size,
     with the style the check would give them. It is the same survey the
     standardise check runs, read as a table instead of a list of
     complaints. */
  /* The per-style counts are folded into the style rows. The count, the
     "changed by hand" note and its Match button live on the style's own
     row (dgOddNote, under styleRow). This table keeps only what has no row
     of its own: the boxes wearing nothing, banded by size. */
  /* the boxes of a type, its looks with it (as its count is), that are not
     as their own style says */
  function dgOdd(id,r){
    var out=[];
    Object.keys((r&&r.named)||{}).forEach(function(k){
      if(!dgInFamily(k,id)) return;
      var d=styleDef(k);
      r.named[k].forEach(function(p){
        if(!stdMatchesStyle(p.a,d)) out.push(p);});
    });
    return out;
  }
  function dgOddNote(id,d,ov,r){
    var odd=dgOdd(id,r);
    if(!odd.length) return null;
    var row=document.createElement('div');row.className='dg-cnt dg-cnt-odd dg-rownote';
    var note=document.createElement('button');
    note.type='button';note.className='dg-cnt-note';
    note.textContent=odd.length+' box'+(odd.length===1?' differs':'es differ');
    note.title='Show these boxes';
    note.addEventListener('click',function(e){
      e.stopPropagation();
      dgSel=id;dgView='boxes';dgOnlyOdd=true;dgMatchArm=false;dgDoor=false;
      dgSheetPick={};dgRail(ov);dgBody(ov);
    });
    row.appendChild(note);
    var b=document.createElement('button');
    b.type='button';b.className='dbtn dg-cnt-fix';
    b.textContent='Reset';
    b.title='Put the '+(d.label||id)+' style back on the '+odd.length
      +' that differ';
    b.addEventListener('click',function(e){
      e.stopPropagation();
      stdFix(odd,function(a){styleReset(a,a.style);},
        odd.length+' box'+(odd.length===1?'':'es')+' put back');
      dgRail(ov);dgBody(ov);
    });
    row.appendChild(b);
    return row;
  }
  function dgCounts(rail,ov){
    if(typeof standardise!=='function') return;
    var r=standardise();
    var host=document.createElement('div');host.className='dg-counts';
    var h=document.createElement('div');
    h.className='dg-family-name';h.textContent='no style yet';
    host.appendChild(h);
    var any=false;
    function cntRow(n,label,cls){
      var row=document.createElement('div');row.className='dg-cnt'+(cls||'');
      var nn=document.createElement('span');
      nn.className='dg-cnt-n';nn.textContent=String(n);
      var l=document.createElement('span');
      l.className='dg-cnt-l';l.textContent=label;l.title=label;
      row.appendChild(nn);row.appendChild(l);
      return row;
    }
    (r.bands||[]).forEach(function(bd){
      if(bd.boxes.length<2) return;
      any=true;
      var sug=(styleDef(bd.suggest)||{}).label||bd.suggest;
      var row=cntRow(bd.boxes.length,'at about '+Math.round(sizePt(bd.size))
        +' pt',' dg-cnt-loose');
      var b=document.createElement('button');
      b.type='button';b.className='dbtn dg-cnt-fix';
      b.textContent='Change to '+sug;
      b.title='Give all '+bd.boxes.length+' the '+sug+' style';
      b.addEventListener('click',function(e){
        e.stopPropagation();stdAdopt(bd);dgRail(ov);dgBody(ov);});
      row.appendChild(b);
      host.appendChild(row);
    });
    if(any) rail.appendChild(host);
  }
  function dgRail(ov){
    var rail=ov.querySelector('#dg-list');
    var railTop=rail.scrollTop;
    rail.innerHTML='';
    /* one survey for the rail: the loose bands at the foot, the odd-wearer
       notes under the rows */
    var std=(typeof standardise==='function')?standardise():null;
    function styleRow(id,isVar){
      var d=styleDef(id); if(!d) return;
      var b=document.createElement('button');
      b.className='dg-row'+(id===dgSel?' on':'')+(isVar?' dg-rowvar':'');
      var nm=document.createElement('span');
      nm.className='dg-name';nm.textContent=d.label||id;
      /* Navigation is navigation, not a second specimen. Rendering every
         row at its style's own size made the rail itself look broken; the
         preview belongs in Look. Colour differences remain as chips. */
      var chip=null;
      if(d.color){
        chip=document.createElement('span');
        chip.className='dg-swatch';
        chip.style.background=tokVal(d.color);
      }
      var ct=document.createElement('span');
      ct.className='dg-count';
      var n=dgFamilyWearers(id).length;
      ct.textContent=String(n);
      b.appendChild(nm);
      if(chip) b.appendChild(chip);
      /* the ground, as a second chip; the name itself is left unpainted
         here on purpose (see above) */
      if(d.bg&&d.bg!=='none'){
        var chipBg=document.createElement('span');
        chipBg.className='dg-swatch dg-swatch-bg';
        chipBg.style.background=tokVal(d.bg);
        chipBg.title='Background '+tokVal(d.bg);
        b.appendChild(chipBg);
      }
      b.appendChild(ct);
      var par=isVar?parentOf(id):'';
      b.title=(n?'Used by '+n+' box'+(n===1?'':'es'):'Not used yet')
        +(par?', a variation of '+(styleDef(par)||{}).label:'');
      b.addEventListener('click',function(){
        dgSel=id;dgMatchArm=false;dgOnlyOdd=false;dgDoor=false;
        dgRail(ov);dgBody(ov);});
      rail.appendChild(b);
      /* "N changed by hand · Match N", under the row it is about */
      var oddRow=dgOddNote(id,d,ov,std);
      if(oddRow) rail.appendChild(oddRow);
    }
    /* A family reads as a family here too. styleOrder appends, so a
       variation of Heading 1 would sit last with nothing saying what it
       varied. Each variation keeps its own row, its own board and its own
       re-stamp. dgWearers must stay an exact match on a.style: dgRestamp is
       built on it and calls applyStyleTo with the selected id, so a looser
       predicate would repaint every colour variation in its parent's
       colour the next time anyone nudged Heading 1. */
    var stylesHead=document.createElement('div');
    stylesHead.className='hd-lab';stylesHead.textContent='Text styles';
    rail.appendChild(stylesHead);
    var headAt=rail.childNodes.length;
    var listed={};
    styleOrder().forEach(function(id){
      if(listed[id]||parentOf(id)) return;
      /* The rail is a catalogue of types this deck actually uses, not a
         promise of every built-in role.  Empty Body/Caption rows made the
         left side look like a second settings menu and hid the real types. */
      var vars=variantsOf(id).filter(function(v){
        return dgWearers(v).length||v===dgSel;});
      listed[id]=1;
      variantsOf(id).forEach(function(v){listed[v]=1;});
      if(!dgFamilyWearers(id).length&&!vars.length&&id!==dgSel) return;
      styleRow(id,false);
      vars.forEach(function(v){
        styleRow(v,true);
      });
    });
    styleOrder().forEach(function(id){
      if(listed[id]) return;       /* a variation whose parent has gone */
      if(dgWearers(id).length||id===dgSel) styleRow(id,false);
    });
    if(rail.childNodes.length===headAt) rail.removeChild(stylesHead);
    /* word and paragraph styles: only the used ones, like every row on this
       rail */
    function tsRow(key,lab,n,unit){
      var b=document.createElement('button');
      b.className='dg-row'+(key===dgSel?' on':'');
      var nm=document.createElement('span');
      nm.className='dg-name';nm.textContent=lab;
      var d=tstyleDef(key.slice(3));
      b.appendChild(nm);
      if(d&&d.color){
        var chip=document.createElement('span');
        chip.className='dg-swatch';chip.style.background=tokVal(d.color);
        b.appendChild(chip);
      }
      var ct=document.createElement('span');ct.className='dg-count';
      ct.textContent=String(n);
      b.appendChild(ct);
      b.title=lab+', used by '+n+' '+unit+(n===1?'':'s');
      b.addEventListener('click',function(){
        dgSel=key;dgMatchArm=false;dgDoor=false;dgRail(ov);dgBody(ov);});
      rail.appendChild(b);
    }
    function tsList(set,prefix,title,unit){
      var head=null;
      Object.keys(set).forEach(function(id){
        var n=tstyleWearers(id);
        if(!n) return;
        if(!head){
          head=document.createElement('div');
          head.className='hd-lab';head.textContent=title;
          rail.appendChild(head);
        }
        tsRow(prefix+id,set[id].label,n,unit);
      });
    }
    tsList(TSTYLE_WORD,'ws:','Word styles','run');
    tsList(TSTYLE_PARA,'ps:','Paragraph styles','paragraph');
    /* and the things that are not text. A figure has no style registry to
       edit, but it has a position, a size and a place in the table. */
    /* Do not print a heading for a section with no rows. */
    var hd=null;
    DG_OBJ_KINDS.forEach(function(pr){
      var key='obj:'+pr[0];
      var b2=document.createElement('button');
      b2.className='dg-row'+(key===dgSel?' on':'');
      var nm2=document.createElement('span');
      nm2.className='dg-name';
      nm2.textContent=pr[1];
      var ct2=document.createElement('span');ct2.className='dg-count';
      var was=dgSel; dgSel=key;
      var n2=dgRows().length;
      dgSel=was;
      /* a kind this deck has none of is not a row. The kind being shown
         stays whatever its count, or choosing an empty kind would make its
         own row vanish. */
      if(!n2&&key!==dgSel) return;
      /* the head says "else": with no text styles above it there is no
         else, and with no rows under it there is nothing */
      if(!n2&&!dgAnyStyleWorn()) return;
      if(!hd){
        hd=document.createElement('div');
        hd.className='hd-lab';hd.textContent='Objects';
        rail.appendChild(hd);
      }
      ct2.textContent=String(n2);
      b2.appendChild(nm2);b2.appendChild(ct2);
      b2.title=pr[1]+' in this '+(kindWord(presKind(pres))||'presentation')
        +(n2?(': '+n2):': none yet');
      b2.addEventListener('click',function(){
        dgSel=key;dgView='boxes';dgMatchArm=false;dgOnlyOdd=false;
        dgDoor=false;dgRail(ov);dgBody(ov);});
      rail.appendChild(b2);
    });
    /* a heading is for a list: over a single row it is only a line between
       that row and the ones above */
    $$('.hd-lab',rail).forEach(function(h){
      var n=0,e=h.nextElementSibling;
      while(e&&!e.classList.contains('hd-lab')){
        if(e.classList.contains('dg-row')) n++;
        e=e.nextElementSibling;}
      if(n>1) return;
      if(h.previousElementSibling){h.className='cm-line';h.textContent='';}
      else h.remove();
    });
    /* the boxes wearing nothing, banded by size, after the rows, since they
       are the one thing without a row of their own */
    dgCounts(rail,ov);
    rail.scrollTop=railTop;
  }
  /* ---- the board: where a named type sits by default ------------------
     The one genuinely new idea. A style has always said how a Heading
     looks and never where it goes, so "global heading layouts" could not
     be expressed at all. x/y/w live on the same pres.styles record, so
     no new deck key and no new documentation: `styles` is already "this
     deck's overrides of the named text types". */
  /* ---- The board shows the real boxes ----
     The board shows every box that wears the style and, when asked,
     everything else on those slides, one colour per kind, so "will my
     heading land on the figure" is answered by looking rather than by
     applying and undoing. It starts focused on the selected style, and Show
     other objects is directly above the canvas when overlap context is
     useful. */
  var dgShowOthers=false;
  var DG_KIND_COL={text:'#6b9bff',cell:'#f0a848',image:'#a586e8',
    rect:'#46a892',table:'#e0a5c6',flip:'#39a9c0',arrow:'#ff6b57',
    line:'#ff6b57',draw:'#ff6b57',chart:'#7fd7c0'};
  /* the key uses the user's word for each kind, not the model's ("cell") */
  var DG_KIND_WORD={text:'other text',cell:'figure',image:'picture',
    rect:'shape',table:'table',flip:'flip book',arrow:'arrow',line:'line',
    draw:'drawing',chart:'chart',web:'web page',code:'code box',
    html:'HTML box'};
  function dgKindCol(a){
    return (a&&DG_KIND_COL[a.k])||'#8aa0b0';
  }
  function dgBoardSlides(){
    var out=[];
    (pres.slides||[]).forEach(function(sl,si){
      if(dgPickedAny()&&!dgSheetPick[si]) return;
      out.push({sl:sl,si:si});
    });
    return out;
  }
  function dgBoardWords(b,a,def){
    var st=def||((a.style&&typeof styleDef==='function')
      ?styleDef(a.style):null)||{};
    var words=String(a.text||'').replace(/\s+/g,' ').trim();
    var t=document.createElement('span');
    t.className='dg-realtx';
    t.textContent=words||annotLabel(a);
    if(!words) t.classList.add('dg-realempty');
    var size=a.size||st.size||2.6;
    t.style.fontSize=size.toFixed(2)+'cqh';
    var col=a.color||st.color;
    t.style.color=tokVal(col||'@ink');
    var fam=a.font||st.font;
    if(fam) t.style.fontFamily=fontCss(fam);
    if(a.b||st.b) t.style.fontWeight='700';
    if(a.i||st.i) t.style.fontStyle='italic';
    t.style.textAlign=a.align||st.align||'left';
    b.appendChild(t);
  }
  function dgGhostsFor(board,id){
    $$('.dg-real,.dg-other',board).forEach(function(n){n.remove();});
    /* The board marks each wearer of the style as keeping to it or not,
       using the same predicate as the Fix-mismatched-text screen, read once
       per repaint. */
    var def=(typeof styleDef==='function')?styleDef(id):null;
    var off=0;
    /* One set of words per place. The first box at a place carries the
       words and the rest are outlines, so many headings at the same spot
       do not draw on top of each other. */
    var wordsAt={};
    dgBoardSlides().forEach(function(e){
      (e.sl.annots||[]).forEach(function(a){
        if(!a||a.hide) return;
        var mine=(a.k==='text'&&dgInFamily(a.style,id));
        if(!mine&&!dgShowOthers) return;
        var own=mine&&a.style!==id?styleDef(a.style):def;
        var bad=!!(mine&&own&&typeof stdMatchesStyle==='function'
          &&!stdMatchesStyle(a,own));
        if(bad) off++;
        var b=document.createElement('div');
        b.className=(mine?'dg-real':'dg-other')+(bad?' dg-off':'');
        /* An arrow has endpoints, not a box. Use the same bounding box the
           outline sheet draws its proxies from. */
        var gx=a.x||0,gy=a.y||0,gw=a.w||10,gh=a.h||6;
        if(a.anch){var pb=dgBox(a);gx=pb.x;gy=pb.y;}
        if(a.k==='arrow'&&typeof arrowEnds==='function'){
          var ae=arrowEnds(null,e.sl,a,0);
          var axs=[ae.x1,ae.x2],ays=[ae.y1,ae.y2];
          if(typeof arrowMids==='function')
            arrowMids(a).forEach(function(m){axs.push(m[0]);ays.push(m[1]);});
          gx=Math.min.apply(null,axs);gy=Math.min.apply(null,ays);
          gw=Math.max.apply(null,axs)-gx;gh=Math.max.apply(null,ays)-gy;
          if(!isFinite(gx)||!isFinite(gy)||!isFinite(gw)||!isFinite(gh)) return;
        }
        b.style.left=gx+'%';
        b.style.top=gy+'%';
        b.style.width=Math.max(1.5,gw)+'%';
        b.style.height=Math.max(1.5,gh)+'%';
        /* a text box has no height of its own: the words give it one,
           or a big heading is cut in half */
        if(a.k==='text'&&!a.h){b.style.minHeight=b.style.height;
          b.style.height='auto';}
        b.style.borderColor=mine?'':dgKindCol(a);
        /* The words, in the box. Each text box carries its own words at its
           own size (container-query units, so 2.6% of the page height is
           2.6cqh of the board), in its colour, face, weight and slant, as
           the Fix-mismatched-text chips do. Other text is drawn faint so the
           board reads as the slide it is. */
        var at=(mine?'m':'o')+a.k+':'+dgPlaceKey(a);
        if(a.k==='text'){
          dgBoardWords(b,a,mine?def:null);
          /* fourteen boxes on one place: only the first shows its words
             and tint (the rest, filled, made a solid block over them), and
             the rest keep their words unseen so their edges line up */
          if(wordsAt[at]) b.classList.add('dg-again');
          wordsAt[at]=1;
        }
        /* Hovering an object shows an information bubble such as "chart
           from slide 7", and clicking it goes to that slide (or lists them
           when there are several). A title attribute waits a second and
           cannot be clicked, so the board has a real bubble (see
           dgBoard). */
        b.dataset.si=e.si;
        b.dataset.what=(mine?((styleDef(id)||{}).label||id):annotLabel(a))
          +', slide '+slideNo(e.si)
          +(bad?', no longer matches this style':'');
        board.appendChild(b);
      });
    });
    /* and say so in words as well as in weight, because a board you have
       to compare box-borders across is not an answer */
    var note=board.parentNode
      &&board.parentNode.querySelector('.dg-offnote');
    if(note){
      note.textContent=off
        ?(off+' of these no longer match the style')
        :'';
      note.hidden=!off;
    }
  }
  /* ---- The looks this type comes in ----
     The ready-made looks were only drawn in the Text-styles dropdown, which
     needs a box selected. Here they are on the type's own page: the
     variations that exist, then the ones you could make, each a specimen of
     what it would look like on this deck. A variation is a type in its own
     right, so making one puts a row in the rail and you swap by choosing
     it. */
  function dgLooks(host,id,ov){
    /* only a BASE type has variations; a variation is one */
    if(typeof variantsOf!=='function'||typeof parentOf!=='function') return;
    if(parentOf(id)) return;
    var have=variantsOf(id)||[];
    var offer=(typeof PRESET_LOOKS!=='undefined'?PRESET_LOOKS:[])
      .filter(function(look){
        if(typeof presetVariantOf==='function'&&presetVariantOf(id,look))
          return false;
        if(look.id==='by-section'
           &&!(pres.sections&&Object.keys(pres.sections).length)) return false;
        return true;
      });
    if(!have.length&&!offer.length) return;
    var wrap=document.createElement('div');
    wrap.className='dg-looks';
    if(have.length){
      var lab=document.createElement('span');
      lab.className='dg-lookslab';lab.textContent='Variations';
      wrap.appendChild(lab);
    }
    have.forEach(function(v){
      var b=document.createElement('button');
      b.className='dbtn dg-look on';
      b.textContent=(d0(v).label||v);
      dgSpecimen(b,v);
      b.title='Go to this variation';
      b.addEventListener('click',function(){
        dgSel=v;dgMatchArm=false;dgRail(ov);dgBody(ov);});
      wrap.appendChild(b);
    });
    /* Which one a new slide gets. A layout's slots name the base type, so
       without this a variation used everywhere would still leave the next
       new slide on the plain parent. */
    if(have.length){
      var now=(pres.slot&&pres.slot[id])||id;
      var pick=document.createElement('select');
      pick.className='dg-slotpick';
      [id].concat(have).forEach(function(v){
        var o=document.createElement('option');
        o.value=v;o.textContent=(d0(v).label||v);
        if(v===now) o.selected=true;
        pick.appendChild(o);
      });
      pick.title='The '+(d0(id).label||id)+' style that new slides use';
      pick.addEventListener('change',function(){
        pres.slot=pres.slot||{};
        if(pick.value===id) delete pres.slot[id];
        else pres.slot[id]=pick.value;
        if(!Object.keys(pres.slot).length) delete pres.slot;
        markDirty();
        toast('New slides get '+(d0(pick.value).label||pick.value));
      });
      var pl=document.createElement('span');
      pl.className='dg-lookslab';pl.textContent='New slides use';
      wrap.appendChild(pl);
      wrap.appendChild(pick);
    }
    var offers=null;
    if(offer.length){
      var more=document.createElement('details');
      more.className='dg-lookmore';
      var sum=document.createElement('summary');
      sum.className='dbtn dg-lookadd';sum.textContent='Add variation';
      sum.setAttribute('role','button');
      sum.setAttribute('aria-expanded','false');
      more.appendChild(sum);
      offers=document.createElement('div');offers.className='dg-lookoffers';
      more.appendChild(offers);wrap.appendChild(more);
      more.addEventListener('toggle',function(){
        sum.setAttribute('aria-expanded',more.open?'true':'false');});
    }
    offer.forEach(function(look){
      var b=document.createElement('button');
      b.className='dbtn dg-look';
      b.textContent=look.label;
      /* a specimen of what it would be: the parent's face and size with
         the look's own colours over it, resolved against this deck */
      var d=d0(id),dd=look.delta;
      b.style.fontWeight=(dd.b===0?0:(dd.b||d.b))?'700':'400';
      if(d.i) b.style.fontStyle='italic';
      if(d.font) b.style.fontFamily=fontCss(d.font);
      var col=tokVal(dd.color||d.color||'');
      if(col) b.style.color=col;
      if(dd.bg&&dd.bg!=='none') b.style.background=tokVal(dd.bg);
      if(dd.bdc&&dd.bdc!=='none') b.style.borderColor=tokVal(dd.bdc);
      b.title='Make “'+look.label+'” a style: '+look.note;
      b.addEventListener('click',function(){
        if(typeof ensurePresetLook!=='function') return;
        var vid=ensurePresetLook(id,look);
        if(!vid){toast('Could not make that variation');return;}
        markDirty();
        dgSel=vid;dgMatchArm=false;dgRail(ov);dgBody(ov);
      });
      offers.appendChild(b);
    });
    host.appendChild(wrap);
  }
  function d0(id){return styleDef(id)||{};}
  function dgBoard(host,id){
    var board=document.createElement('div');
    board.className='dg-board';
    var page=pageOf();
    board.style.aspectRatio=(page.mm[0]/page.mm[1]).toFixed(4);
    /* No dashed rectangle. A "default place" for a type, stamped onto every
       box in the deck by Apply, would overwrite real decisions: a Heading 1
       on a section divider and a Heading 1 over two panels share no correct
       position. The board shows where these boxes are. */
    host.appendChild(board);
    /* the count in words, beside the board. Appended to the same host
       before the ghosts are drawn, because dgGhostsFor writes into it and
       looks for it as a sibling of the board. */
    var offnote=document.createElement('div');
    offnote.className='dg-offnote';offnote.hidden=true;
    host.appendChild(offnote);
    dgGhostsFor(board,id);
    /* One bubble for the whole board, moved and filled on hover -- a
       node per object would be hundreds of them on a real deck. Every
       object under the pointer is named, because "which of these am I
       pointing at" is exactly the question a board of overlapping
       rectangles raises, and each name is a button to its slide. */
    var bub=document.createElement('div');
    bub.className='dg-bub';bub.hidden=true;
    host.appendChild(bub);
    board.addEventListener('mousemove',function(ev){
      var r=board.getBoundingClientRect();
      var hits=$$('.dg-real,.dg-other',board).filter(function(n){
        var q=n.getBoundingClientRect();
        return ev.clientX>=q.left&&ev.clientX<=q.right
          &&ev.clientY>=q.top&&ev.clientY<=q.bottom;
      });
      if(!hits.length){bub.hidden=true;return;}
      bub.innerHTML='';
      hits.slice(0,8).forEach(function(n){
        var line=document.createElement('button');
        line.className='dg-bubline';
        line.textContent=n.dataset.what||'';
        line.addEventListener('click',function(e2){
          e2.stopPropagation();dgClose();go(+n.dataset.si||0);});
        bub.appendChild(line);
      });
      if(hits.length>8){
        var more=document.createElement('span');
        more.className='dg-bubmore';
        more.textContent='and '+(hits.length-8)+' more here';
        bub.appendChild(more);
      }
      bub.hidden=false;
      var bw=bub.offsetWidth||160;
      bub.style.left=Math.max(0,Math.min(r.width-bw,
        ev.clientX-r.left+12))+'px';
      bub.style.top=Math.max(0,ev.clientY-r.top+14)+'px';
    });
    board.addEventListener('mouseleave',function(){bub.hidden=true;});
    /* the key, and the switch that turns the rest of the page on */
    var key=document.createElement('div');key.className='dg-key';
    /* the same switch as the sheet column's Outlines, in the same shape */
    var ck=document.createElement('button');
    ck.type='button';ck.className='dbtn dg-b dg-keyck';
    function ckPaint(){
      ck.setAttribute('aria-pressed',dgShowOthers?'true':'false');
      ck.innerHTML=bic('eye')+' Show other objects';
    }
    ckPaint();
    ck.addEventListener('click',function(e){
      e.stopPropagation();
      dgShowOthers=!dgShowOthers;
      ckPaint();
      dgGhostsFor(board,id);
      dgKeyList(key,id);
    });
    ck.title='Show everything else on the slides too';
    key.appendChild(ck);
    dgKeyList(key,id);
    /* The board can fill a laptop-height viewport. Put its controls first,
       so the way to reveal context is never hidden below the canvas. */
    host.insertBefore(key,board);

  }
  function dgSectionHead(host,text,sub){
    var h=document.createElement('div');
    h.className='dg-h';h.textContent=text;
    host.appendChild(h);
    if(sub){
      var p=document.createElement('p');
      p.className='dg-sub';p.textContent=sub;
      host.appendChild(p);
    }
  }
  /* the slides can narrow the list, where there is more than one */
  function dgSheetOn(){return dgSheetOpen&&pres.slides.length>1;}
  function dgSheetButton(ov){
    var b=document.createElement('button');
    b.type='button';b.className='dbtn dg-sheet-toggle';
    b.setAttribute('aria-pressed',dgSheetOpen?'true':'false');
    b.innerHTML=bic('present')+' Slides'
      +(dgPickedAny()?' ('+dgPickedCount()+')':'');
    b.title='Show slide thumbnails to filter this view';
    b.addEventListener('click',function(){
      dgSheetOpen=!dgSheetOpen;dgBodyKeep(ov);});
    return b;
  }
  function dgTabs(body,ov){
    var nav=document.createElement('div');nav.className='dg-navrow';
    var tabs=document.createElement('div');
    tabs.className='dg-tabs';tabs.setAttribute('role','tablist');
    [['look','Appearance'],['place','Placement'],
     ['boxes','Individual boxes']].forEach(function(pr){
      var b=document.createElement('button');
      b.type='button';b.className='dbtn dg-tab';b.textContent=pr[1];
      b.setAttribute('role','tab');
      b.setAttribute('aria-selected',(dgView===pr[0]).toString());
      b.addEventListener('click',function(){
        dgView=pr[0];dgBodyKeep(ov);});
      tabs.appendChild(b);
    });
    nav.appendChild(tabs);
    if(dgView!=='look'&&pres.slides.length>1) nav.appendChild(dgSheetButton(ov));
    body.appendChild(nav);
  }
  function dgSample(wear){
    for(var i=0;i<wear.length;i++){
      var t=String(wear[i].a.text||'').replace(/\{fig[^}]*\}/g,'1')
        .replace(/\s+/g,' ').trim();
      if(t) return t.slice(0,90);
    }
    return '';
  }
  function dgBody(ov){
    if(!ov) return;
    var body=ov.querySelector('#dg-body');
    body.innerHTML='';
    body.className='dg-body';
    var sheetcol=ov.querySelector('#dg-sheetcol');
    if(sheetcol){sheetcol.innerHTML='';sheetcol.hidden=true;}
    if(dgIsTs()){dgTsBody(body,ov);return;}
    var id=dgSel,d=styleDef(id);
    /* an object kind has no look to edit: it has a table */
    if(dgIsObj()){
      /* a deck with nothing to standardise says so, rather than showing an
         empty table and dead buttons */
      if(!dgRows().length&&!dgAnyStyleWorn()){
        body.innerHTML='<div class="selpane-empty">Nothing here yet. Add '
          +'text, pictures or tables to the slides first.</div>';
        return;
      }
      var objHead=document.createElement('div');objHead.className='dg-viewhead';
      dgSectionHead(objHead,dgKindLabel()+' in this '
        +(kindWord(presKind(pres))||'presentation'));
      if(pres.slides.length>1) objHead.appendChild(dgSheetButton(ov));
      body.appendChild(objHead);
      body.className='dg-body dg-view-boxes';
      dgTable(body,ov);
      if(dgSheetOn()){
        if(sheetcol) sheetcol.hidden=false;
        dgSheet(body,ov);
      }
      return;
    }
    if(!d){body.innerHTML='<div class="selpane-empty">Pick a style on the '
      +'left.</div>';return;}
    /* what this deck changes of it, for the controls below to write to */
    var rec=(pres.styles&&pres.styles[id])||{};
    var wear=dgFamilyWearers(id);

    /* ---- how it looks ----
       One line of prose for the whole screen. Every control below says what
       it is by being what it is. */
    dgSectionHead(body,d.label||id);
    dgTabs(body,ov);
    body.className='dg-body dg-view-'+dgView;
    /* One question at a time. Look, Position and the individual Boxes keep
       their controls and model; the tabs only decide which is in view. */
    var top=document.createElement('div');top.className='dg-top';
    var left=document.createElement('div');left.className='dg-typecol';
    var right=document.createElement('div');right.className='dg-placecol';
    left.hidden=dgView!=='look';right.hidden=dgView!=='place';
    top.appendChild(left);top.appendChild(right);
    body.appendChild(top);
    var spec=document.createElement('div');
    spec.className='dg-spec';
    /* the presentation's own words, where a box has some */
    spec.textContent=dgSample(wear)
      ||'The quick brown fox jumps over the lazy dog';
    dgSpecimen(spec,id);
    /* on the deck's actual page colour, so a specimen reads the way the
       slide will */
    spec.style.background=deckPageBg();
    if(!d.color) spec.style.color=tokVal('@ink');
    left.appendChild(spec);
    dgLooks(left,id,ov);

    var row=document.createElement('div');row.className='dg-ctrls';
    /* Clusters, not one long row. Each group is a box with its name on it,
       as a ribbon run is. */
    var cur_=null;
    function grp(name){
      var g=document.createElement('div');g.className='dg-grp';
      g.dataset.group=name.toLowerCase()||'reset';
      var lb=document.createElement('span');
      lb.className='dg-grplab';lb.textContent=name;
      g.appendChild(lb);
      row.appendChild(g);cur_=g;
      return g;
    }
    function ctl(label,title,on,fn){
      var b=document.createElement('button');
      b.className='dbtn dg-b';b.textContent=label;b.title=title;
      if(on!=null) b.setAttribute('aria-pressed',on?'true':'false');
      b.addEventListener('click',function(){
        dgRestamp(id,function(){fn();dgStylePut(id,rec);});
        markDirty();refresh();dgRail(ov);dgBody(ov);});
      (cur_||row).appendChild(b);
      return b;
    }
    grp('Size');
    ctl('−','Smaller',null,function(){
      rec.size=sizeClamp(Math.round(((d.size||2.6)-0.2)*10)/10);});
    /* a number you can type, between the steppers, since a readout is not a
       property */
    var sz=document.createElement('span');
    sz.className='dg-size';
    var typePct=d.size||2.6;
    var szIn=document.createElement('input');
    szIn.type='number';szIn.className='dgt-n dg-sizein';
    szIn.step='1';szIn.min='4';szIn.max='200';
    szIn.value=String(Math.round(sizePt(typePct)));
    szIn.setAttribute('aria-label','Text size in points');
    szIn.title='Text size, in points';
    szIn.addEventListener('keydown',function(e){
      keysHeld(e,true);
      if(e.key==='Enter'){e.preventDefault();szIn.blur();}
    });
    szIn.addEventListener('change',function(){
      var pt=parseFloat(szIn.value);
      if(!isFinite(pt)||pt<=0) return;
      dgRestamp(id,function(){
        rec.size=sizeClamp(Math.round(ptSize(pt)*100)/100);
        dgStylePut(id,rec);
      });
      markDirty();refresh();dgRail(ov);dgBody(ov);
    });
    sz.appendChild(szIn);
    var szU=document.createElement('span');szU.textContent=' pt';
    sz.appendChild(szU);
    (cur_||row).appendChild(sz);
    ctl('+','Bigger',null,function(){
      rec.size=sizeClamp(Math.round(((d.size||2.6)+0.2)*10)/10);});
    grp('Emphasis');
    ctl('B','Bold',!!d.b,function(){
      if(d.b) rec.b=0; else rec.b=1;});
    ctl('I','Italic',!!d.i,function(){
      if(d.i) rec.i=0; else rec.i=1;});
    grp('Alignment');
    ['left','center','right'].forEach(function(al){
      ctl(al==='left'?'←':al==='right'?'→':'↔',
        'Align '+al,(d.align||'left')===al,function(){rec.align=al;});
    });
    /* ---- Everything a style is ----
       The typeface, then three colours, each writing the same override
       record the size and weight do. */
    grp('Typeface');
    var fsel=document.createElement('select');
    fsel.className='dg-font';
    fsel.title='The font of every box with this style';
    [['','Default face'],['sans','Sans'],['serif','Serif'],
     ['mono','Mono'],['system','System'],['hand','Handwritten']]
      .forEach(function(pr){
        var o=document.createElement('option');
        o.value=pr[0];o.textContent=pr[1];
        if((d.font||'')===pr[0]) o.selected=true;
        fsel.appendChild(o);
      });
    fsel.addEventListener('change',function(){
      dgRestamp(id,function(){
        if(fsel.value) rec.font=fsel.value; else delete rec.font;
        dgStylePut(id,rec);});
      markDirty();refresh();dgRail(ov);dgBody(ov);
    });
    (cur_||row).appendChild(fsel);
    grp('Colours');
    function dgCol(key,label,fallback,none){
      var wrap=document.createElement('span');wrap.className='dg-colw';
      var lb=document.createElement('span');
      lb.className='dg-collab';lb.textContent=label;
      wrap.appendChild(lb);
      var ci=document.createElement('input');
      ci.type='color';ci.className='dg-col';
      var v=d[key];
      var rv=tokVal(v);   /* what a deck colour resolves to */
      ci.value=(v&&v!=='none'&&/^#[0-9a-f]{6}$/i.test(rv))?rv:fallback;
      ci.title=label;
      /* the boxes are held as they were when the colour began to move,
         so a colour passed over on the way takes none of them */
      var held=null,was=[key in rec,rec[key]];
      ci.addEventListener('input',function(){
        if(!held) held=styleHold([id]);
        rec[key]=ci.value;dgStylePut(id,rec);
        held.apply();markDirty();refresh();});
      ci.addEventListener('change',function(){dgRail(ov);dgBody(ov);});
      /* the picker closed without Apply puts the colour back */
      ci.addEventListener('cancel',function(){
        if(was[0]) rec[key]=was[1]; else delete rec[key];
        dgStylePut(id,rec);
        if(held) held.apply();
        markDirty();refresh();dgRail(ov);dgBody(ov);
      });
      wrap.appendChild(ci);
      if(none){
        var nb=document.createElement('button');
        nb.className='dbtn dg-b';nb.textContent=none;
        nb.title='No '+label.toLowerCase();
        nb.setAttribute('aria-pressed',(v==='none').toString());
        nb.addEventListener('click',function(){
          dgRestamp(id,function(){
            if(v==='none') delete rec[key]; else rec[key]='none';
            dgStylePut(id,rec);});
          markDirty();refresh();dgRail(ov);dgBody(ov);
        });
        wrap.appendChild(nb);
      }
      return wrap;
    }
    var cg=cur_;
    /* the format bar's words, as the menu's editor says them */
    cg.appendChild(dgCol('color','Text','#e6eef5',''));
    cg.appendChild(dgCol('bg','Fill','#16273a','None'));
    cg.appendChild(dgCol('bdc','Border','#8aa0b0','None'));
    grp('');
    var rst=document.createElement('button');
    rst.className='dbtn dg-b';rst.textContent='Reset appearance';
    rst.title='Back to how this style started';
    rst.addEventListener('click',function(){
      dgRestamp(id,function(){
        var st=deckStyles();
        var keep={};
        ['x','y','w'].forEach(function(k){
          if(st[id]&&st[id][k]!=null) keep[k]=st[id][k];});
        dgStylePut(id,keep);
      });
      markDirty();refresh();dgRail(ov);dgBody(ov);
    });
    (cur_||row).appendChild(rst);
    left.appendChild(row);

    /* the bubble is placed against the board's own box, so the board
       needs a positioned parent of its own, not the column with a
       label above it */
    var boardWrap=document.createElement('div');
    boardWrap.className='dg-boardwrap';
    right.appendChild(boardWrap);
    dgBoard(boardWrap,id);
    /* the put, scoped: everywhere stays the default, but "these headings,
       in this section" is also available, and a numeric range covers the
       rest */
    var putRow=document.createElement('div');
    putRow.className='dg-putrow';
    /* ---- Apply to what is selected ----
       The button reads the selection, in the order you would say it: the
       boxes you ticked, or failing that the slides you picked, or failing
       that all of them. */
    var pickMode=function(){
      var ticked=wear.filter(function(w){
        return dgMarked[w.s+':'+w.i];});
      if(ticked.length) return {ws:ticked,how:'ticked'};
      if(dgPickedAny()) return {ws:wear.filter(function(w){
        return dgSheetPick[w.s];}),how:'picked'};
      return {ws:wear,how:'all'};
    };
    var inScope=function(){return pickMode().ws;};
    var put=document.createElement('button');
    put.className='dbtn primary dg-put';
    function putWhat(){
      var m=pickMode();
      if(m.how==='ticked') return m.ws.length+' ticked box'
        +(m.ws.length===1?'':'es');
      if(m.how==='picked') return m.ws.length+' box'
        +(m.ws.length===1?'':'es')+' on the '+dgPickedCount()
        +' slide'+(dgPickedCount()===1?'':'s')+' you picked';
      return (m.ws.length>1?'all ':'')+m.ws.length+' box'
        +(m.ws.length===1?'':'es');
    }
    function putSync(){
      var m=pickMode(),ws=m.ws;
      /* a zero-target command was the biggest button on the surface
         (JVUX-10): a zero-target command is an empty state, not a call
         to action */
      /* the button says "Apply to all" */
      /* The target is a group you picked on the board. With nothing picked
         there is nothing to match to, and the button says which half is
         missing rather than going grey for two different reasons. */
      var tgt=dgPickedPlace(id);
      var others=tgt
        ?ws.filter(function(w){return dgPlaceKey(w.a)!==tgt.key;}):[];
      put.innerHTML=!ws.length
        ?(m.how==='all'
          ?'No boxes use this style'
          :'None of what you selected uses this style')
        :(!tgt
          ?'Pick a place above to match'
          :(others.length
            ?(bic('align')+' Move the other '+others.length+' box'
              +(others.length===1?'':'es')+' here')
            :'Every box is in this place already'));
      put.classList.toggle('primary',!!others.length);
      put.disabled=!others.length;
      put.title=others.length?(m.how==='all'?'Tick rows to move fewer':'')
        :(ws.length&&!tgt?'Click a group above first':'');
    }
    put.addEventListener('click',function(){
      var tgt=dgPickedPlace(id); if(!tgt) return;
      var n=0;
      inScope().forEach(function(w){
        if(dgPlaceKey(w.a)===tgt.key) return;
        w.a.x=tgt.a.x;w.a.y=tgt.a.y;
        if(tgt.a.w!=null) w.a.w=tgt.a.w;
        /* an anchored box measures from its anchor, so a moved box takes
           the one its new place has or it lands somewhere else */
        if(tgt.a.anch) w.a.anch=tgt.a.anch; else delete w.a.anch;
        n++;
      });
      if(!n) return;
      markDirty();refresh();renderFilm();dgBodyKeep(ov);
      toast(n+' '+(d.label||id)+' box'+(n===1?'':'es')+' moved');
    });
    putRow.appendChild(put);
    putSync();
    right.appendChild(putRow);

    if(dgView==='boxes') dgTable(body,ov);
    if((dgView==='place'||dgView==='boxes')&&dgSheetOn()){
      if(sheetcol) sheetcol.hidden=false;
      dgSheet(body,ov);
    }
  }
  function openDesign(){
    dgClose();
    var ov=document.createElement('div');
    ov.className='deck-design';ov.id='deck-design';
    ov.setAttribute('role','dialog');
    ov.setAttribute('aria-label','Style system');
    ov.innerHTML='<div class="dh-head">'
      +'<span class="dh-t">Style system of “'+esc(pres.name||'Untitled')
      +'”</span><span class="deck-spring"></span>'
      /* the screen whose job is "what is the standard" needs a way to pick
         one */
      +'<button class="dbtn" id="dg-sets">'+bic('styles')
      +' Style sets</button>'
      +'<button class="dbtn" id="dg-check">'+bic('scope')
      +' Check consistency</button>'
      +'<button class="dbtn" id="dg-close">'+bic('exit')+' Close</button>'
      +'</div><div class="dg-main">'
      +'<div class="dg-rail" id="dg-list"></div>'
      +'<div class="dg-body" id="dg-body"></div>'
      /* The slides go down the side, in one column wide enough for their
         words to be read. */
      +'<div class="dg-sheetcol" id="dg-sheetcol"></div></div>';
    /* The page's colour rides onto the screen. It is mounted on body,
       outside .deck where --page-bg is set, so without this the board
       would fall to its fallback and in Light draw the slide's white words
       on a white board. */
    try{ov.style.setProperty('--page-bg',
      getComputedStyle(deckEl).getPropertyValue('--page-bg')||deckPageBg());
    }catch(err){}
    /* what a variation is, behind this screen's "?" */
    var dgt=ov.querySelector('.dh-t');
    if(dgt) dgt.parentNode.insertBefore(qBtn('A variation follows its parent '
      +'style, such as Title, in everything '
      +'you did not change.\n\nWhat you set by hand on a box stays. Reset '
      +'puts the style back.\n\nCheck consistency finds boxes that differ '
      +'from their style.',
      'Style system'),dgt.nextSibling);
    document.body.appendChild(ov);
    ov.querySelector('#dg-close').addEventListener('click',dgClose);
    /* The button opens the same picker as the ribbon's Style sets button.
       The picker is a dialog over the editor, not over this screen. */
    /* The click that opens the next surface must not reach the overlay
       owner's outside-click handler, which would close it at the same
       instant. */
    /* The screen stays open. The picker opens above the screen (it is at a
       lower z-index otherwise), and the screen redraws when the picker
       closes, wearing what was picked. */
    ov.querySelector('#dg-sets').addEventListener('click',function(e){
      e.stopPropagation();
      if(typeof window.SemDeckStyleSets==='function')
        window.SemDeckStyleSets(function(){
          var o2=$('#deck-design');
          if(o2){dgRail(o2);dgBody(o2);}
        });
    });
    ov.querySelector('#dg-check').addEventListener('click',function(e){
      /* the drift check stays where it is: this surface says what the
         standard is, that pane says who is not keeping to it, and one
         doing both would be a screen answering two questions */
      e.stopPropagation();
      dgClose();
      var b=$('#dsg-std');
      if(b) b.click();
    });
    document.addEventListener('keydown',dgKey,true);
    /* nothing ticked, picked or filtered is carried over from last time:
       the boxes it pointed at may be others by now */
    dgMarked={};dgSheetPick={};dgPlacePick='';dgOnlyOdd=false;
    dgMatchArm=false;
    dgDoor=!!dgWant;
    if(dgWant){dgSel=dgWant;dgWant='';}
    else if(!dgListed(dgSel)) dgSel=dgFirst();
    dgRail(ov);dgBody(ov);
  }
  window.SemDeckDesign=openDesign;
  /* the Style system, open at one row ('ws:em', 'ps:h1', a type) */
  function openDesignAt(key){
    dgWant=key;dgView='look';
    openDesign();
  }
  /* A slide's thumbnail is the shape of its page. A strip of slides can
     hold an A0 portrait beside a 16:9, so the box takes its shape from the
     slide and the sizes inside it from that box's height: `h`, or without
     one the strip's, whose width stays fixed, as a printed contact sheet's
     would. */
  function miniOf(s,h){
    var pg=pageOf(s),d=miniAt(h||miniHOf(s),s);
    if(pg.id!=='16x9') d.style.aspectRatio=pg.aw+' / '+pg.ah;
    return d;
  }
  /* how high the strip draws a slide, in the shape of its page */
  function miniHOf(s){
    var pg=pageOf(s);
    return pg.id==='16x9'?miniHNow:Math.round(miniHNow*MINI_AR*pg.ah/pg.aw);
  }
  /* a slide drawn for a box `h` px high. The words and lines of a drawing
     are px, so one drawn for the strip has the wrong size in any other box */
  function miniAt(h,s){
    var keep=miniHNow;miniHNow=h;
    try{return miniDiagram(s);}finally{miniHNow=keep;}
  }
  function miniDiagram(s){
    var d=document.createElement('span');
    d.className='mini-diagram free';
    if(!s) return d;
    if((pres.slides||[]).indexOf(s)>=0) paintSlide=s;
    /* the slide's own background, so a recoloured slide reads as one, and
       the deck's, resolved the one way (pageBgOf), so a light deck reads
       light in the strip */
    if(typeof pageBgOf==='function') d.style.background=pageBgOf(s);
    else if(s.bg) d.style.background=tokVal(s.bg);
    if(fpPageOf(s)) fpPut(d,fpPageOf(s),miniHNow/SW_REF_H,1);
    /* A thumbnail is a scale model of its slide, so it is its own colour
       context: the deck's tokens (--tk-ink is written on the canvas slide
       alone) and lit for its own page (the strip would otherwise take
       .page-light from whichever slide is current). */
    slideContext(d,s);
    /* what the slide master puts behind it */
    var ms=mastSynth(mastOf(s));
    if(ms){
      var md=miniDiagram(ms);
      md.className='mini-mast';md.removeAttribute('style');
      d.appendChild(md);
    }
    var annots=stpArrives(s).annots||[];
    if(s.layout!=='title'&&!annots.length){
      var e=document.createElement('span');
      e.className='mini-pane empty';
      d.appendChild(e);
      return d;
    }
    if(s.layout==='title'){
      /* a title's references as the slide draws them */
      miniText(d,titleProps(s,'t'),s.title?figSubst(s.title,null):'Title','is-t',true);
      miniText(d,titleProps(s,'s'),s.sub?figSubst(s.sub,null):'','is-s',true);
    }
    /* arrows go last so they sit on top, exactly as on the canvas */
    var arrows=[];
    annots.forEach(function(a,i){
      if(!a||a.hide||(a.priv&&mode==='view'&&!privCtx)) return;
      if(a.k==='arrow'){arrows.push(a);return;}
      /* the slot's outline shows its shape in a thumbnail; its semantic
         label is not ghost copy on the miniature either */
      /* a logbook page's running text, its share of it */
      if(a.k==='text'&&a.flow&&typeof isLogbook==='function'&&isLogbook()){
        miniLbPage(d,a,s);return;}
      if(isShapeText(a)){miniShape(d,a,s);return;}
      if(a.k==='text'){
        /* a formula box as it reads ("E = mc²"), not its source */
        /* (a template's prompt, faint, as on the slide: 00 phOf) */
        miniText(d,a,a.ph===2?String(a.text||''):a.ph?'':a.maths?texPlain(String(a.text||'')
          .replace(/^\s*\$\$?/,'').replace(/\$\$?\s*$/,'')):miniTok(a),
          a.ph?'is-ph':'');return;}
      /* a code box, coloured, in its theme's fill; its height is its
         lines, so the box is as tall as they are */
      if(a.k==='code'){miniCode(d,a);return;}
      /* an HTML box, as a picture of the HTML it renders */
      if(a.k==='html'){miniHtml(d,a,s);return;}
      if(a.k==='image'){
        var bx=miniBox(d,a,'is-img');
        var psrc=picSrc(a,s);
        if(psrc){
          var im=document.createElement('img');
          im.src=psrc;im.alt='';im.loading='lazy';im.draggable=false;
          pfxMini(im,a,s);
          im.setAttribute('aria-hidden','true');   /* decorative */
          if(a.crop) bx.classList.add('is-crop');
          /* resized freely, it takes its box's shape, as on the canvas */
          if(a.stretch) bx.classList.add('is-stretch');
          /* a finished crop is a window; the thumbnail shows it */
          if(a.win&&a.win.w>0&&a.win.h>0){
            bx.classList.add('is-win');
            im.style.width=(10000/a.win.w).toFixed(2)+'%';
            im.style.height=(10000/a.win.h).toFixed(2)+'%';
            im.style.left=(-(a.win.x||0)*100/a.win.w).toFixed(2)+'%';
            im.style.top=(-(a.win.y||0)*100/a.win.h).toFixed(2)+'%';
            /* the window's wrapper wears the crop's shape, as the
               canvas's .an-imgwin does */
            var iw=document.createElement('span');iw.className='mini-imgwin';
            applyCrop(iw,a);iw.appendChild(im);bx.appendChild(iw);
          } else {
            /* the trim and the shape, cut with the canvas's own clip */
            applyCrop(im,a);bx.appendChild(im);
          }
          /* its looks and its shadow, as the canvas casts it */
          olkMini(bx,a,s);
        }
        return;
      }
      if(a.k==='flip'){
        /* the thumbnail shows the frame the slide rests on, which is the
           one the strip is an index to. Without a branch here a flip book
           is invisible in the film strip and every slide holding one
           looks empty (the lesson miniDiagram was rewritten for). */
        var bf=miniBox(d,a,'is-flip');
        var ff=flipFrames(a)[a.at||0];
        if(ff&&ff.src){
          var fim2=document.createElement('img');
          fim2.src=ff.src;fim2.alt='';fim2.loading='lazy';
          pfxMini(fim2,a,s);
          fim2.draggable=false;
          fim2.setAttribute('aria-hidden','true');  /* decorative */
          bf.appendChild(fim2);
        } else if(ff&&ff.ref){
          var fnode2=framePart(ff.ref,ff.part);
          var fimg2=fnode2?fnode2.querySelector('img'):null;
          if(fimg2&&fimg2.src){
            var fc=document.createElement('img');
            fc.src=fimg2.src;fc.alt='';fc.loading='lazy';fc.draggable=false;
            fc.setAttribute('aria-hidden','true');  /* decorative */
            bf.appendChild(fc);
          }
        }
        olkMini(bf,a,s);
        return;
      }
      if(a.k==='rect'){
        miniShape(d,a,s);
        return;
      }
      if(a.k==='draw'){
        var bd=miniBox(d,a,'is-shape');
        bd.appendChild(drawFreeSvg(a,null,s));
        miniStroke(bd,a);
        olkMini(bd,a,s);
        return;
      }
      if(a.k==='video'||a.k==='web'||a.k==='camera'){
        /* a film, a sound, a web page or a camera cannot be drawn small:
           its box, with its sign and, for a sound, its name */
        var bm=miniBox(d,a,'is-media');
        bm.innerHTML=bic(a.k==='web'?'link':a.k==='camera'?'camera'
          :a.audio?'sound':'film');
        olkMini(bm,a,s);
        return;
      }
      if(a.k==='chart'){
        /* A chart is drawn with the slide's own drawing, sized by its
           viewBox. Without a branch here a slide of one is an empty page in
           the strip, the sorter and a project's pictures. */
        var bc=miniBox(d,a,'is-chart');
        bc.appendChild(chartSvg(chsStart(a),s));
        olkMini(bc,a,s);
        return;
      }
      if(a.k==='table'){
        /* a real miniature table: at 116px the words are a smudge, but
           the SHAPE of a table is unmistakable and that is what a
           thumbnail is for */
        var bt=miniBox(d,a,'is-tbl');
        var trows=tableRows(a),tcols=tableCols(a);
        var mt=document.createElement('table');
        mt.className='mini-tbl'+(a.grid===0?' nogrid':'');
        if(a.color) mt.style.color=tokVal(a.color);
        /* the rules the canvas draws (the table's colour where it has no
           rules of their own, as there) */
        mt.style.setProperty('--tbl-line',tableLine(a)||tblGround(a,s).ink);
        if(a.bg!==0&&a.bgc) bt.style.background=tokVal(a.bgc);
        mt.style.fontSize=Math.max(1.5,
          miniHNow*(a.size||2.2)/100).toFixed(2)+'px';
        if(a.font) mt.style.fontFamily=fontCss(a.font);
        if(a.va) mt.style.setProperty('--tbl-va',TBL_VA[a.va]||'top');
        var tsd=/^(all|none)$/.test(tableLines(a))?null:tableSidesOf(a),
          tup=tableGroups(a)?1:0;
        /* merged regions and the cells' colours, as the slide draws them,
           so a styled table is recognisable in the strip */
        var tcov=tableCover(a),tlk=tableResolvedLook(a);
        trows.forEach(function(row,ri){
          var tr=document.createElement('tr');
          row.forEach(function(v,ci){
            var cv=tcov[ri]&&tcov[ri][ci];
            if(cv&&cv.at) return;
            var td=document.createElement((a.thead&&ri===0)?'th':'td');
            if(cv){td.rowSpan=cv.rs;td.colSpan=cv.cs;}
            if(tsd) td.style.borderWidth=tableSidesCss(tsd(ri+tup,ci,cv),'.5px');
            td.style.width=tcols[ci]+'%';
            var lk=(tlk[ri]||[])[ci]||{};
            if(lk.bg) td.style.background=lk.bg;
            var mfp=fpCell(a,tableFillAt(a,ri,ci));
            if(mfp) fpPut(td,mfp,miniHNow/SW_REF_H,1);
            if(lk.ink) td.style.color=lk.ink;
            td.textContent=v==null?'':String(v);
            tr.appendChild(td);});
          mt.appendChild(tr);});
        bt.appendChild(mt);
        olkMini(bt,a,s);
        return;
      }
      if(a.k==='cell'){
        if(miniCell(d,a)) return;
        var w2=paneThumb(a.ref);
        /* a notebook figure wears its corrections in the
           strip as on the page (miniCell hands every figure here) */
        var pf2=pfxCss(a);
        if(pf2) $$('img',w2).forEach(function(m){m.style.filter=pf2;});
        if(pfxHeavy(a.pfx)) $$('img',w2).forEach(function(m){pfxMini(m,a,s);});
        w2.style.position='absolute';
        var ap2=anchorPos(a,a.w,a.h);
        w2.style.left=ap2.x+'%';w2.style.top=ap2.y+'%';
        w2.style.width=(a.w||10)+'%';w2.style.height=(a.h||10)+'%';
        if(a.rot) w2.style.transform='rotate('+a.rot+'deg)';
        /* cropped, it fills its frame and is cut as the canvas cuts it */
        if(a.crop){w2.classList.add('is-crop');applyCrop(w2,a);}
        /* uncropped, the picture keeps its own shape in the frame, as
           the canvas draws a figure (an-figonly), not a white box */
        else if(w2.querySelector('img')) w2.classList.add('is-figpic');
        d.appendChild(w2);
        olkMini(w2,a,s);
      }
    });
    if(arrows.length){
      /* One svg for every arrow, in the page's own 0..100 percentage
         space — preserveAspectRatio="none" makes that space the
         thumbnail, so no pixel measurement is needed and nothing has to
         be re-scaled when the strip is resized */
      var sv=document.createElementNS(AN_NS,'svg');
      sv.setAttribute('class','mini-svg');
      sv.setAttribute('viewBox','0 0 100 100');
      sv.setAttribute('preserveAspectRatio','none');
      arrows.forEach(function(a){
        var p=document.createElementNS(AN_NS,'path');
        p.setAttribute('d',arrowPath(arrowEnds(null,s,a,0),a,100,100));
        p.setAttribute('fill','none');
        p.setAttribute('stroke',strokeCol(a,s));
        p.setAttribute('stroke-width',miniSw(a));
        p.setAttribute('vector-effect','non-scaling-stroke');
        p.setAttribute('stroke-linecap','round');
        if(a.op!=null&&a.op<1) p.setAttribute('opacity',a.op);
        sv.appendChild(p);
      });
      d.appendChild(sv);
    }
    return d;
  }
  function syncStripBtn(){
    var vb=$('#vw-versions'),fb=$('#sht-film');
    if(vb) vb.setAttribute('aria-pressed',
      (!deckEl.classList.contains('strip-off')).toString());
    if(fb) fb.setAttribute('aria-pressed',String(dockUp('film')));
  }
  /* `lay` is a layout from the catalogue when a Home tile asked for this
     slide, `arr` a saved layout whose shapes it should carry. The film
     strip's + passes its click event, which is neither. */
  function newVersion(lay,arr){
    if(!(lay&&lay.items)) lay=null;
    /* After the whole group, as dupSlide places its copy. Using cur+1 from
       the main of a version group would splice the new slide between the
       main and its versions. The untagged slide would close the run,
       normAlts would drop the tag from every member, and "Version 2" would
       become a numbered slide the talk shows. */
    var ar=(typeof altRun==='function')?altRun(cur):null;
    var at=ar?(ar.at+ar.n):(pres.slides.length?cur+1:0);
    /* a new slide asked for inside a part goes after the part */
    if(typeof partSafeAt==='function') at=partSafeAt(at);
    /* a slide is named by what is on it, which is more use than
       "Slide 3" -- so no label is stamped here */
    var ns=emptySlide();
    /* it takes the page of the slide it follows, as it would a deck's: the
       next one after an A1 landscape is an A1 landscape */
    var from=pres.slides[cur];
    if(from&&from.page) ns.page=from.page;
    /* and its slide master */
    if(mastOf(from)) ns.mast=from.mast;
    /* The layout you last chose. A new slide arrives laid out as the last
       one you picked a layout for was, and a deck that has never picked one
       starts with a title, a panel and text. Blank is still one pick
       away. */
    var key=lsGet(newLayKey())||newLayDefault();
    /* A saved layout is remembered by id ('arr:<id>'), so Forget on an
       earlier one cannot move the choice along. An id the store no longer
       has (or an old numeric key) falls through to the default below
       rather than to a random layout. */
    if(!arr&&!lay&&/^arr:/.test(key)&&typeof arrById==='function'){
      var hit=arrById(key.slice(4));
      if(hit&&hit.annots) arr=hit;
    }
    if(arr&&arr.annots){
      /* The shapes arrive as placeholders, like a built-in layout's: the
         words are the slot's kind, drawn faint while editing and nowhere
         else. deep() alone would make them content, which is printed,
         shown and exported. A cell arrives empty (no ref), so a saved
         slide's figure cannot ride in either; its part (which facet the
         slot wanted) is the shape and stays. */
      ns.annots=deep(arr.annots).map(function(a){
        if(a&&a.k==='text') a.ph=1;
        if(a&&a.k==='cell') a.ref=null;
        return a;
      });
    } else {
      /* ...and a layout that no longer exists (deleted in the builder, or
         another deck's 'my1') falls back to the default, not a blank slide
         with no word said */
      lay=lay||layoutById(/^arr:/.test(key)?newLayDefault():key)
        ||layoutById(newLayDefault());
      if(lay) applyLayout(ns,lay);
    }
    /* a new slide joins the section it was inserted into. Without this an
       insert splits the run in two and grows a divider out of nowhere. */
    slideUnder(ns,at);
    pres.slides.splice(at,0,ns);
    /* a deck that keeps an animation rule for new slides gives it to this
       one now, before the markDirty below, so the slide and its animation
       are one undo step */
    if(typeof animRuleNewSlide==='function') animRuleNewSlide(ns);
    cur=at;activePane=-1;selAnnot=null;selSet=[];
    slideFresh=ns;
    normSections();markDirty();refresh();
  }
  /* ---- The outline ----------------------------------------------------
     In headings mode the strip stops being a contact sheet and becomes a
     table of contents, so it must name a slide by its heading and not by
     whatever text happens to sit highest on it. A box wearing a heading
     style says outright that it is the slide's title; slideTitle's
     guesswork is the fallback for slides that never used one. */
  function slideHeading(s){
    var best=null,bestAt=99;
    (s.annots||[]).forEach(function(a){
      if(!a||a.k!=='text'||a.hide||!String(a.text||'').trim()) return;
      if(a.ph) return;   /* a hint is not a heading */
      if(!a.style||!isHeadingStyle(a.style)) return;
      var at=headingStyles().indexOf(a.style);
      if(at>=0&&at<bestAt){bestAt=at;best=a;}
    });
    /* its references as they read, as slideTitle's */
    return best?figSubst(String(best.text),best).trim().split('\n')[0]:'';
  }
  /* how far the row indents in the outline. A title slide and a section
     divider are always level 0 — they are the top of something, whatever
     style their text happens to wear. */
  function headLevel(s){
    if(!s||s.layout==='title'||s.layout==='section') return 0;
    var lv=0;
    (s.annots||[]).forEach(function(a){
      if(!a||a.k!=='text'||a.hide||!a.style) return;
      var at=headingStyles().indexOf(a.style);
      if(at>=0&&(!lv||at<lv)) lv=at;
    });
    return Math.min(3,lv);
  }
  /* One source for the words on a row, so the strip and refreshThumb can
     never disagree about what a slide is called */
  function filmText(s){
    /* a logbook's page is numbered, not named by a text box on it (a
       version keeps the name it was given) */
    if(typeof isLogbook==='function'&&isLogbook()) return (s&&s.label)||'';
    /* under a thumbnail too the slide's heading comes before its first
       figure's title; a version keeps the name it was given */
    if(filmMode()==='thumb') return (s&&s.label)||slideHeading(s)||slideTitle(s);
    return slideHeading(s)||slideTitle(s);
  }
  function slideTitle(s){
    /* a version carries the name you were given or chose; only posters
       get one, so a deck slide is still named by what is on it */
    if(s.label) return s.label;
    s=stpArrives(s);
    /* a title's references as they read, as the box's below */
    if(s.layout==='title') return s.title?figSubst(String(s.title),null):'title slide';
    var cells=slideCells(s);
    for(var i=0;i<cells.length;i++){
      var it=cells[i].a.ref&&resolveRef(cells[i].a.ref);
      if(it) return it.title;
    }
    /* not a placeholder: an untouched Title + text slide holds nothing, so
       it must not be named "Title" in the strip and in every dialog that
       names a slide (a hint is not content) */
    var txs=(s.annots||[]).filter(function(a){
      return a.k==='text'&&a.text&&!a.ph;});
    /* a shape's words name a slide only when no box's do */
    var tx=txs.filter(function(a){return !isShapeText(a);})[0]||txs[0];
    if(tx){
      /* not the source: the strip must not read "$$ E = mc^2 $$" or "# Big
         heading ## Sub" */
      /* nor "Figure {fig}.": a caption's number, as on the slide */
      var t=figSubst(String(tx.text),tx);
      /* a formula as it reads, "E = mc²", not its source */
      if(tx.maths) t=texPlain(t.replace(/^\s*\$\$?/,'').replace(/\$\$?\s*$/,''))
        .replace(/\s+/g,' ').trim()||'equation';
      else if(t.indexOf('$')>=0) t=mathsPlain(t,false).text;
      if(!tx.maths&&tx.md) t=(t.split('\n').map(function(l){
        return l.replace(/^\s*(?:#{1,6}|[-*>]|\d+[.)])\s*/,'').trim();})
        .filter(Boolean)[0])||t;
      /* nor "My **bold** note": the words as they read, without marks */
      if(!tx.maths&&tx.md) t=t.replace(/(\*\*|__)(\S(?:.*?\S)?)\1/g,'$2')
        .replace(/(^|[^\w*])\*(\S(?:[^*]*?\S)?)\*(?![\w*])/g,'$1$2')
        .replace(/`([^`]+)`/g,'$1');
      return t;
    }
    /* a slide that is one big table is named by its first heading, which
       beats calling it "empty slide" */
    var tb=(s.annots||[]).filter(function(a){return a.k==='table';})[0];
    if(tb){
      var r0=(tb.rows||[])[0]||[];
      for(var j=0;j<r0.length;j++)
        if(String(r0[j]||'').trim()) return String(r0[j]).trim();
      return 'table';
    }
    /* and a slide of a chart by the chart's title, or its type */
    var ch=chsStart((s.annots||[]).filter(function(a){
      return a.k==='chart';})[0]);
    if(ch) return String(ch.title||'').trim()||chartKindName(ch);
    /* and a slide of code by its language */
    var cx=(s.annots||[]).filter(function(a){return a.k==='code';})[0];
    if(cx) return cbLangName(cx.lang)+' code';
    /* and a slide of HTML by the words it shows */
    var hx=(s.annots||[]).filter(function(a){return a.k==='html';})[0];
    if(hx) return hbWords(hx.html).slice(0,40)||'HTML box';
    /* and a slide of a picture by the picture's name */
    var px=(s.annots||[]).filter(function(a){
      return a.k==='image'&&a.name&&!a.hide;})[0];
    if(px) return String(px.name);
    /* else by the first thing on it, as Layers names it: a slide of a
       picture, a line, a drawing or a sound is not empty */
    var any=(s.annots||[]).filter(function(a){
      return !a.hide&&!a.ph&&a.k!=='text'&&a.k!=='cell';})[0];
    if(any) return annotLabel(any);
    return 'empty slide';
  }
  /* ---- Slide sections ----
     A section is a tag on the slide (s.sec) plus a name in a keyed map
     (pres.sections). The order is never stored: it is read back off
     pres.slides. Every slide mutation in this file is a raw splice
     (moveSlide, delSlide, dupSlide, newVersion, the strip's drop handler),
     and histRestore replaces the array outright. A tag rides through all
     of them for free, whereas a stored start index would have to be
     shifted correctly in every one and would silently go wrong the first
     time one was missed.

     The one price of tags is that a section can become discontiguous.
     normSections() below fixes that, and every verb here ends by calling
     it. */
  var secSeq=0;
  function secId(){
    /* an id has to survive a save, a reload and an undo, so it cannot be
       a plain counter reset on load — two sections would collide the
       moment you reopened a deck and made another one */
    secSeq++;
    return 's'+Date.now().toString(36)+secSeq.toString(36);
  }
  function secMap(){
    if(!pres.sections||typeof pres.sections!=='object') pres.sections={};
    return pres.sections;
  }
  function secName(id){
    var d=(pres.sections||{})[id];
    return (d&&d.name)||'Untitled section';
  }
  /* The one shared API. The strip, the Apply dialog's scope picker and the
     outline view must agree on what a section is, so all three read it from
     here. Untagged spans come back too, with id '': a caller that wants
     only real sections filters on run.id. */
  /* A part's fold is the session's once the rule (or a click) has decided
     it (57-parts.js, partFoldNow), laid over the one the file keeps. Every
     other section's is the file's. (typeof: a test lifts sectionRuns
     alone.) */
  function secFolded(id){
    var d=id&&(pres.sections||{})[id];
    if(!d) return false;
    /* in a talk of presentations, each section is one: it folds by the
       rule, as a part does */
    /* a logbook's sections fold by hand only */
    if(!d.link&&typeof isLogbook==='function'&&isLogbook()) return !!(d.fold);
    if((d.link||(typeof partTalkHeads==='function'&&partTalkHeads()))
       &&typeof partFoldNow==='function'){
      var o=partFoldNow();
      if(Object.prototype.hasOwnProperty.call(o,id)) return !!o[id];
    }
    return !!d.fold;
  }
  function sectionRuns(){
    var out=[],sl=pres.slides||[],i,id,last=null;
    for(i=0;i<sl.length;i++){
      id=(sl[i]&&sl[i].sec)||'';
      if(!last||last.id!==id){
        last={id:id,name:id?secName(id):'',at:i,n:0,
          fold:secFolded(id),
          color:(id&&(pres.sections||{})[id]&&pres.sections[id].color)||''};
        out.push(last);
      }
      last.n++;
    }
    return out;
  }
  /* The invariant. A section is a contiguous run — that is what a divider
     in a strip means, and nothing in the UI can express anything else. A
     tag can still end up out of place (drag a slide past a boundary, or
     swap one across it with the arrows), so every mutation ends here: a
     tag that reappears after its run has closed is re-tagged to the run
     it now sits in, and any section no slide uses is thrown away.
     Dropping the map entirely when it empties is what keeps a deck that
     never used sections serialising exactly as it did before. */
  function normSections(){
    var sl=pres.slides||[],seen={},closed={},prev='',i,id;
    for(i=0;i<sl.length;i++){
      if(!sl[i]) continue;
      id=sl[i].sec||'';
      if(id&&id!==prev&&(closed[id]||seen[id])) id=prev;
      if(id) seen[id]=1;
      if(prev&&prev!==id) closed[prev]=1;
      if(id) sl[i].sec=id; else delete sl[i].sec;
      prev=id;
    }
    /* a part's slide that left its section is the talk's own now */
    if(typeof partNorm==='function') partNorm();
    var m=pres.sections;
    if(m){
      Object.keys(m).forEach(function(k){if(!seen[k]) delete m[k];});
      if(!Object.keys(m).length) delete pres.sections;
    }
    if(typeof normAlts==='function') normAlts();
  }
  /* the five verbs. Everything that touches sections goes through one of
     these, so normSections() is guaranteed to have run before markDirty
     writes the deck out. */
  /* `quiet` is for the strip's Section button, whose rename question
     follows at once; the naming is the entry (see #film-sec) */
  function newSection(at,name,quiet){
    /* a part's sections are made in the part */
    if(typeof partOfSlide==='function'&&partOfSlide(pres.slides[at])){
      toast(partSays(partOfSlide(pres.slides[at])),7000);return;}
    var id=secId(),i;
    secMap()[id]={name:name||'New section'};
    /* a new section owns everything from `at` down to the next divider —
       that is what "start a section here" means in PowerPoint, and it is
       the only reading that leaves no orphan slides behind */
    var was=(pres.slides[at]&&pres.slides[at].sec)||'';
    for(i=at;i<pres.slides.length;i++){
      if(((pres.slides[i].sec)||'')!==was) break;
      pres.slides[i].sec=id;
    }
    /* refresh, not renderFilm: every other membership verb ends in
       refresh(), and a heading wearing '@section' has to repaint the moment
       the section it now sits in exists */
    normSections();markDirty(!!quiet);refresh();
  }
  /* `then(named,cancelled)` runs once the question is answered either way.
     The strip's Section button takes the new section away on a cancel and
     commits its own entry when the name was left empty. `ok` names the
     button: Add for a section just made. */
  function renameSection(id,then,ok){
    /* prompt(), not an inline edit on the row. The row's own click
       re-renders the strip, so by the time a dblclick handler arrived, the
       node it was editing would already have been replaced. */
    askText({title:'Name this section',value:secName(id),ok:ok||'Rename'},
    function(v){
    var cancelled=(v==null);
    v=cancelled?'':v.trim();
    if(v){
    /* in place, so the arrival and the colour survive a rename */
    var rec=secMap()[id]||(secMap()[id]={});
    rec.name=v;
    markDirty();renderFilm();
    }
    if(then) then(!!v,cancelled);
    });
  }
  function foldSection(id,on){
    var d=secMap()[id]; if(!d) return;
    if(on) d.fold=1; else delete d.fold;
    /* a part folded or opened by hand holds until the next part is
       reached, over whatever the rule decided */
    if((d.link||(typeof partTalkHeads==='function'&&partTalkHeads()))
       &&typeof partFoldSet==='function') partFoldSet(id,on);
    /* markDirty(true): folding is a way of looking at the deck, not an
       edit to it, so it persists in the file but never lands on the undo
       stack — Ctrl+Z must never open or close a section */
    markDirty(true);renderFilm();
  }
  function removeSection(id,withSlides){
    var runs=sectionRuns(),r=null,i;
    for(i=0;i<runs.length;i++) if(runs[i].id===id) r=runs[i];
    if(!r) return;
    var keep=pres.slides[cur];
    if(withSlides) pres.slides.splice(r.at,r.n);
    /* the slides merge upwards into whatever section is above — removing
       a divider must never delete work, which is why the destructive form
       is a separate and differently-worded verb */
    else {
      var up=(r.at>0&&pres.slides[r.at-1].sec)||'';
      /* never into a linked presentation, whose slides are its own */
      if(up&&typeof partLink==='function'&&partLink(up)) up='';
      for(i=r.at;i<r.at+r.n;i++){
        if(up) pres.slides[i].sec=up; else delete pres.slides[i].sec;
      }
    }
    if(pres.sections) delete pres.sections[id];
    slideStays(keep);
    normSections();markDirty();refresh();
  }
