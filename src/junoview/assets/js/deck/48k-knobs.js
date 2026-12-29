/* 48k-knobs.js: a value in some code, as something to drag.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A value and what it may be ----
     A line of code that gives a name one plain value, with a comment that
     says what it may be, is a control where the code is worked on:

       const turns = 2;       // 1 to 4, waves in view       a slider
       size = 0.8             # 0.2 to 1.4 step 0.1, height  the same
       trail = True           # on or off, leave a trail     a tick
       shape = "heart"        # heart | star, what it draws  a menu
       color = "accent"       # colour, of the ring          a colour
       label = "Passed"       # words, under the number      a box to type in

     The control writes the value into the line and nothing else, so the
     code is still all there is, and says what it says to whoever reads it. */
  var KNOB_NUM='-?(?:\\d+\\.?\\d*|\\.\\d+)(?:[eE][-+]?\\d+)?';
  /* how each language gives a name a value, and begins a comment */
  var KNOB_LANG={python:['^([A-Za-z_]\\w*)(\\s*=\\s*)','#'],
    r:['^([A-Za-z.][\\w.]*)(\\s*(?:<-|=)\\s*)','#'],
    javascript:['^(?:(?:const|let|var)\\s+)?([A-Za-z_$][\\w$]*)(\\s*=\\s*)',
      '//']};
  /* PURE. The lines that give a name one plain value: [{name, raw, says,
     at, end, cut, to}]. `raw` is the value as it is written, from `at` to
     `end`, `says` the comment after it, which begins at `cut`, and `to` the
     line's end. */
  function knobLines(src,lang){
    var L=KNOB_LANG[lang]||KNOB_LANG.javascript,out=[],from=0,
      line=new RegExp(L[0]+'("(?:[^"\\\\]|\\\\.)*"|\'(?:[^\'\\\\]|\\\\.)*\'|'
        +'[Tt]rue|[Ff]alse|TRUE|FALSE|'+KNOB_NUM+')(\\s*;?\\s*)(?:'+L[1]
        +'\\s*(.*))?$');
    String(src||'').split('\n').forEach(function(l){
      var m=line.exec(l),k;
      if(m){
        k={name:m[1],raw:m[3],says:(m[5]||'').replace(/\s+$/,''),
          at:from+l.indexOf(m[3],l.indexOf(m[2],m[1].length)+m[2].length),
          to:from+l.length};
        k.end=k.at+m[3].length;
        k.cut=m[5]==null?k.end+m[4].replace(/\s+$/,'').length
          :k.end+m[4].length;
        out.push(k);
      }
      from+=l.length+1;
    });
    return out;
  }
  /* PURE. [{name, kind, value, label, lo, hi, step, opts, at, end}], where
     `at` and `end` are the value's place in the text. */
  function knobsOf(src,lang){
    var out=[];
    knobLines(src,lang).forEach(function(l){
      var says=l.says,c=says.indexOf(','),
        may=(c<0?says:says.slice(0,c)).trim(),
        what=c<0?'':says.slice(c+1).trim(),v=l.raw,k={name:l.name},r;
      if(/^["']/.test(v)){
        v=knobText(v);
        if(/^colou?r$/i.test(may)) k.kind='color';
        else if(/^words$/i.test(may)) k.kind='words';
        else if(may.indexOf('|')>0){
          k.kind='choice';
          k.opts=may.split('|').map(function(x){return x.trim();})
            .filter(Boolean);
          if(k.opts.indexOf(v)<0) k.opts.unshift(v);
        } else return;
      } else if(/^[TtFf]/.test(v)){
        if(!/^on or off$/i.test(may)) return;
        k.kind='tick';v=/^t/i.test(v);
      } else {
        r=new RegExp('^('+KNOB_NUM+')\\s+to\\s+('+KNOB_NUM+')(?:\\s+step\\s+('
          +KNOB_NUM+'))?$').exec(may);
        if(!r||!(+r[2]>+r[1])) return;
        v=+v;
        k.kind='number';k.lo=Math.min(+r[1],v);k.hi=Math.max(+r[2],v);
        k.step=+r[3]>0?+r[3]:knobStep(+r[1],+r[2],[r[1],r[2],l.raw]);
      }
      k.value=v;
      k.label=knobUp(what||knobWord(l.name));
      k.at=l.at;k.end=l.end;
      out.push(k);
    });
    return out;
  }
  /* PURE. Every plain value in some code that a slider, a tick or a few
     words to pick from could change: what knobsOf says of one whose comment
     says what it may be, and a guess (`guess`) for any other, whose comment,
     if it has one, is what it is called. `raw` is the value as written. */
  function knobsMay(src,lang){
    var said={},seen={},out=[];
    knobsOf(src,lang).forEach(function(k){said[k.name]=said[k.name]||k;});
    knobLines(src,lang).forEach(function(l){
      if(seen[l.name]) return;
      seen[l.name]=1;
      var k=said[l.name],whole;
      /* (no words yet: what the code itself fills in) */
      if(!k&&/^(""|'')$/.test(l.raw)) return;
      if(!k){
        k={name:l.name,guess:true,label:knobUp(l.says||knobWord(l.name)),
          at:l.at,end:l.end};
        if(/^["']/.test(l.raw)){
          k.kind='choice';k.value=knobText(l.raw);k.opts=[k.value];
        } else if(/^[TtFf]/.test(l.raw)){
          k.kind='tick';k.value=/^t/i.test(l.raw);
        } else {
          whole=/^-?\d+$/.test(l.raw);
          k.kind='number';k.value=+l.raw;
          k.lo=knobGuess(k.value,whole)[0];k.hi=knobGuess(k.value,whole)[1];
          k.step=knobStep(k.lo,k.hi,[String(k.lo),String(k.hi),l.raw]);
        }
      }
      k.raw=l.raw;
      if(k.kind!=='words'&&k.kind!=='color') out.push(k);
    });
    return out;
  }
  /* PURE. From where to where a number might go, when nothing says: about
     twice as far as it is, to something round. A whole one is 1 at least,
     so that a count is never none. */
  function knobGuess(v,whole){
    var m=Math.abs(v)*2||(whole?10:1),p=Math.pow(10,
      Math.floor(Math.log10(m)+1e-9)),f=m/p,
      hi=+(p*(f<=1?1:f<=2?2:f<=5?5:10)).toPrecision(1);
    if(whole) hi=Math.max(hi,10);
    return v<0?[-hi,hi]:[whole&&v>0?1:0,hi];
  }
  /* PURE. How far a drag of one goes at a time: 1 between whole numbers,
     else something round that makes about a hundred of it */
  function knobStep(lo,hi,said){
    if(said.every(function(x){return /^-?\d+$/.test(x);})) return 1;
    var p=Math.pow(10,Math.floor(Math.log10((hi-lo)/60)+1e-9)),
      f=(hi-lo)/60/p;
    return +(p*(f<1.5?1:f<3.5?2:5)).toPrecision(2);
  }
  /* PURE. A number as it is shown beside its slider: to as many places as
     the slider goes by, so that nothing beside it moves as it changes */
  function knobShown(v,step){
    function dp(x){
      var m=/^-?\d*\.?(\d*)(?:e([-+]\d+))?$/.exec(String(x));
      return m?Math.max(0,m[1].length-(+m[2]||0)):0;}
    return (+v).toFixed(Math.min(12,Math.max(dp(+step),dp(+v))))
      .replace('-','\u2212');
  }
  /* a name in the code as words, where nothing says what to call it */
  function knobWord(n){return n.replace(/[_.]+/g,' ').trim()||n;}
  function knobUp(t){
    return t.replace(/^./,function(c){return c.toUpperCase();});}
  /* what is between a string's quotes, and a string of it */
  function knobText(q){
    return q.slice(1,-1).replace(/\\(.)/g,function(_,c){
      return c==='n'?'\n':c==='t'?'\t':c;});}
  function knobQuote(t,q){
    return q+String(t).replace(/\\/g,'\\\\').replace(/\n/g,'\\n')
      .split(q).join('\\'+q)+q;}
  /* PURE. The code with one of them given another value */
  function knobSet(src,lang,name,v){
    var k=knobsOf(src,lang).filter(function(x){return x.name===name;})[0];
    return k?knobWrite(src,lang,k,v):src;
  }
  /* PURE. The code with the value of `k`, one of its own, now `v`. The
     comment keeps its column while there is room, and in Python a number
     written with a point keeps one: it is another kind of number. */
  function knobWrite(src,lang,k,v){
    var was=src.slice(k.at,k.end),now;
    if(k.kind==='tick') now=lang==='python'?(v?'True':'False')
      :lang==='r'?(v?'TRUE':'FALSE'):(v?'true':'false');
    else if(k.kind==='number'){
      v=Math.max(k.lo,Math.min(k.hi,+v));
      if(!isFinite(v)) return src;
      now=String(+v.toFixed(Math.max(0,Math.ceil(-Math.log10(k.step)-1e-9)+1)));
      if(lang==='python'&&/\./.test(was)&&/^-?\d+$/.test(now)) now+='.0';
    } else now=knobQuote(v,was.charAt(0));
    var rest=src.slice(k.end),gap=/^(;?)( +)(?=\/\/|#)/.exec(rest),
      more=now.length-was.length;
    if(gap) rest=gap[1]+new Array(Math.max(1,gap[2].length-more)+1).join(' ')
      +rest.slice(gap[0].length);
    return src.slice(0,k.at)+now+rest;
  }
  /* PURE. Some code with every one of them as it is in some other: is it
     the same code, but for where its sliders are? */
  function knobsLike(src,other,lang){
    var a=knobsOf(src,lang),o=other;
    a.forEach(function(k){o=knobSet(o,lang,k.name,k.value);});
    return o.replace(/[ \t]+/g,' ').trim()===String(src||'')
      .replace(/[ \t]+/g,' ').trim();
  }
  /* PURE. `to`, the same code in the other language, with every one of them
     as it is in `src`. They are in the same order in both, and not always
     of the same name: `from` is a word that Python keeps for itself. */
  function knobsCarry(src,lang,to,toLang){
    var names=knobsOf(to,toLang).map(function(k){return k.name;});
    knobsOf(src,lang).forEach(function(k,i){
      if(names[i]) to=knobSet(to,toLang,names[i],k.value);});
    return to;
  }

  /* ---- Their controls ---- */
  /* the colours there are to pick from: the presentation's own, which
     change with it, then the ones that do not */
  var KNOB_INKS=[['accent','Accent'],['ink','Text'],['quiet','Quiet text'],
    ['warm','Warm'],['lift','Lift'],['blue','Blue'],['red','Red'],
    ['green','Green'],['orange','Orange'],['yellow','Yellow'],
    ['purple','Purple'],['pink','Pink'],['teal','Teal'],['grey','Grey']];
  /* `host` gets a row for each; `set(name, value, done)` is called as one
     moves, and with `done` when it is let go. Drawn again with the same
     knobs, a row keeps its control: one being dragged is not taken away. */
  function knobRows(host,src,lang,set){
    var ks=knobsOf(src,lang),was=host._knobs||{},key=ks.map(function(k){
      return [k.name,k.kind,k.label,k.lo,k.hi,k.step,(k.opts||[]).join('|')]
        .join('\u0001');}).join('\u0002');
    if(was.key===key&&was.set===set){
      ks.forEach(function(k,i){was.rows[i](k.value);});
      return ks;
    }
    host.textContent='';
    var rows=ks.map(function(k){return knobRow(host,k,function(v,done){
      set(k.name,v,done);});});
    host._knobs={key:key,set:set,rows:rows};
    return ks;
  }
  /* one row; hands back what shows another value in it */
  function knobRow(host,k,set){
    var row=document.createElement('div'),id='kn'+(++knobRow.n),el,out;
    row.className='kn-row';
    var lab=document.createElement('label');
    lab.className='kn-lab';lab.htmlFor=id;lab.textContent=k.label;
    row.appendChild(lab);
    function put(tag,props){
      var e=document.createElement(tag);
      Object.keys(props).forEach(function(p){e[p]=props[p];});
      row.appendChild(e);
      return e;
    }
    if(k.kind==='number'){
      el=put('input',{type:'range',id:id,min:k.lo,max:k.hi,step:k.step,
        className:'kn-range'});
      out=put('input',{type:'number',className:'kn-num',min:k.lo,max:k.hi,
        step:k.step});
      out.setAttribute('aria-label',k.label);
      el.addEventListener('input',function(){
        out.value=el.value;set(+el.value,false);});
      el.addEventListener('change',function(){set(+el.value,true);});
      out.addEventListener('change',function(){
        if(out.value===''||!isFinite(+out.value)){out.value=el.value;return;}
        el.value=out.value;out.value=el.value;set(+el.value,true);});
    } else if(k.kind==='tick'){
      el=put('input',{type:'checkbox',id:id,className:'kn-tick'});
      el.addEventListener('change',function(){set(el.checked,true);});
    } else if(k.kind==='words'){
      el=put('input',{type:'text',id:id,className:'kn-text'});
      el.addEventListener('input',function(){set(el.value,false);});
      el.addEventListener('change',function(){set(el.value,true);});
    } else {
      el=put('select',{id:id,className:'kn-sel'});
      (k.kind==='color'?KNOB_INKS:k.opts.map(function(o){
        return [o,knobUp(o)];}))
        .forEach(function(o){
          var x=document.createElement('option');
          x.value=o[0];x.textContent=o[1];el.appendChild(x);});
      if(k.kind==='color'){
        out=put('input',{type:'color',className:'kn-color'});
        out.title='Any other colour';
        out.setAttribute('aria-label',k.label+': any other colour');
        out.addEventListener('input',function(){set(out.value,false);});
        out.addEventListener('change',function(){set(out.value,true);});
      }
      el.addEventListener('change',function(){set(el.value,true);});
    }
    el.setAttribute('data-knob',k.name);
    host.appendChild(row);
    function show(v){
      var on=document.activeElement;
      if(k.kind==='tick'){el.checked=!!v;return;}
      if(k.kind==='color'){
        var own=KNOB_INKS.some(function(o){return o[0]===v;}),
          x=el.querySelector('option[data-own]');
        if(x) x.remove();
        if(!own){
          x=document.createElement('option');x.setAttribute('data-own','1');
          x.value=v;x.textContent=v;el.appendChild(x);}
        el.value=v;
        out.value=knobHex(v);
        return;
      }
      if(el!==on) el.value=v;
      if(out&&out!==on) out.value=v;
    }
    show(k.value);
    return show;
  }
  knobRow.n=0;
  /* a colour by its name, as a colour input takes one */
  function knobHex(v){
    var K=flmKit();
    return K.hex(K.rgb(v,mmdPal(pres&&pres.slides&&pres.slides[cur])));
  }
