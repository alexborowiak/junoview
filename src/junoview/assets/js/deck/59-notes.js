/* 59-notes.js: a notes page, and the notes on it, as data.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Notes ----
     A notes page is a fourth kind of file (pres.kind 'notes', beside a
     presentation, a logbook and a starboard), so it is kept, saved,
     renamed, pinned, put in a project and opened in two windows by the
     same code as they are. It has one empty slide, which nothing shows:
     what it holds is `pres.cards`, its notes, and `pres.labels`, the
     labels they can wear.
       The notes (this part)  what a note is, checked on the way in
         (jnNormCards), and every change to one as a plain object (jnOp),
         so a change made here to a page another window is editing can be
         sent to that window and applied there.
       The board (59b)  the cards: searched, filtered, coloured, dragged
         into order, opened to be written in. One board in two places: the
         notes page, and the Notes pane beside a slide or a logbook.
       The page (59c)  the notes page in the editor, its ribbon, the
         reminders, and notes brought in and taken out as files.
       In a document (59d)  Paste in and Link in.
     A note: {id, title, made, at} and, where present, `th` (its title's
     words with a look of their own, as rich words), `text` (and `html`
     when the text carries formatting: a text box's two fields, so a note's
     text and a slide's are the same thing), or `items` ({id, t, c, l}: a
     checklist, ticked, under another; and `h`, an item's text with its
     links to notes), `pics` ({id, src, w, h}), `color`, `labels`, `pin`,
     `arch`, `bin` (when it was put there), `due` ('YYYY-MM-DD' or
     'YYYY-MM-DDTHH:MM'), `day` (a daily note's day, 'YYYY-MM-DD'; 59g),
     `type` and `props` (its type's id and its properties' values; 59h,
     whose types are the page's `ntypes`), `tpl` and `tday` (a template's
     name, and 1 on the daily notes' template; 59h). Their order in the
     list is the order you put them in, newest first. */

  /* (functions, not vars: normPres checks notes while the script is still
     being read, before the vars of this part are set) */
  function jnColors(){
    return [['','No colour',''],['red','Red','#e5534b'],
      ['orange','Orange','#e8833a'],['yellow','Yellow','#dfb02e'],
      ['green','Green','#4fa85a'],['teal','Teal','#2aa198'],
      ['blue','Blue','#4a90d9'],['indigo','Indigo','#6b7bd6'],
      ['purple','Purple','#9a6dd7'],['pink','Pink','#d9679d'],
      ['brown','Brown','#a1785a'],['grey','Grey','#87919b']];
  }
  function jnColor(k){
    var hit=null;
    jnColors().forEach(function(c){if(c[0]===(k||'')) hit=c;});
    return hit||jnColors()[0];
  }
  function jnIdOk(v){return typeof v==='string'&&/^[A-Za-z0-9_-]{1,40}$/.test(v);}
  function jnId(){
    return 'n'+Date.now().toString(36)+Math.random().toString(36).slice(2,7);
  }
  function jnDueOk(v){
    return typeof v==='string'
      &&/^\d{4}-\d\d-\d\d(T\d\d:\d\d)?$/.test(v);
  }
  function jnLabelOf(v){
    return String(v==null?'':v).replace(/\s+/g,' ').trim().slice(0,60);
  }
  /* One note, checked: what a file or another window handed over, with
     every field in the shape the rest of this reads, and nothing else. */
  function jnNorm(n){
    if(!n||typeof n!=='object') return null;
    /* above zero, and not the Infinity JSON.parse makes of 1e999
       (notes_page.py _num) */
    function num(v){v=+v;return v>0&&isFinite(v)?v:0;}
    var o={id:jnIdOk(n.id)?n.id:jnId(),title:String(n.title||'').slice(0,2000)};
    /* its title with a look of its own (`th`): the same words as rich
       words, put on screen only through sanitizeRich (jnTitleHtml), and
       left out when its words are not the title's */
    if(typeof n.th==='string'&&n.th&&n.th.length<=20000
       &&jnThWords(n.th)===o.title.replace(/\s+/g,' ').trim()) o.th=n.th;
    if(Array.isArray(n.items)){
      var seen={};
      o.items=n.items.filter(function(x){
        return x&&typeof x==='object';}).slice(0,2000).map(function(x){
        var it={id:jnIdOk(x.id)&&!seen[x.id]?x.id:jnId(),
          t:String(x.t||'').slice(0,20000)};
        seen[it.id]=1;
        if(x.c) it.c=1;
        if(x.l) it.l=1;
        var h=jnItemH(x.h);              /* its links to notes */
        if(h) it.h=h;
        return it;
      });
    } else {
      o.text=String(n.text||'');
      if(typeof n.html==='string'&&n.html) o.html=n.html;
    }
    var pics=(Array.isArray(n.pics)?n.pics:[]).filter(function(p){
      return p&&typeof p.src==='string'
        &&/^(data:image\/(png|jpe?g|gif|webp|svg\+xml|bmp|avif)[;,]|https?:\/\/)/i
          .test(p.src);}).map(function(p){
      var q={id:jnIdOk(p.id)?p.id:jnId(),src:p.src};
      if(num(p.w)&&num(p.h)){q.w=Math.round(+p.w);q.h=Math.round(+p.h);}
      if(typeof p.alt==='string'&&p.alt) q.alt=p.alt.slice(0,500);
      return q;
    });
    if(pics.length) o.pics=pics;
    if(n.color&&jnColor(n.color)[0]===n.color) o.color=n.color;
    var labs=(Array.isArray(n.labels)?n.labels:[]).map(jnLabelOf)
      .filter(function(l,i,a){return l&&a.indexOf(l)===i;});
    if(labs.length) o.labels=labs;
    if(n.pin) o.pin=1;
    if(n.arch) o.arch=1;
    if(n.fold) o.fold=1;             /* its heading only, on a board */
    /* its size on a notes page: columns wide (1.5 to 6, in halves; 6 is
       the page's width) and its height in px (absent: as tall as its
       words). notes_page.py _note is the same. */
    if(typeof n.span==='number'&&isFinite(n.span)&&n.span>=1.5&&n.span<=6)
      o.span=Math.floor(n.span*2)/2;
    if(typeof n.ht==='number'&&isFinite(n.ht)&&n.ht>0)
      o.ht=Math.max(60,Math.min(1600,Math.round(n.ht)));
    /* its number among its type's notes (like TASK-12): jnNumber */
    if(typeof n.num==='number'&&isFinite(n.num)&&n.num>=1)
      o.num=Math.min(1000000,Math.floor(n.num));
    if(num(n.bin)) o.bin=+n.bin;
    if(jnDueOk(n.due)) o.due=n.due;
    if(jnDueOk(n.day)&&n.day.length===10) o.day=n.day;
    if(jnIdOk(n.type)) o.type=n.type;
    var pr=jnPropsNorm(n.props);
    if(pr) o.props=pr;
    var fd=jnPropDefsNorm(n.fields);
    if(fd.length) o.fields=fd;
    if(typeof n.tpl==='string'&&jnLabelOf(n.tpl)){
      o.tpl=jnLabelOf(n.tpl);
      if(n.tday) o.tday=1;
    }
    var al=jnAliasesOf(n.aliases);
    if(al.length) o.aliases=al;
    if(num(n.told)) o.told=+n.told;
    o.made=num(n.made)||Date.now();
    o.at=num(n.at)||o.made;
    return o;
  }
  /* A note's other names (`aliases`): words, each once in any case, twenty
     at the most. Pure; notes_page.py _aliases is the same. */
  function jnAliasesOf(v){
    var seen={};
    return (Array.isArray(v)?v:[]).filter(function(x){
      return typeof x==='string';}).map(function(x){
      return x.replace(/\s+/g,' ').trim().slice(0,200);
    }).filter(function(x){
      var k=x.toLowerCase();
      if(!x||seen[k]) return false;
      seen[k]=1;return true;
    }).slice(0,20);
  }
  /* What a link to a note says of itself beyond the note: the heading it
     goes to (`data-hd`, the heading's label) and the other name it was
     made with (`data-as`), as attributes in the same order every time.
     Pure; notes_page.py _link_attrs is the same. */
  function jnLinkAttrs(tag){
    var hd=/\bdata-hd="([A-Za-z0-9:._\/+-]{1,64})"/.exec(tag||''),
      as=/\bdata-as="([^"<>]{1,400})"/.exec(tag||'');
    return (hd?' data-hd="'+hd[1]+'"':'')+(as?' data-as="'+as[1]+'"':'');
  }
  /* A checklist item's links. An item's text is `t`; one that holds a link
     to a note keeps `h` too, its text with each link as <a data-jn="ID">,
     as a written note keeps `html` beside `text`. Only text and those
     links; none when there is no link. Pure, and a function (normPres
     reads notes while the script is still being read). notes_page.py
     _item_h is the same. */
  function jnItemH(h){
    if(typeof h!=='string'||h.indexOf('data-jn=')<0) return '';
    var re=/<a\b[^>]*?\bdata-jn="([A-Za-z0-9_-]{1,40})"[^>]*>([\s\S]*?)<\/a>/g,
      out='',at=0,m,k=0,any=false;
    function words(w){
      return w.replace(/<br\s*\/?>/gi,' ').replace(/<[^>]*>/g,'')
        .replace(/&nbsp;|\u00a0|[\r\n]/g,' ')
        .replace(/&(?!(amp|lt|gt|quot|#39);)/g,'&amp;')
        .replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }
    while(k<200&&(m=re.exec(h))){
      /* (and the heading and other name it goes by) */
      out+=words(h.slice(at,m.index))+'<a data-jn="'+m[1]+'"'
        +jnLinkAttrs(m[0].slice(0,m[0].indexOf('>')+1))+'>'+words(m[2])+'</a>';
      at=re.lastIndex;k++;any=true;
    }
    out+=words(h.slice(at));
    return any&&out.length<=40000?out:'';
  }
  /* The words of a title's rich words, one line: its tags taken out and
     the characters sanitizeRich writes as entities put back. Pure;
     notes_page.py _th_words is the same. */
  function jnThWords(h){
    return String(h||'').replace(/<[^>]*>/g,'').replace(/&nbsp;|\u00a0/g,' ')
      .replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"')
      .replace(/&#39;/g,"'").replace(/&amp;/g,'&').replace(/\s+/g,' ').trim();
  }
  /* normPres's half: a notes page's notes and labels, checked */
  function jnNormCards(p,out){
    var seen={};
    out.cards=(Array.isArray(p.cards)?p.cards:[]).map(jnNorm).filter(function(n){
      if(!n) return false;
      if(seen[n.id]) n.id=jnId();
      seen[n.id]=1;
      return true;
    });
    var labs=(Array.isArray(p.labels)?p.labels:[]).map(jnLabelOf);
    out.cards.forEach(function(n){labs=labs.concat(n.labels||[]);});
    labs=labs.filter(function(l,i,a){return l&&a.indexOf(l)===i;});
    if(labs.length) out.labels=labs; else delete out.labels;
    var nt=jnTypesNorm(p.ntypes);
    if(nt.length) out.ntypes=nt; else delete out.ntypes;
    jnNumber(out.cards);
    var nb=jnBoardNorm(p.nboard);
    if(nb) out.nboard=nb; else delete out.nboard;
    var nv=jnViewsNorm(p.nviews);
    if(nv.length) out.nviews=nv; else delete out.nviews;
    var tl=jnTblNorm(p.ntbl);           /* its types' tables' layouts (59h) */
    if(tl) out.ntbl=tl; else delete out.ntbl;
  }
  /* A note of a type is numbered among its type's notes, as a Jira issue
     is (TASK-12): a note given a type, or one whose number another note of
     its type already has (a copy), gets the next free number; a note of no
     type has none. In the page's order. Pure but for changing `cards`;
     true when it changed one. notes_page.py _number is the same. */
  function jnNumber(cards){
    var max={},used={},any=false;
    /* (a template takes no number: the first note made from it is 1) */
    (cards||[]).forEach(function(n){
      if(!n.type||n.tpl){if(n.num){delete n.num;any=true;}return;}
      if(n.num>=1) max[n.type]=Math.max(max[n.type]||0,n.num);
    });
    (cards||[]).forEach(function(n){
      if(!n.type||n.tpl) return;
      var u=used[n.type]=used[n.type]||{};
      if(!(n.num>=1)||u[n.num]){max[n.type]=(max[n.type]||0)+1;n.num=max[n.type];any=true;}
      u[n.num]=1;
    });
    return any;
  }
  function isNotesPage(p){
    return presKind(arguments.length?p:pres)==='notes';
  }
  /* ---- what a note says ------------------------------------------------ */
  function jnEmpty(n){
    if(!n) return true;
    return !String(n.title||'').trim()
      /* a link, an embed or a tag begun and left is no text */
      &&!String(n.text||'').trim().replace(/^(!?\[\[|#)$/,'')
      &&!(n.items||[]).some(function(i){return String(i.t||'').trim();})
      &&!(n.pics||[]).length
      &&!Object.keys(n.props||{}).length    /* a property is text */
      &&!(n.fields||[]).length;
  }
  function jnLive(n){return !!n&&!n.arch&&!n.bin;}
  /* the words of a note, as plain lines */
  function jnWords(n){
    if(n.items) return n.items.map(function(i){
      return (i.l?'    ':'')+(i.c?'☑ ':'☐ ')+i.t;}).join('\n');
    return String(n.text||'');
  }
  /* what a note is called where only one line shows */
  function jnName(n){
    var t=String(n.title||'').trim();
    if(t) return t;
    t=(n.items?((n.items[0]||{}).t||''):String(n.text||''))
      .split('\n').filter(function(l){return l.trim();})[0]||'';
    t=t.trim();
    if(t) return t.length>60?t.slice(0,58)+'…':t;
    return (n.pics||[]).length?'Picture':'Empty note';
  }
  function jnHasLink(n){
    return /\b(https?:\/\/|www\.)\S+/i.test(String(n.title||'')+' '+jnWords(n))
      ||/<a\b/i.test(n.html||'');
  }
  /* words searched for, all of them somewhere in the note */
  function jnMatch(n,q){
    q=String(q||'').trim().toLowerCase();
    if(!q) return true;
    var hay=(String(n.title||'')+' '+jnWords(n)+' '
      +(n.labels||[]).join(' ')+' '+(n.aliases||[]).join(' ')
      +(n.type&&n.num?' '+n.type+'-'+n.num:'')
      +' '+Object.keys(n.props||{}).map(function(k){
        var v=n.props[k];return typeof v==='object'?'':v;}).join(' '))
      .toLowerCase();
    return q.split(/\s+/).every(function(w){return hay.indexOf(w)>=0;});
  }
  /* the notes a board shows: `st` is what you asked it for. Pure. */
  function jnPick(list,st){
    st=st||{};
    return (list||[]).filter(function(n){
      var v=st.view||'notes';
      /* a template is under Templates, and nowhere else */
      if(!!n.tpl!==(v==='tpl')) return false;
      if(v==='bin'){if(!n.bin) return false;}
      else {
        if(n.bin) return false;
        if(v==='arch'){if(!n.arch) return false;}
        /* a label's notes and the reminders include the archived, as a
           search does: they are kept, only put away */
        else if(v==='due'){if(!n.due) return false;}
        else if(v==='days'){if(!n.day) return false;}
        /* a label's notes are those of the tags under it too */
        else if(v==='label'){if(!(n.labels||[]).some(function(l){
          return l===st.label||l.indexOf(st.label+'/')===0;})) return false;}
        else if(v==='type'){}            /* archived too, as with a label */
        else if(v==='tpl'){}
        else if(n.arch&&!(st.q||st.type||st.color||st.ntype||st.tag))
          return false;
      }
      if(st.color&&(st.color==='none'?n.color:n.color!==st.color)) return false;
      if(st.tag&&!(n.labels||[]).some(function(l){
        return l===st.tag||l.indexOf(st.tag+'/')===0;})) return false;
      if(st.type==='list'&&!n.items) return false;
      if(st.type==='pic'&&!(n.pics||[]).length) return false;
      if(st.type==='link'&&!jnHasLink(n)) return false;
      if(st.type==='due'&&!n.due) return false;
      if(st.type==='day'&&!n.day) return false;
      if(st.ntype&&(n.type||'note')!==st.ntype) return false;
      return jnMatch(n,st.q);
    });
  }
  /* in the order asked for. Pure; a stable sort, so equal ones keep the
     order you put them in. */
  function jnSorted(list,by){
    var l=(list||[]).slice();
    if(by==='edited') l.sort(function(a,b){return (b.at||0)-(a.at||0);});
    else if(by==='made') l.sort(function(a,b){return (b.made||0)-(a.made||0);});
    else if(by==='title') l.sort(function(a,b){
      return jnName(a).toLowerCase().localeCompare(jnName(b).toLowerCase());});
    else if(by==='due') l.sort(function(a,b){
      return String(a.due||'9').localeCompare(String(b.due||'9'));});
    /* the daily notes, the newest day first */
    else if(by==='day') l.sort(function(a,b){
      return String(b.day||'').localeCompare(String(a.day||''));});
    return l;
  }
  /* when a reminder is for, as a time. A date with no time is the
     morning of that day. */
  function jnDueAt(due){
    if(!jnDueOk(due)) return 0;
    var m=/^(\d{4})-(\d\d)-(\d\d)(?:T(\d\d):(\d\d))?$/.exec(due);
    return new Date(+m[1],+m[2]-1,+m[3],m[4]?+m[4]:9,m[5]?+m[5]:0).getTime();
  }
  function jnDayOf(ms){
    var d=new Date(ms);
    return new Date(d.getFullYear(),d.getMonth(),d.getDate()).getTime();
  }
  function jnPad(n){return (n<10?'0':'')+n;}
  function jnDueStr(ms,withTime){
    var d=new Date(ms);
    return d.getFullYear()+'-'+jnPad(d.getMonth()+1)+'-'+jnPad(d.getDate())
      +(withTime?'T'+jnPad(d.getHours())+':'+jnPad(d.getMinutes()):'');
  }
  function jnDueSay(due,now){
    var at=jnDueAt(due);
    if(!at) return '';
    now=now||Date.now();
    var days=Math.round((jnDayOf(at)-jnDayOf(now))/86400000);
    var d=new Date(at),t=due.length>10?', '+jnPad(d.getHours())+':'
      +jnPad(d.getMinutes()):'';
    var day=days===0?'Today':days===1?'Tomorrow':days===-1?'Yesterday'
      :d.toLocaleDateString([],d.getFullYear()===new Date(now).getFullYear()
        ?{weekday:'short',day:'numeric',month:'short'}
        :{day:'numeric',month:'short',year:'numeric'});
    return day+t;
  }
  function jnDueGone(due,now){
    var at=jnDueAt(due);
    if(!at) return false;
    now=now||Date.now();
    return due.length>10?at<now:jnDayOf(at)<jnDayOf(now);
  }
  /* ---- a note's words, as paragraphs (20-notes-and-tables.js) ---------- */
  function jnBodyParas(n){
    /* a checklist item's links to notes go with it, as a written note's
       do: into a slide or a logbook by Paste in and Link in */
    var ps=n.items?n.items.map(function(i){
      return paraNew({lvl:i.l?1:0},esc(i.c?'☑ ':'☐ ')+(i.h||esc(i.t)));})
      :parasFrom({k:'text'},n.text||'',n.html||'');
    /* a link says its note's name as it is now (59e) */
    return typeof jnLinkNames==='function'?jnLinkNames(ps):ps;
  }
  /* as it goes into a document: its title in bold, then its words */
  function jnParas(n,o){
    var ps=jnBodyParas(n),t=String(n.title||'').trim();
    /* a notes list as its list at this moment (59j) */
    if(typeof jnNqExpand==='function'&&String(n.html||'').indexOf('data-nq=')>=0){
      var gq=jnFind(n.id);
      ps=jnNqExpand(ps,gq&&gq.page,n.id);
    }
    if(t&&!(o&&o.noTitle)){
      /* (with its look, when it has one: 59b jnTitleHtml) */
      var h=paraNew({},'<b>'+(n.th&&typeof jnTitleHtml==='function'
        ?jnTitleHtml(n):esc(t))+'</b>');
      ps=ps.length?[h].concat(ps):[h];
    }
    return ps;
  }
  /* the paragraphs as a list a person can write in: <ul> and <ol> where
     the paragraphs have markers, a <div> a line where they have none */
  function jnParasMarkup(ps){
    var out='',stack=[];
    function down(to){while(stack.length>to) out+='</'+stack.pop()+'>';}
    ps.forEach(function(p){
      if(!p.list){
        down(0);
        /* a heading, a quote or code is a <p data-st>, which is how its
           style is read back (paraAttrs) */
        /* a heading keeps its label, which a link to it goes by */
        /* ...and code its language, colours and line numbers (59f2) */
        out+=p.st&&/^(h1|h2|h3|quote|pre)$/.test(p.st)
          ?'<p data-st="'+p.st+'"'+(p.lbl&&/^h[123]$/.test(p.st)
            &&/^[A-Za-z0-9:._\/+-]{1,64}$/.test(p.lbl)?' data-lbl="'+p.lbl+'"':'')
            +(p.st==='pre'&&/^[a-z0-9_-]{0,20},[a-z0-9_-]{0,20},1?$/.test(p.cb||'')
              ?' data-cb="'+p.cb+'"':'')
            +'>'+(p.h||'<br>')+'</p>'
          :'<div>'+(p.h||'<br>')+'</div>';
        return;
      }
      var want=(p.lvl||0)+1,tag=listIsOrdered(p.list)?'ol':'ul';
      down(want);
      if(stack.length===want&&stack[want-1]!==tag) down(want-1);
      while(stack.length<want){out+='<'+tag+'>';stack.push(tag);}
      out+='<li>'+(p.h||'<br>')+'</li>';
    });
    down(0);
    return out;
  }
  /* what was written in the box, as a note keeps it */
  function jnReadBody(el){
    /* A link to a note, or a notes list's, wears no colour of its own: the
       browser's insert into the deck's editor gave it the text's colour,
       which the sanitiser keeps as a colour set on text. */
    var h=el.innerHTML;
    if(/<a\b[^>]*\bdata-(jn|nq)=[^>]*\bstyle=/i.test(h)){
      var tp=document.createElement('template');tp.innerHTML=h;
      $$('a[data-jn][style],a[data-nq][style]',tp.content).forEach(function(a){
        a.removeAttribute('style');});
      h=tp.innerHTML;
    }
    var ps=parasTrim(parasParse(sanitizeRich(h).html,null));
    /* spaces the browser wrote as no-break ones, so a line still wraps */
    ps.forEach(function(p){p.h=p.h.replace(/&nbsp;|\xa0/g,' ');});
    /* A heading's label belongs to one heading: Enter in a heading makes a
       copy of its line, label and all, and the label stays on the first of
       them that has text (as parasStore keeps a logbook's). */
    var keep={};
    ps.forEach(function(p,i){
      if(!p.lbl) return;
      var full=!!paraPlain(p.h).trim(),k=keep[p.lbl];
      if(!k||(full&&!k.full)) keep[p.lbl]={i:i,full:full};
    });
    ps.forEach(function(p,i){if(p.lbl&&keep[p.lbl].i!==i) delete p.lbl;});
    return {text:parasText(ps),html:parasPlain(ps,{k:'text'})?'':parasHtml(ps)};
  }
  /* text to a checklist, and back (Keep's Show and Hide checkboxes) */
  function jnToItems(n){
    if(n.items) return n;
    var lines=jnBodyParas(n).map(function(p){
      return {t:paraPlain(p.h).replace(/\n/g,' '),l:p.lvl?1:0,h:p.h};})
      .filter(function(x){return x.t.trim();});
    n.items=(lines.length?lines:[{t:'',l:0}]).map(function(x){
      var m=/^\s*(?:[-*]\s+)?(☐|☑|\[ \]|\[x\])\s*/i.exec(x.t);
      var it={id:jnId(),t:m?x.t.slice(m[0].length):x.t};
      if(m&&/☑|\[x\]/i.test(m[1])) it.c=1;
      if(x.l) it.l=1;
      /* a line's links to notes go with it */
      var h=m?'':jnItemH(x.h||'');
      if(h) it.h=h;
      return it;
    });
    delete n.text;delete n.html;
    return n;
  }
  function jnToText(n){
    if(!n.items) return n;
    n.text=n.items.map(function(i){return (i.l?'  ':'')+i.t;}).join('\n');
    /* an item's links to notes are the line's */
    var linked=n.items.some(function(i){return i.h;});
    if(linked) n.html=parasHtml(n.items.map(function(i){
      return {h:i.h||esc(i.t),lvl:i.l?1:0};}));
    else delete n.html;
    delete n.items;
    return n;
  }
  /* ---- Every change to a notes page, as data ---------------------------
     {k:'put', note, at}        a note added, or written over by its id
     {k:'set', ids, f}          fields of some notes; null takes one away
     {k:'del', ids}             taken away for good
     {k:'order', ids}           the notes named, in this order, where the
                                first of them stands
     {k:'labels', list}         the page's labels
     {k:'relabel', from, to}    a label renamed, or ('' ) taken off
     {k:'types', list}          the page's types (59h)
     {k:'board', by, col, set}  a board column's own: its limit, fold,
                                order, old (59k), each null to clear
     {k:'views', list}          the page's saved views (59l)
     {k:'tbl', type, lay}       how a type's table is laid out (59h), all
                                of it; none takes it back to as it starts
     Pure: `d` is the page's record. True when something changed. */
  function jnOp(d,op){
    if(!d||!op) return false;
    if(!Array.isArray(d.cards)) d.cards=[];
    function said(){
      return JSON.stringify([d.cards,d.labels||null,d.ntypes||null,
        d.nboard||null,d.nviews||null,d.ntbl||null],function(k,v){
        return k==='src'&&typeof v==='string'?v.length+v.slice(-40):v;});
    }
    var was=said(),i;
    function each(fn){
      (op.ids||[]).forEach(function(id){
        for(var k=0;k<d.cards.length;k++)
          if(d.cards[k].id===id){fn(d.cards[k],k);return;}
      });
    }
    function addLabels(l){
      var have=Array.isArray(d.labels)?d.labels.slice():[];
      (l||[]).forEach(function(x){
        x=jnLabelOf(x);if(x&&have.indexOf(x)<0) have.push(x);});
      if(have.length) d.labels=have;
    }
    if(op.k==='put'){
      var n=jnNorm(op.note);
      if(!n) return false;
      for(i=0;i<d.cards.length&&d.cards[i].id!==n.id;) i++;
      /* a note being written keeps the number it was given */
      if(i<d.cards.length&&!n.num&&d.cards[i].num&&d.cards[i].type===n.type)
        n.num=d.cards[i].num;
      if(i<d.cards.length) d.cards[i]=n;
      else d.cards.splice(op.at>0?Math.min(op.at,d.cards.length):0,0,n);
      addLabels(n.labels);
    } else if(op.k==='set'){
      each(function(n){
        Object.keys(op.f||{}).forEach(function(f){
          if(f==='id') return;
          if(op.f[f]===null) delete n[f]; else n[f]=deep(op.f[f]);
        });
        addLabels(n.labels);
      });
      d.cards=d.cards.map(jnNorm);
    } else if(op.k==='del'){
      d.cards=d.cards.filter(function(n){return (op.ids||[]).indexOf(n.id)<0;});
    } else if(op.k==='order'){
      var by={},at=-1;
      d.cards.forEach(function(n){by[n.id]=n;});
      var ids=(op.ids||[]).filter(function(id,x,a){
        return by[id]&&a.indexOf(id)===x;});
      for(i=0;i<d.cards.length;i++)
        if(ids.indexOf(d.cards[i].id)>=0){at=i;break;}
      if(at<0) return false;
      /* the places the named notes hold between them, filled in the new
         order: a note not named (archived, or of the other section)
         stays where it is */
      var q=ids.slice();
      d.cards=d.cards.map(function(n){
        return ids.indexOf(n.id)>=0?by[q.shift()]:n;});
    } else if(op.k==='labels'){
      var ls=(op.list||[]).map(jnLabelOf).filter(function(l,x,a){
        return l&&a.indexOf(l)===x;});
      if(ls.length) d.labels=ls; else delete d.labels;
    } else if(op.k==='relabel'){
      var from=jnLabelOf(op.from),to=jnLabelOf(op.to);
      if(!from) return false;
      /* the notes lists and saved views of the label follow its name; one
         deleted, a view is of every label */
      if(to&&typeof jnNqRewrite==='function') d.cards.forEach(function(n){
        jnNqRewrite(n,function(q){if(q.l===from){q.l=to;return true;}});});
      (d.nviews||[]).forEach(function(v){
        var f=v.f||{};
        ['label','tag'].forEach(function(k){
          if(f[k]===from){if(to) f[k]=to; else delete f[k];}});
        if(f.view==='label'&&!f.label) delete f.view;
        if(v.f&&!Object.keys(f).length) delete v.f;
      });
      d.cards.forEach(function(n){
        if(!n.labels||n.labels.indexOf(from)<0) return;
        /* (its #tags in the words follow the name; deleted, the notes keep
           their words) */
        if(to&&typeof jnTagsRename==='function') jnTagsRename(n,from,to);
        n.labels=n.labels.map(function(l){return l===from?to:l;})
          .filter(function(l,x,a){return l&&a.indexOf(l)===x;});
        if(!n.labels.length) delete n.labels;
      });
      d.labels=(d.labels||[]).map(function(l){return l===from?to:l;})
        .filter(function(l,x,a){return l&&a.indexOf(l)===x;});
      if(!d.labels.length) delete d.labels;
    } else if(op.k==='types'){
      var nts=jnTypesNorm(op.list);
      if(nts.length) d.ntypes=nts; else delete d.ntypes;
    } else if(op.k==='board'){
      var bk=String(op.by||''),cv=String(op.col==null?'':op.col);
      if(!bk) return false;
      var nb2=JSON.parse(JSON.stringify(d.nboard||{}));
      var cs=nb2[bk]=nb2[bk]||{},cc=cs[cv]=Object.assign({},cs[cv]||{});
      Object.keys(op.set||{}).forEach(function(f){
        var x=op.set[f];
        if(x==null||x===''||x===0||x===false) delete cc[f]; else cc[f]=x;
      });
      var nbn=jnBoardNorm(nb2);
      if(nbn) d.nboard=nbn; else delete d.nboard;
    } else if(op.k==='views'){
      var nvs=jnViewsNorm(op.list);
      if(nvs.length) d.nviews=nvs; else delete d.nviews;
    } else if(op.k==='tbl'){
      if(!jnIdOk(op.type)) return false;
      var tb2=JSON.parse(JSON.stringify(d.ntbl||{})),lay=jnTblLayNorm(op.lay);
      if(lay) tb2[op.type]=lay; else delete tb2[op.type];
      var tbn=jnTblNorm(tb2);
      if(tbn) d.ntbl=tbn; else delete d.ntbl;
    } else return false;
    jnNumber(d.cards);
    return said()!==was;
  }
  /* ---- Where the notes are ---------------------------------------------- */
  /* every notes page there is, the ones of the project on screen first */
  function jnPages(){
    var out=[],seen={};
    function add(nm){
      if(seen[nm]) return;
      var f=presFacts(nm);
      if(!f||f.kind!=='notes') return;
      seen[nm]=1;out.push(nm);
    }
    jnProjPages((typeof projOn==='function'&&projOn())||jnProjHere())
      .forEach(add);
    savedNameList().concat(draftNames()).forEach(add);
    return out;
  }
  /* the project of the file on screen, or the one File control stands for
     with none of its files open */
  function jnProjHere(){
    return (typeof projMine==='function'&&projMine())
      ||(typeof fdpName==='function'&&$('#deck-folder')?fdpName():'')||'';
  }
  /* the notes pages of one project, in its own order */
  function jnProjPages(bn){
    var b=bn&&typeof binderRec==='function'?binderRec(bn):null;
    if(!b) return [];
    return b.members.map(function(m){return m.deck;}).filter(function(d){
      var f=presFacts(d);
      return !!f&&f.kind==='notes';
    });
  }
  function jnPageName(nm){
    var bn=jnProjHere();
    var inIt=bn&&jnProjPages(bn).indexOf(nm)>=0;
    return inIt&&typeof binderShort==='function'?binderShort(bn,{deck:nm}):nm;
  }
  /* a notes page's record, to read: the one on screen, or the stored one,
     parsed once for each time it is written */
  var jnMemo={};
  function jnDeckOf(nm){
    if(pres&&pres.name===nm) return pres;
    var raw=draftGet(nm);
    if(raw){
      var m=jnMemo[nm];
      if(!m||m.raw!==raw) m=jnMemo[nm]={raw:raw,d:loadDraft(nm)};
      if(m.d) return m.d;
    }
    return savedRawByName(nm);
  }
  function jnNotesOf(nm){
    var d=jnDeckOf(nm);
    return (d&&Array.isArray(d.cards))?d.cards:[];
  }
  function jnLabelsOf(nm){
    var d=jnDeckOf(nm);
    return (d&&Array.isArray(d.labels))?d.labels.slice():[];
  }
  /* a note by its id, on the page it was last known to be on or on any
     other: a note's id is its own, wherever it is moved. `hint` is that
     page. {page, note} or null. */
  function jnFind(id,hint){
    var got=null;
    function look(nm){
      if(got) return;
      jnNotesOf(nm).forEach(function(n){
        if(!got&&n.id===id) got={page:nm,note:n};});
    }
    if(hint&&(presFacts(hint)||{}).kind==='notes') look(hint);
    if(!got) jnPages().forEach(look);
    return got;
  }
  /* ticked Read only in its project (File control) */
  function jnRo(nm){
    return typeof folderRoOf==='function'&&folderRoOf(nm);
  }
  /* changes made to a page: the one on screen, one closed, or one another
     window is editing (which makes them to its own copy). `quiet`: no undo
     step of its own (typing, the step made as the note is closed). */
  function jnDo(nm,ops,quiet){
    if(!nm||!ops||!ops.length) return false;
    if(jnRo(nm)){
      toast('“'+jnPageName(nm)+'” is read only. Untick Read only in File control to edit it',6000);
      return false;
    }
    var hit=false;
    function run(d){
      var any=false;
      ops.forEach(function(op){if(jnOp(d,op)) any=true;});
      return any;
    }
    if(pres&&pres.name===nm
       &&!(typeof winReadOnly==='function'&&winReadOnly(nm))){
      hit=run(pres);
      if(hit) markDirty(quiet);
    } else {
      var held=typeof winHolderOf==='function'&&winHolderOf(nm);
      var here=function(){
        var h=closedDeckEdit(nm,run);
        if(h&&typeof folderOweDeck==='function') folderOweDeck(nm);
        if(h) jnChanged();
        return h;
      };
      if(held){winOpSend(nm,'notes',{ops:ops},here);hit=true;}
      else return here();
    }
    if(hit) jnChanged();
    return hit;
  }
  /* one note's fields; `at` is stamped, its words have changed */
  function jnPut(nm,note,quiet,at){
    var n=jnNorm(note);
    if(!n) return false;
    return jnDo(nm,[{k:'put',note:n,at:at||0}],quiet);
  }
  /* what shows notes hears of it: the boards on screen, and the document
     on screen when it holds a linked one */
  function jnChanged(){
    if(typeof jnBoardsDraw==='function') jnBoardsDraw();
    if(typeof jnLinksFollow==='function') jnLinksFollow();
    if(typeof jnRefsSoon==='function') jnRefsSoon();
    if(typeof jnEmbRefresh==='function') jnEmbRefresh();
    if(typeof jnNqRefresh==='function') jnNqRefresh();
    if(typeof jnNamesSoon==='function') jnNamesSoon();
  }
  /* ---- a picture, brought into a note ----------------------------------- */
  function jnPicFromFile(file){
    return readAsDataURL(file).then(function(u){return jnPicFromSrc(u);});
  }
  function jnPicFromSrc(u){
    return Promise.resolve(/^data:/i.test(u)?shrinkDataUrl(u):u)
      .then(function(src){
        return new Promise(function(res){
          var i=new Image();
          i.onload=function(){
            res({id:jnId(),src:src,w:i.naturalWidth||0,h:i.naturalHeight||0});};
          i.onerror=function(){res(null);};
          i.src=src;
        });
      });
  }
