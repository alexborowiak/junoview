/* 57m3-logbook-abbreviations.js: a logbook's list of abbreviations. Part
   of the deck editor's single IIFE (see 00-page.js); it does not parse on
   its own. */
  /* ---- The list of abbreviations ----
     References › Abbreviations puts a list of the logbook's abbreviations
     where the caret is, as Contents and the lists of figures and of tables
     are put: paragraphs of the running text (abbh for its heading, abb for
     each line: the abbreviation in bold, then what it stands for), A to Z,
     and brought up to date in place when the button is pressed again.
     What an abbreviation stands for is read from the text, where it is
     spelled out: "sea surface temperature (SST)" or "SST (sea surface
     temperature)" (57q2 has the reading), and begins with a capital in
     the list. The words beside an abbreviation already in the list are
     kept as they are when the button is pressed again, so a line can be
     put right by hand, and one the text never spells out can be given
     its words there. The ones everybody reads without help (PDF, UK) are
     listed only when the text spells them out, and one Proofread was
     told to ignore is not listed. */
  var LB_ABBR_ST=/^abbh?$/;
  /* the section the list is in, or null */
  function lbAbbrHome(){
    var home=null,live=lbTx();
    lbSecList().some(function(r){
      var has=live&&live._lbKey===r.id&&!live.__lbDead
        ?!!live.querySelector('p[data-st="abb"],p[data-st="abbh"]')
        :/data-st="abbh?"/.test(String(lbFlowOf(r.id).html||''));
      if(has) home=r.id;
      return has;
    });
    return home;
  }
  /* a line of the list as it stands: {ab, says, hand: typed on a line of
     its own (the list writes the short form in bold)}, null for a blank */
  function lbAbbrLine(p){
    var b=p.querySelector('b,strong'),
      all=String(p.textContent||'').split(LB_WC_ZW).join('').trim(),
      ab=b?String(b.textContent||'').split(LB_WC_ZW).join('').trim():'';
    if(!all) return null;
    if(!ab||all.indexOf(ab)!==0){b=null;ab=all.split(/[\s,:;=]/)[0];}
    return {ab:ab,hand:!b,
      says:all.slice(ab.length).replace(/^[\s,:;=]+/,'')};
  }
  /* what was typed beside each abbreviation in the list as it stands */
  function lbAbbrTyped(tx){
    var out={};
    $$('p[data-st="abb"]',tx).forEach(function(p){
      var x=lbAbbrLine(p);
      if(x&&!out[x.ab]) out[x.ab]=x.says;
    });
    return out;
  }
  /* The list's other lines: `own` are the writer's (typed on a line of
     their own, or of a short form the list would not find, such as pH) and
     stay as they are; `gone` are ones the text does not use now. */
  function lbAbbrRest(tx,lines){
    var have={},own=[],gone=[];
    lines.forEach(function(x){have[x.ab]=1;});
    $$('p[data-st="abb"]',tx).forEach(function(p){
      var x=lbAbbrLine(p);
      if(!x||have[x.ab]) return;
      if(x.hand||lbProofAbbrOf(x.ab)!==x.ab)
        own.push({ab:x.ab,full:x.says||x.ab,own:p.outerHTML});
      else gone.push(x.ab);
    });
    return {own:own,gone:gone};
  }
  /* the words beside the text: captions, text boxes and footnotes */
  function lbAbbrBeside(){
    var out=[];
    function add(t){if(String(t||'').trim()) out.push({t:String(t),st:''});}
    (pres.slides||[]).forEach(function(s){
      ((s&&s.annots)||[]).forEach(function(a){
        if(a&&!a.flow&&!a.hide) add(a.text);});});
    Object.keys(pres.lbfn||{}).forEach(function(id){
      add((pres.lbfn[id]||{}).t);});
    return out;
  }
  function lbAbbrSort(lines){
    return lines.sort(function(x,y){
      var a=x.ab.toLowerCase(),b=y.ab.toLowerCase();
      return a<b?-1:a>b?1:0;
    });
  }
  /* every abbreviation of the logbook: [{ab, full}], A to Z */
  function lbAbbrLines(typed){
    var by={},order=[],ok=lbProofOk();
    lbProofAbbrScan(lbProofPrep(lbProofRead().concat(lbAbbrBeside())))
      .forEach(function(o){
      if(!by[o.ab]){by[o.ab]={ab:o.ab,full:'',said:false};order.push(o.ab);}
      if(o.full&&!by[o.ab].said){by[o.ab].full=o.full;by[o.ab].said=true;}
    });
    return lbAbbrSort(order.map(function(k){return by[k];}).filter(function(x){
      if(!x.said&&!(typed&&typed[x.ab])&&(LB_PROOF_KNOWN.indexOf(' '+x.ab+' ')>=0
         ||ok['abbr:never:'+x.ab])) return false;
      if(typed&&typed[x.ab]) x.full=typed[x.ab];
      else if(x.full) x.full=x.full.charAt(0).toUpperCase()+x.full.slice(1);
      return true;
    }));
  }
  function lbAbbrHtml(lines){
    var out=['<p data-st="abbh">Abbreviations</p>'];
    lines.forEach(function(x){
      out.push(x.own||'<p data-st="abb"><b>'+esc(x.ab)+'</b> '+esc(x.full)+'</p>');});
    return out.join('');
  }
  function lbAbbrInsert(){
    flushTextEdits();
    var home=lbAbbrHome(),isNew=home==null;
    if(!isNew&&home!==lbLiveKey()&&!lbEnterSection(home)) return;
    var tx=lbEnsureEditor();
    if(!tx) return;
    /* a new one goes where the caret is, as Contents does (57j) */
    var ps=paraEls(tx),spot=isNew?lbListSpot(tx,ps):null;
    var lines=lbAbbrLines(lbAbbrTyped(tx)),rest=lbAbbrRest(tx,lines),
      old=lbListOld(ps,LB_ABBR_ST,/^abb$/);
    lines=lbAbbrSort(lines.concat(rest.own));
    if(isNew&&!lines.length){
      toast('There are no abbreviations to list. Spell one out where it is '
        +'first used, as in “sea surface temperature (SST)”',7000);
      return;
    }
    var tpl=document.createElement('template');
    tpl.innerHTML=lbAbbrHtml(lines);
    edOp(tx,function(){
      if(old.length) lbListSwap(tx,tpl.content,old);
      else lbListPut(tx,tpl.content,ps[spot.at],spot.before);
    });
    paraDecorate(tx);
    if(isNew) lbListAfter(tx,LB_ABBR_ST);
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    var none=lines.filter(function(x){return !x.full;}).length;
    var say=isNew?'List of abbreviations added. Press Abbreviations again to '
      +'bring it up to date':'List of abbreviations brought up to date';
    if(none) say+='. '+none+(none===1?' abbreviation is':' abbreviations are')
      +' never spelled out in the text: type what '
      +(none===1?'it stands':'they stand')+' for in the list';
    if(rest.gone.length) say+='. Taken out, not used in the text now: '
      +rest.gone.join(', ');
    toast(say,none||rest.gone.length?9000:5000);
  }
  function lbAbbrBoot(){
    var b=$('#lb-abbr');
    if(!b) return;
    b.addEventListener('mousedown',function(e){e.preventDefault();});
    b.addEventListener('click',function(){lbAbbrInsert();});
  }
  /* in the Word file: the abbreviation, a tab, and its words hung under
     the words of the line above */
  function lbAbbrDx(h,textW){
    var pos=Math.round(Math.min(2268,textW/3));
    return {ppr:'<w:tabs><w:tab w:val="left" w:pos="'+pos+'"/></w:tabs>'
      +'<w:ind w:left="'+pos+'" w:hanging="'+pos+'"/>',
      h:String(h||'').replace(/<\/b>\s?/,'</b>\t')};
  }
