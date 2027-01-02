  /* ================================================================
     21-table-columns.js: structured tables

     Part of the deck editor's single IIFE (see 00-page.js); it does not
     parse on its own.

     One idea: a column knows what it holds. Everything else follows from
     the type: a numeric column right-aligns, pads to a common number of
     decimals (which is decimal alignment), takes a thousands separator and
     a unit, can be coloured by its own values and can be totalled. A text
     column does none of that. So the model is one array beside `cols`, not
     six new keys.

     `a.ctype[i]` = {t, dp, thou, pre, suf, align}, and every field is
     optional: an absent type is inferred from the cells, so a table
     scraped out of a notebook arrives already aligned and totalable with
     nothing configured. Typing over a number does not silently change its
     column's mind, because inference reads the whole column.

     `a.calc[i]` names a footer function for column i; `a.rules[i]` is its
     conditional format; `a.groups` is the spanning row above the header.
     All three are plain data, so they survive the deck file, the undo
     stack and the .pptx the same way the rows do.

     Nothing here runs at load time: tablePaneBoot() is called from the
     boot sequence. */

  /* ---- What is a number ---------------------------------------------
     Deliberately generous, because these cells come from a rendered
     notebook: a thousands separator, a leading currency mark, a
     trailing unit or per-cent, a minus sign that might be a hyphen or a
     real U+2212, and parentheses for negatives (which is how a lot of
     tabular output writes them). Anything else is text. */
  var TBL_NUM_RE=/^[\s ]*\(?\s*([-−+]?)\s*[$£€]?\s*([0-9][0-9, \u2009\u202f ]*(?:\.[0-9]+)?(?:[eE][-−+]?[0-9]{1,3})?|\.[0-9]+|[0-9]{1,3}(?:\.[0-9]{3})+,[0-9]+)\s*(%|[a-zA-Z°µ/²³]{0,6})\s*\)?[\s ]*$/;
  /* The digits of a number with a point for its decimals. A lone comma is
     the decimal mark ("1,5", "0,250"), unless it groups a thousand
     ("1,234"); so is the one after points that group ("1.234,5"). */
  function tblDigits(s){
    s=s.replace(/\s/g,'');
    /* 1.2e-03: its power goes on as it is */
    var x=s.search(/[eE]/);
    if(x>0) return tblDigits(s.slice(0,x))+s.slice(x).replace('−','-');
    if(/^[0-9]{1,3}(?:\.[0-9]{3})+,[0-9]+$/.test(s))
      return s.replace(/\./g,'').replace(',','.');
    if(/^[0-9]+,[0-9]+$/.test(s)&&!/^[1-9][0-9]{0,2},[0-9]{3}$/.test(s))
      return s.replace(',','.');
    return s.replace(/,/g,'');
  }
  function tableNum(v){
    if(v==null) return null;
    if(typeof v==='number') return isFinite(v)?v:null;
    var s=String(v);
    if(!s.trim()) return null;
    var m=TBL_NUM_RE.exec(s);
    if(!m) return null;
    var n=Number(tblDigits(m[2]));
    if(!isFinite(n)) return null;
    if(m[1]==='-'||m[1]==='−') n=-n;
    else if(/^\s*\(/.test(s)&&/\)\s*$/.test(s)) n=-n;
    return n;
  }
  /* typed with a power of ten, as a notebook prints a small number */
  function tblPow(v){
    return /[0-9][eE][-−+]?[0-9]/.test(String(v))&&tableNum(v)!=null;
  }
  /* how many decimals a cell shows, for the "pad them all the same"
     rule that makes a column line up on its point */
  function tableDp(v){
    var q=TBL_NUM_RE.exec(String(v==null?'':v));
    var m=q&&/\.([0-9]+)/.exec(tblDigits(q[2]));   /* (1.2e-03: one) */
    return m?m[1].length:0;
  }
  /* the rows a column's VALUES live in: every row but the header */
  function tableBodyFrom(a){return (a&&a.thead)?1:0;}
  /* What each column holds. An explicit a.ctype[i] wins; otherwise the
     column is numeric when it has at least one number in it and nothing
     that is neither a number nor blank. One empty cell does not make a
     numeric column text. */
  function tableColMeta(a){
    var rows=tableRows(a),n=(rows[0]||[]).length;
    var from=tableBodyFrom(a),out=[],ci;
    for(ci=0;ci<n;ci++){
      var set=(a&&a.ctype&&a.ctype[ci])||{};
      var nums=0,words=0,dp=0,ri;
      for(ri=from;ri<rows.length;ri++){
        var raw=(rows[ri]||[])[ci];
        if(raw==null||!String(raw).trim()) continue;
        var num=tableNum(raw);
        if(num==null){words++;continue;}
        nums++;
        dp=Math.max(dp,tableDp(raw));
      }
      var t=set.t||((nums&&!words)?'num':'text');
      var dpSet=set.dp!=null&&set.dp!=='';
      var m={t:t,dpSet:dpSet,
        dp:dpSet?Math.max(0,Math.min(9,set.dp|0)):dp,
        thou:set.thou?1:0,
        /* how a number reads (as it is, a percentage where 0.25 is 25%, or
           scientific, 1.2 × 10⁴) and which mark groups the thousands (a thin
           space, or , . ') */
        fmt:(set.fmt==='pct'||set.fmt==='sci')?set.fmt:'',
        sep:TBL_SEPS.indexOf(set.sep)>=0?set.sep:'',
        pre:String(set.pre||''),suf:String(set.suf||''),
        align:set.align||(t==='num'?'right':'')};
      /* a share's decimals are two more than its percentage's: 0.25
         reads 25%, not 25.00% (unless you set the decimals) */
      if(m.fmt==='pct'&&(set.dp==null||set.dp===''))
        m.dp=Math.max(0,m.dp-2);
      out.push(m);
    }
    return out;
  }
  /* the marks a thousands group can wear; '' is the thin space. With a
     point between the thousands, the decimals take a comma, as in most of
     Europe. */
  var TBL_SEPS=['',',','.',"'"];
  function tableThou(s,sep){
    var p=String(s).split('.');
    p[0]=p[0].replace(/\B(?=(\d{3})+(?!\d))/g,sep||' ');
    return p.join(sep==='.'?',':'.');
  }
  var TBL_SUP={'0':'\u2070','1':'\u00b9','2':'\u00b2','3':'\u00b3',
    '4':'\u2074','5':'\u2075','6':'\u2076','7':'\u2077','8':'\u2078',
    '9':'\u2079','-':'\u207b'};
  /* 12345 at two decimals: "1.23 × 10⁴" */
  function tableSci(n,dp){
    if(!n) return (0).toFixed(dp);
    var e=Math.floor(Math.log10(Math.abs(n)));
    var c=n/Math.pow(10,e);
    var cs=Math.abs(c).toFixed(dp);
    if(+cs>=10){e++;cs=(Math.abs(c)/10).toFixed(dp);}
    return cs+(e?' \u00d7 10'+String(e).split('').map(function(d){
      return TBL_SUP[d]||d;}).join(''):'');
  }
  /* the mark before a cell's number and the unit after it, as typed */
  function tableMarks(v){
    var m=/^[\s\u00a0]*\(?\s*[-\u2212+]?\s*([$\u00a3\u20ac]?)\s*(?:[0-9,.\s\u00a0]*[0-9])(\s*(?:%|[a-zA-Z\u00b0\u00b5\/\u00b2\u00b3]{0,6}))\s*\)?[\s\u00a0]*$/
      .exec(String(v==null?'':v));
    return {pre:m?m[1]:'',suf:m&&m[2].trim()?m[2]:''};
  }
  /* one cell, as it is READ. A number becomes its own column's number
     once the column says how numbers read (its decimals, a percentage,
     a separator, a unit): the same decimals, so the points line up under
     one another. Until then (dpSet false) a number is shown as it was
     typed. Anything the column cannot read as a number is left exactly
     as it was typed -- a footnote marker in a numeric column is still a
     footnote marker. A cell's own unit stays, unless the column names
     one: 5 kg at one decimal is 5.0 kg. */
  function tableFmtCell(v,m){
    if(!m||m.t!=='num') return v==null?'':String(v);
    var n=tableNum(v);
    if(n==null) return v==null?'':String(v);
    if(m.dpSet===false&&!m.fmt&&!m.thou&&!m.sep&&!m.pre&&!m.suf)
      return String(v);
    /* a percentage reads the cell as a share: a cell typed "12%" is
       already one, and stays 12% */
    var pct=m.fmt==='pct'&&!/%\s*\)?\s*$/.test(String(v));
    /* a cell typed 1.2e-03 stays scientific: at two decimals it is
       1.20 × 10⁻³, not 0.00 */
    var sci=m.fmt==='sci'||(!m.fmt&&tblPow(v));
    var s=sci?tableSci(Math.abs(n),m.dp)
      :Math.abs(pct?n*100:n).toFixed(m.dp);
    if(!sci){
      if(m.thou) s=tableThou(s,m.sep);
      else if(m.sep==='.') s=s.replace('.',',');
    }
    var own=tableMarks(v);
    return (n<0?'−':'')+(m.pre||own.pre)+s+((m.fmt==='pct')?'%':'')
      +(m.suf||(m.fmt==='pct'&&/%/.test(own.suf)?'':own.suf));
  }
  /* ---- The footer (the "formulas" half) ------------------------------
     Five functions, over the column's own numbers, and no expression
     language: a slide table wants a total or a mean under a column, and
     a spreadsheet grammar in a presentation is a second product. The
     row is computed at draw time, never stored, so editing a cell moves
     it and nothing can go stale. */
  var TBL_CALCS=[['','None'],['sum','Sum'],['mean','Mean'],
    ['min','Minimum'],['max','Maximum'],['count','Count']];
  function tableCalcOne(vals,fn){
    if(!fn||!vals.length) return null;
    if(fn==='count') return vals.length;
    if(fn==='min') return Math.min.apply(null,vals);
    if(fn==='max') return Math.max.apply(null,vals);
    var t=0;vals.forEach(function(v){t+=v;});
    return fn==='mean'?t/vals.length:t;
  }
  function tableHasCalc(a){
    return !!(a&&Array.isArray(a.calc)&&a.calc.some(function(c){return c;}));
  }
  /* the footer row as display strings, or null when no column asks for
     one. `count` is a count and never wears the column's unit; the rest
     wear the unit every cell shares. */
  function tableCalcRow(a,metas){
    if(!tableHasCalc(a)) return null;
    var rows=tableRows(a),from=tableBodyFrom(a);
    return (metas||tableColMeta(a)).map(function(m,ci){
      var fn=(a.calc||[])[ci];
      if(!fn) return '';
      var vals=[],mk=null,pow=false;
      for(var ri=from;ri<rows.length;ri++){
        var raw=(rows[ri]||[])[ci],num=tableNum(raw);
        if(num==null) continue;
        vals.push(num);
        pow=pow||tblPow(raw);
        var own=tableMarks(raw);
        mk=!mk?own:{pre:mk.pre===own.pre?mk.pre:'',
          suf:mk.suf===own.suf?mk.suf:''};
      }
      var got=tableCalcOne(vals,fn);
      if(got==null) return '';
      if(fn==='count') return String(got);
      /* a computed number always reads at the column's decimals */
      var mm={};for(var k in m) mm[k]=m[k];
      mm.dpSet=true;
      if(pow&&!mm.fmt) mm.fmt='sci';   /* as its cells are typed */
      if(!mm.pre) mm.pre=mk.pre;
      /* of cells typed 12% the result is a percentage already, not a
         share */
      var share=m.fmt==='pct'&&/%/.test(mk.suf);
      if(!mm.suf&&!share) mm.suf=mk.suf;
      if(fn==='mean'&&Math.abs(got-Math.round(got))>1e-9&&m.dp<2) mm.dp=2;
      return tableFmtCell(got+(share?'%':''),mm);
    });
  }
  /* ---- Conditional format --------------------------------------------
     Two rules, because they are the two a table on a slide is for:
     "colour this column by its own values" and "mark the ones over (or
     under) a threshold". A rule paints the cell's background and leaves
     the words alone, so it never fights the deck's ink. */
  /* A rule's effect is `fx`: fill (the cell), ink (the words) or bold. A
     column of words has rules of its own: Equals and Contains. */
  var TBL_RULES=[['','None'],['scale','Colour by value'],
    ['scale2','Two colours'],['above','Above a number'],
    ['below','Below a number'],['between','Between'],['equals','Equals']];
  var TBL_TEXT_RULES=[['','None'],['equals','Equals'],
    ['contains','Contains']];
  var TBL_RULE_FX=[['fill','Fill'],['ink','Text colour'],['bold','Bold']];
  /* a rule's own number, read as a cell's is ("1,5"); "50%" is a half
     where the cell holds a share */
  function tblRuleNum(v,val){
    var n=tableNum(v);
    if(n==null) n=(v===''||v==null)?NaN:Number(v);
    return /%\s*$/.test(String(v))&&!/%\s*\)?\s*$/.test(String(val))
      ?n/100:n;
  }
  /* does the cell meet its column's rule? (scales: everything numeric) */
  function tableRuleHit(r,val,n){
    if(!r) return false;
    if(r.kind==='equals'){
      var at=String(r.at==null?'':r.at).trim();
      if(!at) return false;
      var an=tableNum(at)==null?null:tblRuleNum(at,val);
      return (an!=null&&n!=null)?n===an
        :String(val==null?'':val).trim().toLowerCase()===at.toLowerCase();
    }
    if(r.kind==='contains'){
      var w=String(r.at==null?'':r.at).trim().toLowerCase();
      return !!w&&String(val==null?'':val).toLowerCase().indexOf(w)>=0;
    }
    if(n==null) return false;
    var lo=tblRuleNum(r.at,val);
    if(r.kind==='between'){
      var hi=tblRuleNum(r.to,val);
      if(!isFinite(lo)||!isFinite(hi)) return false;
      return n>=Math.min(lo,hi)&&n<=Math.max(lo,hi);
    }
    if(!isFinite(lo)) return false;
    return r.kind==='above'?(n>lo):(r.kind==='below'?(n<lo):false);
  }
  /* the colour a scale gives this value: a share of one colour, or the
     way from the low colour to the high one */
  function tableScaleCol(r,n,range){
    if(!range||range.hi===range.lo||n==null) return '';
    var f=(n-range.lo)/(range.hi-range.lo);
    var col=tokVal(r.color)||'#39a9c0';
    if(r.kind==='scale2'){
      var lowc=tokVal(r.color2)||'#f0a848';
      return tblMix(col,lowc,f);
    }
    return 'color-mix(in srgb,'+col+' '+Math.round(6+f*52)+'%,transparent)';
  }
  /* what the rule does to this cell: {bg, ink, b}, or null */
  function tableRuleLook(a,ci,val,range){
    var r=tableRuleOf(a,ci);
    if(!r) return null;
    var n=tableNum(val),fx=r.fx||'fill',col;
    if(r.kind==='scale'||r.kind==='scale2'){
      col=tableScaleCol(r,n,range);
      if(!col) return null;
    } else {
      if(!tableRuleHit(r,val,n)) return null;
      col=tokVal(r.color)||'#39a9c0';
    }
    if(fx==='bold') return {b:1};
    if(fx==='ink'){
      /* words take the full colour; a one-colour scale's share is for a
         ground, so its words take the colour itself */
      return {ink:(r.kind==='scale')?(tokVal(r.color)||'#39a9c0'):col};
    }
    if(r.kind==='scale'||r.kind==='scale2') return {bg:col};
    return {bg:'color-mix(in srgb,'+col+' 34%,transparent)'};
  }
  function tableRuleOf(a,ci){
    var r=(a&&a.rules&&a.rules[ci])||null;
    return (r&&r.kind)?r:null;
  }
  function tableColRange(a,ci,from){
    var rows=tableRows(a),lo=Infinity,hi=-Infinity;
    for(var ri=from;ri<rows.length;ri++){
      var n=tableNum((rows[ri]||[])[ci]);
      if(n==null) continue;
      if(n<lo) lo=n; if(n>hi) hi=n;
    }
    return isFinite(lo)?{lo:lo,hi:hi}:null;
  }
  /* the Columns pane's rule rows: which rule, its numbers or words, what it
     does (fill, words, bold) and its colours */
  function tableRulesUi(a,m,ncol,lab,row,btn,field){
    var num=m.t==='num',list=num?TBL_RULES:TBL_TEXT_RULES;
    lab(num?'Colour the cells by their values':'Mark the cells that say');
    var rr=row(),rule=tableRuleOf(a,tablePaneCol)||{};
    list.forEach(function(c){
      btn(rr,c[1],(rule.kind||'')===c[0],function(){
        tablePaneWrite(function(a2){
          a2.rules=a2.rules||[];
          while(a2.rules.length<ncol) a2.rules.push(null);
          var nr=c[0]?{kind:c[0],color:rule.color||'@accent'}:null;
          if(nr){
            if(rule.at!=null) nr.at=rule.at;
            if(rule.to!=null) nr.to=rule.to;
            if(rule.fx) nr.fx=rule.fx;
            if(c[0]==='scale2') nr.color2=rule.color2||'#f0a848';
          }
          a2.rules[tablePaneCol]=nr;
          if(!a2.rules.some(function(x){return x;})) delete a2.rules;
        });});
    });
    if(!rule.kind) return;
    var rr2=row();
    function setR(k,v){
      tablePaneWrite(function(a2){
        if(v===''||v==null) delete a2.rules[tablePaneCol][k];
        else a2.rules[tablePaneCol][k]=v;});
    }
    if(rule.kind==='between'){
      field(rr2,rule.at,'from',false,function(v){setR('at',v);});
      field(rr2,rule.to,'to',false,function(v){setR('to',v);});
    } else if(rule.kind!=='scale'&&rule.kind!=='scale2'){
      field(rr2,rule.at,num&&rule.kind!=='equals'?'number'
        :'words or a number',rule.kind==='contains'||rule.kind==='equals',
        function(v){setR('at',v);});
    }
    function well(key,val,tip){
      var w=document.createElement('input');
      w.type='color';w.className='tp-col';w.title=tip;
      w.value=/^#[0-9a-f]{6}$/i.test(tokVal(val)||'')?tokVal(val):'#39a9c0';
      w.addEventListener('change',function(){setR(key,w.value);});
      rr2.appendChild(w);
    }
    if(rule.kind==='scale2'){
      well('color2',rule.color2||'#f0a848','Colour of the lowest value');
      well('color',rule.color,'Colour of the highest value');
    } else well('color',rule.color,'Colour');
    lab('It changes');
    var rr3=row();
    TBL_RULE_FX.forEach(function(f){
      btn(rr3,f[1],(rule.fx||'fill')===f[0],function(){
        setR('fx',f[0]==='fill'?'':f[0]);},
        f[0]==='fill'?'Cell background':(f[0]==='ink'
          ?'Text colour':'Bold text'));
    });
  }
  /* the cell's fill for a rule, or '' (through tableRuleLook) */
  function tableRuleFill(a,ci,val,range){
    var lk=tableRuleLook(a,ci,val,range);
    return (lk&&lk.bg)||'';
  }
  function tableRuleScales(a,ci){
    var k=(tableRuleOf(a,ci)||{}).kind;
    return k==='scale'||k==='scale2';
  }
  /* ---- Merged headers -------------------------------------------------
     A row above the header that spans groups of columns -- "2020" over
     three months, "2021" over the next three. Stored as a list of
     {at, n, text}; anything a group does not cover is a blank cell, so
     the row is always exactly as wide as the table. */
  function tableGroups(a){
    var n=(tableRows(a)[0]||[]).length;
    var raw=(a&&Array.isArray(a.groups))?a.groups:[];
    var out=[],at=0;
    raw.slice().sort(function(x,y){return (x.at|0)-(y.at|0);})
      .forEach(function(g){
        var gAt=Math.max(at,g.at|0),gN=Math.max(1,g.n|0);
        if(gAt>=n) return;
        gN=Math.min(gN,n-gAt);
        if(gAt>at) out.push({at:at,n:gAt-at,text:''});
        out.push({at:gAt,n:gN,text:String(g.text||'')});
        at=gAt+gN;
      });
    if(at<n) out.push({at:at,n:n-at,text:''});
    return out.length&&raw.length?out:null;
  }
  /* ---- What the exports and the scrapers see ----
     One list of rows, formatted, with the group row on top and the footer
     underneath, so the .pptx, the PDF, the review markdown and the
     standalone HTML all show the table the slide shows, rather than the raw
     cells with the structure dropped. */
  function tableViewRows(a){
    var metas=tableColMeta(a);
    var rows=tableRows(a).map(function(row,ri){
      return row.map(function(v,ci){
        return (a.thead&&ri===0)?(v==null?'':String(v))
          :tableFmtCell(v,metas[ci]);
      });
    });
    var gs=tableGroups(a);
    if(gs){
      var g=[];
      gs.forEach(function(one){
        for(var k=0;k<one.n;k++) g.push(k===0?one.text:'');
      });
      rows.unshift(g);
    }
    var calc=tableCalcRow(a,metas);
    if(calc) rows.push(calc);
    return rows;
  }

  /* ---- Merged cells ----
     A merge is a region: `a.merge` is a list of [r, c, rows, cols] with its
     words in the top-left cell. The cells it covers keep a slot in `a.rows`
     (so every row stays as long as the header, the rule tableNormalise
     keeps) and are drawn by nobody. Regions are read through tableMerges,
     which drops what no longer fits the table and the later of two that
     overlap, so a hand-edited or stale list can never draw a cell twice.
     Rows and columns are inserted and removed through tblInsert/tblDelete,
     which move the regions, the fills and every per-column list (widths,
     what a column holds, its footer, its colour rule, the header groups)
     with them. */
  function tableMerges(a){
    var rows=tableRows(a),nr=rows.length,nc=(rows[0]||[]).length;
    var raw=(a&&Array.isArray(a.merge))?a.merge:[];
    var taken={},out=[];
    raw.forEach(function(m){
      if(!Array.isArray(m)||m.length<4) return;
      var r=m[0]|0,c=m[1]|0,rs=Math.max(1,m[2]|0),cs=Math.max(1,m[3]|0);
      if(r<0||c<0||r>=nr||c>=nc) return;
      rs=Math.min(rs,nr-r);cs=Math.min(cs,nc-c);
      if(rs===1&&cs===1) return;
      var i,j;
      for(i=r;i<r+rs;i++) for(j=c;j<c+cs;j++) if(taken[i+','+j]) return;
      for(i=r;i<r+rs;i++) for(j=c;j<c+cs;j++) taken[i+','+j]=1;
      out.push({r:r,c:c,rs:rs,cs:cs});
    });
    return out;
  }
  /* who draws each cell: null for a plain cell, {rs,cs} for the top-left
     of a region, and {at:[r,c]} for a cell a region covers */
  function tableCover(a){
    var rows=tableRows(a),grid=rows.map(function(row){
      return row.map(function(){return null;});});
    tableMerges(a).forEach(function(m){
      for(var i=m.r;i<m.r+m.rs;i++)
        for(var j=m.c;j<m.c+m.cs;j++)
          grid[i][j]=(i===m.r&&j===m.c)?{rs:m.rs,cs:m.cs}:{at:[m.r,m.c]};
    });
    return grid;
  }
  function tableMergeAt(a,r,c){
    var hit=null;
    tableMerges(a).forEach(function(m){
      if(!hit&&r>=m.r&&r<m.r+m.rs&&c>=m.c&&c<m.c+m.cs) hit=m;});
    return hit;
  }
  function tableMergeWrite(a,list){
    var keep=list.filter(function(m){return m.rs>1||m.cs>1;})
      .map(function(m){return [m.r,m.c,m.rs,m.cs];});
    if(keep.length) a.merge=keep; else delete a.merge;
  }
  /* a cell's own fill: a colour, '@token' or '' -- kept as rows of the
     same shape as a.rows, and absent when no cell has one */
  function tableFillAt(a,r,c){
    var f=a&&a.fills;
    return (Array.isArray(f)&&Array.isArray(f[r])&&f[r][c])||'';
  }
  function tableFillSet(a,r,c,v){tableCellSet(a,'fills',r,c,v);}
  /* one cell's own fill, colour of its words or weight ('fills', 'inks',
     'bolds'); a cell outside the table only puts the list in shape */
  function tableCellSet(a,k,r,c,v){
    var none=k==='bolds'?null:'',was=Array.isArray(a[k])?a[k]:[],any=false;
    var out=tableRows(a).map(function(row,i){return row.map(function(x,j){
      var o=(i===r&&j===c)?v:Array.isArray(was[i])?was[i][j]:null;
      if(o==null||o==='') return none;
      any=true;
      return k==='bolds'?(o?1:0):String(o);});});
    if(any) a[k]=out; else delete a[k];
  }
  /* the cells of a block that are drawn: not those a merged one covers */
  function tblCells(a,p){
    var out=[],r,c,m;
    for(r=p.r0;r<=p.r1;r++) for(c=p.c0;c<=p.c1;c++){
      m=tableMergeAt(a,r,c);
      if(!m||(m.r===r&&m.c===c)) out.push([r,c]);
    }
    return out;
  }
  /* these cells bold or not. One that is so already by the table's look (a
     header, a first column) keeps no weight of its own. */
  function tblBoldSet(a,cells,on){
    cells.forEach(function(q){tableCellSet(a,'bolds',q[0],q[1],null);});
    var L=tableResolvedLook(a);
    cells.forEach(function(q){
      if(L[q[0]][q[1]].b!==on) tableCellSet(a,'bolds',q[0],q[1],on?1:0);});
  }
  function tblBoldAll(a,cells){
    var L=tableResolvedLook(a);
    return cells.every(function(q){return L[q[0]][q[1]].b;});
  }
  /* the per-cell lists beside a.rows, kept row for row with it */
  function tblCellLists(a,fn){
    ['fills','inks','bolds'].forEach(function(k){
      if(Array.isArray(a[k])) fn(a[k],k==='bolds'?null:'');});
  }
  /* PURE. The cells [r0, c0, r1, c1] of a table once a line has been put in
     before `at` (`by` 1) or the one there has gone (-1). `k`: 0 for a row, 1
     for a column. Null when none of them are left. */
  function tblSpan(c,k,at,by){
    var q=c.slice(),lo=q[k],hi=q[k+2];
    if(by>0){if(at<=lo) lo++;if(at<=hi) hi++;}
    else {if(at<lo) lo--;if(at<=hi) hi--;}
    q[k]=lo;q[k+2]=hi;
    return hi<lo?null:q;
  }
  /* What is on some of a table's cells, a focus (15) or a mark (48q), stays
     on those, and goes with the last of them: a mark by being on none
     (mkSweepSoon). */
  function tblCellsMoved(a,what,at,by){
    var k=what==='row'?0:1,s=mkSlide(a);
    [].concat(a.focus||[]).map(function(f,j){
      if(!f||!f.c) return -1;
      var q=tblSpan(f.c,k,at,by);
      if(q) f.c=q;
      return q?-1:j;
    }).reverse().forEach(function(j){if(j>=0) focusDrop(a,j);});
    if(s) mkOn(s,a).forEach(function(i){
      var m=s.annots[i].mk;
      if(m.c) m.c=tblSpan(m.c,k,at,by)||[-1,-1,-1,-1];});
  }
  /* insert one row or column before `at` (at === length appends) */
  function tblInsert(a,what,at){
    tableNormalise(a);
    var rows=a.rows,nr=rows.length,nc=(rows[0]||[]).length,i;
    var ms=tableMerges(a);
    if(what==='row'){
      at=Math.max(0,Math.min(nr,at));
      var blank=[];for(i=0;i<nc;i++) blank.push('');
      rows.splice(at,0,blank);
      tblCellLists(a,function(f,none){
        var fb=[];for(i=0;i<nc;i++) fb.push(none);
        while(f.length<at) f.push([]);
        f.splice(at,0,fb);
      });
      ms.forEach(function(m){
        if(m.r>=at) m.r++;
        else if(m.r+m.rs>at) m.rs++;     /* the new row runs through it */
      });
    } else {
      at=Math.max(0,Math.min(nc,at));
      /* dragged widths keep their proportions, the new column an even
         share */
      if(Array.isArray(a.cols)&&a.cols.length===nc){
        a.cols=a.cols.map(function(w){return w*nc/(nc+1);});
        a.cols.splice(at,0,100/(nc+1));
      }
      rows.forEach(function(row){row.splice(at,0,'');});
      tblCellLists(a,function(f,none){f.forEach(function(row){
        if(Array.isArray(row)&&row.length>at) row.splice(at,0,none);});});
      ms.forEach(function(m){
        if(m.c>=at) m.c++;
        else if(m.c+m.cs>at) m.cs++;
      });
      ['ctype','calc','rules'].forEach(function(k){
        if(Array.isArray(a[k])&&a[k].length>at) a[k].splice(at,0,null);
      });
      if(Array.isArray(a.calc)) a.calc=a.calc.map(function(x){
        return x||'';});
      if(Array.isArray(a.groups)) a.groups.forEach(function(g){
        if((g.at|0)>=at) g.at=(g.at|0)+1;
        else if((g.at|0)+(g.n|0)>at) g.n=(g.n|0)+1;
      });
    }
    tableMergeWrite(a,ms);
    tblCellsMoved(a,what,at,1);
    tableNormalise(a);
    if(Array.isArray(a.fills)) tableFillSet(a,-1,-1,'');
  }
  /* one cell's fill, words' colour and weight given to another */
  function tblLookCopy(a,r0,c0,r,c){
    tblCellLists(a,function(f,none){
      var v=Array.isArray(f[r0])?f[r0][c0]:none;
      while(f.length<=r) f.push([]);
      if(!Array.isArray(f[r])) f[r]=[];
      while(f[r].length<=c) f[r].push(none);
      f[r][c]=v==null?none:v;
    });
  }
  /* the line put in at `to` looks like the one it was put after, as a new
     row does in PowerPoint: each cell's own fill, colour of words and
     weight. After the header row it looks like the first row under it. */
  function tblLineLook(a,what,to){
    var row=what==='row',n=(row?a.rows[0]:a.rows).length,from=to-1,k,m;
    if(row&&a.thead&&from===0) from=to+1;
    if(from<0||from>=(row?a.rows:a.rows[0]).length) return;
    for(k=0;k<n;k++){
      m=row?tableMergeAt(a,from,k):tableMergeAt(a,k,from);
      if(row) tblLookCopy(a,m?m.r:from,m?m.c:k,to,k);
      else tblLookCopy(a,m?m.r:k,m?m.c:from,k,to);
    }
    ['fills','inks','bolds'].forEach(function(p){
      if(Array.isArray(a[p])) tableCellSet(a,p,-1,-1,null);});
  }
  /* remove row or column `at`; a region loses that line, and one left a
     single cell is no region at all */
  function tblDelete(a,what,at){
    tableNormalise(a);
    var rows=a.rows,nr=rows.length,nc=(rows[0]||[]).length;
    if(what==='row'?nr<=1:nc<=1) return false;
    var ms=tableMerges(a),out=[];
    if(what==='row'){
      at=Math.max(0,Math.min(nr-1,at));
      /* the words and the look of a region's top-left cell go down a row
         rather than out with the row they started on */
      ms.forEach(function(m){
        if(m.r!==at||m.rs<2||String(rows[at+1][m.c]||'').trim()) return;
        rows[at+1][m.c]=rows[at][m.c];
        tblLookCopy(a,at,m.c,at+1,m.c);
      });
      rows.splice(at,1);
      tblCellLists(a,function(f){if(f.length>at) f.splice(at,1);});
      /* a region whose last row this was goes with it: kept at 0 rows it
         would read back as 1 and merge the row that moved up into its
         place */
      ms.forEach(function(m){
        if(m.r>at){m.r--;out.push(m);}
        else if(m.r+m.rs>at){m.rs--;if(m.rs>0) out.push(m);}
        else out.push(m);
      });
    } else {
      at=Math.max(0,Math.min(nc-1,at));
      ms.forEach(function(m){
        if(m.c!==at||m.cs<2||String(rows[m.r][at+1]||'').trim()) return;
        rows[m.r][at+1]=rows[m.r][at];
        tblLookCopy(a,m.r,at,m.r,at+1);
      });
      if(Array.isArray(a.cols)&&a.cols.length===nc){
        var gone=a.cols.splice(at,1)[0];
        a.cols=a.cols.map(function(w){return w*100/((100-gone)||1);});
      }
      rows.forEach(function(row){row.splice(at,1);});
      tblCellLists(a,function(f){f.forEach(function(row){
        if(Array.isArray(row)&&row.length>at) row.splice(at,1);});});
      ms.forEach(function(m){
        if(m.c>at){m.c--;out.push(m);}
        else if(m.c+m.cs>at){m.cs--;if(m.cs>0) out.push(m);}
        else out.push(m);
      });
      ['ctype','calc','rules'].forEach(function(k){
        if(Array.isArray(a[k])&&a[k].length>at) a[k].splice(at,1);
        if(Array.isArray(a[k])&&!a[k].some(function(x){return x;}))
          delete a[k];
      });
      if(Array.isArray(a.groups)){
        a.groups=a.groups.filter(function(g){
          if((g.at|0)>at){g.at=(g.at|0)-1;return true;}
          if((g.at|0)+(g.n|0)>at){g.n=(g.n|0)-1;return g.n>0;}
          return true;
        });
        if(!a.groups.length) delete a.groups;
      }
    }
    tableMergeWrite(a,out);
    tblCellsMoved(a,what,at,-1);
    tableNormalise(a);
    if(Array.isArray(a.fills)) tableFillSet(a,-1,-1,'');
    return true;
  }
  /* one region over the rectangle; its words are every non-empty cell's
     in reading order, as PowerPoint gathers them -- joined by a space,
     since a cell's words are drawn as one run that wraps */
  function tableMerge(a,r0,c0,r1,c1){
    tableNormalise(a);
    var words=[],i,j;
    for(i=r0;i<=r1;i++) for(j=c0;j<=c1;j++){
      var cov=tableMergeAt(a,i,j);
      if(cov&&(cov.r!==i||cov.c!==j)) continue;
      var w=String(a.rows[i][j]||'').trim();
      if(w) words.push(w);
      if(i!==r0||j!==c0) a.rows[i][j]='';
    }
    a.rows[r0][c0]=words.join(' ');
    var ms=tableMerges(a).filter(function(m){
      return m.r+m.rs-1<r0||m.r>r1||m.c+m.cs-1<c0||m.c>c1;});
    ms.push({r:r0,c:c0,rs:r1-r0+1,cs:c1-c0+1});
    tableMergeWrite(a,ms);
  }
  function tableUnmerge(a,r,c){
    var m=tableMergeAt(a,r,c); if(!m) return false;
    tableMergeWrite(a,tableMerges(a).filter(function(x){
      return x.r!==m.r||x.c!==m.c;}));
    return true;
  }
  /* Split a single cell in two, PowerPoint's Split Cells for 2 x 1: a new
     column (or row) beside it, and every other cell on that line merged
     across the new one so only this cell is divided. A merged cell is
     split by taking its region apart (tableUnmerge). */
  function tableSplit(a,r,c,what){
    if(what==='col'){
      var ws=tableCols(a).slice(),w=ws[c]/2;
      tblInsert(a,'col',c+1);
      ws.splice(c,1,w,w);a.cols=ws;
      tblLookCopy(a,r,c,r,c+1);   /* both halves look as the cell did */
      var ms=tableMerges(a);
      /* a region ending on the split column runs across the new one
         too, or its rows grew a stray empty cell beside it (the split
         cell itself is never in a region) */
      ms.forEach(function(m){if(m.c+m.cs-1===c) m.cs++;});
      for(var i=0;i<a.rows.length;i++){
        if(i===r||tableMergeAt(a,i,c)) continue;
        ms.push({r:i,c:c,rs:1,cs:2});
      }
      tableMergeWrite(a,ms);
    } else {
      tblInsert(a,'row',r+1);
      tblLookCopy(a,r,c,r+1,c);
      var ms2=tableMerges(a);
      ms2.forEach(function(m){if(m.r+m.rs-1===r) m.rs++;});
      for(var j=0;j<a.rows[0].length;j++){
        if(j===c||tableMergeAt(a,r,j)) continue;
        ms2.push({r:r,c:j,rs:2,cs:1});
      }
      tableMergeWrite(a,ms2);
    }
  }

  /* ---- Table styles ----
     PowerPoint's Table Design, cut to what a slide table needs: a gallery
     of looks and three switches: Header row (a.thead), Banded rows (a.band)
     and First column (a.first). A look is drawn from the deck's colours
     (the accent, the ink, the page), never fixed ones, so a table follows a
     colour theme as the words around it do. It is resolved to plain colours
     here, once, for the slide, the thumbnail and the .pptx alike.
     Precedence, cell by cell: a cell's own fill, then its column's colour
     rule, then the look. */
  var TBL_STYLES=[
    ['','Plain','Lines only, no background'],
    ['soft','Soft','A pale accent header and pale bands'],
    ['accent','Accent','The header in the accent colour'],
    ['ink','Strong','The header in the ink colour, words in the page colour'],
    ['warm','Warm','The header in the warm colour'],
    ['lines','Lines','No fills, and a heavier rule under the header']];
  function tblHex(c){
    var rgb=Array.isArray(c)?c:rgbOf(c); if(!rgb) return '';
    return '#'+rgb.map(function(v){
      return ('0'+Math.max(0,Math.min(255,Math.round(v))).toString(16))
        .slice(-2);}).join('');
  }
  /* t of the way from b to a: tblMix(accent, page, .2) is a pale accent */
  function tblMix(a,b,t){
    var x=rgbOf(a),y=rgbOf(b);
    if(!x||!y) return tblHex(a)||tblHex(b);
    return tblHex([0,1,2].map(function(k){return x[k]*t+y[k]*(1-t);}));
  }
  function tblContrast(x,y){
    var p=rgbOf(x),q=rgbOf(y); if(!p||!q) return 1;
    var l1=relLum(p),l2=relLum(q);
    return (Math.max(l1,l2)+0.05)/(Math.min(l1,l2)+0.05);
  }
  /* The page a table is mixed against is its slide's. The looks read the
     deck's page and ink, so on a slide with its own white background a Soft
     table's bands would be mixed toward the dark deck page and Strong's
     header would be white on white, on the canvas, the strip, the print and
     the .pptx alike. The slide is the one being painted (paintSlide, set by
     every render funnel and both .pptx loops) unless the caller names one;
     its ink is what the CSS gives a table's words there (slideLook's). */
  function tblGround(a,s){
    var lk=slideLook(s||paintSlide||null);
    return {page:tblHex(lk.page)||'#0b141d',
      ink:tblHex(tokVal(a&&a.color)||lk.ink)||'#ffffff'};
  }
  /* the look as colours: hd/hdInk the header's fill and words, band the
     banded rows', first the first column's fill, rule the header's
     underline weight (1 is the table's own) */
  function tableLook(a,s){
    var id=(a&&a.tstyle)||'';
    var gr=tblGround(a,s),page=gr.page,ink=gr.ink;
    var acc=tblHex(tokVal('@accent'))||'#39a9c0';
    var warm=tblHex(tokVal('@warm'))||'#ff6b57';
    function on(bg){return tblContrast(bg,ink)>=tblContrast(bg,page)?ink:page;}
    var L={id:id,hd:'',hdInk:'',band:'',first:'',rule:1};
    if(id==='soft'){L.hd=tblMix(acc,page,.40);L.hdInk=on(L.hd);
      L.band=tblMix(acc,page,.14);}
    else if(id==='accent'){L.hd=acc;L.hdInk=on(acc);
      L.band=tblMix(acc,page,.18);}
    else if(id==='ink'){L.hd=ink;L.hdInk=page;L.band=tblMix(ink,page,.11);}
    else if(id==='warm'){L.hd=warm;L.hdInk=on(warm);
      L.band=tblMix(warm,page,.16);}
    else {L.band=tblMix(ink,page,.10);if(id==='lines') L.rule=2.5;}
    if(L.hd) L.first=tblMix(L.hd,page,.30);
    return L;
  }
  /* the words over a cell's own fill: the table's ink while it reads
     there (3:1, WCAG's large-text floor, since a slide table is big
     type), else the page colour when that reads better -- so a cell
     filled amber on a dark deck does not keep white words on it */
  function tableInkOver(a,bg){
    var b=tblHex(tokVal(bg)); if(!b) return '';
    var gr=tblGround(a),page=gr.page,ink=gr.ink;
    if(tblContrast(b,ink)>=3) return '';
    return tblContrast(b,page)>tblContrast(b,ink)?page:'';
  }
  /* a rule is a share of a colour over whatever is under it: as the one
     plain colour a .pptx takes, mixed over the page */
  function tableRuleFlat(a,rule){
    var m=/color-mix\(in srgb,(.+) (\d+)%,transparent\)/.exec(rule);
    return m?tblMix(tokVal(m[1]),tblGround(a).page,(+m[2])/100):rule;
  }
  /* one cell's fill, words and weight under the look -- '' where the look
     says nothing, so the table's own colours show through */
  function tableCellLook(a,L,ri,ci,head){
    var o={bg:'',ink:'',b:false};
    if(head){o.bg=L.hd;o.ink=L.hdInk;return o;}
    var from=tableBodyFrom(a);
    if(a.band&&((ri-from)%2===1)) o.bg=L.band;
    if(a.first&&ci===0){o.b=true;if(L.first) o.bg=L.first;}
    return o;
  }
  /* a plain header's ground, .an-tbl th's share of the ink */
  function tableHeadTint(a,L){
    var g=tblGround(a);
    return L.id==='lines'?'':tblMix(g.ink,g.page,.12);
  }
  /* ---- Which lines a table draws ----
     None where a.grid is 0. Otherwise a.lines says which: absent for all of
     them, 'h' those across, 'v' those down, 'box' only round the table, and
     'ends' as a journal sets one: heavier at the top and the bottom, and one
     under the header. */
  var TBL_LINES=['h','v','box','ends'];
  function tableLines(a){
    return !a||a.grid===0?'none'
      :TBL_LINES.indexOf(a.lines)>=0?a.lines:'all';
  }
  /* PURE. The lines round one cell, [top, right, bottom, left], as shares of
     the table's line weight. `q` is the rows and columns it fills of those
     drawn ({r, c, r2, c2}), and `t` the table: nr and nc drawn, hd the
     header's row and ft the footer's (-1 for none), rule the weight of the
     line under the header. Cells that share a line both have it. */
  function tableSides(kind,q,t){
    var out=kind==='all'?[1,1,1,1]:kind==='h'?[1,0,1,0]
      :kind==='v'?[0,1,0,1]:[0,0,0,0];
    if(kind==='box') out=[q.r===0?1:0,q.c2===t.nc-1?1:0,
      q.r2===t.nr-1?1:0,q.c===0?1:0];
    if(kind==='ends')
      out=[q.r===0?1.6:q.r-1===t.hd||q.r===t.ft?1:0,0,
        q.r2===t.nr-1?1.6:q.r2===t.hd||q.r2+1===t.ft?1:0,0];
    if(t.rule>1&&t.hd>=0){
      if(out[2]&&q.r2===t.hd) out[2]=t.rule;
      if(out[0]&&q.r-1===t.hd) out[0]=t.rule;
    }
    return out;
  }
  /* those of every cell of a table as it is drawn, its group row and its
     footer with it: fn(row drawn, column, its merged region or null) */
  function tableSidesOf(a){
    var kind=tableLines(a),up=tableGroups(a)?1:0,ft=tableHasCalc(a),
      n=tableRows(a).length,t={nr:n+up+(ft?1:0),nc:tableCols(a).length,
        hd:a.thead?up:-1,ft:ft?n+up:-1,rule:tableLook(a).rule};
    return function(r,c,m){
      return tableSides(kind,{r:r,c:c,r2:r+(m?m.rs:1)-1,c2:c+(m?m.cs:1)-1},t);
    };
  }
  /* ...as rows, for the .pptx, or null for a table with the same line
     round every cell. `up` is 1 with a group row. */
  function tableSidesRows(a,up){
    var kind=tableLines(a),of=tableSidesOf(a),nc=tableCols(a).length,
      cover=tableCover(a);
    if(kind==='none'||(kind==='all'&&!(a.thead&&tableLook(a).rule>1)))
      return null;
    return tableViewRows(a).map(function(row,r){
      var out=[];
      for(var c=0;c<nc;c++){
        var m=(cover[r-up]||[])[c],q=m&&m.at;
        /* (a covered cell has its region's: PowerPoint reads them all) */
        out.push(q?of(q[0]+up,q[1],cover[q[0]][q[1]]):of(r,c,m));
      }
      return out;
    });
  }
  /* a cell's lines as CSS, each a share of `w` */
  function tableSidesCss(l,w){
    return l.map(function(k){return k?'calc('+w+' * '+k+')':'0';}).join(' ');}
  /* every cell's resolved fill, words and weight, as rows: what the
     .pptx writes, so PowerPoint shows the table the slide does */
  function tableResolvedLook(a){
    var L=tableLook(a),rows=tableRows(a),metas=tableColMeta(a);
    var ranges=metas.map(function(m,ci){
      return tableRuleScales(a,ci)
        ?tableColRange(a,ci,tableBodyFrom(a)):null;});
    return rows.map(function(row,ri){
      return row.map(function(val,ci){
        var head=!!(a.thead&&ri===0);
        var o=tableCellLook(a,L,ri,ci,head);
        if(head&&!o.bg) o.bg=tableHeadTint(a,L);
        var own=tableFillAt(a,ri,ci);
        var rl=head?null:tableRuleLook(a,ci,val,ranges[ci]);
        var rule=(rl&&rl.bg)||'';
        var ofp=fpCell(a,own);   /* its one colour, for what has one */
        if(ofp) own=fpFlat(ofp);
        var bg=own?tokVal(own):(rule?tableRuleFlat(a,rule):o.bg);
        var ink=(own||rule)?(tableInkOver(a,own||bg)||o.ink):o.ink;
        if(rl&&rl.ink) ink=tblHex(rl.ink)||ink;
        /* and a cell's own words and weight (a.inks, a.bolds), as drawTable
           puts them over all of that */
        var cink=tableInkAt(a,ri,ci),cb=tableBoldAt(a,ri,ci);
        if(cink) ink=tblHex(tokVal(cink))||ink;
        return {bg:tblHex(bg)||'',ink:ink||'',
          b:cb!=null?cb:(o.b||head||!!(rl&&rl.b))};
      });
    });
  }

  /* ---- The cell selection ----
     A second kind of selection beside the item selection, needed for
     merging. It is as small as it can be: a click on a cell that does not
     move the table picks that cell, a Shift+click stretches it to a
     rectangle, typing in a cell picks it (`own`), and it belongs to the one
     table that is selected. Choosing anything else clears it. A region is
     picked whole. The commands read it through tblPick(), which answers null
     when it is stale. */
  var tblSel=null;
  /* PURE. The cells from r0, c0 to r1, c1, grown until no merged one is cut
     by the edge: [r0, c0, r1, c1] */
  function tblGrow(a,r0,c0,r1,c1){
    var grew=true,ms=tableMerges(a);
    while(grew){
      grew=false;
      ms.forEach(function(m){
        var hit=m.r<=r1&&m.r+m.rs-1>=r0&&m.c<=c1&&m.c+m.cs-1>=c0;
        if(!hit) return;
        if(m.r<r0){r0=m.r;grew=true;}
        if(m.c<c0){c0=m.c;grew=true;}
        if(m.r+m.rs-1>r1){r1=m.r+m.rs-1;grew=true;}
        if(m.c+m.cs-1>c1){c1=m.c+m.cs-1;grew=true;}
      });
    }
    return [r0,c0,r1,c1];
  }
  function tblPick(a){
    if(!tblSel||!a||a.k!=='table') return null;
    var s=pres.slides[cur];
    if(tblSel.s!==s||tblSel.i!==selAnnot||(s.annots||[])[tblSel.i]!==a)
      return null;
    var nr=tableRows(a).length,nc=(tableRows(a)[0]||[]).length;
    var r0=Math.min(tblSel.r0,tblSel.r1),r1=Math.max(tblSel.r0,tblSel.r1);
    var c0=Math.min(tblSel.c0,tblSel.c1),c1=Math.max(tblSel.c0,tblSel.c1);
    if(r1>=nr||c1>=nc) return null;
    var g=tblGrow(a,r0,c0,r1,c1);
    r0=g[0];c0=g[1];r1=g[2];c1=g[3];
    return {r0:r0,c0:c0,r1:r1,c1:c1,
      n:(r1-r0+1)*(c1-c0+1),one:!!(function(){
        var m=tableMergeAt(a,r0,c0);
        return (r0===r1&&c0===c1)||(m&&m.r===r0&&m.c===c0
          &&m.r+m.rs-1===r1&&m.c+m.cs-1===c1);})()};
  }
  function tblPickCell(i,r,c,extend){
    var s=pres.slides[cur];
    if(extend&&tblSel&&tblSel.s===s&&tblSel.i===i){tblSel.r1=r;tblSel.c1=c;}
    else tblSel={s:s,i:i,r0:r,c0:c,r1:r,c1:c};
    tblPaint();
    if(typeof showFmt==='function') showFmt();
  }
  function tblUnpick(){
    if(!tblSel) return;
    tblSel=null;tblPaint();
  }
  /* The cells picked in the one selected table, {a,p}: several, or the one
     that is or was being typed in. Null for a cell only clicked as the table
     was selected, which says where the caret goes and a row is added. Delete,
     copy, cut and the colours are then about the cells and not the table. */
  function tblBlock(){
    var s=pres.slides[cur],a=s&&(s.annots||[])[selAnnot];
    var p=selSet.length===1?tblPick(a):null;
    return p&&(!p.one||tblSel.own)?{a:a,p:p}:null;
  }
  /* their words taken out, the table kept */
  function tblBlockClear(){
    var b=tblBlock(); if(!b||lockedAll(b.a)) return false;
    tblApply(function(t){
      for(var r=b.p.r0;r<=b.p.r1;r++) for(var c=b.p.c0;c<=b.p.c1;c++)
        t.rows[r][c]='';});
    return true;
  }
  /* rows of cells as a spreadsheet's clipboard has them: tabs and lines */
  function tblTsv(rows){
    return rows.map(function(r){return r.map(function(v){
      return /[\t\n"]/.test(v)?'"'+v.replace(/"/g,'""')+'"':v;
    }).join('\t');}).join('\n');
  }
  /* a whole table for the clipboard, its words as they read: {txt, html} */
  function tblClip(a){
    var cover=tableCover(a),rows=tableRows(a).map(function(r){
      return r.map(function(v){
        return figSubst(String(v==null?'':v),null);});});
    return {txt:tblTsv(rows),
      html:'<table style="border-collapse:collapse">'+rows.map(function(r,i){
        var tag=a.thead&&!i?'th':'td';
        return '<tr>'+r.map(function(v,j){
          var m=cover[i][j];
          if(m&&m.at) return '';
          return '<'+tag+(m&&m.cs>1?' colspan="'+m.cs+'"':'')
            +(m&&m.rs>1?' rowspan="'+m.rs+'"':'')
            +' style="border:1px solid #999;padding:2px 5px">'
            +esc(v).replace(/\n/g,'<br>')+'</'+tag+'>';
        }).join('')+'</tr>';}).join('')+'</table>'};
  }
  /* The cells on the clipboard as a spreadsheet's are, so that a paste into
     a table fills from the cell picked there and one into a spreadsheet is
     cells. Returns how many. */
  function tblBlockCopy(){
    var b=tblBlock(); if(!b) return 0;
    histSettle();
    var rows=b.a.rows.slice(b.p.r0,b.p.r1+1).map(function(r){
      return r.slice(b.p.c0,b.p.c1+1).map(function(v){
        return String(v==null?'':v);});});
    var txt=tblTsv(rows);
    var html='<table>'+rows.map(function(r){return '<tr>'+r.map(function(v){
      return '<td>'+esc(v)+'</td>';}).join('')+'</tr>';}).join('')+'</table>';
    /* the newest copy wins over an object or a slide copied before it */
    clipBuf=[];clipGrpMeta={};cellClip=null;slideClip=null;
    clipSig='';clipMarked=false;
    var cb=navigator.clipboard;
    function textOnly(){
      if(cb&&cb.writeText) cb.writeText(txt).catch(function(){});}
    try{
      cb.write([new ClipboardItem({
        'text/plain':new Blob([txt],{type:'text/plain'}),
        'text/html':new Blob([html],{type:'text/html'})})]).catch(textOnly);
    }catch(e){textOnly();}
    return b.p.n;
  }
  /* B on the picked cells, one or many: bold, or not when they all are */
  function tblBlockBold(){
    var s=pres.slides[cur],a=s&&(s.annots||[])[selAnnot],
      b={a:a,p:selSet.length===1?tblPick(a):null};
    if(!b.p||lockedAll(a)) return false;
    var cs=tblCells(b.a,b.p),on=!tblBoldAll(b.a,cs);
    tblApply(function(t){tblBoldSet(t,cs,on);});
    return true;
  }
  /* the colour of the words, for the ribbon and its menus: the picked
     cells' while several are picked, else the whole table's */
  function tblBlockInk(a){
    var b=tblBlock();
    return b&&b.a===a?tableInkAt(a,b.p.r0,b.p.c0):'';
  }
  /* A right-click on a cell of the selected table picks that cell, unless
     it is one of those picked, so that Add row and the rest of the menu are
     about the cell under the pointer. */
  function tblPickAt(ev){
    var td=ev.target&&ev.target.closest
        &&ev.target.closest('.an-table [data-r]'),
      it=td&&td.closest('.an-item');
    if(!it||selSet.length!==1||+it.dataset.idx!==selAnnot) return;
    var p=tblPick((pres.slides[cur].annots||[])[selAnnot]),
      r=+td.dataset.r,c=+td.dataset.c;
    if(!p||r<p.r0||r>p.r1||c<p.c0||c>p.c1) tblPickCell(selAnnot,r,c);
  }
  /* "4 cells copied", "1 cell cut" */
  function cellsSay(n,did){return n+' cell'+(n===1?'':'s')+' '+did;}
  function tblBlockCut(){
    var n=tblBlock()&&!lockedAll(tblBlock().a)?tblBlockCopy():0;
    if(n) tblBlockClear();
    return n;
  }
  /* The picked cells wear .tc-sel; one that only says where (see tblBlock)
     wears .tc-at with it, and is a ring without the tint. Drawn on the live
     table without a re-render, and again by drawTable on every render
     after. */
  function tblPickMark(td,p){
    td.classList.add('tc-sel');
    td.classList.toggle('tc-at',p.one&&!tblSel.own);
  }
  function tblPaint(){
    $$('.an-table td.tc-sel,.an-table th.tc-sel').forEach(function(td){
      td.classList.remove('tc-sel','tc-at');});
    var s=pres.slides[cur],a=s&&(s.annots||[])[selAnnot];
    var p=tblPick(a); if(!p) return;
    var host=document.querySelector('.deck-stage .an-item.an-table[data-idx="'
      +selAnnot+'"]');
    if(!host) return;
    $$('[data-r]',host).forEach(function(td){
      var r=+td.dataset.r,c=+td.dataset.c;
      if(r>=p.r0&&r<=p.r1&&c>=p.c0&&c<=p.c1) tblPickMark(td,p);
    });
  }

  /* ---- Cells from a spreadsheet ----
     A block of cells copied in a spreadsheet, or a table in a page, is
     tabs between cells and lines between rows on the clipboard, with a
     <table> in its markup (and, from Excel, a picture of itself). Pasted
     into a table it fills the cells from the one picked, growing the table
     to fit; pasted on a slide it is a table. */
  var TBL_PASTE_ROWS=100,TBL_PASTE_COLS=30;
  /* does the markup say the clipboard is cells? */
  function clipIsSheet(html,txt){
    return !!String(txt||'').trim()&&/<table\b/i.test(html||'')
      &&!/<img\b/i.test(html||'');
  }
  /* the words as rows of cells, or null. A cell holding a line break is in
     quotes. Every row has as many cells as the first, which words and code
     that happen to hold tabs do not; without the markup to say so, rows
     that all begin with a tab are indented words. */
  function clipRows(txt,sheet){
    var t=String(txt||'').replace(/\r\n?/g,'\n').replace(/\n+$/,'');
    if(!/[\t\n]/.test(t)||(!sheet&&t.indexOf('\t')<0)) return null;
    var re=/(?:"((?:[^"]|"")*)"(?=[\t\n]|$)|([^\t\n]*))(\t|\n|$)/g;
    var rows=[[]],m;
    while((m=re.exec(t))){
      rows[rows.length-1].push((m[1]!=null?m[1].replace(/""/g,'"')
        :m[2]).trim());
      if(!m[3]) break;
      if(m[3]==='\n') rows.push([]);
    }
    var n=rows[0].length;
    if(rows.some(function(r){return r.length!==n;})) return null;
    if(!sheet&&(n<2||rows.every(function(r){return !r[0];}))) return null;
    return rows;
  }
  /* put rows into table `a` from cell r, c */
  function tableFillFrom(a,r,c,rows){
    tableNormalise(a);
    rows=rows.slice(0,TBL_PASTE_ROWS).map(function(x){
      return x.slice(0,TBL_PASTE_COLS);});
    while(a.rows.length<r+rows.length) tblInsert(a,'row',a.rows.length);
    while(a.rows[0].length<c+rows[0].length)
      tblInsert(a,'col',a.rows[0].length);
    var cv=tableCover(a);
    rows.forEach(function(row,i){row.forEach(function(v,j){
      /* a cell under a merged one is drawn by nobody */
      if(!(cv[r+i][c+j]&&cv[r+i][c+j].at)) a.rows[r+i][c+j]=v;});});
  }
  /* a new table of these rows */
  function tableOfRows(rows,at){
    var nc=Math.max.apply(null,rows.map(function(r){return r.length;}));
    /* (on the page from where it starts; a board has no end to stop at) */
    var bd=isStarboard();
    return {k:'table',x:at.x,y:at.y,
      w:Math.min(bd?95:95-at.x,Math.max(30,nc*12)),
      h:Math.min(bd?95:95-at.y,rows.length*6),
      size:bornSize('small',2.2),thead:1,grid:1,sw:1,
      rows:rows};
  }
  /* a paste of cells: into the selected table, else onto the slide.
     Returns whether it was one. */
  function pasteCells(txt,html){
    if(isNotesPage()||isLogbook()) return false;
    var s=pres.slides[cur],rows=clipRows(txt,clipIsSheet(html,txt));
    if(!s||!rows) return false;
    var a=(s.annots||[])[selAnnot],p=tblPick(a);
    var ae=document.activeElement,
      typing=!!(ae&&ae.isContentEditable&&ae.closest('.an-table'));
    /* the words typed so far are their own step */
    if(typing) ae.blur();
    if(p&&!lockedAll(a)){
      tableFillFrom(a,p.r0,p.c0,rows);
      tblSel={s:s,i:selAnnot,r0:p.r0,c0:p.c0,
        r1:Math.min(a.rows.length,p.r0+rows.length)-1,
        c1:Math.min(a.rows[0].length,p.c0+rows[0].length)-1};
    } else {
      var w=Math.min(84,Math.max(30,rows[0].length*12)),
        h=Math.min(76,rows.length*6);
      a=tableOfRows(rows.slice(0,TBL_PASTE_ROWS).map(function(r){
        return r.slice(0,TBL_PASTE_COLS);}),freeSpot(50-w/2,Math.max(12,50-h/2),w,h));
      a.w=w;
      s.annots=s.annots||[];s.annots.push(a);
    }
    markDirty();renderSlide();
    var l=stage.querySelector('.annot-layer');
    if(l) selectAnnot(l,s.annots.indexOf(a));
    toast(rows.length>TBL_PASTE_ROWS||rows[0].length>TBL_PASTE_COLS
      ?'Pasted the first '+TBL_PASTE_ROWS+' rows and '+TBL_PASTE_COLS
        +' columns':'Cells pasted');
    return true;
  }

  /* ---- The table pane ----
     Per column, one column at a time, so the pane is a column's card
     rather than a spreadsheet of its own. */
  var tablePaneCol=0;
  function tablePaneItem(){
    var s=pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?(s.annots||[])[selAnnot]:null;
    return (a&&a.k==='table')?a:null;
  }
  function showTablePane(on){
    var p=$('#tablepane'); if(!p) return;
    if(on){paneShow('tablepane');tablePaneSync();}
    else paneHide('tablepane');
  }
  function tablePaneWrite(fn){
    var a=tablePaneItem(); if(!a) return;
    tablePaneSoon();
    fn(a);
    markDirty();renderSlide();
  }
  var tablePaneAgain=null;
  function tablePaneNext(){
    if(!tablePaneAgain) tablePaneAgain=paneRebuild($('#tablepane-body'),
      function(){tablePaneSync(true);});
    return tablePaneAgain;
  }
  /* the card is drawn again, here and in the Format panel (30n) */
  function tablePaneSoon(){
    tablePaneNext().soon();
    if(fmpNext) fmpNext.soon();
  }
  function tableSetCol(a,ci,key,val){
    a.ctype=a.ctype||[];
    while(a.ctype.length<=ci) a.ctype.push(null);
    var m=a.ctype[ci]||{};
    if(val===''||val==null) delete m[key]; else m[key]=val;
    a.ctype[ci]=Object.keys(m).length?m:null;
    if(!a.ctype.some(function(x){return x;})) delete a.ctype;
  }
  /* each column lined up as `list` says ('' for what it says nothing of),
     which is kept where the column would not be so by itself */
  function tableAlignCols(a,list){
    var m=tableColMeta(a);
    list.forEach(function(v,i){
      if(v&&m[i]&&v!==(m[i].align||'left')) tableSetCol(a,i,'align',v);});
  }
  /* the same busy rule the Chart pane uses: a write renders the slide, the
     slide syncs the panes, and a pane that rebuilt itself under the pointer
     would destroy the control being used */
  var tablePaneAt=null;
  function tablePaneBusy(){
    var p=$('#tablepane');
    return !!(p&&!p.hidden&&p.contains(document.activeElement)
      &&document.activeElement!==document.body);
  }
  function tablePaneSync(now){
    var p=$('#tablepane'); if(!p||p.hidden) return;
    var body=$('#tablepane-body'); if(!body) return;
    var a=tablePaneItem();
    if(now!==true&&(tablePaneNext().held()
       ||(a&&a===tablePaneAt&&tablePaneBusy()))) return;
    tablePaneAt=a;
    var down=body.scrollTop;
    body.innerHTML='';
    if(!a){
      var no=document.createElement('div');no.className='np-lab';
      no.textContent='Select a table on the slide';
      body.appendChild(no);
      return;
    }
    tableColCard(body,a);
    body.scrollTop=down;
  }
  /* one column's card, into `body`, which has the class tablepane or is in
     something that has */
  function tableColCard(body,a){
    function lab(t,cls){
      var l=document.createElement('div');
      l.className='np-lab'+(cls?' '+cls:'');
      l.textContent=t;body.appendChild(l);return l;
    }
    var rows=tableRows(a),metas=tableColMeta(a);
    var ncol=(rows[0]||[]).length;
    if(tablePaneCol>=ncol) tablePaneCol=0;
    function row(cls){
      var r=document.createElement('div');
      r.className='np-row tp-row'+(cls?' '+cls:'');
      body.appendChild(r);return r;
    }
    function btn(host,label,on,fn,title){
      var b=document.createElement('button');
      b.className='dbtn tp-btn'+(on?' on':'');b.textContent=label;
      if(title) b.title=title;
      b.setAttribute('aria-pressed',(!!on).toString());
      b.addEventListener('click',function(e){e.stopPropagation();fn();});
      host.appendChild(b);return b;
    }
    function field(host,val,ph,wide,fn){
      var i=document.createElement('input');
      i.className='np-goal tp-in'+(wide?' tp-wide':'');
      i.type='text';i.value=(val==null?'':String(val));
      i.placeholder=ph||'';
      i.addEventListener('keydown',function(e){
        keysHeld(e);if(e.key==='Enter') i.blur();});
      i.addEventListener('change',function(){
        tablePaneWrite(function(){fn(i.value.trim());});});
      host.appendChild(i);return i;
    }
    /* which column this card is about */
    lab('Column');
    var cr=row('tp-cols');
    for(var ci=0;ci<ncol;ci++){
      (function(k){
        var head=(a.thead&&rows[0]&&rows[0][k])?String(rows[0][k]):'';
        btn(cr,head?head.slice(0,12):('Column '+(k+1)),
          k===tablePaneCol,function(){
            tablePaneCol=k;tablePaneSoon();},
          'Set what column '+(k+1)+' holds');
      })(ci);
    }
    var m=metas[tablePaneCol]||{t:'text'};
    var set=(a.ctype&&a.ctype[tablePaneCol])||{};
    lab('Holds');
    var tr2=row();
    [['','Automatic'],['num','Numbers'],['text','Text']]
      .forEach(function(o){
        btn(tr2,o[1],(set.t||'')===o[0],function(){
          tablePaneWrite(function(){
            tableSetCol(a,tablePaneCol,'t',o[0]);});},
          o[0]?'':'Work out the type from the cells');
      });
    if(m.t==='num'){
      lab('The same number of decimals in every cell','tp-hint');
      var nr=row();
      field(nr,set.dp,String(m.dp),false,function(v){
        tableSetCol(a,tablePaneCol,'dp',
          v===''?'':Math.max(0,Math.min(9,parseInt(v,10)||0)));});
      btn(nr,'Thousands',!!m.thou,function(){
        tablePaneWrite(function(){
          tableSetCol(a,tablePaneCol,'thou',m.thou?'':1);});},
        'Write 1,000 instead of 1000');
      /* which mark, and how the number reads */
      if(m.thou){
        lab('Thousands mark');
        var sr=row();
        [['','1 234'],[',','1,234'],['.','1.234,5'],["'","1'234"]]
          .forEach(function(o){
          btn(sr,o[1],(m.sep||'')===o[0],function(){
            tablePaneWrite(function(){
              tableSetCol(a,tablePaneCol,'sep',o[0]);});},
            '');
        });
      }
      lab('Show as');
      var fr0=row();
      [['','Number','The number as it is'],
       ['pct','Percent','0.25 reads 25%'],
       ['sci','Scientific','12345 reads 1.23 \u00d7 10\u2074']]
        .forEach(function(o){
        btn(fr0,o[1],(m.fmt||'')===o[0],function(){
          tablePaneWrite(function(){
            tableSetCol(a,tablePaneCol,'fmt',o[0]);});},o[2]);
      });
      lab('Before and after each number');
      var ur=row();
      field(ur,set.pre,'£',false,function(v){
        tableSetCol(a,tablePaneCol,'pre',v);});
      field(ur,set.suf,'%  km  °C',false,function(v){
        tableSetCol(a,tablePaneCol,'suf',v);});
      lab('Footer');
      var fr=row();
      TBL_CALCS.forEach(function(c){
        btn(fr,c[1],((a.calc||[])[tablePaneCol]||'')===c[0],function(){
          tablePaneWrite(function(a2){
            a2.calc=a2.calc||[];
            while(a2.calc.length<ncol) a2.calc.push('');
            a2.calc[tablePaneCol]=c[0];
            if(!a2.calc.some(function(x){return x;})) delete a2.calc;
          });},
          c[0]?'Add a row under the table':'');
      });
    } else {
      lab('Numbers can be aligned and totalled.','tp-hint');
    }
    /* the rules, for a column of numbers or of words */
    tableRulesUi(a,m,ncol,lab,row,btn,field);
    /* the spanning row above the header */
    lab('Header groups');
    var gr=row();
    var gs=(a.groups||[]);
    var gAt=document.createElement('span');
    gAt.className='tp-hint';
    gAt.textContent=gs.length
      ?(gs.length+' group'+(gs.length===1?'':'s')):'none';
    btn(gr,'Group these columns',false,function(){
      askText({title:'Group these columns',multi:true,
        label:'One group per line: first column, how many, label',
        placeholder:'2, 3, 2020\n5, 3, 2021',
        note:'Columns count from 1. Leave empty to remove groups. Ctrl+Enter applies.',ok:'Apply',
        value:gs.map(function(g){
          return ((g.at|0)+1)+', '+(g.n|0)+', '+(g.text||'');}).join('\n')},
      function(txt){
      if(txt==null) return;
      var made=[];
      String(txt).split(/\r?\n/).forEach(function(ln){
        if(!ln.trim()) return;
        var bits=ln.split(',');
        var at=parseInt(bits[0],10),nn=parseInt(bits[1],10);
        if(!isFinite(at)||!isFinite(nn)) return;
        made.push({at:Math.max(0,at-1),n:Math.max(1,nn),
          text:bits.slice(2).join(',').trim()});
      });
      tablePaneWrite(function(a2){
        if(made.length) a2.groups=made; else delete a2.groups;});
      });
    },'Put one heading over several columns');
    gr.appendChild(gAt);
  }
  function tablePaneBoot(){
    var b=$('#fmt-table'),p=$('#tablepane');
    if(b&&p) b.addEventListener('click',function(){showTablePane(p.hidden);});
    var cl=$('#tablepane-close');
    if(cl) cl.addEventListener('click',function(){showTablePane(false);});
    window.SemDeckTable={pane:showTablePane,meta:tableColMeta,
      fmt:tableFmtCell,view:tableViewRows,calc:tableCalcRow,
      num:tableNum,groups:tableGroups};
  }
