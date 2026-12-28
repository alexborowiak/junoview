/* 57j6-logbook-latex.js: a logbook's words as LaTeX. Part of the deck
   editor's single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- A logbook as LaTeX ----
     File > LaTeX (.tex) writes a logbook as an article that compiles as it
     is and that a journal's template can take: its title, its headings as
     sections, lists, quotations, code, tables and footnotes; a citation as
     \cite, a cross-reference as the \ref it already is, with the \label on
     what it names; maths as it was typed, a numbered equation in an
     equation environment. A picture in line is a figure with its caption,
     naming a file to save beside the .tex, and the sources are a .bib file
     beside it (References > Export .bib). What LaTeX makes from the
     document it is asked to make again: the contents, the lists of figures
     and of tables, and the reference list. A tracked deletion is not among
     the words, and a named value says what it says. */
  var LB_TEX_CH={'\\':'\\textbackslash{}','{':'\\{','}':'\\}','#':'\\#',
    '$':'\\$','%':'\\%','&':'\\&','_':'\\_','^':'\\textasciicircum{}',
    '~':'\\textasciitilde{}'};
  /* what is LaTeX already among the words, and stays as typed: the
     commands a reference and a citation are, and a dollar written \$ */
  var LB_TEX_KEEP=new RegExp('~?\\\\(?:ref|eqref|autoref|cref|Cref|nameref'
    +'|pageref|cpageref|Cpageref|cite[a-z]*)\\*?[{][^}]*[}]'
    +'|\\\\[$]|\\[@[^\\]\\s][^\\]]*\\]','g');
  /* [@key], [@a; @b] and [@key, p. 3] as \cite */
  function lbTexCite(tok){
    var parts=tok.slice(1,-1).split(';').map(function(x){
      var m=/^\s*@?\s*([^\s,]+)\s*(?:,\s*([\s\S]*))?$/.exec(x);
      return m?{k:m[1],loc:(m[2]||'').trim()}:null;
    }).filter(function(x){return x;});
    if(!parts.length) return '';
    if(!parts.some(function(x){return x.loc;}))
      return '\\cite{'+parts.map(function(x){return x.k;}).join(',')+'}';
    return parts.map(function(x){
      return '\\cite'+(x.loc?'['+lbTexPlain(x.loc)+']':'')+'{'+x.k+'}';
    }).join(', ');
  }
  /* Letters and signs typed as themselves that pdfLaTeX has no glyph for
     among words: a Greek letter and the signs of sums are maths there.
     [code point, what LaTeX is given]; the Greek small letters run from
     alpha (945) in the order of LB_TEX_GREEK. */
  var LB_TEX_GREEK=['alpha','beta','gamma','delta','epsilon','zeta','eta',
    'theta','iota','kappa','lambda','mu','nu','xi','o','pi','rho','varsigma',
    'sigma','tau','upsilon','phi','chi','psi','omega'];
  var LB_TEX_SIGNS=[[915,'$\\Gamma$'],[916,'$\\Delta$'],[920,'$\\Theta$'],
    [923,'$\\Lambda$'],[926,'$\\Xi$'],[928,'$\\Pi$'],[931,'$\\Sigma$'],
    [934,'$\\Phi$'],[936,'$\\Psi$'],[937,'$\\Omega$'],
    [177,'$\\pm$'],[215,'$\\times$'],[247,'$\\div$'],[176,'\\textdegree{}'],
    [181,'\\textmu{}'],[8722,'$-$'],[8804,'$\\leq$'],[8805,'$\\geq$'],
    [8800,'$\\neq$'],[8776,'$\\approx$'],[8734,'$\\infty$'],
    [8594,'$\\rightarrow$'],[8592,'$\\leftarrow$'],[8596,'$\\leftrightarrow$'],
    [8658,'$\\Rightarrow$'],[8730,'$\\surd$'],[8721,'$\\sum$'],
    [8706,'$\\partial$'],[8733,'$\\propto$'],[8764,'$\\sim$'],
    [8226,'\\textbullet{}'],[10003,'$\\checkmark$'],[10007,'$\\times$'],
    [8747,'$\\int$'],[8711,'$\\nabla$'],[8593,'$\\uparrow$'],
    [8595,'$\\downarrow$'],[8660,'$\\Leftrightarrow$'],[8712,'$\\in$'],
    [8242,"$'$"],[8243,"$''$"],[8315,'$^-$'],[8314,'$^+$'],
    [9744,'$\\square$'],[9745,'$\\boxtimes$'],
    [8201,'\\,'],[8239,'\\,'],[8209,'-']];
  var LB_TEX_UNI=null;
  function lbTexUni(){
    if(LB_TEX_UNI) return LB_TEX_UNI;
    var m={};
    LB_TEX_GREEK.forEach(function(n,i){
      m[String.fromCharCode(945+i)]=n==='o'?'o':'$\\'+n+'$';});
    LB_TEX_SIGNS.forEach(function(p){m[String.fromCharCode(p[0])]=p[1];});
    for(var d=0;d<10;d++){
      if(!d||d>3) m[String.fromCharCode(8304+d)]='$^'+d+'$';
      m[String.fromCharCode(8320+d)]='$_'+d+'$';
    }
    return (LB_TEX_UNI=m);
  }
  /* words with nothing of LaTeX's in them */
  function lbTexPlain(s){
    var uni=lbTexUni();
    return String(s).replace(/[\\{}#$%&_^~]/g,function(c){return LB_TEX_CH[c];})
      .split(String.fromCharCode(160)).join('~')
      .replace(/[^\x00-\xff]|[\xb0\xb1\xb5\xd7\xf7]/g,function(c){
        return uni[c]||c;});
  }
  /* the words between two formulas: LaTeX's own characters escaped, a
     reference left as typed, a citation made a \cite */
  function lbTexWords(t){
    var out='',re=new RegExp(LB_TEX_KEEP.source,'g'),at=0,m;
    while((m=re.exec(t))){
      out+=lbTexPlain(t.slice(at,m.index));
      out+=m[0].charAt(0)==='['?lbTexCite(m[0]):m[0];
      at=m.index+m[0].length;
    }
    return out+lbTexPlain(t.slice(at));
  }
  /* words as LaTeX reads them. What is maths is what the page typesets
     as maths (texFind), left exactly as typed. */
  function lbTexEsc(t){
    t=String(t==null?'':t);
    var out='',at=0;
    texFind(t).forEach(function(f){
      out+=lbTexWords(t.slice(at,f.at))+t.slice(f.at,f.end);
      at=f.end;
    });
    return out+lbTexWords(t.slice(at));
  }
  /* a web address inside \href's first braces */
  function lbTexUrl(u){
    return String(u).replace(/[{}\\]/g,'')
      .replace(/[%#&]/g,function(c){return '\\'+c;});
  }
  /* the words of an element, with their marks. `cx` is the document being
     written: the packages it needs (`pk`), its endnotes by id (`en`) */
  function lbTexInline(el,cx){
    function wrap(open,s){
      /* the command hugs the words: the space round them stays outside */
      var m=/^(\s*)([\s\S]*?)(\s*)$/.exec(s);
      return m[2]?m[1]+open+m[2]+'}'+m[3]:s;
    }
    function walk(n){
      var out='';
      for(var c=n.firstChild;c;c=c.nextSibling){
        if(c.nodeType===3){
          out+=lbTexEsc(valSubst(c.nodeValue.split(LB_WC_ZW).join('')));
          continue;
        }
        if(c.nodeType!==1) continue;
        var tg=c.tagName;
        if(tg==='DEL') continue;
        if(tg==='BR'){out+=cx.cell?' ':'\\\\\n';continue;}
        if(tg==='SUP'&&c.hasAttribute('data-fn')){
          out+='\\footnote{'+lbTexEsc(String(lbFnText(c.getAttribute('data-fn')))
            .replace(/<[^>]*>/g,' ').split(LB_WC_ZW).join('')
            .replace(/\s+/g,' ').trim())+'}';
          continue;
        }
        if(tg==='SUP'&&c.hasAttribute('data-en')){
          var en=cx.en[c.getAttribute('data-en')];
          if(en!=null){cx.pk.enotez=1;out+='\\endnote{'+en+'}';}
          continue;
        }
        var s=walk(c);
        if(tg==='B'||tg==='STRONG') out+=wrap('\\textbf{',s);
        else if(tg==='I'||tg==='EM') out+=wrap('\\emph{',s);
        else if(tg==='U') out+=wrap('\\underline{',s);
        else if(tg==='S'){cx.pk.ulem=1;out+=wrap('\\sout{',s);}
        else if(tg==='SUP') out+=wrap('\\textsuperscript{',s);
        else if(tg==='SUB') out+=wrap('\\textsubscript{',s);
        else if(tg==='A'&&/^(https?:|mailto:)/i.test(c.getAttribute('href')||''))
          out+=wrap('\\href{'+lbTexUrl(c.getAttribute('href'))+'}{',s);
        else if(c.hasAttribute('data-tp')&&out) out+=' '+s;
        else out+=s;
      }
      return out;
    }
    return walk(el);
  }
  /* a table's rows as a tabular: a header row over a rule */
  function lbTexTable(rows,cx){
    var host=document.createElement('div'),wide=0,out=[];
    cx.pk.booktabs=1;
    var cells=rows.map(function(p){
      host.innerHTML=p.h||'';
      cx.cell=true;
      var row=[].map.call(host.querySelectorAll('span[data-td]'),function(td){
        return lbTexInline(td,cx).replace(/\s+/g,' ').trim();});
      cx.cell=false;
      wide=Math.max(wide,row.length);
      return row;
    });
    if(!wide) return '';
    out.push('\\begin{center}','\\begin{tabular}{'
      +new Array(wide+1).join('l')+'}','\\toprule');
    cells.forEach(function(row,i){
      while(row.length<wide) row.push('');
      out.push(row.join(' & ')+' \\\\');
      if(rows[i].th&&rows[i+1]&&!rows[i+1].th) out.push('\\midrule');
    });
    out.push('\\bottomrule','\\end{tabular}','\\end{center}');
    return out.join('\n');
  }
  /* a paragraph that is one display formula and nothing else: [its TeX,
     the environment it is already in or ''] */
  function lbTexDisplay(t){
    var fs=texFind(t),f=fs[0];
    if(fs.length!==1||!f.d||t.slice(0,f.at).trim()||t.slice(f.end).trim())
      return null;
    var tex=f.tex.trim();
    var env=/^\\begin[{](align|gather|multline|eqnarray|flalign|alignat)(\*?)[}]/
      .exec(tex);
    return [tex,env?env[1]+env[2]:''];
  }
  /* a picture in line: a figure naming the file to save beside the .tex */
  function lbTexFigure(p,key,cx){
    var hit=typeof lbObjFind==='function'?lbObjFind(p.obj,key):null;
    if(!hit) return '';
    var ci=capOfFig(hit.s,hit.a),cap=ci>=0?hit.s.annots[ci]:null;
    var words=cap?(paraPlain(cap.html||'')||String(cap.text||'')):'';
    /* LaTeX writes "Figure 1." itself */
    words=String(words).replace(/^\s*(Figure|Fig\.?|Table)\s*[{]fig[}][.:]?\s*/i,'')
      .replace(/\s+/g,' ').trim();
    var name='figure-'+(++cx.figs),lbl=refNames(hit.a.lbl)[0]
      ||(cap?refNames(cap.lbl)[0]:'');
    cx.pk.graphicx=1;
    return ['% Save this picture as '+name+' (.png, .jpg or .pdf) beside '
        +'this file.',
      '\\begin{figure}[htbp]','\\centering',
      '\\includegraphics[width=0.8\\linewidth]{'+name+'}']
      .concat(words?['\\caption{'+lbTexEsc(valSubst(words))+'}']:[])
      .concat(lbl?['\\label{'+lbl+'}']:[])
      .concat(['\\end{figure}']).join('\n');
  }
  var LB_TEX_SEC={h1:'section',h2:'subsection',h3:'subsubsection'};
  function lbLatex(){
    flushTextEdits();
    var dp=lbDocParas(),ps=dp.ps,marks=parasMarks(ps),
      host=document.createElement('div'),
      cx={pk:{},en:{},cell:false,figs:0},body=[],open=[],lst=[],
      title='',sub='',once={},tcap='';
    function words(p){host.innerHTML=p.h||'';return lbTexInline(host,cx).trim();}
    /* a list is one block: its lines are kept until its last one closes */
    function shut(to){
      while(open.length>to){
        var env=open.pop();
        lst.push(new Array(open.length+1).join('  ')+'\\end{'+env+'}');
      }
      if(!open.length&&lst.length){body.push(lst.join('\n'));lst=[];}
    }
    function label(p){
      var n=refNames(p.lbl)[0];
      return n?'\\label{'+n+'}':'';
    }
    /* an endnote's words, by the mark that names it */
    ps.forEach(function(p){
      if(p.st!=='en') return;
      host.innerHTML=p.h||'';
      var mk=host.querySelector('sup[data-en]');
      if(!mk) return;
      var id=mk.getAttribute('data-en');
      mk.parentNode.removeChild(mk);
      cx.en[id]=lbTexInline(host,cx).replace(/^[\s~]+/,'').trim();
    });
    for(var i=0;i<ps.length;i++){
      var p=ps[i],st=p.st||'';
      /* what LaTeX makes again from the document */
      if(/^toc/.test(st)||/^lof/.test(st)||/^lot/.test(st)||/^bib/.test(st)
         ||st==='enh'||st==='en'){
        var made=/^toc/.test(st)?'\\tableofcontents'
          :/^lof/.test(st)?'\\listoffigures':/^lot/.test(st)?'\\listoftables'
          :/^bib/.test(st)?'\\bibliographystyle{plain}\n\\bibliography{references}'
          :'\\printendnotes';
        if(!once[made]){once[made]=1;shut(0);body.push(made);}
        continue;
      }
      if(p.tbl){
        var rows=[p];
        while(ps[i+1]&&ps[i+1].tbl===p.tbl) rows.push(ps[++i]);
        shut(0);
        var tb=lbTexTable(rows,cx);
        if(tb) body.push(tcap?tb.replace('\\begin{center}',function(){return tcap;})
          .replace(/\\end[{]center[}]$/,'\\end{table}'):tb);
        tcap='';
        continue;
      }
      if(st==='pre'){
        var code=[paraPlain(p.h)];
        while(ps[i+1]&&ps[i+1].st==='pre') code.push(paraPlain(ps[++i].h));
        shut(0);
        body.push('\\begin{verbatim}\n'+code.join('\n').split(LB_WC_ZW).join('')
          .replace(/\\end[{]verbatim[}]/g,'\\end {verbatim}')
          +'\n\\end{verbatim}');
        continue;
      }
      if(p.obj){
        shut(0);
        var fig=lbTexFigure(p,String(dp.at[i]||'').split('|')[0],cx);
        if(fig) body.push(fig);
        continue;
      }
      /* a formula on a line of its own */
      var raw=valSubst(paraPlain(p.h)).split(LB_WC_ZW).join('');
      var dm=(!p.list&&!st)?lbTexDisplay(raw):null;
      if(dm){
        shut(0);
        var lb=label(p);
        if(dm[1]) body.push(lb?dm[0].replace(/^(\\begin[{][^}]+[}])/,'$1'+lb):dm[0]);
        else if(p.eqn||lb)
          body.push('\\begin{equation}'+lb+'\n'+dm[0]+'\n\\end{equation}');
        else body.push('\\[\n'+dm[0]+'\n\\]');
        continue;
      }
      var t=words(p);
      if(!t){continue;}
      if(p.pb){shut(0);body.push('\\newpage');}
      if(st==='abb'){
        if(open[open.length-1]!=='description'){
          shut(0);lst.push('\\begin{description}');open.push('description');}
        lst.push('  '+t.replace(/^\\textbf[{]([^}]*)[}]\s*/,'\\item[$1] ')
          .replace(/^(?!\\item)/,'\\item '));
        continue;
      }
      /* a checklist's line is a box and its words, in a list or not */
      var box=st?null:/^\$\\(square|boxtimes)\$\s*/.exec(t);
      if((p.list||box)&&!st){
        var lv=p.lvl||0,
          env=(!box&&listIsOrdered(p.list))?'enumerate':'itemize';
        while(open.length>lv+1) shut(open.length-1);
        if(open.length===lv+1&&open[lv]!==env) shut(lv);
        while(open.length<lv+1){
          lst.push(new Array(open.length+1).join('  ')+'\\begin{'+env+'}');
          open.push(env);
          /* one that starts at a number, or goes on from the list above */
          var n0=env==='enumerate'&&open.length===lv+1&&marks[i]?marks[i].n:1;
          if(n0>1) lst.push(new Array(open.length+1).join('  ')
            +'\\setcounter{enum'+(['i','ii','iii','iv'][lv]||'iv')+'}{'+(n0-1)+'}');
        }
        if(box){
          t='[$\\'+box[1]+'$] '+t.slice(box[0].length);
        } else t=' '+t;
        lst.push(new Array(open.length+1).join('  ')+'\\item'+t);
        continue;
      }
      shut(0);
      if(st==='tcap'&&ps[i+1]&&ps[i+1].tbl)
        tcap='\\begin{table}[htbp]\n\\centering\n\\caption{'+t+'}'+label(p);
      else if(st==='title'){if(!title) title=t; else body.push(t);}
      else if(st==='subtitle'){if(!sub&&title) sub=t; else body.push('\\emph{'+t+'}');}
      else if(LB_TEX_SEC[st])
        body.push('\\'+LB_TEX_SEC[st]+'{'+t+'}'+label(p));
      else if(st==='abbh') body.push('\\section*{'+t+'}');
      else if(st==='quote'){
        var q=[t];
        while(ps[i+1]&&ps[i+1].st==='quote'){var t2=words(ps[++i]);if(t2) q.push(t2);}
        body.push('\\begin{quote}\n'+q.join('\n\n')+'\n\\end{quote}');
      }
      else if(p.al==='c') body.push('\\begin{center}\n'+t+'\n\\end{center}');
      else body.push(t);
    }
    shut(0);
    /* endnotes marked in the words, with no list of them in the logbook */
    if(cx.pk.enotez&&!once['\\printendnotes']) body.push('\\printendnotes');
    var all=body.join('\n\n');
    /* citations with no reference list in the logbook still need one */
    if(/\\cite[a-z]*\*?(\[[^\]]*\])?[{]/.test(all)&&!once['\\bibliographystyle{plain}\n\\bibliography{references}'])
      all+='\n\n\\bibliographystyle{plain}\n\\bibliography{references}';
    if(/\\[cC]ref[{]/.test(all)) cx.pk.cleveref=1;
    if(/\\(?:square|boxtimes|checkmark)\b/.test(all)) cx.pk.amssymb=1;
    /* \citet, \citep and their kin are natbib's, and want its style */
    if(/\\cite(?:t|p|author|year|alt|alp|num)\*?(?:\[[^\]]*\])*[{]/.test(all)){
      cx.pk.natbib=1;
      all=all.replace('\\bibliographystyle{plain}','\\bibliographystyle{plainnat}');
    }
    var head=['\\documentclass{article}','\\usepackage[T1]{fontenc}',
      '\\usepackage{amsmath}'];
    /* Chinese, Japanese and Korean words need fonts of their own: ctex
       finds the computer's, and leaves the English headings as they are */
    if(lbTexCjk(all+sub+(title||pres.name||''))){
      head.unshift('% Compile this file with XeLaTeX, for the Chinese, '
        +'Japanese or Korean in it.');
      head.push('\\usepackage[scheme=plain]{ctex}');
    }
    if(cx.pk.amssymb) head.push('\\usepackage{amssymb}');
    if(cx.pk.graphicx) head.push('\\usepackage{graphicx}');
    if(cx.pk.booktabs) head.push('\\usepackage{booktabs}');
    if(cx.pk.ulem) head.push('\\usepackage[normalem]{ulem}');
    if(cx.pk.enotez) head.push('\\usepackage{enotez}');
    if(cx.pk.natbib) head.push('\\usepackage{natbib}');
    head.push('\\usepackage{hyperref}');
    if(cx.pk.cleveref) head.push('\\usepackage{cleveref}');
    /* headings that wear no number here wear none there, and are still
       in the contents */
    if(!pres.lbhn) head.push('\\setcounter{secnumdepth}{0}');
    if(!title) title=lbTexPlain(pres.name||'Logbook');
    head.push('','\\title{'+title+(sub?'\\\\[0.4em]\\large '+sub:'')+'}',
      '\\author{}','\\date{}','','\\begin{document}','\\maketitle','','');
    if(/\\bibliography[{]references[}]/.test(all))
      head.unshift('% The sources: References > Export .bib in Junoview, '
        +'saved beside this file as references.bib.');
    return head.join('\n')+all+'\n\n\\end{document}\n';
  }
  function lbTexCjk(t){
    return /[\u1100-\u11ff\u3040-\u30ff\u3130-\u318f\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff]/
      .test(t);
  }
  /* FILE > LaTeX (.tex): the file, saved */
  function lbTexExport(){
    if(!isLogbook()){toast('LaTeX files are for logbooks');return;}
    var tex;
    try{tex=lbLatex();}
    catch(e){
      toast('The LaTeX file could not be made: '+((e&&e.message)||e),9000);
      return;
    }
    var blob=new Blob([tex],{type:'application/x-tex'});
    var a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download=String(pres.name||'logbook').replace(/[\\/:*?"<>|]+/g,' ')
      .trim()+'.tex';
    a.click();
    setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
    var figs=(tex.match(/\\includegraphics/g)||[]).length,
      bib=/\\bibliography[{]/.test(tex);
    /* the sources it cites go with it, under the name the file looks for */
    var bibOut=false;
    if(bib&&typeof citeBibText==='function'&&typeof citeUsed==='function'){
      var lib=bibLib(),keys=citeUsed().filter(function(k){return !!lib[k];});
      if(keys.length){
        bibOut=true;
        var bb=document.createElement('a');
        bb.href=URL.createObjectURL(new Blob([citeBibText(keys,lib)],
          {type:'application/x-bibtex'}));
        bb.download='references.bib';
        setTimeout(function(){bb.click();
          setTimeout(function(){URL.revokeObjectURL(bb.href);},2000);},400);
      }
    }
    toast('Saved the .tex file'+(bibOut?' and references.bib':'')
      +(figs?'. Save the '+(figs===1?'picture':figs+' pictures')
        +' beside the file':'')
      +(bib&&!bibOut?'. For the sources, use References › Export .bib and '
        +'call the file references.bib':''),
      (figs||bib)?9000:undefined);
  }
