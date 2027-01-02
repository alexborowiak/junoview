/* 22-autocorrect.js: AutoCorrect as you type. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- AutoCorrect ----
     PowerPoint's, the parts people notice: straight quotes curl, -- is an
     en dash and a third hyphen makes it an em dash, (c) (r) (tm) are the
     three signs, ... is an ellipsis, and -> <- => <=> are arrows.

     1. It runs the moment the last character is typed, through the
        browser's own insertText, so the correction is a step of the box's
        own undo and Ctrl+Z straight after puts back what was typed.
     2. It does not run where it would break something: a Markdown box (its
        words are source), a box set in the mono face (code), an equation,
        and, on the line being typed, inside $maths$ or `code` (the prime in
        $f'(x)$ must stay a prime).
     3. Text > AutoCorrect opens the list: the switch, the person's own
        replacements, and every built-in one with a tick. All of it is kept
        in this browser: a habit of the person, not a fact about the deck.
        The first correction this browser makes says what happened and
        offers to turn it off. */
  var AC_KEY='jv-autocorrect',AC_TOLD='jv-autocorrect-told';
  function acOn(){
    try{return localStorage.getItem(AC_KEY)!=='0';}catch(e){return true;}
  }
  function acSet(on){
    try{
      if(on) localStorage.removeItem(AC_KEY);
      else localStorage.setItem(AC_KEY,'0');
    }catch(e){}
    acSync();
  }
  function acSync(){
    var b=$('#tx-autocorrect'); if(!b) return;
    b.setAttribute('aria-pressed',acOn().toString());
  }
  /* longest first: <=> before =>, the em dash before the en dash */
  var AC_RULES=[['<=>','\u21d4'],['(tm)','\u2122'],['(TM)','\u2122'],
    ['(c)','\u00a9'],['(C)','\u00a9'],['(r)','\u00ae'],['(R)','\u00ae'],
    ['...','\u2026'],['\u2013-','\u2014'],['---','\u2014'],['--','\u2013'],
    ['\u2013>','\u2192'],['->','\u2192'],['<-','\u2190'],['=>','\u21d2']];
  /* every rule's last character */
  var AC_LAST='"\'->).';
  /* what ends a word, so that the word before it is put right */
  var AC_ENDS=' .,;:!?)';
  /* a character that may correct something: anything else is typed on */
  function acMay(ch){
    return !!ch&&(ch==='\u00a0'||AC_ENDS.indexOf(ch)>=0||AC_LAST.indexOf(ch)>=0);
  }
  /* Word's commonest slips, put right as what ends them is typed;
     a lone i is I. Whole words only, and a capital stays a capital. */
  var AC_WORDS={teh:'the',hte:'the',adn:'and',nad:'and',taht:'that',
    thier:'their',wich:'which',becuase:'because',recieve:'receive',
    recieved:'received',seperate:'separate',definately:'definitely',
    occured:'occurred',untill:'until',alot:'a lot',i:'I'};
  /* A replacement of the person's own that `txt` ends with: {len, fix}, or
     null. The longest wins. One written in small letters is found with
     any capitals, and a capital first letter stays a capital; any other is
     found as it is written. */
  function acOwn(txt,add){
    var t=txt.replace(/\u00a0/g,' '),best=null;
    add.forEach(function(r){
      var f=r[0],tail=t.slice(-f.length),low=/^[a-z ]+$/.test(f);
      if(best&&best.len>=f.length) return;
      if((low?tail.toLowerCase():tail)!==f) return;
      var b=t.charAt(t.length-f.length-1);
      if(b&&!/[\s(\[\u201c\u2018"\x27\u2014\u2013-]/.test(b)) return;
      var fix=r[1];
      if(low&&tail.charAt(0)!==f.charAt(0))
        fix=fix.charAt(0).toUpperCase()+fix.slice(1);
      if(fix!==tail) best={len:f.length,fix:fix};
    });
    return best;
  }
  /* what the words before a typed space, or other end of a word, become:
     one of the person's own replacements or a slip put right ({len, fix}),
     or a web address made a link ({len, url}), else null. `txt` is the
     text up to the end, in the one run being typed, `mine` what acMine
     reads, and `end` the character typed (a space when left out). */
  function acWord(txt,mine,end){
    var add=mine&&mine.add||[],off=mine&&mine.off||[];
    var sp=!end||end===' ',own=acOwn(txt,add);
    if(own) return own;
    var u=sp&&off.indexOf('www')<0&&/(^|\s)((?:https?:\/\/|www\.)[^\s<>"]+)$/.exec(txt);
    if(u){
      /* a full stop or bracket after an address ends the sentence */
      var url=u[2].replace(/[.,;:!?)\]'\u2019\u201d]+$/,'');
      if(url.length<5||/^www\.?$/.test(url)) return null;
      return {len:u[2].length,cut:u[2].length-url.length,
        url:(/^www\./.test(url)?'https://':'')+url,text:url};
    }
    var m=/(^|[\s(\[\u201c\u2018"'\u2014\u2013-])([A-Za-z]+)$/.exec(txt);
    if(!m) return null;
    var w=m[2],low=w.toLowerCase();
    /* its own words only: "constructor" is on every object */
    if(!Object.prototype.hasOwnProperty.call(AC_WORDS,low)
      ||off.indexOf(low)>=0) return null;
    var fix=AC_WORDS[low];
    /* I alone, as typed: not an i of a list ("(i", "[i" or "i)"), the
       start of i.e., nor a capital already */
    if(low==='i') return (w==='i'&&(sp||end===',')&&!/[(\[]$/.test(m[1]))
      ?{len:1,fix:'I'}:null;
    if(w===fix) return null;
    if(w.charAt(0)!==low.charAt(0)) fix=fix.charAt(0).toUpperCase()+fix.slice(1);
    return {len:w.length,fix:fix};
  }
  /* a word just ended: the word or address before the caret, in the text
     the caret is in (never the whole box, which a long logbook would make
     slow); `end` is the character that ended it */
  function acSpace(el,node,off,end){
    var fin=off-(end?1:0);   /* where the word ends */
    if(fin<1) return false;
    var txt=node.nodeValue.slice(0,fin);
    if(acGuarded(txt)) return false;
    var hit=acWord(txt,acMine(),end); if(!hit) return false;
    var sel=window.getSelection(),rg=document.createRange();
    if(hit.url){
      /* never an address already inside a link */
      if(node.parentNode&&node.parentNode.closest
         &&node.parentNode.closest('a')) return false;
      if(!end) return false;   /* (Enter leaves an address as typed) */
      var st=fin-hit.len;
      rg.setStart(node,st);rg.setEnd(node,st+hit.text.length);
      sel.removeAllRanges();sel.addRange(rg);
      try{document.execCommand('createLink',false,hit.url);}
      catch(err){return false;}
      /* the caret back after the space */
      var a=sel.anchorNode&&sel.anchorNode.parentNode
        &&sel.anchorNode.parentNode.closest?sel.anchorNode.parentNode.closest('a'):null;
      var after=a&&a.nextSibling;
      if(after&&after.nodeType===3){
        var at=Math.min(after.nodeValue.length,hit.cut+1);
        var r2=document.createRange();r2.setStart(after,at);r2.collapse(true);
        sel.removeAllRanges();sel.addRange(r2);
      } else sel.collapseToEnd();
      acTell(hit.text,null);
      return true;
    }
    var was=txt.slice(-hit.len);
    if(!acPut(el,node,fin-hit.len,fin,hit.fix,end)) return false;
    acTell(was,hit.fix);
    return true;
  }
  /* The letters from `a` to `b` of the text the caret is in become `txt`,
     the caret after them and after `end`, the character that ended them.
     Where the editor keeps its own undo they are written in their place, so
     a run they are all the words of (a marker's, a face's, a link's) stays.
     Elsewhere the words have no looks, and the browser's undo needs its
     command. */
  function acPut(el,node,a,b,txt,end){
    var sel=window.getSelection(),rg=document.createRange(),n=end?1:0;
    if(el.__jvOp){
      node.replaceData(a,b-a,txt);
      rg.setStart(node,a+txt.length+n);rg.collapse(true);
      sel.removeAllRanges();sel.addRange(rg);
      return true;
    }
    rg.setStart(node,a);rg.setEnd(node,b+n);
    sel.removeAllRanges();sel.addRange(rg);
    try{document.execCommand('insertText',false,txt+(end||''));}
    catch(err){return false;}
    return true;
  }
  /* a quote opens at the start of a line, after a space, an opening
     bracket or a dash, and closes everywhere else -- which is what gives
     "it's" its apostrophe */
  function acQuote(prev,dbl){
    /* an opening brace is asked for by its code: a brace in the
       pattern would throw every brace-counting reader of this file */
    var open=!prev||/[\s(\[\u2014\u2013\u201c\u2018\/-]/.test(prev)
      ||prev.charCodeAt(0)===123;
    if(dbl) return open?'\u201c':'\u201d';
    return open?'\u2018':'\u2019';
  }
  /* the line being typed, up to the caret, read the way caseNodes reads
     a box: a line break wherever a line or a list item begins */
  function acLine(el,node,off){
    var cn=caseNodes(el),at=-1;
    for(var i=0;i<cn.list.length;i++)
      if(cn.list[i].n===node){at=cn.list[i].at+off;break;}
    if(at<0) return null;
    return cn.full.slice(cn.full.lastIndexOf('\n',at-1)+1,at);
  }
  /* inside maths or code on this line: an odd number of $ (an escaped
     \$ is a dollar sign) or of backticks, or an open \( */
  function acGuarded(line){
    var d=(line.replace(/\\\$/g,'').match(/\$/g)||[]).length;
    var b=(line.match(/`/g)||[]).length;
    var po=(line.match(/\\\(/g)||[]).length,pc=(line.match(/\\\)/g)||[]).length;
    return d%2===1||b%2===1||po>pc;
  }
  /* what `line` (ending in the character just typed) becomes: [pattern
     length, replacement], or null. `off` holds the ones turned off, by
     the names acBuiltIn gives them. */
  function acRule(line,off){
    var ch=line.charAt(line.length-1),no=off||[];
    if(ch==='"'||ch==='\'') return no.indexOf('"')>=0?null
      :[1,acQuote(line.charAt(line.length-2),ch==='"')];
    for(var i=0;i<AC_RULES.length;i++){
      var r=AC_RULES[i];
      /* a dash already made from two hyphens counts as them */
      var nm=r[0].toLowerCase().replace('\u2013>','->').replace('\u2013','--');
      if(line.slice(-r[0].length)===r[0]&&no.indexOf(nm)<0)
        return [r[0].length,r[1]];
    }
    return null;
  }
  /* one `input` from a box or a table cell being typed in; `a` is its
     item, for the boxes that are never corrected */
  function autoCorrect(el,e,a){
    if(!e||e.inputType!=='insertText'||e.isComposing) return false;
    var ch=String(e.data||'');
    ch=ch.charAt(ch.length-1);
    var end=ch==='\u00a0'?' ':ch&&AC_ENDS.indexOf(ch)>=0?ch:'';
    if(!acMay(ch)||!acOn()) return false;
    if(el.classList&&el.classList.contains('an-md')) return false;
    if(a&&(a.md||a.maths||a.font==='mono')) return false;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||!sel.isCollapsed) return false;
    var node=sel.focusNode,off=sel.focusOffset;
    if(!node||node.nodeType!==3||!el.contains(node)) return false;
    /* nor in a logbook's code block, which is typed as it is */
    if(typeof paraIsCode==='function'&&paraIsCode(node.parentNode.closest('p')))
      return false;
    /* nor in code words marked inside a line */
    if(node.parentNode.closest&&node.parentNode.closest('code')) return false;
    if(end&&acSpace(el,node,off,end)) return true;
    if(end&&AC_LAST.indexOf(end)<0) return false;
    var line=acLine(el,node,off);
    if(line==null||acGuarded(line)) return false;
    var hit=acRule(line,acMine().off); if(!hit) return false;
    var len=hit[0],was=line.slice(-len);
    /* the whole pattern must be in the text the caret is in: one typed
       across the edge of a bold run is left exactly as typed */
    if(off<len||node.nodeValue.slice(off-len,off)!==was) return false;
    if(!acPut(el,node,off-len,off,hit[1])) return false;
    acTell(was,hit[1]);
    return true;
  }
  /* Enter ends a word as a space does, and is not typed yet: the word
     before the caret is put right, then the line begins. */
  function acEnter(el,a){
    if(!acOn()||(el.classList&&el.classList.contains('an-md'))) return false;
    if(a&&(a.md||a.maths||a.font==='mono')) return false;
    var sel=window.getSelection();
    if(!sel||!sel.rangeCount||!sel.isCollapsed) return false;
    var node=sel.focusNode;
    if(!node||node.nodeType!==3||!el.contains(node)) return false;
    var up=node.parentNode;
    if(typeof paraIsCode==='function'&&paraIsCode(up.closest('p'))) return false;
    if(up.closest('code')) return false;
    return acSpace(el,node,sel.focusOffset,'');
  }
  /* Enter or Tab leaving a table's cell, whose words stay whole: only a word
     that ends where the caret is. */
  function acLeave(el,a){
    var sel=window.getSelection(),n=sel&&sel.focusNode;
    if(!n||n.nodeType!==3
      ||/[A-Za-z0-9_\u00C0-\u024F]/.test(n.data.charAt(sel.focusOffset)))
      return false;
    return acEnter(el,a);
  }
  /* `now`: what it became, null for an address made a link */
  function acTell(was,now){
    try{
      if(localStorage.getItem(AC_TOLD)) return;
      localStorage.setItem(AC_TOLD,'1');
    }catch(e){
      if(acTell.done) return;
      acTell.done=true;
    }
    /* said once, so it names the other things AutoCorrect changes too. A
       quote is said in words: quotes round a quote mark read as a slip. */
    var qt=was==='"'||was==='\'';
    toastUndo('AutoCorrect '+(qt?'made a straight quote curly'
        :now===null?'made \u201c'+was+'\u201d a link'
        :'changed \u201c'+was+'\u201d to \u201c'+now+'\u201d')
      +'. It also '+(qt?'':'curls quotes, ')+'makes dashes, arrows and signs, '
      +'and puts right common slips. Ctrl+Z undoes a change',
      'Turn AutoCorrect off',
      function(){
        acSet(false);
        toast('AutoCorrect off');
      },10000);
  }
  /* ---- AutoCorrect's list ----
     {add: [[replace, with], ...], off: [the built-in ones turned off]},
     kept in this browser. Pure: whatever the store holds becomes that. */
  var AC_MINE='jv-autocorrect-mine';
  function acMineNorm(x){
    var o={add:[],off:[]};
    function words(v,n){
      return typeof v==='string'?v.replace(/\s+/g,' ').trim().slice(0,n):'';}
    if(!x||typeof x!=='object') return o;
    (Array.isArray(x.add)?x.add:[]).forEach(function(r){
      if(!Array.isArray(r)||o.add.length>=500) return;
      var f=words(r[0],40),t=words(r[1],200);
      if(!f||!t||f===t||o.add.some(function(q){return q[0]===f;})) return;
      o.add.push([f,t]);
    });
    (Array.isArray(x.off)?x.off:[]).forEach(function(k){
      var w=words(k,40);
      if(w&&o.off.length<100&&o.off.indexOf(w)<0) o.off.push(w);});
    return o;
  }
  function acMine(){
    try{return acMineNorm(JSON.parse(localStorage.getItem(AC_MINE)||'null'));}
    catch(e){return acMineNorm(null);}
  }
  function acMineSet(o){
    var n=acMineNorm(o);
    try{
      if(n.add.length||n.off.length)
        localStorage.setItem(AC_MINE,JSON.stringify(n));
      else localStorage.removeItem(AC_MINE);
    }catch(e){toast('This browser would not keep that');}
  }
  /* every built-in correction as the list shows it: [its name in `off`,
     what is typed, what it becomes] */
  function acBuiltIn(){
    return [['"','Straight quotes','\u201ccurly\u201d'],
      ['--','--','\u2013'],['---','---','\u2014'],['...','...','\u2026'],
      ['(c)','(c)','\u00a9'],['(r)','(r)','\u00ae'],['(tm)','(tm)','\u2122'],
      ['->','->','\u2192'],['<-','<-','\u2190'],['=>','=>','\u21d2'],
      ['<=>','<=>','\u21d4'],['www','Web addresses','links']]
      .concat(Object.keys(AC_WORDS).map(function(k){
        return [k,k,AC_WORDS[k]];}));
  }
  function acPanel(btn){
    var old=$('#ac-pop');
    if(old){overlayHide(old);return;}
    var m=document.createElement('div');
    m.className='sh-menu tok-pop ac-pop';m.id='ac-pop';
    /* what is typed and what it becomes, side by side: an arrow between
       them would be one more arrow in a list of arrows */
    function pair(a,b){
      var s=document.createElement('span');s.className='ac-pair';
      [a,b].forEach(function(t){
        var e=document.createElement('span');e.textContent=t;
        s.appendChild(e);});
      s.title=a+' becomes '+b;
      return s;
    }
    function tick(host,say,on,fn){
      var l=document.createElement('label');l.className='find-ck';
      var c=document.createElement('input');c.type='checkbox';c.checked=on;
      c.addEventListener('change',function(){fn(c.checked);});
      var s=say;
      if(typeof say==='string'){
        s=document.createElement('span');s.textContent=say;
      } else c.setAttribute('aria-label',say.title);
      l.appendChild(c);l.appendChild(s);host.appendChild(l);
    }
    menuHead(m,'AutoCorrect');
    tick(m,'Correct as you type',acOn(),acSet);
    menuHead(m,'your own');
    var mine=document.createElement('div');mine.className='ac-mine';
    function field(say){
      var l=document.createElement('label');l.className='ac-f';
      var s=document.createElement('span');s.textContent=say;
      var i=document.createElement('input');i.type='text';i.className='ff-in';
      i.autocomplete='off';i.spellcheck=false;
      l.appendChild(s);l.appendChild(i);return l;
    }
    var form=document.createElement('div');form.className='ac-new';
    var fl=field('Replace'),tl=field('With');
    var from=fl.lastChild,to=tl.lastChild;
    from.maxLength=40;to.maxLength=200;
    var add=document.createElement('button');add.type='button';
    add.className='dbtn ac-add';add.innerHTML=bic('plus')+' Add';
    add.title='Replace the first with the second as you type';
    function put(){
      var f=from.value.trim(),t=to.value.trim();
      if(!f||!t){(f?to:from).focus();return;}
      if(f===t){toast('The two are the same');to.focus();return;}
      var o=acMine();
      o.add=o.add.filter(function(r){return r[0]!==f;});
      o.add.unshift([f,t]);
      acMineSet(o);from.value=to.value='';draw();from.focus();
    }
    add.addEventListener('click',put);
    from.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();to.focus();}});
    to.addEventListener('keydown',function(e){
      if(e.key==='Enter'){e.preventDefault();put();}});
    [fl,tl,add].forEach(function(x){form.appendChild(x);});
    m.appendChild(form);m.appendChild(mine);
    function draw(){
      mine.textContent='';
      acMine().add.forEach(function(r){
        var d=document.createElement('div');d.className='ac-row';
        var s=pair(r[0],r[1]);
        var x=document.createElement('button');x.type='button';
        x.className='dbtn';x.innerHTML=bic('trash')+' Remove';
        x.setAttribute('aria-label','Remove '+r[0]);
        x.addEventListener('click',function(){
          var o=acMine();
          o.add=o.add.filter(function(q){return q[0]!==r[0];});
          acMineSet(o);draw();from.focus();
        });
        d.appendChild(s);d.appendChild(x);mine.appendChild(d);
      });
    }
    draw();
    menuHead(m,'built in');
    var all=document.createElement('div');all.className='ac-all';
    var off=acMine().off;
    acBuiltIn().forEach(function(r){
      tick(all,pair(r[1],r[2]),off.indexOf(r[0])<0,function(on){
        var o=acMine();
        o.off=o.off.filter(function(k){return k!==r[0];});
        if(!on) o.off.push(r[0]);
        acMineSet(o);
      });
    });
    m.appendChild(all);
    overlayMount(btn,m);
    floatBelowRibbon(m);
  }
  /* the tile, from the boot sequence */
  function acBoot(){
    var b=$('#tx-autocorrect'); if(!b) return;
    acSync();
    b.addEventListener('click',function(e){e.stopPropagation();acPanel(b);});
  }
