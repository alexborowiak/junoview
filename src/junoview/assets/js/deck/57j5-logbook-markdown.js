/* 57j5-logbook-markdown.js: a logbook's words as Markdown. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- A logbook as Markdown ----
     File › Words for review (.md) writes a presentation out slide by slide. A
     logbook is its running text, so it is written as the document it is:
     its title and headings as Markdown headings, lists as lists (a ticked
     or unticked box as a task), tables as tables, a quote as a quote, code
     between fences, bold, italic, strikethrough and links as Markdown has
     them, and each footnote as a note at the foot of the file. A citation
     stays `[@key]` and maths stays between dollar signs, which is how
     Pandoc and Quarto read both, and a reference stays the `\ref` it is.
     What is left out is what is made from the document and would be made
     again from the Markdown: the contents, and the lists of figures and
     of tables. A tracked deletion is not among the words. A picture in
     line is named by its caption. */
  var LB_MD_LISTS=/^(toch|toc[123]|lofh|lof|loth|lot)$/;
  /* words as Markdown reads them: a star is a star, and what would open a
     tag is not one. Maths and code are left exactly as typed. */
  function lbMdEsc(t){
    var out='',re=/\$\$[\s\S]*?\$\$|\$[^$\n]+\$|`[^`\n]+`/g,at=0,m;
    function plain(s){
      return s.replace(/\*/g,'\\*').replace(/<(?=[A-Za-z\/!])/g,'\\<')
        /* an underscore in a word is one; round words it is emphasis */
        .replace(/(^|[\s([])(_+)(?=\S[^\n]*_)/g,function(all,a,u){
          return a+u.replace(/_/g,'\\_');});
    }
    while((m=re.exec(t))){
      out+=plain(t.slice(at,m.index))+m[0];
      at=m.index+m[0].length;
    }
    return out+plain(t.slice(at));
  }
  /* the words of an element, with their marks: `cx` collects the notes
     marked on the way ({fn: [ids]}) and says when a table's cell is being
     read (`cell`) */
  function lbMdInline(el,cx){
    function wrap(mark,s,end){
      /* the marks hug the words: a space inside them undoes them */
      var m=/^(\s*)([\s\S]*?)(\s*)$/.exec(s);
      return m[2]?m[1]+mark+m[2]+(end||mark)+m[3]:s;
    }
    function walk(n){
      var out='';
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){
          var v=valSubst(c.nodeValue.split(LB_WC_ZW).join(''));
          out+=cx.cell?lbMdEsc(v).replace(/\|/g,'\\|'):lbMdEsc(v);
          continue;
        }
        if(c.nodeType!==1) continue;
        var tg=c.tagName;
        if(tg==='DEL') continue;
        if(tg==='BR'){out+=cx.cell?'<br>':'  \n';continue;}
        if(tg==='SUP'&&c.hasAttribute('data-fn')){
          var id=c.getAttribute('data-fn');
          if(cx.fn.indexOf(id)<0) cx.fn.push(id);
          out+='[^'+(cx.fn.indexOf(id)+1)+']';
          continue;
        }
        if(tg==='SUP'&&c.hasAttribute('data-en')){
          out+='[^en-'+c.getAttribute('data-en')+']';
          continue;
        }
        var s=walk(c);
        if(tg==='B'||tg==='STRONG') out+=wrap('**',s);
        else if(tg==='I'||tg==='EM') out+=wrap('*',s);
        else if(tg==='S') out+=wrap('~~',s);
        else if(tg==='U') out+=wrap('<u>',s,'</u>');
        else if(tg==='SUP') out+=wrap('<sup>',s,'</sup>');
        else if(tg==='SUB') out+=wrap('<sub>',s,'</sub>');
        else if(tg==='A'&&/^(https?:|mailto:)/i.test(c.getAttribute('href')||''))
          out+='['+s+']('+c.getAttribute('href')+')';
        else if(c.hasAttribute('data-tp')&&out) out+='<br>'+s;
        else out+=s;
      }
      return out;
    }
    return walk(el);
  }
  /* a table's rows, as a table: its first row heads it, as Markdown wants */
  function lbMdTable(rows,cx){
    var host=document.createElement('div'),out=[],wide=0;
    var cells=rows.map(function(p){
      host.innerHTML=p.h||'';
      cx.cell=true;
      var row=[].map.call(host.querySelectorAll('span[data-td]'),function(td){
        return lbMdInline(td,cx).trim();});
      cx.cell=false;
      wide=Math.max(wide,row.length);
      return row;
    });
    cells.forEach(function(row,i){
      while(row.length<wide) row.push('');
      out.push('| '+row.join(' | ')+' |');
      if(!i) out.push('|'+row.map(function(){return ' --- ';}).join('|')+'|');
    });
    return out.join('\n');
  }
  /* a picture in line: its caption, or what it is called */
  function lbMdPicture(p,key){
    var hit=typeof lbObjFind==='function'?lbObjFind(p.obj,key):null;
    if(!hit) return '';
    var ci=capOfFig(hit.s,hit.a),cap=ci>=0?hit.s.annots[ci]:null;
    var words=cap?paraPlain(cap.html||'')||String(cap.text||''):'';
    words=String(words||hit.a.alt||hit.a.name||'Picture').replace(/\s+/g,' ')
      .trim();
    return '*['+lbMdEsc(words)+']*';
  }
  function lbMarkdown(){
    flushTextEdits();
    var dp=lbDocParas(),ps=dp.ps,marks=parasMarks(ps),blocks=[],
      cx={fn:[],cell:false},host=document.createElement('div');
    /* with a title, Heading 1 is the level under it */
    var down=ps.some(function(p){return p.st==='title';})?1:0;
    function words(p){host.innerHTML=p.h||'';return lbMdInline(host,cx).trim();}
    function hashes(n){return new Array(n+1).join('#')+' ';}
    if(!down) blocks.push('# '+lbMdEsc(pres.name||'Logbook'));
    for(var i=0;i<ps.length;i++){
      var p=ps[i],st=p.st||'';
      if(LB_MD_LISTS.test(st)) continue;
      if(p.tbl){
        var rows=[p];
        while(ps[i+1]&&ps[i+1].tbl===p.tbl) rows.push(ps[++i]);
        blocks.push(lbMdTable(rows,cx));
        continue;
      }
      if(st==='pre'){
        var code=[paraPlain(p.h)];
        while(ps[i+1]&&ps[i+1].st==='pre') code.push(paraPlain(ps[++i].h));
        blocks.push(mdFenced('',code.join('\n').split(LB_WC_ZW).join('')));
        continue;
      }
      if(p.obj){
        var pic=lbMdPicture(p,String(dp.at[i]||'').split('|')[0]);
        if(pic) blocks.push(pic);
        continue;
      }
      var t=words(p);
      if(!t) continue;
      if(st==='title') blocks.push('# '+t);
      else if(st==='subtitle') blocks.push('*'+t+'*');
      else if(/^h[123]$/.test(st)) blocks.push(hashes(+st.charAt(1)+down)+t);
      else if(st==='bibh'||st==='enh'||st==='abbh') blocks.push(hashes(1+down)+t);
      /* a table's caption, as Pandoc reads one */
      else if(st==='tcap') blocks.push('Table: '+t);
      else if(st==='quote') blocks.push({quote:'> '+t.replace(/\n/g,'\n> ')});
      else if(st==='en'){
        /* an endnote: the note its mark names */
        var en=/^\[\^(en-[^\]]+)\]\s*/.exec(t);
        blocks.push({note:en?'[^'+en[1]+']: '+t.slice(en[0].length):t});
      } else if(st==='abb'){
        blocks.push({item:'- '+t.replace(/^(\*\*[^*]+\*\*)\s*/,'$1: ')});
      } else if(p.list||(!st&&/^[☐☑]/.test(t))){
        /* (a checklist's line is a task, in a list or not) */
        var pad=new Array((p.lvl||0)+1).join('    '),mk=marks[i]||{};
        var box=/^[☐☑]\s*/.exec(t),ord=!box&&listIsOrdered(p.list);
        blocks.push({item:pad+(box?'- ['+(box[0].charAt(0)==='☑'?'x':' ')+'] '
          +t.slice(box[0].length):(ord?(mk.n||1)+'. ':'- ')+t),
          list:(p.lvl||0)+(ord?'n':'b')});
      } else{
        /* a line that would read as a heading, a quote or a list is a line */
        blocks.push(t.replace(/^(#{1,6} |> |[-+] )/,'\\$1')
          .replace(/^(\d+)([.)] )/,'$1\\$2'));
      }
    }
    cx.fn.forEach(function(id,k){
      blocks.push({note:'[^'+(k+1)+']: '+lbMdEsc(String(lbFnText(id))
        .replace(/<[^>]*>/g,' ').split(LB_WC_ZW).join('').replace(/\s+/g,' ')
        .trim())});
    });
    /* A blank line between blocks; none between the items of one list or
       between notes. A list of numbers after one of bullets is a new list,
       and the paragraphs of one quotation stay one quotation. */
    var out='';
    blocks.forEach(function(b,k){
      var was=blocks[k-1]||'',text=typeof b==='string'?b
        :(b.item||b.note||b.quote),gap='\n\n';
      if(!k) gap='';
      else if(b.quote&&was.quote) gap='\n>\n';
      else if(b.note&&was.note) gap='\n';
      else if(b.item&&was.item&&(b.list===was.list||!b.list||!was.list
        ||b.list.charAt(0)!=='0'||was.list.charAt(0)!=='0')) gap='\n';
      out+=gap+text;
    });
    return out+'\n';
  }
  /* What Export for review lists for a logbook: what Proofread finds, each
     going to its words. */
  var LB_REVIEW_WHY='The logbook as Markdown, with headings, lists, tables, '
    +'footnotes and '
    +'citations.\nThe list is what Proofread finds: press a line to go '
    +'to its words.\n'
    +'Review › Proofread can make each change.';
  function lbReviewLints(){
    flushTextEdits();
    var paras=lbProofRead(),names={},things=lbProofThings(paras);
    LB_PROOF_KINDS.forEach(function(k){names[k[0]]=k[1];});
    return lbProofRun(paras,{lang:lbLang(),off:lbProofOff(),ok:lbProofOk(),
      things:things})
      .map(function(f){
        return {sev:f.k==='todo'?'err':'warn',si:null,i:null,
          head:names[f.k]+': '+lbProofClip(f.w,70),why:f.say,
          go:function(){
            lbProofShow(true);
            /* a figure the words never mention is gone to as it is */
            var now=f.go?f:(lbProofAgain(f,paras[f.i])||f);
            if(!lbProofGo(now)) lbProofSoon(0);
          }};
      });
  }
