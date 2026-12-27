  /* ---- Every way in, and every way out ----
     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     One list. Whatever offers an entrance or an exit, names it, plays it
     or writes it to a file reads it here.

       id        what a presentation stores (a.anim.type, a.outfx.type)
       a, z      what it is called coming in, and going out
       g         the heading it stands under
       k         its letter in Quick animate, for the few that have one
       s, e      seconds coming in, and going out where that differs. With
                 no `s` it lasts as long as there is to draw or to type
                 (fxOwn)
       p         its pace, a CSS timing function; the keyframes of some
                 hold their own
       d         the directions it has, the one it starts with first
       js        drawn by fxKit (48a2), not by keyframes
       w         only for words
       o         its own keyframes going out
       say, bye  what it does, coming in and going out

     The keyframes are deck.css's, anIn-<id>. An exit plays the same ones
     backwards, or anOut-<o>.

     How an object arrives is a.anim {type, order, dir, dur, ...}. When it
     leaves is a.out, a click; how is a.outfx {type, dir, dur}, and with
     none of that it fades. A direction or a length that is the effect's
     own is not stored. */
  var FX_IN='cubic-bezier(.2,.7,.2,1)',FX_ON='cubic-bezier(.45,.05,.3,1)';
  var FX=[
    {id:'appear',a:'Appear',z:'At once',g:'Plain',k:'A',s:0,
      say:'There at once',bye:'Gone at once'},
    {id:'fade',a:'Fade',z:'Fade',g:'Plain',k:'F',s:0.45,e:0.3,p:'ease',
      say:'Comes up softly',bye:'Fades away'},
    {id:'rise',a:'Float in',z:'Float away',g:'Plain',k:'U',s:0.5,p:FX_IN,
      d:['b','t','l','r'],say:'Drifts a short way into its place',
      bye:'Drifts a short way off as it fades'},
    {id:'zoom',a:'Grow',z:'Shrink',g:'Plain',k:'G',s:0.45,p:FX_IN,
      say:'Grows to its size',bye:'Shrinks away'},
    {id:'slide',a:'Fly in',z:'Fly out',g:'Plain',k:'L',s:0.6,p:FX_IN,
      d:['l','r','t','b','tl','tr','bl','br'],
      say:'Flies in from past the edge of the slide',
      bye:'Flies off past the edge of the slide'},
    {id:'wipe',a:'Wipe',z:'Wipe away',g:'Uncover',s:0.7,p:FX_ON,
      d:['l','r','t','b'],say:'Uncovered from one side to the other',
      bye:'Wiped away from one side to the other'},
    {id:'draw',a:'Draw',z:'Rub out',g:'Uncover',js:1,
      say:'Drawn as you watch: lines run, words and equations are written, '
        +'a chart plots itself',
      bye:'Rubbed out, the last of it first'},
    {id:'split',a:'Split open',z:'Close up',g:'Uncover',s:0.7,p:FX_ON,
      d:['x','y'],say:'Opens from its middle',bye:'Closes to its middle'},
    {id:'iris',a:'Circle',z:'Circle',g:'Uncover',s:0.8,p:FX_ON,
      say:'Uncovered by a circle that grows',
      bye:'Closed in on by a circle'},
    {id:'clock',a:'Clock',z:'Clock',g:'Uncover',s:0.9,p:FX_ON,d:['c','a'],
      say:'Uncovered as a clock\u2019s hand goes round',
      bye:'Covered as a clock\u2019s hand goes round'},
    {id:'pop',a:'Pop',z:'Pop',g:'Lively',s:0.6,
      say:'Springs up past its size and settles',
      bye:'Swells a little and is gone'},
    {id:'drop',a:'Drop in',z:'Fall off',g:'Lively',s:0.9,e:0.8,o:'fall',
      say:'Falls from above and bounces',
      bye:'Falls off the bottom of the slide'},
    {id:'swing',a:'Swing in',z:'Come loose',g:'Lively',s:1.2,e:1.2,o:'loose',
      say:'Swings from its top edge, as a sign on a hook',
      bye:'Comes off one hook, hangs, then falls'},
    {id:'spin',a:'Spin in',z:'Spin out',g:'Lively',s:0.7,p:FX_IN,
      d:['c','a'],say:'Turns as it grows into its place',
      bye:'Turns as it shrinks away'},
    {id:'roll',a:'Roll in',z:'Roll out',g:'Lively',s:1,
      p:'cubic-bezier(.25,.6,.4,1)',d:['l','r'],
      say:'Rolls in along the slide',bye:'Rolls off the slide'},
    {id:'flip',a:'Flip',z:'Flip',g:'Lively',s:0.9,e:0.6,d:['x','y'],
      say:'Turns over to show its face',bye:'Turns over and is gone'},
    {id:'turn',a:'Page turn',z:'Page turn',g:'Lively',k:'P',s:0.7,p:FX_IN,
      d:['l','r','t','b'],say:'Opens on one edge, as a page does',
      bye:'Closes on one edge, as a page does'},
    {id:'blur',a:'Blur in',z:'Blur away',g:'Special',s:0.7,p:'ease-out',
      say:'Comes into focus',bye:'Goes out of focus'},
    {id:'neon',a:'Flicker on',z:'Flicker out',g:'Special',s:1,
      say:'Flickers on, as a neon sign does',bye:'Flickers and goes out'},
    {id:'dust',a:'From dust',z:'To dust',g:'Special',s:1.7,js:1,
      d:['r','l'],say:'Gathers itself out of dust',
      bye:'Crumbles to dust and blows away'},
    {id:'bits',a:'Assemble',z:'Shatter',g:'Special',s:1.2,e:1.3,js:1,
      say:'Its pieces fly together',bye:'Breaks into pieces that fall'},
    {id:'type',a:'Typewriter',z:'Backspace',g:'Words and numbers',k:'T',
      js:1,w:1,say:'Typed a letter at a time',
      bye:'Deleted a letter at a time'},
    {id:'code',a:'Decode',z:'Scramble',g:'Words and numbers',js:1,w:1,
      say:'Its letters scramble until they settle',
      bye:'Its letters scramble and go'},
    {id:'count',a:'Count up',z:'Count down',g:'Words and numbers',s:1.6,
      js:1,w:1,say:'Its numbers run up to what they say',
      bye:'Its numbers run down to nothing'}];
  /* the list as the choosers and the Quick animate letters take it: [id,
     name coming in, letter, what it does] */
  var SEQ_FX=[['none','From start','N','On the slide from the start']]
    .concat(FX.map(function(f){return [f.id,f.a,f.k||'',f.say];}));
  /* a direction in words, coming in and going out. A side is where it comes
     from, or goes to. */
  var FX_WAYS={l:['From the left','To the left'],
    r:['From the right','To the right'],t:['From the top','To the top'],
    b:['From the bottom','To the bottom'],
    tl:['From the top left','To the top left'],
    tr:['From the top right','To the top right'],
    bl:['From the bottom left','To the bottom left'],
    br:['From the bottom right','To the bottom right'],
    x:['Side to side','Side to side'],y:['Up and down','Up and down'],
    c:['Clockwise','Clockwise'],a:['Anticlockwise','Anticlockwise']};
  /* ...and a page's, which is the edge it turns on */
  var FX_EDGES={l:'On its left edge',r:'On its right edge',
    t:'On its top edge',b:'On its bottom edge'};
  function fxDef(t){
    for(var i=0;i<FX.length;i++) if(FX[i].id===t) return FX[i];
    return null;
  }
  function fxName(t,out){
    var f=fxDef(t);
    return f?(out?f.z:f.a):t==='none'?'From start':String(t||'');
  }
  function fxWay(t,d,out){
    if(t==='turn') return FX_EDGES[d]||'';
    var w=FX_WAYS[d];
    return w?w[out?1:0]:'';
  }
  /* ---- What an object can do ----
     An effect it cannot do plays as the nearest it can, so a presentation
     from anywhere has something to show on every click. */
  /* what there is to type: 0 nothing, 1 words, 2 words with a number among
     them. Maths is drawn whole and has no letters of its own. */
  function fxWords(a){
    var t='';
    if(!a) return 0;
    if(a.k==='text'&&!a.maths) t=fxPlain(a);
    else if(a.k==='table') t=JSON.stringify(a.rows||[]);
    return !/[^\s"\[\],{}:]/.test(t)?0:/\d/.test(t)?2:1;
  }
  /* a text box's words, its formulas left out */
  function fxPlain(a){
    var t=String(a.text||''),out='',at=0;
    if(typeof texFind==='function') texFind(t).forEach(function(f){
      out+=t.slice(at,f.at)+' ';at=f.end;});
    return out+t.slice(at);
  }
  function fxCan(a,t){
    var f=fxDef(t);
    if(!a||!f) return false;
    if(t==='count') return fxWords(a)>1;
    if(f.w) return fxWords(a)>0;
    /* a film or a page cannot be in many pieces at once, and an arrow is
       one line of the drawing that holds them all */
    if(t==='dust'||t==='bits')
      return !/^(arrow|video|web|html|camera)$/.test(a.k);
    return true;
  }
  /* how an object arrives, or (`out`) leaves, as it will be played: {t, d,
     s, out}, the length its own when it has none */
  function fxNow(a,out){
    var x=(a&&(out?a.outfx:a.anim))||{},t=x.type||'fade',f;
    if(!fxDef(t)) t='fade';
    if(!fxCan(a,t)) t=fxDef(t).w&&a&&a.k==='text'?'draw':'fade';
    f=fxDef(t);
    var r={t:t,d:'',s:0,out:out?1:0};
    if(f.d) r.d=f.d.indexOf(x.dir)<0?f.d[0]:x.dir;
    r.s=+x.dur>0?Math.min(10,+x.dur):fxOwn(a,r);
    return r;
  }
  /* how long an effect takes of itself. One that is as long as there is to
     draw goes by the object, so the ribbon, the show's clock and every
     export have one answer. `j`: only that piece of a text box. */
  function fxOwn(a,x,j){
    var f=fxDef(x.t),n=0;
    function lim(v,lo,hi){
      return Math.round(Math.max(lo,Math.min(hi,v))*100)/100;}
    if(!f) return 0;
    if(f.s!=null) return x.out&&f.e!=null?f.e:f.s;
    if(a&&a.k==='text'){
      var t=j!=null&&typeof textPieces==='function'
        ?String(textPieces(a)[j]||''):String(a.text||'');
      n=t.replace(/\s+/g,' ').length;
    } else if(a&&a.k==='table') n=JSON.stringify(a.rows||[]).length;
    if(x.t==='type') return lim(n*0.033,1.2,4);
    if(x.t==='code') return lim(0.8+n*0.025,1,2.4);
    if(!a) return 1.2;
    if(a.mk&&typeof mkLong==='function') return mkLong(a,mopAsp());
    if(a.k==='arrow') return lim(Math.sqrt(Math.pow((a.x2-a.x1)||0,2)
      +Math.pow((a.y2-a.y1)||0,2))/45,0.6,1.6);
    if(a.k==='text') return lim((a.shape?0.8:0)+n*(a.maths?0.04:0.05),0.8,3);
    if(a.k==='table') return lim(0.7+(a.rows||[]).length*0.18,1,2.6);
    return {chart:1.8,rect:1.1,draw:1.4}[a.k]||1.4;
  }
  /* What a .pptx has it as (pptx.js fxPlan): {t, d, s} as fxNow says, with
     `casc` where its letters come one at a time, over `over` seconds.
     `like`: PowerPoint has nothing of the kind, and this is the nearest it
     has, by the name it has there. */
  function fxPptx(a,out){
    var x=fxNow(a,out),t=x.t,r={t:t,d:x.d,s:x.s,like:''};
    var letters=a.k==='text'&&!a.maths;
    if(t==='type'||t==='code'){
      if(!letters){r.t='wipe';r.d='t';r.like='Wipe';return r;}
      r.casc='letter';
      if(t==='type'){r.t='appear';r.over=x.s;}
      else{r.t='fade';r.s=0.3;r.over=Math.max(0.1,x.s-0.3);
        r.like='Fade by letter';}
      return r;
    }
    if(t==='draw'){
      r.d='l';r.like='Wipe';
      if(a.k==='arrow'){
        var dx=a.x2-a.x1,dy=(a.y2-a.y1)/mopAsp();
        r.d=Math.abs(dy)>Math.abs(dx)?(dy<0?'b':'t'):dx<0?'r':'l';
      }
    }
    if(t==='blur'||t==='count') r.t='fade';
    r.like=r.like||{blur:'Fade',count:'Fade',dust:'Dissolve',
      bits:'Checkerboard'}[t]||(t==='clock'&&x.d==='a'?'Wheel, clockwise':'');
    return r;
  }
  /* what is stored: nothing that is the effect's own */
  function fxStore(o,key,v){
    var f=fxDef(o.type);
    if(key==='dir'&&f&&f.d&&f.d[0]===v) v='';
    if(key==='dur') v=+v>0?Math.round(Math.max(0.1,Math.min(10,+v))*100)/100:'';
    if(v) o[key]=v; else delete o[key];
  }
  /* an effect as another file has it, put on `o`: the direction only where
     the effect has it, the length only where it is not its own (or near
     enough: PowerPoint's fade is half a second) */
  function fxRead(a,o,t,dir,dur,out){
    var f=fxDef(t)||fxDef('fade');
    o.type=f.id;
    if(f.d&&f.d.indexOf(dir)>0) o.dir=dir;
    if(+dur>0&&f.s!==0
       &&Math.abs(+dur-fxOwn(a,{t:f.id,out:out?1:0}))>0.06)
      fxStore(o,'dur',dur);
    return o;
  }
  /* another effect keeps the length that was asked for, and the direction
     where it has it */
  function fxChange(o,t){
    var f=fxDef(t);
    o.type=t;
    if(o.dir!=null&&!(f&&f.d&&f.d.indexOf(o.dir)>0)) delete o.dir;
    if(f&&f.s===0) delete o.dur;
    return o;
  }
  /* ---- An effect on an element ----
     fxDress gives an element what its keyframes read: how far it comes,
     which way it turns, and what it has of its own that they must keep
     (its opacity, the turn it stands at, its picture's filter). */
  function fxRoom(el){
    var b,x=0,y=0,n=el,sv=el.ownerSVGElement;
    if(sv){
      try{b=el.getBBox();}catch(e){return null;}
      return {x:b.x,y:b.y,w:b.width,h:b.height,W:sv.clientWidth,
        H:sv.clientHeight};
    }
    while(n&&!n.classList.contains('annot-layer')){
      x+=n.offsetLeft;y+=n.offsetTop;n=n.offsetParent;}
    return n?{x:x,y:y,w:el.offsetWidth,h:el.offsetHeight,W:n.clientWidth,
      H:n.clientHeight}:null;
  }
  function fxPut(el){
    return function(k,v){el.style.setProperty('--fx-'+k,v);};}
  /* the part of it that is only a matter of which way */
  function fxWays(el,put,x){
    var t=x.t,d=x.d;
    if(/^(wipe|split|iris|clock)$/.test(t)) el.classList.add('fx-m-'+t);
    if(t==='wipe'||t==='split') put('w',{l:'90deg',r:'270deg',t:'180deg',
      b:'0deg',x:'90deg',y:'180deg'}[d]);
    /* Going out plays backwards, so what turns clockwise on its way out is
       what turns the other way on its way in. */
    var back=(d==='a')!==!!x.out;
    if(t==='spin') put('r',back?'200deg':'-200deg');
    if(t==='clock'){
      put('ca',back?'transparent':'#000');put('cb',back?'#000':'transparent');
      put('a0',back?'360deg':'-14deg');put('a1',back?'-14deg':'360deg');
      put('a',back?'-14deg':'360deg');
    }
    if(t==='flip'||t==='turn')
      put('ax',d==='y'||d==='t'||d==='b'?'1,0,0':'0,1,0');
    if(t==='turn'){
      put('ta',(d==='r'||d==='t'?-100:100)+'deg');
      put('ex',d==='l'?'50%':d==='r'?'-50%':'0%');
      put('ey',d==='t'?'50%':d==='b'?'-50%':'0%');
    }
  }
  /* a direction as two signs, across and down */
  function fxSide(d){
    return [/l/.test(d)?-1:/r/.test(d)?1:0,/^t/.test(d)?-1:/^b/.test(d)?1:0];}
  /* a word or a letter of a box that flows in: the same, at its own size */
  function fxDressBit(el,x){
    var put=fxPut(el),t=x.t,v=fxSide(x.d),n={rise:0.7,roll:1.6}[t]||1.3;
    var k={rise:['nx','ny'],slide:['dx','dy'],roll:['dx','dy']}[t];
    fxWays(el,put,x);
    if(k) k.forEach(function(q,i){put(q,(v[i]*n).toFixed(2)+'em');});
    if(t==='roll') put('r',v[0]*360+'deg');
    if(t==='drop') put('dy','-1.8em');
    if(t==='flip'||t==='turn') put('d','7em');
    if(t==='blur') put('b','.35em');
  }
  function fxDress(el,a,x){
    var st=el.style,t=x.t,d=x.d,r=null,far,put=fxPut(el);
    var own=a&&+a.op<1?String(+a.op):'';
    if(own) put('op',own);
    if(st.transform) put('tf',st.transform);
    fxWays(el,put,x);
    if(t==='blur'&&st.filter) put('fi',st.filter);
    if(/^(slide|roll|drop|swing|flip|turn|spin|rise)$/.test(t)
      ||el.ownerSVGElement) r=fxRoom(el);
    if(!r) r={x:0,y:0,w:0,h:0,W:0,H:0};
    /* a turned object sticks out past its box */
    far=a&&a.rot?Math.max(r.w,r.h)*0.25+8:8;
    var v=fxSide(d),n=Math.max(16,r.W*0.02);
    if(t==='rise'){
      put('nx',(v[0]*n).toFixed(1)+'px');put('ny',(v[1]*n).toFixed(1)+'px');}
    if((t==='slide'||t==='roll')&&r.W){
      put('dx',(v[0]<0?-(r.x+r.w+far):v[0]?r.W-r.x+far:0).toFixed(1)+'px');
      put('dy',(v[1]<0?-(r.y+r.h+far):v[1]?r.H-r.y+far:0).toFixed(1)+'px');
    }
    /* it is whole all the way, from past the edge */
    if(/^(slide|roll|drop)$/.test(t)&&r.W) put('o',own||'1');
    if(t==='roll'){
      /* as many turns as the ground it covers takes */
      var way=r.W?(d==='r'?r.W-r.x:r.x+r.w)/(Math.PI
        *Math.max(24,Math.min(r.w,r.h)||60)):1;
      put('r',(d==='r'?1:-1)*Math.max(180,Math.min(1080,
        Math.round(way*4)*90))+'deg');
    }
    if((t==='drop'||t==='swing')&&r.H){
      put('dy',(x.out?r.H-r.y+far+12:-(r.y+r.h+far)).toFixed(1)+'px');
      put('r',(r.x+r.w/2>r.W/2?9:-9)+'deg');
    }
    if(t==='flip'||t==='turn')
      put('d',Math.round(Math.max(600,2.4*Math.max(r.w,r.h)))+'px');
    /* a line's shares are the page's, not its own */
    if(el.ownerSVGElement){
      st.transformOrigin=(r.x+r.w/2)+'px '+(r.y+r.h/2)+'px';
      put('hx',(r.w/2)+'px');put('hy',(r.h/2)+'px');
      if(t==='turn'){
        put('ex',(d==='l'?r.w/2:d==='r'?-r.w/2:0)+'px');
        put('ey',(d==='t'?r.h/2:d==='b'?-r.h/2:0)+'px');}
    }
  }
  /* the animation an effect is, for an element's own style. '' for one that
     is at once, or that fxKit draws */
  function fxCss(x){
    var f=fxDef(x.t),own=x.out&&f&&f.o;
    if(!f||f.js||!x.s) return '';
    return (own?'anOut-'+f.o:'anIn-'+f.id)+' '+x.s+'s '
      +(own?'linear':f.p||'linear')
      +(own?' forwards':x.out?' reverse forwards':'');
  }
  /* ...and the element as it was before the two of them */
  function fxShed(el){
    var st=el.style,i;
    st.animation='';
    for(i=st.length-1;i>=0;i--)
      if(st[i].indexOf('--fx-')===0) st.removeProperty(st[i]);
    clsCut(el,/\bfx-m-[a-z]+\b/g);
  }
  /* ---- An effect in the show ----
     The reveal pass (20) says what arrives on this click (fxArrive) and
     what goes (fxOut). A still (storyPaint) is marked with what would play
     and plays nothing. The frames of an exported page are stills too, which
     its own player plays from the marks. */
  var fxRest=false;       /* what is there is simply there */
  var fxFrames=false;     /* painting an exported page's frames */
  var fxSeen=null,fxPlayer=null,fxWaits=[];
  function fxer(){return fxPlayer||(fxPlayer=fxKit());}
  function fxStop(el){if(fxPlayer) fxPlayer.stop(el);}
  function fxStill(){
    return typeof storyPaint!=='undefined'&&!!storyPaint;}
  /* Things arrive when the show goes on a click, and only then. A step back,
     a slide gone back to and one drawn again (the window's size, the size of
     its words) have what is on it there at once. `draw` draws the stage. */
  function fxStage(draw){
    var s=pres.slides[cur],was=fxSeen;
    fxSeen=mode==='view'?{s:s,k:revealCount}:null;
    fxRest=mode==='view'&&!(was&&was.s===s&&revealCount>was.k);
    try{draw();}finally{fxRest=false;}
  }
  /* Whatever comes next by itself waits for it. The ordinary half second
     is part of the beat between one thing and the next. */
  function fxTail(s){
    if(s>0.6&&typeof cascTail==='number'&&s>cascTail) cascTail=s;}
  /* An element is marked with an effect that fxKit draws (what the marks
     say is fxKit's `go`). It starts once this render is done: the words are
     fitted to their box after they arrive, and the kit measures them. */
  function fxMark(el,x,j){
    el.setAttribute('data-fx',[x.t,x.d,x.s,x.out,j==null?'':j].join('|'));
    fxTail(x.s);
    if(fxStill()||!motionOK()) return;
    fxWaits.push(el);
    if(fxWaits.length===1) Promise.resolve().then(function(){
      var l=fxWaits;fxWaits=[];
      l.forEach(function(e){
        /* (the presenter's own views show where things stand) */
        if(e.isConnected&&e.ownerDocument===document) fxer().go(e);
        else if(e.classList.contains('an-anim-out'))
          e.style.visibility='hidden';
      });
    });
  }
  function fxWear(el,a,x){
    fxDress(el,a,x);
    el.style.animation=fxCss(x);
    fxTail(x.s);
  }
  /* its words flow in, one by one (17) */
  function fxFlows(a){
    return !fxRest&&(!fxStill()||fxFrames)&&!!cascOf(a);}
  /* is there more to a text box than its words? */
  function fxFace(a){
    return a.bg!==0||!!(a.bdc&&a.bdc!=='none')||isShapeText(a)||!!fpOf(a);}
  /* What arrives on this click: the object, or, of a text box that comes in
     pieces, the pieces `now`. `whole`: the box itself comes with them, and
     it has the entrance if there is anything to it besides its words. */
  function fxArrive(el,a,now,whole){
    var x=fxNow(a),f=fxDef(x.t),parts=[];
    el._fxIn=null;
    if(fxRest) return;
    if(fxFlows(a)){cascPaint(el,a,now);return;}
    now.forEach(function(pe){
      var j=+pe.getAttribute('data-part');
      if(parts.indexOf(j)<0) parts.push(j);});
    /* as long as there is of it to draw */
    function own(j){
      return +a.anim.dur>0||j==null?x:{t:x.t,d:x.d,s:fxOwn(a,x,j),out:0};}
    if(x.t==='appear') return;
    if(whole&&(!parts.length||fxFace(a))){
      /* an arrow is a line and the wider one that is pressed */
      if(!f.js) fxWear(el,a,x);
      else if(!el.classList.contains('an-arrow-hit'))
        fxMark(el,x=own(parts[0]));
      el.classList.add('an-anim-'+x.t);
      el._fxIn=x;
      return;
    }
    /* A bullet is a block and arrives as an object does. A sentence is a run
       in the middle of a line, so its words do, all at once. */
    parts.forEach(function(j){
      var of=now.filter(function(pe){
        return +pe.getAttribute('data-part')===j;});
      if(f.js) fxMark(of[0],own(j),j);
      else of.forEach(function(pe){
        if(pe.classList.contains('an-blk')) fxWear(pe,null,x);
        else if(!fxStill()||fxFrames) cascPaint(el,a,[pe],true);
      });
    });
  }
  function fxOut(el,a){
    var x=fxNow(a,true),f=fxDef(x.t);
    el._fxOut='';
    if(fxRest){el.classList.add('an-prebuild');return;}
    el.classList.add('an-anim-out');
    if(!a.outfx) return;             /* the fade that is the class's own */
    if(f.js||x.t==='appear') el.classList.add('an-out-js');
    if(x.t==='appear') el.style.visibility='hidden';
    else if(f.js){
      if(!el.classList.contains('an-arrow-hit')) fxMark(el,x);
    } else {fxWear(el,a,x);el._fxOut=el.style.animation;}
  }
  /* A page that is only looked at: what arrived is there and what went is
     gone. It goes into an exported page as text (60), as fxKit does. */
  function fxFinish(root){
    [].forEach.call(root.querySelectorAll('.an-item,.an-arrow-line,.an-part,'
      +'.an-fl,.an-mk-flow'),function(el){
      var c=el.getAttribute('class')||'';
      if(/\ban-anim-out\b/.test(c)) el.style.visibility='hidden';
      if(el.style.animation&&!/\ban-lens\b/.test(c)) el.style.animation='none';
      el.removeAttribute('data-fx');
      el.setAttribute('class',
        c.replace(/\b(an-anim|fx-m)-[a-z]+\b/g,'').trim());
    });
  }
  /* ---- An effect tried in the editor ----
     The real one on the object itself, then the object as it was. `list`:
     [{i, x}], an object's index and an effect as fxNow says it. It is asked
     for, so it plays in full whatever the machine asks of a show. */
  var fxTries=[],fxTryT=null;
  function fxTryStop(){
    if(fxTryT){clearTimeout(fxTryT);fxTryT=null;}
    fxTries.forEach(function(r){
      r.t.forEach(clearTimeout);
      fxStop(r.el);
      if(r.copy){
        $$('[data-fx]',r.copy).concat(r.copy).forEach(fxStop);
        r.copy.parentNode.removeChild(r.copy);
      }
      clsCut(r.el,/\b(an-pv|(an-anim|fx-m)-[a-z]+)\b/g);
      if(r.st==null) r.el.removeAttribute('style');
      else r.el.setAttribute('style',r.st);
    });
    fxTries=[];
  }
  function fxTry(list,then){
    fxTryStop();
    var s=pres.slides[cur],layer=stage&&stage.querySelector('.annot-layer');
    var long=0,out=false;
    if(!s||!layer) return 0;
    list.slice(0,24).forEach(function(q){
      var a=(s.annots||[])[q.i];
      if(!a||a.hide||!fxDef(q.x.t)||(q.x.t==='appear'&&!q.x.out)) return;
      var el=layer.querySelector('.an-item[data-idx="'+q.i+'"]'
        +':not(.an-arrow-hit),.an-arrow-line[data-idx="'+q.i+'"]');
      /* not under a caret: the words being typed are the words */
      if(!el||el.contains(document.activeElement)
        &&document.activeElement.isContentEditable) return;
      fxTries.push({el:el,st:el.getAttribute('style'),a:a,x:q.x,t:[]});
    });
    if(!fxTries.length) return 0;
    fxTries.forEach(function(r){r.el.style.animation='none';});
    /* one layout for all of them, or a class put back restarts nothing */
    void layer.offsetWidth;
    fxTries.forEach(function(r){
      var x=r.x,f=fxDef(x.t),sec=x.s||0;
      out=out||!!x.out;
      r.el.classList.add('an-pv');
      if(x.t==='appear') r.el.style.visibility='hidden';
      else if(!x.out&&r.a.k==='text'&&r.a.anim&&(cascOf(r.a)||textBy(r.a)))
        sec=fxTryText(r);
      else if(f.js) fxer().play(r.el,{t:x.t,d:x.d,s:x.s,out:x.out,back:1})
        ||(r.el.style.animation=fxCss({t:'fade',s:0.45,out:x.out}));
      else {
        fxDress(r.el,r.a,x);
        r.el.classList.add('an-anim-'+(x.out?'out':x.t));
        r.el.style.animation=fxCss(x);
      }
      long=Math.max(long,sec);
    });
    /* what went stays away long enough to be seen gone. A timer, because an
       animation's own end is not always told. */
    fxTryT=setTimeout(function(){fxTryStop();if(then) then();},
      long*1000+(out?650:150));
    return long;
  }
  /* A text box whose words flow in, or that comes a piece to a click, does
     so on a copy: the words are cut into boxes of their own, which the ones
     being edited must not be. The pieces follow one another by themselves.
     Returns the seconds it all takes. */
  function fxTryText(r){
    var c=r.el.cloneNode(true),x=r.x,at=0,by={},own=cascTail;
    var a=Object.assign({},r.a,{anim:Object.assign({},r.a.anim,
      {type:x.t,dir:x.d,dur:x.s})});
    $$('[contenteditable]',c).concat(c).forEach(function(e){
      e.removeAttribute('contenteditable');});
    c.removeAttribute('data-idx');c.setAttribute('aria-hidden','true');
    c.setAttribute('style',r.st||'');
    r.copy=c;r.el.style.visibility='hidden';
    r.el.parentNode.insertBefore(c,r.el.nextSibling);
    $$('[data-part]',c).forEach(function(p){
      var j=p.getAttribute('data-part');
      (by[j]||(by[j]=[])).push(p);});
    var js=textBy(a)?Object.keys(by):[];
    function come(now,whole){
      cascTail=0;
      motionAsk(function(){fxArrive(c,a,now,whole);});
      var sec=Math.max(cascTail,x.s);
      cascTail=own;
      return sec;
    }
    if(!js.length) return come([],true);
    js.forEach(function(j){by[j].forEach(function(p){
      p.style.visibility='hidden';});});
    js.slice(0,8).forEach(function(j,n){
      function go(){
        by[j].forEach(function(p){p.style.visibility='';});
        return come(by[j],n===0);
      }
      if(n===0){at=go();return;}
      r.t.push(setTimeout(go,at*1000));
      at+=Math.max(0.35,x.s);
    });
    return at;
  }
