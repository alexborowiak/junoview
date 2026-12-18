  /* ================================================================
     23c-cite-styles.js: reference styles

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own. Nothing here runs at load time.

     A deck chooses how it cites (`pres.cite.style`): the two plain styles
     it always had, "Numbered [1]" and "Author-year (Smith 2020)", and the
     house styles below. Each says how a citation reads in the words
     (citeStyleMark) and how its entry reads in the list (citeStyleEntry),
     as words and as markup (the journal in italics, Nature's volume in
     bold). The numbered styles list in the order things are first cited;
     the author-date ones alphabetically, a second work of the same authors
     in the same year taking "2020a", "2020b".
     What each style writes follows its own guide for the kinds a slide
     cites (a journal article, a book, a chapter or paper in a book or a
     conference's proceedings, a thesis, a report, a web page or other),
     from the fields BibTeX gives. A field that is not there is left out,
     never guessed. */

  var CITE_STYLES=[
    {id:'num',name:'Numbered [1]',kind:'num'},
    {id:'ay',name:'Author–year (Smith 2020)',kind:'ay'},
    {id:'apa7',name:'APA 7th edition',kind:'ay'},
    {id:'harvard',name:'Harvard',kind:'ay'},
    {id:'chicago',name:'Chicago (author-date)',kind:'ay'},
    {id:'mla9',name:'MLA 9th edition',kind:'ay',head:'Works Cited'},
    {id:'nature',name:'Nature',kind:'num'},
    {id:'science',name:'Science',kind:'num'},
    {id:'ieee',name:'IEEE',kind:'num'},
    {id:'vancouver',name:'Vancouver',kind:'num'}];
  function citeStyleOf(id){
    for(var i=0;i<CITE_STYLES.length;i++) if(CITE_STYLES[i].id===id) return CITE_STYLES[i];
    return CITE_STYLES[0];
  }
  /* the plain two keep the words they always had (bibFormat, bibShort) */
  function citeStyleHouse(id){return id!=='num'&&id!=='ay'&&citeStyleOf(id).id===id;}

  /* ---- Markup ------------------------------------------------------------ */
  function csEsc(s){
    return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  function csI(s){return s?'<i>'+csEsc(s)+'</i>':'';}
  function csB(s){return s?'<b>'+csEsc(s)+'</b>':'';}
  /* the words of an entry's markup */
  function csText(h){
    return String(h||'').replace(/<[^>]*>/g,'').replace(/&quot;/g,'"')
      .replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
  }

  /* ---- NAMES ------------------------------------------------------------- */
  /* an organisation is one name, never split into a given name and a
     family name (BibTeX's braces, which said so, are gone by now) */
  var CS_CORP=/\b(organi[sz]ation|group|consortium|institute|society|association|committee|agency|team|collaboration|council|office|department|ministry|foundation|network|project|programme|program|university|centre|center|survey|bureau|commission|service|panel|board|authority|union|laboratory|nations)\b/i;
  /* one BibTeX name: "Family, Given", "Family, Jr, Given", "Given Family",
     "Given von Family" */
  function bibNameSplit(raw){
    var s=String(raw||'').replace(/\s+/g,' ').trim();
    if(!s) return null;
    if(/^others$/i.test(s)) return {others:1};
    if(/^\{.*\}$/.test(s)) return {family:s.slice(1,-1).trim(),given:'',corp:1};
    var parts=s.split(',').map(function(x){return x.trim();});
    if(parts.length>=2&&parts[0])
      return {family:parts[0],given:parts[parts.length-1],
        suffix:parts.length>2?parts[1]:''};
    var w=s.split(' ');
    if(w.length===1) return {family:w[0],given:''};
    if(CS_CORP.test(s)||w.length>4) return {family:s,given:'',corp:1};
    for(var i=1;i<w.length-1;i++)
      if(/^[a-z]/.test(w[i])) return {family:w.slice(i).join(' '),given:w.slice(0,i).join(' ')};
    return {family:w[w.length-1],given:w.slice(0,-1).join(' ')};
  }
  function bibNameList(ent,field){
    var raw=String((ent&&ent[field||'author'])||'').trim();
    if(!raw) return [];
    var out=[],more=false;
    bibNamesCut(raw).forEach(function(one){
      var n=bibNameSplit(one);
      if(!n) return;
      if(n.others) more=true; else out.push(n);
    });
    out.more=more;
    return out;
  }
  /* "Jean-Paul Anne" -> "J.-P. A." (dot, space), "J.-P.A." (dot), "JPA" */
  function csInits(given,dot,space){
    return String(given||'').split(/\s+/).filter(Boolean).map(function(w){
      return w.split('-').map(function(h){
        var c=h.replace(/[.\s]/g,'').charAt(0);
        return c?c.toUpperCase()+(dot?'.':''):'';
      }).filter(Boolean).join(dot?'-':'');
    }).join(space?' ':'');
  }
  /* one name, as a style writes it:
     fi "Smith, J. A."  fd "Smith, J.A."  if "J. A. Smith"
     fg "Smith, John A."  gf "John A. Smith"  v "Smith JA" */
  function csName(n,f){
    if(!n) return '';
    var fam=n.family+(n.suffix&&f!=='fg'?' '+n.suffix:'');
    if(n.corp||!n.given) return n.family;
    var g=n.given;
    if(f==='fi') return fam+', '+csInits(g,true,true);
    if(f==='fd') return fam+', '+csInits(g,true,false);
    if(f==='if') return csInits(g,true,true)+' '+fam;
    if(f==='fg') return n.family+', '+g+(n.suffix?', '+n.suffix:'');
    if(f==='gf') return g+' '+fam;
    if(f==='v') return fam+' '+csInits(g,false,false);
    return fam;
  }
  /* a list of names: o = {max: how many before "et al.", keep: how many
     kept then, f: each name's form, f1: the first's, sep, last (before
     the last name), two (between two), etal} */
  function csNames(ns,o){
    if(!ns.length) return '';
    var many=ns.length>o.max||ns.more;
    var keep=many?Math.min(ns.length,o.keep):ns.length;
    var w=ns.slice(0,keep).map(function(n,i){return csName(n,i===0&&o.f1?o.f1:o.f);});
    if(many) return w.join(o.sep)+o.etal;
    if(w.length===1) return w[0];
    if(w.length===2&&o.two!=null) return w[0]+o.two+w[1];
    return w.slice(0,-1).join(o.sep)+o.last+w[w.length-1];
  }

  /* ---- FIELDS ------------------------------------------------------------ */
  function csF(e,k){return String((e&&e[k])||'').replace(/\s+/g,' ').trim();}
  function csTitle(e){return csF(e,'title').replace(/[.\s]+$/,'');}
  /* a sentence closed, unless it closes itself */
  function csEnd(s){s=String(s||'');return /[.?!]$/.test(s)?s:s+'.';}
  function csPages(e){return csF(e,'pages').replace(/\s*-+\s*/g,'–');}
  function csWhere(e){
    return csF(e,'journal')||csF(e,'journaltitle')||csF(e,'booktitle');}
  function csPub(e){
    return csF(e,'publisher')||csF(e,'organization')||csF(e,'institution')
      ||csF(e,'school')||csF(e,'howpublished');}
  function csOrd(ed){
    var n=parseInt(ed,10);
    if(!n) return String(ed||'');
    var s=(n%100>=11&&n%100<=13)?'th':(['th','st','nd','rd'][n%10]||'th');
    return n+s;
  }
  function csKind(e){
    var t=String((e&&e.type)||'misc').toLowerCase();
    if(t==='article') return 'article';
    if(t==='book'||t==='booklet') return 'book';
    if(t==='inproceedings'||t==='incollection'||t==='conference'||t==='inbook') return 'chapter';
    if(t==='phdthesis'||t==='mastersthesis'||t==='thesis') return 'thesis';
    if(t==='techreport'||t==='report') return 'report';
    return 'other';
  }
  function csDoi(e){
    var d=csF(e,'doi').replace(/^https?:\/\/(dx\.)?doi\.org\//i,'');
    return d;
  }

  /* ---- Who, as the words say it (the author-date styles) ---- */
  function csWho(st,ent){
    var ns=bibNameList(ent,'author');
    if(!ns.length) ns=bibNameList(ent,'editor');
    if(!ns.length) return csTitle(ent).split(' ').slice(0,3).join(' ')||'Anon.';
    var f=ns.map(function(n){return n.family;});
    var etal=ns.more;
    if(st==='apa7'){
      if(f.length>=3||etal) return f[0]+' et al.';
      return f.length===2?f[0]+' & '+f[1]:f[0];
    }
    if(st==='harvard'){
      if(f.length>=4||etal) return f[0]+' et al.';
      if(f.length===3) return f[0]+', '+f[1]+' and '+f[2];
      return f.length===2?f[0]+' and '+f[1]:f[0];
    }
    if(st==='chicago'){
      if(f.length>=4||etal) return f[0]+' et al.';
      if(f.length===3) return f[0]+', '+f[1]+', and '+f[2];
      return f.length===2?f[0]+' and '+f[1]:f[0];
    }
    /* mla9, and the numbered styles' "Smith et al." */
    if(f.length>=3||etal) return f[0]+' et al.';
    return f.length===2?f[0]+' and '+f[1]:f[0];
  }
  /* the letters that tell two works of one author and year apart:
     {key: 'a'} -- in the order the list puts them (by title) */
  function csLetters(st,keys,lib){
    var groups={},out={};
    if(st!=='apa7'&&st!=='harvard'&&st!=='chicago') return out;
    keys.forEach(function(k){
      var e=lib[k];
      if(!e) return;
      var g=csWho(st,e)+'|'+bibYear(e);
      (groups[g]=groups[g]||[]).push(k);
    });
    Object.keys(groups).forEach(function(g){
      var ks=groups[g];
      if(ks.length<2) return;
      ks.slice().sort(function(a,b){
        return csTitle(lib[a]).localeCompare(csTitle(lib[b]));
      }).forEach(function(k,i){out[k]=String.fromCharCode(97+i);});
    });
    return out;
  }
  /* the author-date styles' order: authors, year, title */
  function csSortKey(st,e){
    var ns=bibNameList(e,'author');
    var who=ns.length?ns.map(function(n){return n.family+' '+n.given;}).join(' ')
      :csTitle(e);
    return (who+' '+bibYear(e)+' '+csTitle(e)).toLowerCase();
  }

  /* ---- In the words ---- */
  var CS_SUP={'0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵','6':'⁶',
    '7':'⁷','8':'⁸','9':'⁹','–':'⁻',',':','};
  function csSup(s){
    return String(s).split('').map(function(c){return CS_SUP[c]||c;}).join('');}
  /* numbers, sorted, three or more in a row one range: "1–3, 5" */
  function csRuns(ns,sep,wrap){
    var v=ns.slice().sort(function(a,b){return a-b;}).filter(function(x,i,a){
      return i===0||x!==a[i-1];});
    var out=[],i=0;
    while(i<v.length){
      var j=i;
      while(j+1<v.length&&v[j+1]===v[j]+1) j++;
      if(j-i>=2){out.push(wrap(v[i])+'–'+wrap(v[j]));i=j+1;continue;}
      out.push(wrap(v[i]));i++;
    }
    return out.join(sep);
  }
  /* a citation as the words read it. cmd: '' (or citep, cite), 'citet'
     (narrative: "Smith et al. (2020)"), 'citeauthor', 'citeyear'.
     A key not in the library is shown as such. */
  function citeStyleMark(st,keys,map,lib,letters,cmd){
    cmd=String(cmd||'').toLowerCase().replace(/\*$/,'');
    var miss=[],ok=[];
    keys.forEach(function(k){if(lib[k]) ok.push(k); else miss.push('?'+k);});
    var S=citeStyleOf(st);
    function yr(k){return (bibYear(lib[k])||(st==='harvard'?'no date':'n.d.'))+(letters[k]||'');}
    if(cmd==='citeauthor')
      return ok.map(function(k){return csWho(st,lib[k]);}).concat(miss).join('; ');
    if(cmd==='citeyear')
      return ok.map(yr).concat(miss).join(', ');
    if(S.kind==='num'){
      var nums=ok.map(function(k){return map[k];}).filter(function(n){return n>0;});
      var mark;
      if(st==='nature') mark=csSup(csRuns(nums,',',String));
      else if(st==='ieee') mark=csRuns(nums,', ',function(n){return '['+n+']';});
      else if(st==='science') mark='('+csRuns(nums,', ',String)+')';
      else mark='('+csRuns(nums,',',String)+')';
      if(!nums.length) mark='';
      if(miss.length) mark+=(mark?' ':'')+miss.join(' ');
      if(cmd==='citet'&&ok.length)
        return ok.map(function(k){return csWho('',lib[k]);}).join(', ')
          +(st==='nature'?'':' ')+mark;
      return (st==='nature'&&nums.length?'⁣':'')+mark;
    }
    /* author-date */
    var sorted=ok.slice().sort(function(a,b){
      return csSortKey(st,lib[a]).localeCompare(csSortKey(st,lib[b]));});
    if(st==='mla9'){
      var whoN={};
      Object.keys(map).concat(ok).filter(function(k,i,a){
        return lib[k]&&a.indexOf(k)===i;}).forEach(function(k){
        var w=csWho(st,lib[k]);whoN[w]=(whoN[w]||0)+1;});
      var one=function(k){
        var w=csWho(st,lib[k]);
        if(whoN[w]>1) {
          var t=csTitle(lib[k]).split(' ').slice(0,3).join(' ');
          return w+', “'+t+'”';
        }
        return w;
      };
      if(cmd==='citet') return sorted.map(one).join('; ');
      return '('+sorted.map(one).concat(miss).join('; ')+')';
    }
    var sepY=(st==='chicago')?' ':', ';
    if(cmd==='citet')
      return sorted.map(function(k){return csWho(st,lib[k])+' ('+yr(k)+')';})
        .concat(miss).join('; ');
    return '('+sorted.map(function(k){return csWho(st,lib[k])+sepY+yr(k);})
      .concat(miss).join('; ')+')';
  }

  /* ---- In the list ---- */
  /* one entry, as markup; `letter` the author-date styles' a/b */
  function citeStyleEntry(st,ent,letter){
    var e=ent||{},k=csKind(e),ti=csTitle(e),wh=csWhere(e),vol=csF(e,'volume'),
      num=csF(e,'number')||csF(e,'issue'),pg=csPages(e),y=bibYear(e),
      pub=csPub(e),addr=csF(e,'address')||csF(e,'location'),ed=csF(e,'edition'),
      doi=csDoi(e),url=csF(e,'url'),au=bibNameList(e,'author'),
      eds=bibNameList(e,'editor'),h='';
    var L=letter||'';
    /* a thesis says what it is, before its university */
    if(k==='thesis'&&st!=='apa7')
      pub=[/master/i.test(e.type||'')?'Master’s thesis':'PhD thesis',pub]
        .filter(Boolean).join(', ');
    /* a paper given at a conference keeps its title in every style; a
       chapter of a book does not in Nature's and Science's */
    var paper=/^(inproceedings|conference)$/i.test(e.type||'');
    if(st==='apa7'){
      var A=au.length>20?csNames(au.slice(0,19),{max:99,keep:19,f:'fi',sep:', ',
        last:', ',two:', ',etal:''})+', … '+csName(au[au.length-1],'fi')
        :csNames(au,{max:20,keep:20,f:'fi',sep:', ',last:', & ',two:', & ',etal:''});
      var Y='('+(y||'n.d.')+L+').';
      var link=doi?' https://doi.org/'+csEsc(doi):url?' '+csEsc(url):'';
      var head=A?csEsc(csEnd(A))+' '+Y+' ':'';
      if(k==='article'){
        h=(A?head+csEsc(csEnd(ti)):csEsc(csEnd(ti))+' '+Y)+' '+csI(wh)
          +(vol?', '+csI(vol)+(num?'('+csEsc(num)+')':''):'')+(pg?', '+csEsc(pg):'')+'.';
      } else if(k==='book'||k==='thesis'||k==='report'||k==='other'){
        var tail=k==='thesis'?' ['+(/master/i.test(e.type||'')?'Master’s thesis':'Doctoral dissertation')
          +(pub?', '+csEsc(pub):'')+']':k==='report'&&num?' ('+csEsc('Report No. '+num)+')':'';
        h=(A?head:'')+csI(ti)+(ed?' ('+csEsc(csOrd(ed))+' ed.)':'')+tail+'.'
          +(A?'':' '+Y)+(pub&&k!=='thesis'?' '+csEsc(csEnd(pub)):'');
      } else {
        var E=eds.length?csNames(eds,{max:20,keep:20,f:'if',sep:', ',last:', & ',two:' & ',etal:''})
          +(eds.length>1?' (Eds.), ':' (Ed.), '):'';
        h=(A?head:'')+csEsc(csEnd(ti))+' In '+csEsc(E)+csI(wh)+(pg?' (pp. '+csEsc(pg)+')':'')
          +'.'+(pub?' '+csEsc(csEnd(pub)):'');
      }
      return h+link;
    }
    if(st==='harvard'){
      var AH=csNames(au,{max:3,keep:1,f:'fd',sep:', ',last:' and ',two:' and ',etal:' et al.'});
      var YH='('+(y||'no date')+L+')';
      var lk=doi?' Available at: https://doi.org/'+csEsc(doi)+'.':url?' Available at: '+csEsc(url)+'.':'';
      var hd=(AH?csEsc(AH)+' ':'')+YH+' ';
      if(k==='article')
        h=hd+'‘'+csEsc(ti)+'’, '+csI(wh)+(vol?', '+csEsc(vol)+(num?'('+csEsc(num)+')':''):'')
          +(pg?', pp. '+csEsc(pg):'')+'.';
      else if(k==='chapter'){
        var EH=eds.length?csNames(eds,{max:3,keep:1,f:'fd',sep:', ',last:' and ',two:' and ',
          etal:' et al.'})+' (ed'+(eds.length>1?'s':'')+'.) ':'';
        h=hd+'‘'+csEsc(ti)+'’, in '+csEsc(EH)+csI(wh)+'.'+(pub?' '+csEsc(pub)+(pg?',':'.'):'')
          +(pg?' pp. '+csEsc(pg)+'.':'');
      } else
        h=hd+csI(ti)+'.'+(ed?' '+csEsc(csOrd(ed))+' edn.':'')
          +(addr?' '+csEsc(addr)+':':'')+(pub?' '+csEsc(csEnd(pub)):'');
      return h+lk;
    }
    if(st==='chicago'){
      var AC=au.length>10?csNames(au.slice(0,7),{max:99,keep:7,f:'gf',f1:'fg',sep:', ',
        last:', ',two:', ',etal:''})+', et al.'
        :csNames(au,{max:10,keep:10,f:'gf',f1:'fg',sep:', ',last:', and ',two:', and ',etal:''});
      var lkC=doi?' https://doi.org/'+csEsc(doi)+'.':url?' '+csEsc(url)+'.':'';
      var hc=(AC?csEsc(csEnd(AC))+' ':'')+csEsc((y||'n.d.')+L)+'. ';
      if(k==='article')
        h=hc+'“'+csEsc(csEnd(ti))+'” '+csI(wh)+(vol?' '+csEsc(vol):'')
          +(num?' ('+csEsc(num)+')':'')+(pg?': '+csEsc(pg):'')+'.';
      else if(k==='chapter'){
        var EC=eds.length?', edited by '+csNames(eds,{max:10,keep:10,f:'gf',sep:', ',
          last:', and ',two:' and ',etal:''}):'';
        h=hc+'“'+csEsc(csEnd(ti))+'” In '+csI(wh)+csEsc(EC)+(pg?', '+csEsc(pg):'')+'.'
          +(addr?' '+csEsc(addr)+':':'')+(pub?' '+csEsc(csEnd(pub)):'');
      } else
        h=hc+csI(ti)+'.'+(ed?' '+csEsc(csOrd(ed))+' ed.':'')
          +(addr?' '+csEsc(addr)+':':'')+(pub?' '+csEsc(csEnd(pub)):'');
      return h+lkC;
    }
    if(st==='mla9'){
      var AM=csNames(au,{max:2,keep:1,f:'gf',f1:'fg',sep:', ',last:', and ',two:', and ',etal:', et al'});
      var hm=AM?csEsc(csEnd(AM))+' ':'';
      var lkM=doi?' https://doi.org/'+csEsc(doi)+'.':url?' '+csEsc(url)+'.':'';
      if(k==='article')
        h=hm+'“'+csEsc(csEnd(ti))+'” '+csI(wh)+(vol?', vol. '+csEsc(vol):'')
          +(num?', no. '+csEsc(num):'')+(y?', '+csEsc(y):'')+(pg?', pp. '+csEsc(pg):'')+'.';
      else if(k==='chapter'){
        var EM=eds.length?', edited by '+csNames(eds,{max:2,keep:1,f:'gf',sep:', ',
          last:', and ',two:' and ',etal:' et al.'}):'';
        h=hm+'“'+csEsc(csEnd(ti))+'” '+csI(wh)+csEsc(EM)+(pub?', '+csEsc(pub):'')
          +(y?', '+csEsc(y):'')+(pg?', pp. '+csEsc(pg):'')+'.';
      } else
        h=hm+csI(ti)+'.'+(ed?' '+csEsc(csOrd(ed))+' ed.,':'')+(pub?' '+csEsc(pub)+(y?',':'.'):'')
          +(y?' '+csEsc(y)+'.':'');
      return h+lkM;
    }
    if(st==='nature'){
      var AN=csNames(au,{max:5,keep:1,f:'fi',sep:', ',last:' & ',two:' & ',etal:' et al.'});
      var hn=AN?csEsc(csEnd(AN))+' ':'';
      if(k==='article')
        h=hn+csEsc(csEnd(ti))+' '+csI(wh)+(vol?' '+csB(vol):'')+(pg?', '+csEsc(pg):'')
          +(y?' ('+csEsc(y)+')':'')+'.';
      else if(k==='chapter'){
        var EN=eds.length?' (eds '+csNames(eds,{max:5,keep:1,f:'fi',sep:', ',last:' & ',
          two:' & ',etal:' et al.'})+')':'';
        /* Nature names the book, not the chapter */
        h=hn+(paper?csEsc(csEnd(ti))+' In ':'in ')+csI(wh)+csEsc(EN)
          +(pg?' '+csEsc(pg):'')+' ('
          +csEsc([pub,y].filter(Boolean).join(', '))+').';
      } else
        h=hn+csI(ti)+' ('+csEsc([pub,y].filter(Boolean).join(', '))+').'
          +(k==='other'&&url?' '+csEsc(url):'');
      return h.replace(' ().','.');
    }
    if(st==='science'){
      var AS=csNames(au,{max:5,keep:1,f:'if',sep:', ',last:', ',two:', ',etal:' et al.'});
      var hs=AS?csEsc(AS)+', ':'';
      if(k==='article')
        h=hs+csEsc(csEnd(ti))+' '+csI(wh)+(vol?' '+csB(vol):'')+(pg?', '+csEsc(pg):'')
          +(y?' ('+csEsc(y)+')':'')+'.';
      else if(k==='chapter'){
        var ES=eds.length?', '+csNames(eds,{max:5,keep:1,f:'if',sep:', ',last:', ',two:', ',
          etal:' et al.'})+(eds.length>1?', Eds.':', Ed.'):'';
        h=hs+(paper?csEsc(ti)+', ':'')+'in '+csI(wh)+csEsc(ES)+' ('
          +csEsc([pub,y].filter(Boolean).join(', '))+')'+(pg?', pp. '+csEsc(pg):'')+'.';
      } else
        h=hs+csI(ti)+' ('+csEsc([pub,y].filter(Boolean).join(', '))+').'
          +(k==='other'&&url?' '+csEsc(url):'');
      return h.replace(' ().','.');
    }
    if(st==='ieee'){
      var AI=csNames(au,{max:6,keep:1,f:'if',sep:', ',last:', and ',two:' and ',etal:' et al.'});
      var hi=AI?csEsc(AI)+', ':'';
      var dI=doi?', doi: '+csEsc(doi):'';
      if(k==='article')
        h=hi+'“'+csEsc(ti)+',” '+csI(wh)+(vol?', vol. '+csEsc(vol):'')
          +(num?', no. '+csEsc(num):'')+(pg?', pp. '+csEsc(pg):'')+(y?', '+csEsc(y):'')+dI+'.';
      else if(k==='chapter')
        h=hi+'“'+csEsc(ti)+',” in '+csI(wh)+(addr?', '+csEsc(addr):'')+(y?', '+csEsc(y):'')
          +(pg?', pp. '+csEsc(pg):'')+dI+'.';
      else if(k==='other')
        h=hi+'“'+csEsc(ti)+'.” '+(pub?csEsc(csEnd(pub))+' ':'')+(y?csEsc(y)+'. ':'')
          +(url?'[Online]. Available: '+csEsc(url):'');
      else
        h=hi+csI(ti)+(ed?', '+csEsc(csOrd(ed))+' ed':'')+'. '+(addr?csEsc(addr)+': ':'')
          +csEsc(pub)+(y?', '+csEsc(y):'')+'.';
      return h.replace(/\s+$/,'');
    }
    if(st==='vancouver'){
      var AV=au.length>6?csNames(au.slice(0,6),{max:99,keep:6,f:'v',sep:', ',last:', ',two:', ',
        etal:''})+', et al.':csNames(au,{max:6,keep:6,f:'v',sep:', ',last:', ',two:', ',etal:''});
      var hv=AV?csEsc(csEnd(AV))+' ':'';
      var pgV=csPages(e).replace(/–/g,'-');
      if(k==='article')
        h=hv+csEsc(csEnd(ti))+' '+csEsc(wh)+'. '+csEsc(y)+(vol?';'+csEsc(vol):'')
          +(num?'('+csEsc(num)+')':'')+(pgV?':'+csEsc(pgV):'')+'.'+(doi?' doi:'+csEsc(doi):'');
      else if(k==='chapter'){
        var EV=eds.length?csNames(eds,{max:6,keep:6,f:'v',sep:', ',last:', ',two:', ',etal:''})
          +(eds.length>1?', editors. ':', editor. '):'';
        h=hv+csEsc(csEnd(ti))+' In: '+csEsc(EV)+csEsc(csEnd(wh))+' '+(addr?csEsc(addr)+': ':'')
          +(pub?csEsc(pub)+'; ':'')+csEsc(y)+(pgV?'. p. '+csEsc(pgV):'')+'.';
      } else if(k==='other'&&url)
        h=hv+csEsc(ti)+' [Internet]. '+(pub?csEsc(pub)+'; ':'')+csEsc(y)
          +(y?'. ':'')+'Available from: '+csEsc(url);
      else
        h=hv+csEsc(csEnd(ti))+' '+(ed?csEsc(csOrd(ed))+' ed. ':'')+(addr?csEsc(addr)+': ':'')
          +(pub?csEsc(pub)+'; ':'')+csEsc(y)+'.';
      return h.replace(/;\s*\./,'.');
    }
    return csEsc(bibFormat(e));
  }
  /* the list's entries, in the style's order: [{key, html, text}] -- the
     numbered styles in the order of `keys` (first cited first), with
     their numbers; the author-date ones by authors, year and title */
  function citeStyleList(st,keys,lib){
    var S=citeStyleOf(st);
    keys=keys.filter(function(k){return lib[k];});
    var letters=csLetters(st,keys,lib);
    if(S.kind==='ay') keys=keys.slice().sort(function(a,b){
      return csSortKey(st,lib[a]).localeCompare(csSortKey(st,lib[b]))
        ||String(letters[a]||'').localeCompare(String(letters[b]||''));});
    return keys.map(function(k,i){
      /* (a name that ends in a full stop takes the sentence's) */
      var h=citeStyleEntry(st,lib[k],letters[k]).replace(/\.(<\/[ib]>)\./g,'.$1');
      if(S.kind==='num')
        h=(st==='ieee'?'['+(i+1)+'] ':(i+1)+'. ')+h;
      return {key:k,html:h,text:csText(h)};
    });
  }
