/* 57q2-logbook-proof-rules.js: what Proofread looks for in a logbook's
   words. Part of the deck editor's single IIFE (see 00-page.js); it does
   not parse on its own. */
  /* ---- Proofread: the rules ----
     Plain functions over plain text, so each can be called and checked on
     its own. A logbook's paragraphs go in as [{t, st, tb}] (the words of
     each, its style, and whether it is a table row) and what is found
     comes out as
       {k, i, a, b, w, say, fix, key}
     k the kind (LB_PROOF_KINDS), i the paragraph, a and b where in its
     words, w the words themselves, `say` the line under them in the pane,
     `fix` what would go there instead when there is one right answer (an
     empty string takes the words away), `key` what Ignore remembers.
     Nothing leaves the page and no dictionary is fetched: every rule is a
     pattern or a count over the document's own words. The rules lean
     towards saying nothing, because a check that is often wrong is soon
     switched off. The ones about English style (wordy phrases, vague
     words, passive voice, British and American spelling) run only on a
     logbook written in English. */
  var LB_PROOF_KINDS=[
    ['todo','Left to finish',
      'Notes to yourself still in the text: TODO, TK, ???, [citation needed]'],
    ['rep','Repeated words','The same word twice in a row'],
    ['space','Spacing and punctuation',
      'Two spaces, a space before a comma, a bracket that is never closed'],
    ['slip','Small slips',
      'A or an before the wrong sound, a sentence starting with a small '
      +'letter, “e.g” without its last full stop'],
    ['two','Written two ways',
      'One term spelled, hyphenated, capitalised or shortened in two ways'],
    ['abbr','Abbreviations',
      'An abbreviation never spelled out, spelled out twice, or never used'],
    ['figs','Figures and tables',
      'Figures and tables not mentioned, out of order, or missing'],
    ['heads','Headings','A heading with nothing under it, or a level skipped'],
    ['long','Long sentences','Sentences of more than 30 words'],
    ['wordy','Wordy phrases','A phrase that fewer words say as well'],
    ['vague','Vague words','Words that add weight without saying how much'],
    ['passive','Passive voice',
      'Was measured, were found: who did it is left out']];
  var LB_PROOF_LONG=30;
  /* styles whose words are not prose (code, and lists made from the
     document), and the headings, which are not sentences */
  var LB_PROOF_SKIP=/^(pre|toch|toc[123]|bibh|bib|lofh|lof|loth|lot|enh|abbh|abb)$/;
  var LB_PROOF_HEAD=/^(title|subtitle|h[123])$/;
  var LB_PROOF_BLANK=String.fromCharCode(65532);
  /* What is not prose, blanked out so that no rule reads it: maths, code
     in backticks, addresses (less the full stop or comma after one), and
     the codes of a citation, a reference or a figure number. Every other
     character keeps its place. */
  function lbProofMask(t){
    var re=new RegExp('\\$\\$[^$]*\\$\\$|\\$[^$\\n]+\\$|\\\\\\([^\\n]*?\\\\\\)'
      +'|`[^`\\n]+`|(?:https?://|www\\.)[^\\s]*[^\\s.,;:!?)\\]]'
      +'|[^\\s@]+@[^\\s@]+\\.[A-Za-z]+'
      +'|\\\\[A-Za-z]+\\*?\\x7b[^\\x7d]*\\x7d|\\[@[^\\]]*\\]'
      +'|\\x7b[a-z]+:[^\\x7d]*\\x7d','g');
    return String(t||'').replace(re,function(m){
      return m.replace(/[\s\S]/g,LB_PROOF_BLANK);});
  }
  /* the words of `t`, each with its place: letters, with digits, hyphens
     and apostrophes inside */
  function lbProofToks(t){
    var re=/[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ0-9]*(?:['’-][A-Za-zÀ-ɏ0-9]+)*/g,out=[],m;
    while((m=re.exec(t))) out.push({w:m[0],a:m.index,b:m.index+m[0].length});
    return out;
  }
  /* how many words, as a word count counts them */
  function lbProofCount(t){
    var n=0;
    String(t||'').split(/\s+/).forEach(function(w){
      if(/[A-Za-zÀ-ɏ0-9]/.test(w)) n++;});
    return n;
  }
  /* A full stop that ends no sentence: after "e.g.", "Fig." or an initial
     it never does; after "etc." or "et al." it does only before a capital. */
  var LB_PROOF_NOEND=/(?:^|[^A-Za-z])(?:e\.g|i\.e|cf|vs|Fig|Figs|Eq|Eqs|Sec|Tab|Ref|Refs|No|Nos|Dr|Mr|Mrs|Ms|Prof|approx|ca|pp|vol|[A-Z])$/;
  var LB_PROOF_MAYEND=/(?:^|[^A-Za-z])(?:etc|al|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|St|ed|eds)$/;
  /* the sentences of one paragraph: [[a, b], ...] */
  function lbProofSents(t){
    var out=[],from=0,m,
      re=/([.!?]+)["'”’)\]]*(\s+|$)|[\n\t]+/g;
    function put(to){
      var a=from,b=to;
      while(a<b&&/\s/.test(t.charAt(a))) a++;
      while(b>a&&/\s/.test(t.charAt(b-1))) b--;
      if(b>a) out.push([a,b]);
    }
    while((m=re.exec(t))){
      var end=m.index+m[0].length;
      if(m[1]==='.'&&end<t.length){
        var head=t.slice(from,m.index),next=t.charAt(end);
        if(/[a-z]/.test(next)||LB_PROOF_NOEND.test(head)) continue;
        if(LB_PROOF_MAYEND.test(head)&&!/[A-Z]/.test(next)) continue;
      }
      put(m[1]?end:m.index);
      from=end;
    }
    put(t.length);
    return out;
  }
  function lbProofLong(t){
    var out=[];
    lbProofSents(t).forEach(function(s){
      var n=lbProofCount(t.slice(s[0],s[1]));
      if(n>LB_PROOF_LONG) out.push({k:'long',a:s[0],b:s[1],say:n+' words'});
    });
    return out;
  }
  /* "had had" and "that that" are English */
  var LB_PROOF_TWICE={had:1,that:1};
  /* only spaces between two words: a tab is the edge between two cells, and
     a line break another line */
  var LB_PROOF_SP=/^[^\S\t\n]+$/;
  function lbProofRep(t){
    var toks=lbProofToks(t),out=[];
    for(var i=1;i<toks.length;i++){
      var p=toks[i-1],q=toks[i],lo=q.w.toLowerCase();
      /* "a a" counts; other single letters are labels (x and y, a b c) */
      if((q.w.length<2&&lo!=='a')||p.w.toLowerCase()!==lo
         ||LB_PROOF_TWICE[lo]) continue;
      if(!LB_PROOF_SP.test(t.slice(p.b,q.a))) continue;
      /* three or more in a row are one finding, as two of them would share
         a word */
      var n=2;
      while(toks[i+1]&&toks[i+1].w.toLowerCase()===lo
            &&LB_PROOF_SP.test(t.slice(q.b,toks[i+1].a))){q=toks[++i];n++;}
      out.push({k:'rep',a:p.a,b:q.b,
        say:n>2?n+' times in a row':'Twice in a row',fix:p.w});
    }
    return out;
  }
  /* Notes to yourself. Each pattern's second group is what is marked. */
  var LB_PROOF_TODO=[
    [/(^|[^A-Za-z0-9])(TODO|TO DO|TO-DO|TBD|TBC|TBA|FIXME|XXX+|TK+)(?![A-Za-z0-9])/g,
      'A note to yourself'],
    [/(^|[^A-Za-z?!])(\?\?+)/g,'Something still to find out'],
    [/()(\[(?:citation needed|citation|cite|ref|refs|reference|source|insert[^\]]*|todo[^\]]*|add [^\]]*|check[^\]]*|tk[^\]]*|\?+)\])/gi,
      'A gap left to fill'],
    [/()(lorem ipsum)/gi,'Filler text'],
    [/()(Error! (?:Reference source not found|Bookmark not defined)\.?)/g,
      'A reference that broke in Word']];
  function lbProofTodo(t){
    var out=[];
    LB_PROOF_TODO.forEach(function(rule){
      var re=rule[0],m;
      re.lastIndex=0;
      while((m=re.exec(t))){
        var a=m.index+m[1].length;
        out.push({k:'todo',a:a,b:a+m[2].length,say:rule[1]});
      }
    });
    return out;
  }
  function lbProofSpace(t,lang){
    var out=[],m,re,fr=/^fr/i.test(lang||'');
    re=/[^\s] {2,}(?=[^\s])/g;
    while((m=re.exec(t)))
      out.push({k:'space',a:m.index+1,b:m.index+m[0].length,w:'two spaces',
        say:'After “'+lbProofNear(t,m.index+1,-1)+'”',fix:' ',key:'space:two'});
    /* French sets a space before ; : ! ? */
    re=/[A-Za-zÀ-ɏ0-9)\]”’"'] +([,.;:!?])(?=\s|$|["”’])/g;
    while((m=re.exec(t))){
      if(fr&&m[1]!==','&&m[1]!=='.') continue;
      out.push({k:'space',a:m.index+1,b:m.index+m[0].length-1,
        w:'a space before “'+m[1]+'”',
        say:'After “'+lbProofNear(t,m.index+1,-1)+'”',fix:'',
        key:'space:before'});
    }
    /* " ,and": the space on the wrong side of the comma */
    re=/[A-Za-zÀ-ɏ0-9] ([,;])(?=[A-Za-zÀ-ɏ])/g;
    while((m=re.exec(t)))
      out.push({k:'space',a:m.index+1,b:m.index+3,
        w:'a space before “'+m[1]+'” and none after',
        say:'After “'+lbProofNear(t,m.index+1,-1)+'”',fix:m[1]+' ',
        key:'space:wrongside'});
    /* "5 %" (French, German, Spanish and others set the space) */
    var gap=/^(fr|de|sv|nb|nn|no|da|fi|cs|sk|sl|es|ca|ru|uk|lt|lv)\b/i.test(lang);
    re=/\d( )%/g;
    while(!gap&&(m=re.exec(t)))
      out.push({k:'space',a:m.index+1,b:m.index+2,w:'a space before “%”',
        say:'After “'+lbProofNear(t,m.index+1,-1)+'”',fix:'',
        key:'space:percent'});
    re=/[A-Za-zÀ-ɏ]{2}([,;])(?=[A-Za-zÀ-ɏ]{2})/g;
    while((m=re.exec(t)))
      out.push({k:'space',a:m.index+2,b:m.index+3,
        w:'no space after “'+m[1]+'”',
        say:'Before “'+lbProofNear(t,m.index+3,1)+'”',fix:m[1]+' ',
        key:'space:after'});
    re=/([,;])\1+|[A-Za-zÀ-ɏ](\.\.)(?=\s|$)/g;
    while((m=re.exec(t))){
      var dots=!m[1],a=m.index+(dots?1:0);
      out.push({k:'space',a:a,b:m.index+m[0].length,
        w:'“'+t.slice(a,m.index+m[0].length)+'”',
        say:'After “'+lbProofNear(t,a,-1)+'”',fix:dots?'.':m[1],
        key:'space:doubled'});
    }
    return out.concat(lbProofBrackets(t));
  }
  /* Small slips, in English: "a" or "an" before the wrong sound, a
     sentence that starts with a small letter, "e.g" or "i.e" without its
     last full stop. The sound is judged by the spelling, so the words
     that break the rule (an hour, a university, a one-off, but an
     unidentified, an onerous) are listed, and a word in capitals (an MRI, a
     NASA) is left alone, as is "herb", said both ways. */
  var LB_PROOF_AN=/^(hour|honest|honou?r|heir)/;
  var LB_PROOF_A=new RegExp('^(uni(?!n(?!uc|om)|mp|mag|mm|de|dio|ro|rr|ss)'
    +'|una(?:nim[io]|ry)|us[aeu]|ut[ei]|utop|ur[aeio]|uv[aeu]|ug[ao]|uk[ru]'
    +'|ubi|eu|ewe|one(?!r|i)|once)');
  function lbProofSlip(t){
    var out=[],m,re=/(^|[^A-Za-z])(a|an|A|An)\s+([A-Za-z][a-z]+)/g;
    while((m=re.exec(t))){
      var art=m[2].toLowerCase(),w=m[3],lo=w.toLowerCase();
      /* a capital A inside a sentence is a label (Group A included) */
      if(m[2].charAt(0)==='A'){
        var pre=t.slice(0,m.index+m[1].length).replace(/\s+$/,'');
        if(pre&&!/[.!?:"“(\[]$/.test(pre)) continue;
      }
      if(/^herb/.test(lo)) continue;
      var vow=/^[aeiou]/.test(lo);
      var wantAn=(vow&&!LB_PROOF_A.test(lo))||LB_PROOF_AN.test(lo);
      if((art==='an')===wantAn) continue;
      var a=m.index+m[1].length,fix=wantAn?m[2]+'n':m[2].charAt(0);
      out.push({k:'slip',a:a,b:a+m[2].length,
        w:'“'+m[2]+' '+w+'”',say:'Before “'+w+'”',fix:fix,
        key:'slip:article:'+art+' '+lo});
      re.lastIndex=m.index+m[0].length-w.length;
    }
    re=/([A-Za-z]+)\. +([a-z])/g;
    while((m=re.exec(t))){
      var before=t.slice(0,m.index+m[1].length);
      if(LB_PROOF_NOEND.test(before)||LB_PROOF_MAYEND.test(before)) continue;
      var at=m.index+m[0].length-1;
      out.push({k:'slip',a:at,b:at+1,w:'a small letter starting a sentence',
        say:'After “'+m[1]+'.”',fix:m[2].toUpperCase(),
        key:'slip:capital'});
    }
    re=/(^|[^A-Za-z.])(e\.g|i\.e)(?=[\s,:;])/g;
    while((m=re.exec(t))){
      var a2=m.index+m[1].length;
      out.push({k:'slip',a:a2,b:a2+m[2].length,w:'“'+m[2]+'”',
        say:'Without its last full stop',fix:m[2]+'.',
        key:'slip:'+m[2]});
    }
    return out;
  }
  /* the word beside place `at`, for a line that says where */
  function lbProofNear(t,at,dir){
    var s=dir<0?t.slice(Math.max(0,at-24),at):t.slice(at,at+24);
    var m=dir<0?/[^\s]+\s*$/.exec(s):/^\s*[^\s]+/.exec(s);
    return (m?m[0]:s).trim();
  }
  /* A bracket never closed, or closed and never opened. Round and square
     ones close each other, as a half-open interval's do, and "a)" or "1)"
     at the start of an item is a label, not a stray bracket. */
  function lbProofBrackets(t){
    var out=[],open=[];
    for(var i=0;i<t.length;i++){
      var c=t.charAt(i);
      if(c==='('||c==='['){open.push(i);continue;}
      if(c!==')'&&c!==']') continue;
      if(open.length){open.pop();continue;}
      var before=t.slice(Math.max(0,i-4),i);
      if(/(?:^|\s)[A-Za-z0-9]{1,3}$/.test(before)||/[:;=8-]$/.test(before)) continue;
      out.push({k:'space',a:i,b:i+1,w:'“'+c+'” with no opening bracket',
        say:'After “'+lbProofNear(t,i,-1)+'”',key:'space:stray'+i});
    }
    open.forEach(function(at){
      if(/[:;=]$/.test(t.slice(Math.max(0,at-1),at))) return;
      out.push({k:'space',a:at,b:at+1,
        w:'“'+t.charAt(at)+'” that is never closed',
        say:'Before “'+lbProofNear(t,at+1,1)+'”',key:'space:open'+at});
    });
    return out;
  }
  /* ---- Proofread: English style ----------------------------------------- */
  /* phrase=shorter; a phrase with nothing after the "=" can simply go */
  var LB_PROOF_WORDY='in order to=to|so as to=to|due to the fact that=because'
    +'|owing to the fact that=because|in light of the fact that=because'
    +'|in view of the fact that=because|on account of the fact that=because'
    +'|despite the fact that=although|in spite of the fact that=although'
    +'|at this point in time=now|at the present time=now|at this moment in time=now'
    +'|in the event that=if|in the near future=soon|in close proximity to=near'
    +'|in the vicinity of=near|a large number of=many|a small number of=a few'
    +'|the vast majority of=most|the majority of=most|a majority of=most'
    +'|has the ability to=can|have the ability to=can|is able to=can'
    +'|are able to=can|with regard to=about|with regards to=about'
    +'|in regard to=about|for the purpose of=for|by means of=by'
    +'|in the absence of=without|with the exception of=except'
    +'|on a daily basis=daily|on a regular basis=regularly'
    +'|on a weekly basis=weekly|on an annual basis=yearly'
    +'|prior to=before|subsequent to=after|in addition to=besides'
    +'|whether or not=whether|each and every=every|first and foremost=first'
    +'|in a timely manner=promptly|at all times=always'
    +'|is dependent on=depends on|are dependent on=depend on'
    +'|is indicative of=indicates|are indicative of=indicate'
    +'|is in agreement with=agrees with|are in agreement with=agree with'
    +'|take into consideration=consider|make a decision=decide'
    +'|come to a conclusion=conclude|conduct an investigation of=investigate'
    +'|give consideration to=consider|make use of=use|utilise=use'
    +'|utilize=use|utilises=uses|utilizes=uses|utilised=used|utilized=used'
    +'|utilising=using|utilizing=using|end result=result'
    +'|final outcome=outcome|past history=history|future plans=plans'
    +'|completely eliminate=eliminate|absolutely essential=essential'
    +'|basic fundamentals=fundamentals|advance planning=planning'
    +'|very unique=unique|small in size=small|large in size=large'
    +'|for the most part=mostly|in most cases=usually|in many cases=often'
    +'|in some cases=sometimes|the reason is because=because'
    +'|the reason why is that=because|as a matter of fact=in fact'
    +'|a total of=|it is important to note that=|it should be noted that='
    +'|it is worth noting that=|it is interesting to note that='
    +'|it is worth mentioning that=|it must be noted that='
    +'|it is clear that=|it goes without saying that=|needless to say=';
  var LB_PROOF_VAGUE='very|really|quite|extremely|fairly|somewhat|rather'
    +'|remarkably|surprisingly|interestingly|clearly|obviously|of course'
    +'|basically|actually|essentially|literally|simply|a bit|a lot|sort of'
    +'|kind of|pretty much|significantly';
  /* the ones a sentence reads the same without */
  var LB_PROOF_DROP={very:1,really:1,quite:1,extremely:1,basically:1,
    actually:1,literally:1};
  var LB_PROOF_PART='awoken|been|born|beaten|become|begun|bent|bitten|blown'
    +'|broken|bred|brought|built|burnt|bought|cast|caught|chosen|cut|dealt'
    +'|dug|done|drawn|driven|drunk|eaten|fallen|fed|felt|fought|found|flown'
    +'|forbidden|forgotten|forgiven|frozen|given|gone|ground|grown|hung'
    +'|heard|hidden|hit|held|hurt|kept|known|laid|led|learnt|left|lent|let'
    +'|lit|lost|made|meant|met|paid|put|read|ridden|rung|risen|run|said|seen'
    +'|sought|sold|sent|set|shaken|shed|shot|shown|shrunk|shut|sung|sunk'
    +'|slept|spoken|spent|split|spread|stood|stolen|stuck|struck|sworn'
    +'|swept|taken|taught|torn|told|thought|thrown|understood|upheld|woken'
    +'|worn|woven|won|withheld|written';
  var LB_PROOF_NOTPART={indeed:1,red:1,hundred:1,sacred:1,naked:1,wicked:1,
    rugged:1,speed:1,need:1,seed:1,feed:1,bed:1,shred:1,inbred:1,proceed:1,
    exceed:1,succeed:1};
  var lbProofRes=null;
  function lbProofStyleRes(){
    if(lbProofRes) return lbProofRes;
    var map={},phr=[];
    LB_PROOF_WORDY.split('|').forEach(function(x){
      var at=x.indexOf('=');
      map[x.slice(0,at)]=x.slice(at+1);phr.push(x.slice(0,at));
    });
    /* the longest first: "the vast majority of" before "the majority of" */
    function alt(list){
      return list.slice().sort(function(a,b){return b.length-a.length;})
        .join('|').replace(/ /g,'\\s+');
    }
    lbProofRes={map:map,
      wordy:new RegExp('(^|[^A-Za-z])('+alt(phr)+')(?![A-Za-z])','gi'),
      vague:new RegExp('(^|[^A-Za-z])('+alt(LB_PROOF_VAGUE.split('|'))
        +')(?![A-Za-z-])','gi'),
      passive:new RegExp('(^|[^A-Za-z])((?:am|are|were|being|is|been|was|be)'
        +'\\s+(?:[a-z]+ly\\s+)?([a-z]+ed|'+LB_PROOF_PART+'))(?![A-Za-z])','gi')};
    return lbProofRes;
  }
  /* a replacement that begins as the words it replaces began */
  function lbProofCase(rep,was){
    if(!rep||!/^[A-ZÀ-Þ]/.test(was)) return rep;
    if(was.length>1&&was===was.toUpperCase()&&/[A-Z]{2}/.test(was))
      return rep.toUpperCase();
    return rep.charAt(0).toUpperCase()+rep.slice(1);
  }
  /* words to take away: the space after them goes too, and when they began
     a sentence the next word takes the capital */
  function lbProofCut(t,a,b){
    var e=b;
    while(e<t.length&&t.charAt(e)===' ') e++;
    if(/^[A-ZÀ-Þ]/.test(t.slice(a,a+1))&&/[a-zà-ÿ]/.test(t.charAt(e)))
      return {b:e+1,fix:t.charAt(e).toUpperCase()};
    return {b:e,fix:''};
  }
  function lbProofStyle(t,off){
    var R=lbProofStyleRes(),out=[],m,a,b,w,taken=[];
    if(!off.wordy){
      R.wordy.lastIndex=0;
      while((m=R.wordy.exec(t))){
        a=m.index+m[1].length;b=a+m[2].length;w=m[2];
        var rep=R.map[w.toLowerCase().replace(/\s+/g,' ')];
        taken.push([a,b]);
        if(rep) out.push({k:'wordy',a:a,b:b,say:'“'+rep+'” says the same',
          fix:lbProofCase(rep,w),key:'wordy:'+w.toLowerCase()});
        else{
          var cut=lbProofCut(t,a,b);
          out.push({k:'wordy',a:a,b:cut.b,w:w,
            say:'The sentence says the same without these words',
            fix:cut.fix,key:'wordy:'+w.toLowerCase()});
        }
      }
    }
    if(!off.vague){
      R.vague.lastIndex=0;
      while((m=R.vague.exec(t))){
        a=m.index+m[1].length;b=a+m[2].length;w=m[2];
        var lo=w.toLowerCase().replace(/\s+/g,' ');
        if(lo==='rather'&&/^\s+than\b/i.test(t.slice(b))) continue;
        if(taken.some(function(x){return a>=x[0]&&b<=x[1];})) continue;
        var f={k:'vague',a:a,b:b,key:'vague:'+lo,
          say:lo==='significantly'?'Kept for a statistical test, by many journals'
            :'Says how strongly, not how much'};
        if(LB_PROOF_DROP[lo]){
          var c2=lbProofCut(t,a,b);
          f.b=c2.b;f.fix=c2.fix;f.w=w;
        }
        out.push(f);
      }
    }
    if(!off.passive){
      R.passive.lastIndex=0;
      while((m=R.passive.exec(t))){
        if(LB_PROOF_NOTPART[m[3].toLowerCase()]) continue;
        a=m.index+m[1].length;
        out.push({k:'passive',a:a,b:a+m[2].length,
          say:'Who or what did this?',
          key:'passive:'+m[2].toLowerCase().replace(/\s+/g,' ')});
      }
    }
    return out;
  }
  /* ---- Proofread: one term, written two ways ----
     Counted over the whole logbook, never looked up: a word is only ever
     compared with the logbook's own other words. Where two ways of writing
     one thing are both in use, the way used less is what is marked, and
     the way used more is what is offered. */
  /* words that make a different word when joined to the next ("may be",
     "in to", "every day"), so an open pair beginning or ending with one
     is not compared with its closed form */
  var LB_PROOF_SMALL=' a an the in on at to of by for up out off over under'
    +' with any every some all no not may can will be is are was were has'
    +' had have do did but and or nor so as if it its he she we they you'
    +' his her our your their my him them us me this that these those there'
    +' here where when what who how why one two per non pre post sub anti'
    +' self well more most less much many such than then also too very new'
    +' old down back away about around through into onto upon while ever'
    +' never always just only even still yet now am been being does done ';
  /* British=American. A stem before "+" takes the endings after it. */
  var LB_PROOF_UKUS=['colour=color+s,ed,ing,ful,less,ist,ists',
    'behaviour=behavior+s,al,ally,ist,ists','favour=favor+s,ed,ing,able,ably,ite,ites',
    'honour=honor+s,ed,ing,able','labour=labor+s,ed,ing,er,ers',
    'neighbour=neighbor+s,ing,hood,hoods,ly','flavour=flavor+s,ed,ing',
    'harbour=harbor+s,ed,ing','humour=humor+s,ed,ing','rumour=rumor+s,ed',
    'vapour=vapor+s','odour=odor+s,less','tumour=tumor+s','vigour=vigor',
    'rigour=rigor','endeavour=endeavor+s,ed,ing','armour=armor+ed',
    'saviour=savior+s','parlour=parlor+s','candour=candor','fervour=fervor',
    'splendour=splendor','valour=valor','demeanour=demeanor',
    'centre=center+s','centred=centered','centring=centering',
    'fibre=fiber+s','litre=liter+s','theatre=theater+s','calibre=caliber',
    'sombre=somber','spectre=specter','lustre=luster','meagre=meager',
    'manoeuvre=maneuver+s','manoeuvred=maneuvered','manoeuvring=maneuvering',
    'kilometre=kilometer+s','centimetre=centimeter+s','millimetre=millimeter+s',
    'micrometre=micrometer+s','nanometre=nanometer+s',
    'catalogue=catalog+s','catalogued=cataloged','cataloguing=cataloging',
    'analogue=analog+s','dialogue=dialog+s',
    'defence=defense+s','offence=offense+s','pretence=pretense',
    'analyse=analyze','analysed=analyzed','analysing=analyzing',
    'paralyse=paralyze','paralysed=paralyzed','catalyse=catalyze',
    'catalysed=catalyzed','hydrolyse=hydrolyze','hydrolysed=hydrolyzed',
    'anaemia=anemia','anaemic=anemic','anaesthesia=anesthesia',
    'anaesthetic=anesthetic+s','haemoglobin=hemoglobin',
    'haemorrhage=hemorrhage+s','leukaemia=leukemia','paediatric=pediatric+s',
    'oestrogen=estrogen','oesophagus=esophagus','foetus=fetus','foetal=fetal',
    'diarrhoea=diarrhea','oedema=edema','coeliac=celiac',
    'gynaecology=gynecology','orthopaedic=orthopedic+s',
    'encyclopaedia=encyclopedia+s','palaeoclimate=paleoclimate',
    'palaeontology=paleontology','grey=gray+s,ish,scale',
    'aluminium=aluminum','sulphur=sulfur+ic','sulphate=sulfate+s',
    'sulphide=sulfide+s','artefact=artifact+s','sceptic=skeptic+s,al,ism',
    'ageing=aging','judgement=judgment+s',
    'acknowledgement=acknowledgment+s','mould=mold+s,ed,ing,y',
    'plough=plow+s,ed,ing','cosy=cozy','maths=math','yoghurt=yogurt',
    'jewellery=jewelry','enrol=enroll','enrolment=enrollment+s',
    'fulfil=fulfill','fulfilment=fulfillment','skilful=skillful',
    'wilful=willful','instalment=installment+s','programme=program+s'];
  /* British doubles the l before an ending; American does not */
  var LB_PROOF_LL='model label travel cancel channel signal fuel level total'
    +' tunnel marvel counsel dial equal initial panel pencil shovel spiral'
    +' funnel barrel jewel marshal parcel rival swivel towel unravel quarrel'
    +' libel bevel chisel grovel revel duel';
  /* verbs spelled -ise or -ize, by their stems */
  var LB_PROOF_ISE='organ real recogn character general minim maxim optim'
    +' normal parameter summar emphas visual standard categor initial'
    +' priorit synthes hypothes critic apolog special stabil local discret'
    +' linear regular random quant digit custom harmon modern memor theor'
    +' penal capital final formal ideal item mobil polar popular public'
    +' rational symbol sympath synchron token vector serial author central'
    +' computer conceptual contextual crystall econom equal fertil global'
    +' homogen hospital immun individual industrial internal external legal'
    +' liberal marginal material mechan neutral oxid personal pressur privat'
    +' scrutin sensit social steril subsid systemat urban anonym colon factor'
    +' monet parallel patron util';
  var LB_PROOF_UNITS='km|cm|mm|µm|μm|nm|kg|mg|µg|μg|ms|Hz|kHz|MHz|GHz|kW|MW'
    +'|GW|kJ|MJ|hPa|kPa|MPa|Pa|mV|mA|mL|ml|mol|ppm|ppb|dB|GB|MB|kB|KB|TB|px'
    +'|°C|°F';
  var lbProofSpell=null;
  function lbProofSpellMaps(){
    if(lbProofSpell) return lbProofSpell;
    var uk={},us={},ise={};
    function pair(a,b){if(a!==b){uk[a]=b;us[b]=a;}}
    LB_PROOF_UKUS.forEach(function(x){
      var plus=x.indexOf('+'),eq=x.indexOf('='),
        a=x.slice(0,eq),b=x.slice(eq+1,plus<0?x.length:plus);
      pair(a,b);
      if(plus>=0) x.slice(plus+1).split(',').forEach(function(e){
        /* "grey" + "scale" is one word; an ending after an e drops it */
        pair(a+e,b+e);});
    });
    LB_PROOF_LL.split(' ').forEach(function(s){
      ['ed','ing','er','ers'].forEach(function(e){pair(s+'l'+e,s+e);});});
    LB_PROOF_ISE.split(' ').forEach(function(s){ise[s]=1;});
    lbProofSpell={uk:uk,us:us,ise:ise};
    return lbProofSpell;
  }
  /* `best` written as `tok` is: all capitals, a capital first, or as it is */
  function lbProofLike(best,tok){
    if(tok.length>1&&tok===tok.toUpperCase()&&/[A-Z]/.test(tok)
       &&best!==best.toUpperCase()) return best.toUpperCase();
    if(/^[A-ZÀ-Þ]/.test(tok)&&/^[a-zà-ÿ]/.test(best))
      return best.charAt(0).toUpperCase()+best.slice(1);
    return best;
  }
  /* the -ise or -ize a verb is spelled with: [stem, "s" or "z", ending] */
  function lbProofIse(lo){
    var m=/^([a-z]{3,})i([sz])(e|es|ed|ing|er|ers|able|ation|ations)$/.exec(lo);
    if(!m||!lbProofSpellMaps().ise[m[1]]) return null;
    return m;
  }
  function lbProofTwo(paras,lang,en){
    var out=[],occ={},order=[],small=LB_PROOF_SMALL;
    /* one way of writing something, seen at paragraph i from a to b */
    function see(group,form,i,a,b){
      var g=occ[group];
      if(!g){g=occ[group]={};order.push(group);}
      (g[form]||(g[form]=[])).push({i:i,a:a,b:b});
    }
    var count={},toksOf=[];
    paras.forEach(function(p,i){
      var toks=toksOf[i]=p.skip?[]:lbProofToks(p.t);
      toks.forEach(function(k){
        k.lo=k.w.toLowerCase();
        count[k.lo]=(count[k.lo]||0)+1;
      });
    });
    var S=lbProofSpellMaps(),both={};
    /* A word with a hyphen whose closed form is also in the logbook, and
       two words that are also there as one: `both` holds the closed form
       of each, and only those words are kept. */
    function shutOf(lo){
      return lo.indexOf('-')>0&&!/[0-9]/.test(lo)?lo.replace(/-/g,''):'';
    }
    function pairOf(t,k,q){
      if(!q||k.w.length<3||q.w.length<3||!/^[a-zà-ÿ]+$/.test(k.lo)
         ||!/^[a-zà-ÿ]+$/.test(q.lo)||(k.lo+q.lo).length<7
         ||small.indexOf(' '+k.lo+' ')>=0||small.indexOf(' '+q.lo+' ')>=0
         ||!LB_PROOF_SP.test(t.slice(k.b,q.a))) return '';
      return k.lo+q.lo;
    }
    paras.forEach(function(p,i){
      toksOf[i].forEach(function(k,n){
        var shut=shutOf(k.lo)||pairOf(p.t,k,toksOf[i][n+1]);
        if(shut&&count[shut]) both[shut]=1;
      });
    });
    paras.forEach(function(p,i){
      if(p.skip) return;
      var t=p.t,toks=toksOf[i],starts={};
      lbProofSents(t).forEach(function(s){starts[s[0]]=1;});
      toks.forEach(function(k,n){
        var lo=k.lo,shut=shutOf(lo),q=toks[n+1],pair=pairOf(t,k,q);
        if(shut&&both[shut]) see('h:'+shut,lo,i,k.a,k.b);
        else if(both[lo]) see('h:'+lo,lo,i,k.a,k.b);
        if(pair&&both[pair]) see('h:'+pair,lo+' '+q.lo,i,k.a,q.b);
        if(!en) return;
        if(S.uk[lo]) see('ukus','uk',i,k.a,k.b);
        else if(S.us[lo]) see('ukus','us',i,k.a,k.b);
        var z=lbProofIse(lo);
        if(z) see('ise',z[2],i,k.a,k.b);
      });
      lbProofLabels(t,starts,function(group,form,a,b){see(group,form,i,a,b);});
      if(!p.head) lbProofCaps(t,toks,starts,function(group,form,a,b){
        see(group,form,i,a,b);});
    });
    order.forEach(function(group){
      var g=occ[group],forms=Object.keys(g);
      if(forms.length<2) return;
      /* the way used most; with a tie, the one the logbook's language has */
      forms.sort(function(x,y){return g[y].length-g[x].length;});
      var top=forms[0];
      if(group==='ukus'&&g.uk.length===g.us.length)
        top=/^en-us/i.test(lang||'')?'us':'uk';
      if(group.indexOf('cap:')===0){
        /* only a word that mostly has its capital is missing one */
        if(top!=='cap'||g.cap.length<2) return;
      }
      forms.forEach(function(form){
        if(form===top) return;
        g[form].forEach(function(o){
          var was=paras[o.i].t.slice(o.a,o.b),f={k:'two',i:o.i,a:o.a,b:o.b};
          lbProofTwoSay(f,group,form,top,was,g,S);
          out.push(f);
        });
      });
    });
    return out;
  }
  /* what is said of one way of writing, and what is offered instead */
  function lbProofTwoSay(f,group,form,top,was,g,S){
    var lo=was.toLowerCase(),n=g[top].length,times=n===1?'once':n+' times';
    if(group==='ukus'){
      var to=(form==='uk'?S.uk:S.us)[lo];
      f.say=(form==='uk'?'British':'American')+' spelling; '
        +(form==='uk'?'American':'British')+' spelling is used '+times;
      f.fix=lbProofLike(to,was);f.key='two:'+lo;
    } else if(group==='ise'){
      var z=lbProofIse(lo),other=z[1]+'i'+top+z[3];
      f.say='Verbs ending -i'+top+'e are spelled with “'+top+'” '+times
        +' in this logbook';
      f.fix=lbProofLike(other,was);f.key='two:'+lo;
    } else if(group.indexOf('cap:')===0){
      f.say='Has a capital '+times+' in this logbook';
      f.fix=was.charAt(0).toUpperCase()+was.slice(1);f.key='two:cap:'+lo;
    } else if(group.indexOf('h:')===0){
      f.say='“'+top+'” is written '+times;
      f.fix=lbProofLike(top,was);f.key='two:'+form;
    } else{
      /* a label, a short form or a unit: the forms are the words */
      f.say=lbProofFormSay(group,top,times);
      f.fix=lbProofFormFix(group,form,top,was);
      f.key='two:'+group+':'+form;
    }
  }
  /* Figure and Fig., et al. with its full stop and without, e.g. and eg,
     versus and vs, per cent and percent, and a number set against its unit
     or apart from it. A label that opens a sentence is left out: many
     journals spell out "Figure 3 shows" and shorten it everywhere else. */
  var LB_PROOF_LABELS=[['fig','Fig','Figure'],['eq','Eq','Equation'],
    ['sec','Sec','Section'],['tab','Tab','Table']];
  function lbProofLabels(t,starts,see){
    var m,re,B=LB_PROOF_BLANK;
    LB_PROOF_LABELS.forEach(function(L){
      re=new RegExp('(^|[^A-Za-z])('+L[1]+'(s?)\\.?|'+L[2]+'(s?))(?=[\\s\\xa0]*[0-9'
        +B+'])','g');
      while((m=re.exec(t))){
        var a=m.index+m[1].length;
        if(starts[a]) continue;
        see('lab:'+L[0],m[2].indexOf(L[2])===0?'long':'short',a,a+m[2].length);
      }
    });
    re=/(^|[^A-Za-z])(et al)(\.?)(?![A-Za-z])/g;
    while((m=re.exec(t))){
      var at=m.index+m[1].length,end=at+m[2].length+m[3].length;
      /* at a sentence's end the full stop is the sentence's */
      if(m[3]&&(end>=t.length||/^\s+[A-ZÀ-Þ]/.test(t.slice(end)))) continue;
      see('etal',m[3]?'dot':'bare',at,end);
    }
    re=/(^|[^A-Za-z.])(e\.g\.|e\.g|eg\.|eg|i\.e\.|i\.e|ie\.|ie)(?=[\s,:;)]|$)/g;
    while((m=re.exec(t))){
      var w=m[2];
      see(w.charAt(0)==='e'?'eg':'ie',w,m.index+m[1].length,
        m.index+m[1].length+w.length);
    }
    re=/(^|[^A-Za-z])(versus|vs\.|vs)(?=\s)/g;
    while((m=re.exec(t)))
      see('vs',m[2],m.index+m[1].length,m.index+m[1].length+m[2].length);
    re=/[0-9]\s+(per cent|percent)(?![A-Za-z])/g;
    while((m=re.exec(t))){
      var pa=m.index+m[0].length-m[1].length;
      see('pc',m[1],pa,pa+m[1].length);
    }
    /* the whole of "6km" is marked, so there is something to see */
    re=new RegExp('[0-9]+(?:[.,][0-9]+)*([ \\xa0]?)(?:'+LB_PROOF_UNITS
      +')(?![A-Za-z0-9])','g');
    while((m=re.exec(t)))
      see('unit',m[1]?'apart':'joined',m.index,m.index+m[0].length);
    re=/[0-9]+(?:[.,][0-9]+)*([ \xa0]?)%/g;
    while((m=re.exec(t)))
      see('pct',m[1]?'apart':'joined',m.index,m.index+m[0].length);
  }
  function lbProofFormSay(group,top,times){
    if(group.indexOf('lab:')===0)
      return (top==='long'?'Spelled out ':'Shortened ')+times+' elsewhere';
    if(group==='etal')
      return 'Written '+(top==='dot'?'“et al.”':'“et al”')+' '+times+' elsewhere';
    if(group==='unit'||group==='pct')
      return 'A number and its '+(group==='pct'?'% sign':'unit')+' are '
        +(top==='apart'?'apart':'together')+' '+times+' elsewhere';
    return '“'+top+'” is written '+times;
  }
  function lbProofFormFix(group,form,top,was){
    if(group.indexOf('lab:')===0){
      var L=null;
      LB_PROOF_LABELS.forEach(function(x){if('lab:'+x[0]===group) L=x;});
      var many=/s\.?$/.test(was)&&was.replace(/\.$/,'')!==L[1];
      if(top==='long') return L[2]+(many?'s':'');
      return L[1]+(many?'s':'')+'.';
    }
    if(group==='etal') return top==='dot'?'et al.':'et al';
    if(group==='unit'||group==='pct')
      return was.replace(/^([0-9.,]*[0-9])[ \xa0]?/,top==='apart'?'$1 ':'$1');
    return top;
  }
  /* A word that has its capital in the middle of a sentence, standing on
     its own, more often than it goes without: Arctic, Bayesian, Python.
     A capital that belongs to a name of several words (North Atlantic) or
     to a label (Section 3) says nothing about the word alone. */
  /* two words each, one with a capital and one without */
  var LB_PROOF_TWO=' may march august will mark bill rose grant frank grace'
    +' hope joy art jack dean sue drew miles china turkey polish reading bath'
    +' nice job earth ';
  function lbProofCaps(t,toks,starts,see){
    var B=LB_PROOF_BLANK;
    function capd(k){return !!k&&/^[A-ZÀ-Þ]/.test(k.w);}
    toks.forEach(function(k,n){
      if(k.w.length<3||!/^[A-Za-zÀ-ÿ]+$/.test(k.w)) return;
      var lo=k.lo;
      if(LB_PROOF_TWO.indexOf(' '+lo+' ')>=0) return;
      if(k.w===lo){see('cap:'+lo,'low',k.a,k.b);return;}
      if(k.w!==k.w.charAt(0)+lo.slice(1)) return;
      if(starts[k.a]) return;
      var before=t.slice(Math.max(0,k.a-2),k.a),after=t.slice(k.b,k.b+3),
        p=toks[n-1],q=toks[n+1];
      if(/[:“"(\[‘']\s?$/.test(before)||!before.trim()) return;
      if(new RegExp('^[\\s\\xa0]*[0-9'+B+']').test(after)) return;
      if(capd(p)&&/^[\s\xa0–-]+$/.test(t.slice(p.b,k.a))) return;
      if(capd(q)&&/^[\s\xa0–-]+$/.test(t.slice(k.b,q.a))) return;
      see('cap:'+lo,'cap',k.a,k.b);
    });
  }
  /* ---- Proofread: abbreviations ----
     An abbreviation is a short word mostly of capitals and digits: ENSO,
     CMIP6, GCMs. It is spelled out where its words stand before it in
     brackets, "sea surface temperature (SST)", or after it, "SST (sea
     surface temperature)". The ones everybody reads without help are never
     asked for. */
  var LB_PROOF_KNOWN=' USA US UK EU UN OK TV PDF URL HTML CSS HTTP HTTPS API'
    +' CPU GPU RAM ID AM PM BC AD CE BCE CEO FAQ DIY GPS DNA RNA PhD MSc BSc'
    +' MA BA MD UTC GMT ISO NASA AI CO2 H2O CH4 N2O O2 O3 N2 H2 SO2 3D 2D IQ'
    +' AC DC UV LED USB SI ASCII JSON XML SQL CSV PNG JPEG JPG GIF SVG RGB'
    +' ISBN DOI LaTeX BibTeX TeX MATLAB IEEE NB PS ASAP FYI AKA ETA TODO TBD'
    +' TBC TBA FIXME TK OS IT PC CD DVD HD IO UI UX QA HR PR MW GW TW GB MB'
    +' KB TB MHz GHz MPa RPM NaN NA NOTE ';
  var LB_PROOF_LITTLE={of:1,the:1,and:1,for:1,'in':1,on:1,to:1,a:1,an:1,de:1,
    la:1,del:1,von:1,per:1};
  /* the abbreviation a word is, or '' */
  function lbProofAbbrOf(w){
    var s=String(w||'');
    if(/^[A-Z0-9]{2,}s$/.test(s)) s=s.slice(0,-1);
    if(s.length<2||s.length>10||!/^[A-Za-z][A-Za-z0-9]*$/.test(s)) return '';
    var up=(s.match(/[A-Z]/g)||[]).length,dig=(s.match(/[0-9]/g)||[]).length;
    if(up<2||(up+dig)/s.length<0.6||/^[IVX]+$/.test(s)) return '';
    return s;
  }
  /* the words that spell `ab` out, at the end of `toks`: the fewest whose
     initials are its letters, or failing that the fewest that begin with
     its first letter and hold the rest in order */
  function lbProofSpelt(ab,toks){
    var want=ab.replace(/[0-9]/g,'').toUpperCase(),max=Math.min(toks.length,
      want.length+3),k,span,ini,all;
    for(k=1;k<=max;k++){
      span=toks.slice(toks.length-k);
      all=span.map(function(x){return x.w.charAt(0).toUpperCase();}).join('');
      ini=span.filter(function(x){return !LB_PROOF_LITTLE[x.w.toLowerCase()];})
        .map(function(x){return x.w.charAt(0).toUpperCase();}).join('');
      if((all===want||ini===want)&&!LB_PROOF_LITTLE[span[0].w.toLowerCase()])
        return span;
    }
    for(k=2;k<=max;k++){
      span=toks.slice(toks.length-k);
      if(span[0].w.charAt(0).toUpperCase()!==want.charAt(0)) continue;
      var text=span.map(function(x){return x.w;}).join(' ').toUpperCase(),at=0;
      for(var c=0;c<want.length&&at>=0;c++){
        at=text.indexOf(want.charAt(c),at);
        if(at>=0) at++;
      }
      if(at>=0) return span;
    }
    return null;
  }
  /* every abbreviation in the logbook, in order: {ab, i, a, b, full} --
     `full` its words where this is the place it is spelled out */
  function lbProofAbbrScan(paras){
    var seen=[];
    paras.forEach(function(p,i){
      if(p.skip) return;
      var t=p.t,toks=lbProofToks(t),caps=0,alpha=0;
      toks.forEach(function(k){
        if(/^[A-Za-z]+$/.test(k.w)){alpha++;if(k.w===k.w.toUpperCase()) caps++;}});
      /* a line typed in capitals is not a line of abbreviations */
      if(alpha>=2&&caps/alpha>=0.5) return;
      toks.forEach(function(k){
        /* each piece of "ENSO-related" or "GCM's" on its own */
        var at=k.a;
        k.w.split(/['’-]/).forEach(function(piece){
          var a=at,b=at+piece.length;at=b+1;
          var ab=lbProofAbbrOf(piece);
          if(!ab) return;
          var o={ab:ab,i:i,a:a,b:b,full:''},span=null;
          if(t.charAt(a-1)==='('&&/^s?[),;]/.test(t.slice(b))){
            /* the words right before the bracket (a number may end them:
               "Phase 6 (CMIP6)") */
            span=lbProofSpelt(ab,toks.filter(function(x){return x.b<a;})
              .slice(-ab.length-3));
            if(span&&/^[\s0-9]*$/.test(t.slice(span[span.length-1].b,a-1)))
              o.full=t.slice(span[0].a,a-1).trim();
          } else{
            /* or everything in the bracket right after it */
            var after=/^s?\s?\(([^()]+)\)/.exec(t.slice(b,b+100));
            if(after){
              var open=b+after[0].indexOf('('),shut=open+after[1].length+1,
                inner=toks.filter(function(x){return x.a>open&&x.b<=shut;});
              span=inner.length>=2?lbProofSpelt(ab,inner):null;
              if(span&&span.length===inner.length) o.full=after[1].trim();
            }
          }
          seen.push(o);
        });
      });
    });
    return seen;
  }
  function lbProofAbbr(paras){
    var by={},order=[],out=[];
    lbProofAbbrScan(paras).forEach(function(o){
      if(!by[o.ab]){by[o.ab]=[];order.push(o.ab);}
      by[o.ab].push(o);
    });
    order.forEach(function(ab){
      var all=by[ab],defs=all.filter(function(o){return o.full;});
      function find(o,say,key){
        out.push({k:'abbr',i:o.i,a:o.a,b:o.b,say:say,key:'abbr:'+key+':'+ab});
      }
      if(!defs.length){
        if(LB_PROOF_KNOWN.indexOf(' '+ab+' ')>=0) return;
        find(all[0],'Used '+(all.length===1?'once':all.length+' times')
          +' and never spelled out','never');
        return;
      }
      if(!all[0].full) find(all[0],'Used here before it is spelled out','early');
      defs.slice(1).forEach(function(o){
        find(o,'Already spelled out earlier','again');});
      if(all.length===1) find(all[0],'Spelled out, then never used','unused');
    });
    return out;
  }
  /* the abbreviations a logbook spells out: [{ab, full}], A to Z */
  function lbProofAbbrList(paras){
    var got={},out=[];
    lbProofAbbrScan(paras).forEach(function(o){
      if(o.full&&!got[o.ab]){got[o.ab]=1;out.push({ab:o.ab,full:o.full});}
    });
    return out.sort(function(x,y){
      return x.ab.toLowerCase()<y.ab.toLowerCase()?-1:1;});
  }
  /* ---- Proofread: figures and tables ----
     What a journal's checklist asks of them: every numbered figure and
     table is mentioned in the text, they are first mentioned in the order
     of their numbers, and a mention is of one that is there.
     opt.things are this logbook's numbered figures and tables, [{kind, n,
     w, words, key, go}]. A paragraph's references (\ref and the rest),
     already looked up, are p.refs: [{a, b, w, to, miss}], `to` the things
     each names and `miss` what is wrong with a name that leads nowhere.
     A mention typed out ("Fig. 3", "Tables 1 and 2") is read from the
     words. While a logbook has no numbered figure of a kind, typed
     mentions of that kind are left alone: the numbers are the writer's. */
  var LB_PROOF_FIGRE=/(^|[^A-Za-z])(figures?|figs?\.?|tables?|tabs?\.)[ \xa0]*([0-9]+[a-z]?(?:[ \xa0]*(?:,|and|&|–|-|to)[ \xa0]*[0-9]+[a-z]?)*)/gi;
  /* "2–4, 6 and 7a" is 2, 3, 4, 6 and 7 */
  function lbProofNos(s){
    var out=[],m,re=/([0-9]+)[a-z]?(?:[ \xa0]*(?:–|-|to)[ \xa0]*([0-9]+))?/gi;
    while((m=re.exec(s))){
      var x=+m[1],y=m[2]?+m[2]:x;
      if(y<x||y-x>50) y=x;
      for(var n=x;n<=y;n++) if(out.indexOf(n)<0) out.push(n);
    }
    return out;
  }
  /* A mention of a figure in another work: "their Figure 2", "Fig. 3 of
     Smith", "(Smith 2020, Fig. 3)". Left alone. */
  function lbProofTheirs(t,a,b){
    if(/(?:['’]s|\btheir|\bhis|\bher|\bwhose)\s+$/i.test(t.slice(Math.max(0,a-12),a)))
      return true;
    if(new RegExp('^\\s+(?:of|in|from)\\s+(?:[A-Z]|'+LB_PROOF_BLANK+')')
      .test(t.slice(b,b+40))) return true;
    var open=t.lastIndexOf('(',a),shut=open<0?-1:t.indexOf(')',open);
    return open>=0&&(shut<0||shut>=a)
      &&new RegExp('[12][0-9]{3}|'+LB_PROOF_BLANK).test(t.slice(open,a));
  }
  /* every mention, in reading order: {i, a, b, w, to, miss, kind, ns} */
  function lbProofMentions(P,things){
    var has={},byNo={},out=[];
    things.forEach(function(x,k){has[x.kind]=1;byNo[x.kind+':'+x.n]=k;});
    P.forEach(function(p,i){
      if(p.skip) return;
      (p.refs||[]).forEach(function(r){
        out.push({i:i,a:r.a,b:r.b,w:r.w,to:r.to||[],miss:r.miss||[]});});
      var re=LB_PROOF_FIGRE,t=p.t,m;
      re.lastIndex=0;
      while((m=re.exec(t))){
        var a=m.index+m[1].length,b=m.index+m[0].length,
          kind=/^t/i.test(m[2])?'table':'figure';
        /* "Figure 2.3" is numbered by chapter, which these are not */
        if(t.charAt(b)==='.'&&/[0-9]/.test(t.charAt(b+1))) continue;
        if(!has[kind]||lbProofTheirs(t,a,b)) continue;
        var ns=lbProofNos(m[3]);
        out.push({i:i,a:a,b:b,w:p.raw.slice(a,b),kind:kind,ns:ns,miss:[],
          to:ns.map(function(n){return byNo[kind+':'+n];})
            .filter(function(k){return k!=null;})});
      }
    });
    return out.sort(function(x,y){return x.i-y.i||x.a-y.a;});
  }
  function lbProofFigs(P,things,off){
    var out=[],first=[],top={};
    things.forEach(function(x){top[x.kind]=Math.max(top[x.kind]||0,x.n);});
    lbProofMentions(P,things).forEach(function(m){
      /* a reference that leads nowhere is left to finish */
      if(!off.todo) m.miss.forEach(function(say){
        out.push({k:'todo',i:m.i,a:m.a,b:m.b,w:m.w,say:say,
          key:'todo:ref:'+m.w.slice(0,80)});});
      if(!off.figs&&m.ns){
        var no=m.ns.filter(function(n){return n>top[m.kind];})[0];
        if(no!=null){
          var Word=m.kind==='table'?'Table':'Figure';
          out.push({k:'figs',i:m.i,a:m.a,b:m.b,
            say:'There is no '+Word+' '+no+'; the last is '+Word+' '+top[m.kind],
            key:'figs:none:'+m.kind+no});
        }
      }
      m.to.forEach(function(k){if(!first[k]) first[k]=m;});
    });
    if(off.figs) return out;
    /* the first mentions in reading order, a mention of several at once
       ("Figures 3 and 2") being one place */
    var seen={};
    things.map(function(x,k){return k;})
      .filter(function(k){return first[k];})
      .sort(function(j,k){
        return first[j].i-first[k].i||first[j].a-first[k].a||j-k;})
      .forEach(function(k,_,all){
        var m=first[k],x=things[k];
        if(!seen[k]&&!m.said){
          var early=things.filter(function(y,j){
            return y.kind===x.kind&&y.n<x.n&&first[j]&&first[j]!==m&&!seen[j];
          }).sort(function(y,z){return y.n-z.n;})[0];
          if(early){
            m.said=1;
            out.push({k:'figs',i:m.i,a:m.a,b:m.b,w:m.w,
              say:'Mentioned before '+early.w,key:'figs:order:'+x.key});
          }
        }
        all.forEach(function(j){if(first[j]===m) seen[j]=1;});
      });
    things.forEach(function(x,k){
      if(first[k]) return;
      out.push({k:'figs',i:-1,a:0,b:0,
        w:x.w+(x.words?': '+x.words:''),say:'The text never mentions it',
        key:'figs:never:'+x.key,go:x.go});
    });
    return out;
  }
  /* ---- Proofread: headings ----
     The headings go down one level at a time (a Heading 3 straight under
     a Heading 1 skips one), and each has something under it before the
     next heading of its level. A heading at the very end is where the
     writing is still going on, and is left alone; so is one in a section
     with a figure that floats on its pages, since what is under a heading
     may then be the figure. */
  function lbProofHeads(P){
    var out=[],last=0;
    function lv(p){
      var m=/^h([123])$/.exec(p.st);
      return m&&p.raw.trim()?+m[1]:0;
    }
    P.forEach(function(p,i){
      var k=lv(p);
      if(!k) return;
      var a=p.raw.search(/\S/),b=p.raw.replace(/\s+$/,'').length,
        key=p.raw.trim().toLowerCase().slice(0,60);
      if(last&&k>last+1)
        out.push({k:'heads',i:i,a:a,b:b,
          say:'Heading '+k+' straight under Heading '+last,key:'heads:skip:'+key});
      last=k;
      if(p.fl) return;
      for(var j=i+1;j<P.length;j++){
        var q=P[j];
        if(!q.raw.trim()&&!q.obj) continue;
        var kq=lv(q);
        if(kq&&kq<=k) out.push({k:'heads',i:i,a:a,b:b,
          say:'Nothing under it before the next heading',key:'heads:empty:'+key});
        break;
      }
    });
    return out;
  }
  /* ---- Proofread: the numbers ------------------------------------------- */
  function lbProofSyl(w){
    w=String(w||'').toLowerCase().replace(/[^a-z]/g,'');
    if(w.length<=3) return w?1:0;
    w=w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/,'').replace(/^y/,'');
    return Math.max(1,(w.match(/[aeiouy]+/g)||[]).length);
  }
  /* the prose's sentences, the words in each, and Flesch's reading ease */
  function lbProofStats(paras){
    var sents=0,syl=0,longest=0;
    paras.forEach(function(p){
      if(p.skip||p.head||p.tb) return;
      lbProofSents(p.t).forEach(function(s){
        var n=lbProofCount(p.t.slice(s[0],s[1]));
        if(!n) return;
        sents++;
        if(n>longest) longest=n;
      });
      lbProofToks(p.t).forEach(function(k){syl+=lbProofSyl(k.w);});
    });
    var prose=0;
    paras.forEach(function(p){
      if(!p.skip&&!p.head&&!p.tb) prose+=lbProofToks(p.t).length;});
    var ease=(sents&&prose)?Math.round(206.835-1.015*(prose/sents)
      -84.6*(syl/prose)):null;
    return {sents:sents,per:sents?Math.round(prose/sents):0,
      longest:longest,
      ease:ease==null?null:Math.max(0,Math.min(100,ease))};
  }
  /* ---- Proofread: the whole logbook -------------------------------------
     paras: [{t, st, tb, skip, obj, fl, refs}] in order (`skip` for a
     paragraph that is not the logbook's own to change, `obj` for a
     picture's line, `fl` for one in a section with a floating figure).
     opt: {lang, off: {kind: 1}, ok: {key: 1}, things} -- the kinds switched
     off, what has been ignored, and the numbered figures and tables. */
  function lbProofPrep(paras){
    return paras.map(function(p){
      var st=p.st||'',raw=String(p.t||'');
      return {raw:raw,t:lbProofMask(raw),st:st,tb:!!p.tb,
        head:LB_PROOF_HEAD.test(st),obj:!!p.obj,fl:!!p.fl,refs:p.refs||[],
        skip:!!p.skip||LB_PROOF_SKIP.test(st)||!raw.trim()};
    });
  }
  function lbProofNumbers(paras){return lbProofStats(lbProofPrep(paras));}
  function lbProofRun(paras,opt){
    opt=opt||{};
    var off=opt.off||{},ok=opt.ok||{},lang=opt.lang||'',
      en=!lang||/^en/i.test(lang),out=[];
    var P=lbProofPrep(paras);
    P.forEach(function(p,i){
      if(p.skip) return;
      var t=p.t,got=[];
      if(!off.todo) got=got.concat(lbProofTodo(t));
      if(!off.rep) got=got.concat(lbProofRep(t));
      if(!off.space&&!p.tb) got=got.concat(lbProofSpace(t,lang));
      if(!off.slip&&!p.tb&&!p.head&&en) got=got.concat(lbProofSlip(t));
      if(!p.head&&!p.tb){
        if(!off.long) got=got.concat(lbProofLong(t));
        if(en) got=got.concat(lbProofStyle(t,off));
      }
      got.forEach(function(f){f.i=i;out.push(f);});
    });
    if(!off.two) out=out.concat(lbProofTwo(P,lang,en));
    if(!off.abbr) out=out.concat(lbProofAbbr(P));
    out=out.concat(lbProofFigs(P,opt.things||[],off));
    if(!off.heads) out=out.concat(lbProofHeads(P));
    out.forEach(function(f){
      if(f.w==null) f.w=P[f.i].raw.slice(f.a,f.b);
      if(!f.key) f.key=f.k+':'+f.w.toLowerCase().replace(/\s+/g,' ').slice(0,80);
    });
    return out.filter(function(f){return !ok[f.key];})
      .sort(function(x,y){return x.i-y.i||x.a-y.a;});
  }
