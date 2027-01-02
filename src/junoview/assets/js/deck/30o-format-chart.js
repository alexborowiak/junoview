/* 30o-format-chart.js: the Format panel's chart: everything the Chart pane
   can ask of one, and the way to its steps. Part of the deck editor's
   single IIFE (see 00-page.js); it does not parse on its own. */
  /* ---- The Format panel: a chart ----
     The rows are the Chart pane's own (chartLookRows, 47), drawn here by the
     same function and written by the same one, so neither says something the
     other does not. */
  function fmcOn(c){return !!c.a&&c.a.k==='chart'&&!c.lb;}
  /* (they say what the chart is now: a change of any of it draws them
     again, as the pane does) */
  function fmcSig(c){return JSON.stringify(chsView(c.a))+selIdxs().join();}
  function fmcBuild(host,c){
    var K=fmpKit(host,c),b=K.add('div','chartpane fmc-rows');
    chartLookRows(b,chsView(c.a),c.a);
    if(chsOk()) K.btn(K.row(),'What it turns into',function(){
      showChartPane(true,'steps');},{icon:'steps',
      title:'The steps of this chart, one for each click'});
  }
