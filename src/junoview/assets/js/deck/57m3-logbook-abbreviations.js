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
  /* what was typed beside each abbreviation in the list as it stands */
  function lbAbbrTyped(tx){
    var out={};
    $$('p[data-st="abb"]',tx).forEach(function(p){
      var b=p.querySelector('b');
      if(!b) return;
      var ab=String(b.textContent||'').trim(),all=String(p.textContent||'');
      if(ab) out[ab]=all.slice(all.indexOf(ab)+ab.length)
        .split(LB_WC_ZW).join('').trim();
    });
    return out;
  }
  /* every abbreviation of the logbook: [{ab, full}], A to Z */
  function lbAbbrLines(typed){
    var by={},order=[],ok=lbProofOk();
    lbProofAbbrScan(lbProofPrep(lbProofRead())).forEach(function(o){
      if(!by[o.ab]){by[o.ab]={ab:o.ab,full:'',said:false};order.push(o.ab);}
      if(o.full&&!by[o.ab].said){by[o.ab].full=o.full;by[o.ab].said=true;}
    });
    return order.map(function(k){return by[k];}).filter(function(x){
      if(!x.said&&(LB_PROOF_KNOWN.indexOf(' '+x.ab+' ')>=0
         ||ok['abbr:never:'+x.ab])) return false;
      if(typed&&typed[x.ab]) x.full=typed[x.ab];
      else if(x.full) x.full=x.full.charAt(0).toUpperCase()+x.full.slice(1);
      return true;
    }).sort(function(x,y){
      var a=x.ab.toLowerCase(),b=y.ab.toLowerCase();
      return a<b?-1:a>b?1:0;
    });
  }
  function lbAbbrHtml(lines){
    var out=['<p data-st="abbh">Abbreviations</p>'];
    if(!lines.length)
      out.push('<p data-st="abb">Spell an abbreviation out where it is first '
        +'used, as in “sea surface temperature (SST)”, then press '
        +'Abbreviations again</p>');
    lines.forEach(function(x){
      out.push('<p data-st="abb"><b>'+esc(x.ab)+'</b> '+esc(x.full)+'</p>');});
    return out.join('');
  }
  function lbAbbrInsert(){
    flushTextEdits();
    var home=lbAbbrHome(),isNew=home==null;
    if(!isNew&&home!==lbLiveKey()&&!lbEnterSection(home)) return;
    var tx=lbEnsureEditor();
    if(!tx) return;
    var ps=paraEls(tx),at=0,before=false;
    if(isNew){
      var s=window.getSelection(),r=s&&s.rangeCount?s.getRangeAt(0):null;
      var cp=r?paraAt(tx,r.startContainer,r.startOffset):null;
      at=cp?ps.indexOf(cp):0;
      /* at the start of a paragraph the list goes in before it, as
         Contents does; at its end, after it */
      before=!!(cp&&!paraEmpty(cp)&&paraAtStart(cp,r.startContainer,r.startOffset));
    }
    var lines=lbAbbrLines(lbAbbrTyped(tx)),f=-1,l=-1;
    ps.forEach(function(p,k){
      if(LB_ABBR_ST.test(p.getAttribute('data-st')||'')){if(f<0) f=k;l=k;}});
    var tpl=document.createElement('template');
    tpl.innerHTML=lbAbbrHtml(lines);
    edOp(tx,function(){
      if(f>=0){
        var anchor=ps[l].nextSibling;
        for(var k=f;k<=l;k++) ps[k].remove();
        tx.insertBefore(tpl.content,anchor);
      } else if(ps[at]&&paraEmpty(ps[at])){
        var e0=ps[at];tx.insertBefore(tpl.content,e0);e0.remove();
      } else if(before) tx.insertBefore(tpl.content,ps[at]||null);
      else tx.insertBefore(tpl.content,ps[at]?ps[at].nextSibling:null);
    });
    paraDecorate(tx);
    /* a new list: the caret after it, so what is typed next is under it */
    if(isNew){
      var all=paraEls(tx),end=-1;
      all.forEach(function(p,k){
        if(LB_ABBR_ST.test(p.getAttribute('data-st')||'')) end=k;});
      if(end>=0&&all[end+1]) lbCaretTo(end+1,0);
      else if(end>=0) lbCaretTo(end,(all[end].textContent||'').length);
    }
    if(tx.__jvFlush) tx.__jvFlush();
    markDirty();
    lbSettleSoon(0);
    var none=lines.filter(function(x){return !x.full;}).length;
    var say=isNew?'List of abbreviations added. Press Abbreviations again to '
      +'bring it up to date':'List of abbreviations brought up to date';
    if(none) say+='. '+none+(none===1?' abbreviation is':' abbreviations are')
      +' never spelled out in the text: type what '
      +(none===1?'it stands':'they stand')+' for in the list';
    toast(say,none?9000:5000);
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
