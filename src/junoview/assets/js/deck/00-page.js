/* ======================================================================
   deck/ is the presentation builder: one IIFE split into one file per
   fragment. Everything shares one closure (`pres`, `cur`, `mode`,
   `selAnnot` and several hundred functions), and ES modules are not an
   option because a rendered page is often opened from file://, where
   type="module" is blocked. assets.deck_js() concatenates the parts in the
   order named in assets/__init__.py.

   A part does not parse on its own, so an editor will underline the last
   brace of every file. tests/test_js_contract.py assembles the parts and
   parses the result, which is what ships.

   Boot order: all load-time execution runs from the boot sequence at the
   end of the assembled file, after every declaration and every `var`
   initialiser. Never add mid-file boot calls or sub-IIFEs that run logic
   at load: function declarations hoist but `var` initialisers do not, and
   a throw at load time silently kills everything below it. Sub-IIFEs that
   only wire listeners or build static menu DOM from values declared above
   them are fine. Anything that calls into app state belongs in the boot.

   Navigate by the section banners: grep "/* ----". The major regions, in
   order: page setup, ribbon, panes, data, editing, styles, content,
   arranging, extras, shell, files.
   ====================================================================== */
(function(){
  'use strict';
  var deckEl=document.getElementById('deck');
  if(!deckEl) return;
  var APP=window.SemApp||{mode:'static',shells:{},order:[],
    project:{presentations:[],recent:[]}};

  var $=function(s,r){return (r||document).querySelector(s);};
  var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s));};
  function esc(t){var d=document.createElement('div');d.textContent=(t==null?'':String(t));return d.innerHTML;}
  /* Two names in the order a person reads them, for sort(): "Talk 2" before
     "Talk 10", and a capital or an accent no reason to come first or last.
     Every list of files, folders, notes and styles is in this order, so the
     same ones stand in the same order wherever they are listed. */
  function nameCmp(a,b){
    var c=nameCmp.by||(nameCmp.by=new Intl.Collator(undefined,
      {numeric:true,sensitivity:'base'}));
    return c.compare(String(a),String(b));
  }
  /* A copy that shares nothing with what it copies but the text of its
     strings. It is what JSON.parse(JSON.stringify(o)) gives, value for
     value: what JSON leaves out is left out, and toJSON is asked the same
     way with the same key. It is made without writing the text out and
     reading it back, because a picture pasted into a slide is megabytes
     of string: a string cannot be changed, so the copy holds the same
     one. */
  function deep(o){
    function val(v,k){
      var t=typeof v,out,ks,i,n,x;
      if(t==='string') return v;
      if(v&&t==='object'&&typeof v.toJSON==='function'){
        v=v.toJSON(typeof k==='number'?String(k):k);t=typeof v;
        if(t==='string') return v;
      }
      if(t==='number') return isFinite(v)?(v||0):null;
      if(t==='boolean'||v===null) return v;
      if(t!=='object'){
        if(t==='bigint') throw new TypeError('a BigInt is not JSON');
        return undefined;
      }
      if(Array.isArray(v)){
        out=[];
        for(i=0,n=v.length;i<n;i++){
          x=val(v[i],i);out[i]=x===undefined?null:x;}
        return out;
      }
      x=Object.getPrototypeOf(v);
      if(x!==Object.prototype&&x!==null){
        if(v instanceof Number) return val(Number(v),k);
        if(v instanceof String) return String(v);
        if(v instanceof Boolean) return v.valueOf();
      }
      out={};ks=Object.keys(v);
      for(i=0,n=ks.length;i<n;i++){
        x=val(v[ks[i]],ks[i]);
        if(x===undefined) continue;
        /* (assigning this one name would set the copy's prototype) */
        if(ks[i]==='__proto__') Object.defineProperty(out,'__proto__',
          {value:x,writable:true,enumerable:true,configurable:true});
        else out[ks[i]]=x;
      }
      return out;
    }
    var c=val(o,'');
    if(c===undefined) throw new SyntaxError('"undefined" is not valid JSON');
    return c;
  }
  /* the chrome icon set. window.SemIcons is stamped into the page by
     branding.py (key -> the same <svg class="bic"> markup the template
     tokens expand to), so DOM built here wears the artwork the page
     already wears — no path data lives in this file. Soft on absence:
     a page without the map gets ''-icons, never a dead script. */
  function bic(k){return (window.SemIcons||{})[k]||'';}

  var stage=$('#deck-stage');
  /* layouts are just preset arrangements of cell frames (percent rects);
     every box on a slide is a "+ Cell" frame — movable and resizable */
  var PRESETS={
    full:[[3,4,94,91]],
    halves:[[2,7,47.5,86],[50.5,7,47.5,86]],
    rows:[[6,2,88,47],[6,51,88,47]],
    quarters:[[2,2,47.5,47],[50.5,2,47.5,47],
              [2,51,47.5,47],[50.5,51,47.5,47]]
  };
  /* the slide-template catalog: each layout is a list of typed slots,
     either notebook-card frames (k:'cell') or text boxes (k:'text', with a
     placeholder and size). A title slide is simply two text boxes. h on a
     text slot only draws the picker preview (the real box auto-sizes).
     A text slot's `style` says what it is (title, h1, h2, h3, body, small,
     caption: STYLE_DEFAULTS), so the outline, "apply to all headings", the
     standardiser and the pptx export can tell a heading from a bold
     sentence. The POSTER templates leave it unset: their type scale is the
     page's, not the 16:9 ladder's, so stamping built-in names on them
     would make every poster read as drift. */
  var LAYOUTS=[
    {id:'title',label:'Title',items:[
      {k:'text',x:12,y:33,w:76,h:16,text:'Presentation title',size:7.2,
        b:1,align:'center',style:'title'},
      /* the subtitle has its own built-in style, sized at its own number so
         the box is not drift as soon as it lands */
      {k:'text',x:12,y:55,w:76,h:8,text:'Subtitle',size:3.4,
        align:'center',style:'subtitle'}]},
    {id:'section',label:'Section',items:[
      {k:'text',x:8,y:41,w:84,h:18,text:'Section',size:7.2,b:1,
        align:'center',style:'title'}]},
    {id:'title-body',label:'Title + text',items:[
      {k:'text',x:6,y:6,w:88,h:12,text:'Title',size:5,b:1,style:'h1'},
      {k:'text',x:6,y:24,w:88,h:64,text:'Body text',size:3.9,
        style:'body'}]},
    {id:'full',label:'One panel',items:[
      {k:'cell',x:3,y:4,w:94,h:91}]},
    {id:'title-full',label:'Title + panel',items:[
      {k:'text',x:5,y:5,w:90,h:11,text:'Title',size:5,b:1,style:'h1'},
      {k:'cell',x:4,y:20,w:92,h:76}]},
    {id:'halves',label:'Two panels',items:[
      {k:'cell',x:2,y:7,w:47.5,h:86},{k:'cell',x:50.5,y:7,w:47.5,h:86}]},
    {id:'title-halves',label:'Title + two',items:[
      {k:'text',x:5,y:5,w:90,h:11,text:'Title',size:5,b:1,style:'h1'},
      {k:'cell',x:3,y:20,w:46.5,h:76},{k:'cell',x:50.5,y:20,w:46.5,h:76}]},
    {id:'rows',label:'Stacked',items:[
      {k:'cell',x:6,y:2,w:88,h:47},{k:'cell',x:6,y:51,w:88,h:47}]},
    {id:'title-rows',label:'Title + stack',items:[
      {k:'text',x:5,y:4,w:90,h:10,text:'Title',size:5,b:1,style:'h1'},
      {k:'cell',x:6,y:17,w:88,h:39},{k:'cell',x:6,y:58,w:88,h:39}]},
    {id:'quarters',label:'Four panels',items:[
      {k:'cell',x:2,y:2,w:47.5,h:47},{k:'cell',x:50.5,y:2,w:47.5,h:47},
      {k:'cell',x:2,y:51,w:47.5,h:47},{k:'cell',x:50.5,y:51,w:47.5,h:47}]},
    /* named for everything on them: both carry a title too */
    /* ...and a short name for the strip tile, as the posters have: the
       full name is three lines of 8px under a 16:9 icon that leaves room
       for one. The tooltip and the Design menu keep the full name. */
    {id:'text-cell',label:'Title + text + panel',short:'Text + panel',items:[
      {k:'text',x:5,y:5,w:90,h:11,text:'Title',size:5,b:1,style:'h1'},
      {k:'text',x:5,y:23,w:40,h:60,text:'Body text',size:3.9,style:'body'},
      {k:'cell',x:49,y:20,w:47,h:76}]},
    {id:'cell-text',label:'Title + panel + text',short:'Panel + text',items:[
      {k:'text',x:5,y:5,w:90,h:11,text:'Title',size:5,b:1,style:'h1'},
      {k:'cell',x:4,y:20,w:47,h:76},
      {k:'text',x:56,y:23,w:39,h:60,text:'Body text',size:3.9,
        style:'body'}]},
    {id:'cell-above',label:'Panel / text',items:[
      {k:'cell',x:4,y:4,w:92,h:62},
      {k:'text',x:6,y:70,w:88,h:26,text:'Body text',size:3.9,
        style:'body'}]},
    {id:'text-above',label:'Text / panel',items:[
      {k:'text',x:6,y:5,w:88,h:14,text:'Title',size:5,b:1,style:'h1'},
      {k:'cell',x:4,y:22,w:92,h:74}]},
    {id:'blank',label:'Blank',items:[]},
    /* ---- POSTER templates -------------------------------------------
       Modelled on what actually hangs in a conference poster hall: a title
       banner over authors/affiliation, numbered section headings (a reader
       walking past needs to know the reading order), prose for
       Introduction / Discussion / Conclusions and figure panels for
       Results, and a footer for references, funding and contact. The
       headings are real text boxes, so they are editable like anything
       else. `land:1` marks the templates shaped for a landscape page.
       Text `size` is a % of page height, so the landscape templates carry
       larger numbers for the same physical type size. ---- */
    {id:'poster-3col',label:'3 columns, classic',poster:1,short:'3 columns',
      scale:{title:3.1,subtitle:1.4,h1:2.3,h2:1.9,h3:1.6,body:1.35,small:1.1,
        caption:1.1},items:[
      /* a prompt that fits its own box: a longer one breaks onto a second
         line at this size and runs into the author line under it */
      {k:'text',x:3,y:1.4,w:94,h:3.6,
        text:'Your finding, in one line',size:3.1,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:5.4,w:84,h:2.2,
        text:'Author, Author, Institution, contact@institution.edu',
        size:1.4,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:9.2,w:29.7,h:2.6,text:'1. Introduction',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:2.5,y:12.4,w:29.7,h:13,
        text:'Why this matters, the question you asked, and what was '
          +'already known.',size:1.35,style:'body'},
      {k:'text',x:2.5,y:26.8,w:29.7,h:2.6,text:'2. Methods',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:2.5,y:30,w:29.7,h:10.5,
        text:'Data sources, processing and the analysis in brief.',
        size:1.35,style:'body'},
      {k:'cell',x:2.5,y:42,w:29.7,h:22},
      {k:'text',x:2.5,y:65.6,w:29.7,h:2.6,text:'3. Key numbers',
        size:1.9,b:1,style:'h2'},
      {k:'cell',x:2.5,y:68.8,w:29.7,h:22.8},
      {k:'text',x:35.15,y:9.2,w:29.7,h:2.6,text:'4. Results',
        size:1.9,b:1,style:'h2'},
      {k:'cell',x:35.15,y:12.4,w:29.7,h:37.5},
      {k:'cell',x:35.15,y:51.5,w:29.7,h:40.1},
      {k:'text',x:67.8,y:9.2,w:29.7,h:2.6,text:'5. More results',
        size:1.9,b:1,style:'h2'},
      {k:'cell',x:67.8,y:12.4,w:29.7,h:29},
      {k:'text',x:67.8,y:43,w:29.7,h:2.6,text:'6. Discussion',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:67.8,y:46.2,w:29.7,h:17.5,
        text:'What the results mean, and the caveats.',size:1.35,style:'body'},
      {k:'text',x:67.8,y:65.6,w:29.7,h:2.6,text:'7. Conclusions',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:67.8,y:68.8,w:29.7,h:22.8,
        text:'The take-home messages, as short bullets.',size:1.35,style:'body'},
      {k:'text',x:2.5,y:93.4,w:95,h:4.6,
        text:'References, funding, acknowledgements, '
          +'Code and data: github.com/…',size:1.1,style:'small'}]},
    {id:'poster-2col',label:'2 columns, wide figures',poster:1,short:'2 columns',
      scale:{title:3.3,subtitle:1.5,h1:2.5,h2:2.1,h3:1.7,body:1.5,small:1.2,
        caption:1.2},items:[
      {k:'text',x:3,y:1.4,w:94,h:3.8,text:'Poster title',size:3.3,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:5.6,w:84,h:2.2,
        text:'Author, Author, Institution',size:1.5,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:9.4,w:46,h:2.8,text:'1. Introduction',
        size:2.1,b:1,style:'h2'},
      {k:'text',x:2.5,y:12.8,w:46,h:14,
        text:'Motivation, the question, and the gap this fills.',
        size:1.5,style:'body'},
      {k:'text',x:2.5,y:28.2,w:46,h:2.8,text:'2. Methods',size:2.1,b:1,style:'h2'},
      {k:'text',x:2.5,y:31.6,w:46,h:12.5,
        text:'Data and analysis, in enough detail to be believed.',
        size:1.5,style:'body'},
      {k:'cell',x:2.5,y:45.6,w:46,h:24},
      {k:'text',x:2.5,y:71.4,w:46,h:2.8,text:'4. Take-home message',
        size:2.1,b:1,style:'h2'},
      {k:'text',x:2.5,y:74.8,w:46,h:15,
        text:'The one thing you want remembered.',size:1.7,b:1,style:'h3'},
      {k:'text',x:51.5,y:9.4,w:46,h:2.8,text:'3. Results',size:2.1,b:1,style:'h2'},
      {k:'cell',x:51.5,y:12.8,w:46,h:37},
      {k:'cell',x:51.5,y:51.2,w:46,h:38.6},
      {k:'text',x:2.5,y:92,w:95,h:5.5,
        text:'References, acknowledgements, contact@institution.edu',
        size:1.2,style:'small'}]},
    {id:'poster-fig',label:'Hero figure',poster:1,short:'Hero fig',
      scale:{title:3.1,subtitle:1.4,h1:2,h2:1.8,h3:1.6,body:1.35,small:1,
        caption:1.1},items:[
      {k:'text',x:3,y:1.4,w:94,h:3.6,text:'Poster title',size:3.1,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:5.4,w:84,h:2.2,
        text:'Author, Author, Institution',size:1.4,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:9.4,w:95,h:2.8,text:'Headline result',
        size:2,b:1,style:'h1'},
      {k:'cell',x:2.5,y:12.8,w:95,h:42},
      {k:'text',x:2.5,y:56.4,w:95,h:2.6,text:'Supporting evidence',
        size:1.8,b:1,style:'h2'},
      {k:'cell',x:2.5,y:59.8,w:29.7,h:22},
      {k:'cell',x:35.15,y:59.8,w:29.7,h:22},
      {k:'cell',x:67.8,y:59.8,w:29.7,h:22},
      {k:'text',x:2.5,y:83.6,w:46,h:2.6,text:'What it means',
        size:1.8,b:1,style:'h2'},
      {k:'text',x:2.5,y:86.8,w:46,h:8,
        text:'Interpretation and limitations.',size:1.35,style:'body'},
      {k:'text',x:51.5,y:83.6,w:46,h:2.6,text:'Methods in brief',
        size:1.8,b:1,style:'h2'},
      {k:'text',x:51.5,y:86.8,w:46,h:8,
        text:'Data, model, validation.',size:1.35,style:'body'},
      {k:'text',x:2.5,y:95.6,w:95,h:3.6,
        text:'References, contact@institution.edu',size:1,style:'small'}]},
    {id:'poster-flow',label:'Intro → results → conclusions',poster:1,
      short:'Flow',
      scale:{title:3.1,subtitle:1.4,h1:2.3,h2:1.9,h3:1.6,body:1.4,small:1,
        caption:1.1},
      items:[
      {k:'text',x:3,y:1.4,w:94,h:3.6,text:'Poster title',size:3.1,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:5.4,w:84,h:2.2,
        text:'Author, Author, Institution',size:1.4,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:9.4,w:95,h:2.6,text:'1. Introduction',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:2.5,y:12.6,w:95,h:7.5,
        text:'Motivation, question and data, in two or three sentences.',
        size:1.4,style:'body'},
      {k:'text',x:2.5,y:21.6,w:95,h:2.6,text:'2. Results',size:1.9,b:1,style:'h2'},
      {k:'cell',x:2.5,y:24.8,w:46,h:32},
      {k:'cell',x:51.5,y:24.8,w:46,h:32},
      {k:'cell',x:2.5,y:58.4,w:46,h:27},
      {k:'cell',x:51.5,y:58.4,w:46,h:27},
      {k:'text',x:2.5,y:87,w:95,h:2.6,text:'3. Conclusions',
        size:1.9,b:1,style:'h2'},
      {k:'text',x:2.5,y:90.2,w:95,h:6,
        text:'What it means, and what is next.',size:1.4,style:'body'},
      {k:'text',x:2.5,y:96.8,w:95,h:2.8,
        text:'References, acknowledgements, contact@institution.edu',
        size:1,style:'small'}]},
    {id:'poster-billboard',label:'Billboard, one big message',poster:1,
      short:'Billboard',
      scale:{title:2.6,subtitle:1.3,h1:4.6,h2:1.7,h3:1.45,body:1.25,small:1.05,
        caption:1.05},
      items:[
      {k:'text',x:3,y:1.6,w:94,h:3.2,text:'Poster title',size:2.6,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:5.2,w:84,h:2,
        text:'Author, Author, Institution',size:1.3,align:'center',style:'subtitle'},
      {k:'text',x:5,y:9.6,w:90,h:15,
        text:'The one sentence a passer-by should remember.',
        size:4.6,b:1,align:'center',style:'h1'},
      {k:'cell',x:5,y:26.5,w:90,h:37},
      {k:'text',x:2.5,y:66,w:29.7,h:2.6,text:'Why it matters',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:2.5,y:69.2,w:29.7,h:20,
        text:'The problem, in plain words.',size:1.25,style:'body'},
      {k:'text',x:35.15,y:66,w:29.7,h:2.6,text:'How we did it',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:35.15,y:69.2,w:29.7,h:20,
        text:'Data, method, validation.',size:1.25,style:'body'},
      {k:'text',x:67.8,y:66,w:29.7,h:2.6,text:'Detail & references',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:67.8,y:69.2,w:29.7,h:20,
        text:'Caveats, citations, funding.',size:1.25,style:'body'},
      {k:'text',x:2.5,y:91,w:95,h:3.4,
        text:'Paper, code and data: github.com/…, contact@institution.edu',
        size:1.05,align:'center',style:'small'}]},
    {id:'poster-4col',label:'4 columns, dense',poster:1,short:'4 columns',
      scale:{title:2.9,subtitle:1.3,h1:2.1,h2:1.7,h3:1.45,body:1.25,small:1.05,
        caption:1.05},items:[
      {k:'text',x:3,y:1.2,w:94,h:3.2,text:'Poster title',size:2.9,b:1,
        align:'center',style:'title'},
      {k:'text',x:8,y:4.9,w:84,h:2,
        text:'Author, Author, Institution',size:1.3,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:8.8,w:21.87,h:2.4,text:'1. Introduction',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:2.5,y:11.8,w:21.87,h:16,
        text:'Motivation and question.',size:1.25,style:'body'},
      {k:'text',x:2.5,y:29.2,w:21.87,h:2.4,text:'2. Methods',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:2.5,y:32.2,w:21.87,h:14,
        text:'Data and analysis.',size:1.25,style:'body'},
      {k:'cell',x:2.5,y:47.6,w:21.87,h:20},
      {k:'cell',x:2.5,y:69,w:21.87,h:22.5},
      {k:'text',x:26.87,y:8.8,w:21.87,h:2.4,text:'3. Results',
        size:1.7,b:1,style:'h2'},
      {k:'cell',x:26.87,y:11.8,w:21.87,h:26},
      {k:'cell',x:26.87,y:39.6,w:21.87,h:26},
      {k:'cell',x:26.87,y:67.4,w:21.87,h:24.1},
      {k:'text',x:51.25,y:8.8,w:21.87,h:2.4,text:'4. More results',
        size:1.7,b:1,style:'h2'},
      {k:'cell',x:51.25,y:11.8,w:21.87,h:26},
      {k:'cell',x:51.25,y:39.6,w:21.87,h:26},
      {k:'cell',x:51.25,y:67.4,w:21.87,h:24.1},
      {k:'text',x:75.62,y:8.8,w:21.87,h:2.4,text:'5. Discussion',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:75.62,y:11.8,w:21.87,h:24,
        text:'Interpretation and caveats.',size:1.25,style:'body'},
      {k:'text',x:75.62,y:37.2,w:21.87,h:2.4,text:'6. Conclusions',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:75.62,y:40.2,w:21.87,h:22,
        text:'The take-home messages.',size:1.25,style:'body'},
      {k:'text',x:75.62,y:63.8,w:21.87,h:2.4,text:'References',
        size:1.7,b:1,style:'h2'},
      {k:'text',x:75.62,y:66.8,w:21.87,h:24.7,
        text:'Citations and funding.',size:1.05,style:'small'},
      {k:'text',x:2.5,y:93,w:95,h:5,
        text:'Acknowledgements, contact@institution.edu',size:1.05,style:'small'}]},
    {id:'poster-land3',label:'Landscape, 3 columns',poster:1,
      short:'Land 3 col',
      scale:{title:4.4,subtitle:2,h1:3.2,h2:2.6,h3:2.2,body:1.85,small:1.5,
        caption:1.5},land:1,
      items:[
      {k:'text',x:2.5,y:2.2,w:95,h:6,text:'Poster title',size:4.4,b:1,
        align:'center',style:'title'},
      {k:'text',x:10,y:9,w:80,h:3.4,
        text:'Author, Author, Institution, contact@institution.edu',
        size:2,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:15.5,w:29.7,h:4,text:'1. Introduction',
        size:2.6,b:1,style:'h2'},
      {k:'text',x:2.5,y:20.5,w:29.7,h:20,
        text:'Motivation, the question, and what was already known.',
        size:1.85,style:'body'},
      {k:'text',x:2.5,y:42.5,w:29.7,h:4,text:'2. Methods',size:2.6,b:1,style:'h2'},
      {k:'text',x:2.5,y:47.5,w:29.7,h:16,
        text:'Data sources and analysis.',size:1.85,style:'body'},
      {k:'cell',x:2.5,y:65.5,w:29.7,h:22.5},
      {k:'text',x:35.15,y:15.5,w:29.7,h:4,text:'3. Results',
        size:2.6,b:1,style:'h2'},
      {k:'cell',x:35.15,y:20.5,w:29.7,h:32},
      {k:'cell',x:35.15,y:54.5,w:29.7,h:33.5},
      {k:'text',x:67.8,y:15.5,w:29.7,h:4,text:'4. Discussion',
        size:2.6,b:1,style:'h2'},
      {k:'text',x:67.8,y:20.5,w:29.7,h:23,
        text:'What the results mean, and the caveats.',size:1.85,style:'body'},
      {k:'text',x:67.8,y:45.5,w:29.7,h:4,text:'5. Conclusions',
        size:2.6,b:1,style:'h2'},
      {k:'text',x:67.8,y:50.5,w:29.7,h:37.5,
        text:'The take-home messages, as short bullets.',size:1.85,style:'body'},
      {k:'text',x:2.5,y:89.5,w:95,h:7,
        text:'References, funding. Code and data: github.com/…',
        size:1.5,style:'small'}]},
    {id:'poster-land-fig',label:'Landscape, hero and notes',poster:1,
      short:'Land hero',
      scale:{title:4.4,subtitle:1.9,h1:2.6,h2:2.4,h3:2.1,body:1.8,small:1.6,
        caption:1.6},
      land:1,items:[
      {k:'text',x:2.5,y:2.2,w:95,h:6,text:'Poster title',size:4.4,b:1,
        align:'center',style:'title'},
      {k:'text',x:10,y:9,w:80,h:3.2,
        text:'Author, Author, Institution',size:1.9,align:'center',style:'subtitle'},
      {k:'text',x:2.5,y:15.5,w:63,h:4,text:'Headline result',
        size:2.6,b:1,style:'h1'},
      {k:'cell',x:2.5,y:20.5,w:63,h:60},
      {k:'text',x:2.5,y:82,w:63,h:6.5,
        text:'What this figure shows, and the key numbers.',size:1.6,style:'small'},
      {k:'text',x:67.8,y:15.5,w:29.7,h:4,text:'Introduction',
        size:2.4,b:1,style:'h2'},
      {k:'text',x:67.8,y:20.5,w:29.7,h:22,
        text:'Motivation and question.',size:1.8,style:'body'},
      {k:'text',x:67.8,y:44,w:29.7,h:4,text:'Methods',size:2.4,b:1,style:'h2'},
      {k:'text',x:67.8,y:49,w:29.7,h:14,
        text:'Data and analysis.',size:1.8,style:'body'},
      {k:'text',x:67.8,y:64.5,w:29.7,h:4,text:'Conclusions',
        size:2.4,b:1,style:'h2'},
      {k:'text',x:67.8,y:69.5,w:29.7,h:19,
        text:'The take-home messages.',size:1.8,style:'body'},
      {k:'text',x:2.5,y:89.5,w:95,h:7,
        text:'References, acknowledgements, contact@institution.edu',
        size:1.6,style:'small'}]}
  ];
  var LAYOUTBYID={};
  LAYOUTS.forEach(function(l){LAYOUTBYID[l.id]=l;});
  /* apply a template to a slide: reposition the cards/text it already has
     into the template's slots (in order), fill empty slots with placeholders,
     and keep any free decorations (arrows/images/shapes) the user added. */
  /* the layout a new slide takes, remembered per project */
  /* A poster page keeps a choice of its own, or picking a poster layout
     would turn up on the next 16:9 slide. Its default is a poster layout,
     shaped like the page. */
  function newLayKey(){
    return 'jv-deck-newlay:'+(pageOf().poster?'poster:':'')+SCOPE;
  }
  /* a portrait poster starts on its own three columns; a wide page, big or
     small, is laid out as slides are */
  function newLayDefault(){
    var pg=pageOf();
    return pg.poster&&pg.aw<=pg.ah?'poster-3col':'cell-text';
  }
  /* The catalogue is the built-in table plus whatever this deck has made.
     It is one list, so a layout of your own is a layout in every sense:
     applyLayout stamps it, the picker draws it, and New slide remembers
     it. */
  function allLayouts(){
    var mine=(pres&&Array.isArray(pres.layouts))?pres.layouts:[];
    return LAYOUTS.concat(mine.filter(function(l){
      return l&&l.id&&Array.isArray(l.items);}));
  }
  function layoutById(id){
    var hit=null;
    allLayouts().forEach(function(l){if(!hit&&l.id===id) hit=l;});
    return hit;
  }
  /* ---- Slots that want a kind of thing ----
     A figure frame (k cell) may say what it is for with `want`: picture,
     logo, bg (a background picture, behind everything), table or chart. A
     text slot may have a role: 'footer' (a quiet placeholder) or 'num'
     (the slide's own number, {n}). Laying a slide out pairs its pictures,
     tables and charts with the slots for them, as its text and figures
     always were. An empty slot is a frame that says what goes in it, and a
     click puts it there. */
  var SLOT_WANT_SAY={picture:'Click to add a picture',
    logo:'Click to add your logo',bg:'Click to add a background picture',
    table:'Click to add a table',chart:'Click to add a chart'};
  function slotWantOf(it){
    var w=it&&it.k==='cell'&&it.want;
    return (w&&SLOT_WANT_SAY[w])?w:'';
  }
  /* what the slot that object `a` of slide `s` stands in is for, or '' */
  function slotWantAt(s,a){
    var l=a&&a.slot&&s&&s.lay?layoutById(s.lay):null,w='';
    ((l&&l.items)||[]).forEach(function(it,j){
      if(layoutSlotId(l,j)===a.slot) w=slotWantOf(it);});
    return w;
  }
  function slotRound(v){return Math.round(v*100)/100;}
  /* a picture, table or chart into a slot's rect. A picture keeps its
     shape, as large as fits and centred (a background fills the page and
     shows the picture's middle, as PowerPoint's Fill does); a table and a
     chart take the rect. */
  function slotFit(a,it,s){
    if(!a||!it) return;
    if(typeof a.anch!=='undefined') delete a.anch;
    var sw=+it.w||20,sh=(it.h!=null?+it.h:sw);
    if(a.k!=='image'){
      a.x=it.x;a.y=it.y;a.w=sw;if(it.h!=null||a.k==='chart') a.h=sh;
      return;
    }
    var pg=pageOf(s),PW=pg.mm[0],PH=pg.mm[1];
    var iw=+a.w||20,ih=+a.h||iw;
    var rImg=(iw*PW)/(ih*PH),rSlot=(sw*PW)/(sh*PH);
    if(it.want==='bg'&&!a.win&&!(a.crop&&a.crop.path)){
      var win={x:0,y:0,w:100,h:100};
      if(rImg>rSlot){win.w=slotRound(rSlot/rImg*100);win.x=slotRound((100-win.w)/2);}
      else{win.h=slotRound(rImg/rSlot*100);win.y=slotRound((100-win.h)/2);}
      if(win.w<99.9||win.h<99.9) a.win=win;
      a.x=it.x;a.y=it.y;a.w=sw;a.h=sh;
      return;
    }
    var w=sw,h=sh;
    if(rImg>rSlot) h=w*PW/(rImg*PH); else w=h*rImg*PH/PW;
    a.w=slotRound(w);a.h=slotRound(h);
    a.x=slotRound(it.x+(sw-w)/2);a.y=slotRound(it.y+(sh-h)/2);
  }
  /* the sizes a new poster's words are typed at, before a layout is
     chosen: the classic poster's, not a slide's */
  function posterScale(){return deep(layoutById('poster-3col').scale);}
  /* the figure captions a layout has no caption box for: each stays with
     its own figure (capAfter) instead of taking a heading's place.
     [{c: caption, f: figure, y: how far under the figure's foot, up: it
     stands over the figure}] */
  function capsRiding(annots,items){
    var room=(items||[]).filter(function(it){
      return it&&it.k==='text'&&it.style==='caption';}).length;
    return (annots||[]).filter(function(c){
      return c&&c.k==='text'&&c.capOf&&!c.ph&&!c.role;}).slice(room)
      .map(function(c){
        var f=(annots||[]).filter(function(x){
          return x&&x.cap===c.capOf;}).pop();
        if(!f) return null;
        var gap=(+c.y||0)-(+f.y||0)-(+f.h||0);
        return {c:c,f:f,y:gap>=0&&gap<12?gap:1,up:(+c.y||0)<(+f.y||0)};
      }).filter(Boolean);
  }
  /* a figure has been put in a slot: its caption goes with it, and the
     figure gives up the room, so the two stand inside the slot `it` */
  function capAfter(r,tall,it){
    var f=r.f,c=r.c,h=+f.h||0,y=+f.y||0;
    var foot=Math.min(98,(+it.y||0)+(+it.h||98));
    var over=r.up?tall-(y-(+it.y||0)):y+h+r.y+tall-foot;
    if(over>0&&h-over>8){
      if(f.k==='image'){
        var w=(+f.w||0)*(h-over)/h;
        f.x=slotRound(f.x+(f.w-w)/2);f.w=slotRound(w);
      }
      f.h=slotRound(h-over);
      if(r.up) f.y=slotRound(y+over);
    }
    c.x=f.x;c.w=Math.max(12,+f.w||0);
    c.y=slotRound(r.up?Math.max(1,f.y-tall)
      :f.y+(+f.h||0)+r.y);
    delete c.slot;delete c.anch;
  }
  function applyLayout(s,layout){
    if(!s||!layout) return;
    s.layout='blank';s.lay=layout.id;
    /* A poster template seeds the page's type scale. Its slots are stamped
       with the built-in names below, sized to the sheet. pres.scale is the
       one place those sizes live, read by styleDef under the deck's
       overrides, so the stamped boxes are not drift when the page is made
       and a style set keeps them so. */
    /* a second template does not re-scale the slides the first one made:
       one seed per deck, and a deck with nothing else on it takes the new
       one */
    if(layout.poster&&layout.scale&&(!pres.scale
       ||!(pres.slides||[]).some(function(x){
         return x&&x!==s&&(x.annots||[]).length;})))
      scaleSeed();
    /* a box typed at its style's size takes the new size of the style, or
       a title sized for a slide would cover the line under it */
    function scaleSeed(){
      var worn=(s.annots||[]).filter(function(a){
        var d=a.k==='text'&&!a.ph&&a.style&&styleDef(a.style);
        return d&&a.size===d.size;});
      pres.scale=deep(layout.scale);
      worn.forEach(function(a){a.size=styleDef(a.style).size;});
    }
    var old=s.annots||[];
    /* a locked object stays as it is and takes no slot (an empty one is
       not content: see below) */
    function stays(a){
      return pinned(a)&&!a.ph&&(a.k!=='cell'||!!a.ref);}
    var free=old.filter(function(a){return !stays(a);});
    var cells=free.filter(function(a){return a.k==='cell';});
    /* A placeholder is not content, so it is not carried over. Only typed
       boxes are content; an untouched hint such as "Subtitle" or "Body
       text" is dropped, and every slot of the new layout is born fresh
       below, the same rule the cells follow (a cell survives only with a
       ref). Otherwise a hint would be paired to the new layout's first
       slot with its old words, type, size and alignment, and surplus ones
       would stay at their old coordinates over the new panel. */
    /* a footer or a slide number is the layout's, not content */
    /* nor is a shape with words in it: it stays where it is */
    var rides=capsRiding(free,layout.items);
    var texts=free.filter(function(a){return a.k==='text'&&!a.ph&&!a.role
      &&!isShapeText(a)&&!rides.some(function(r){return r.c===a;});});
    /* a caption goes to a caption box when the layout has one */
    function textFor(it){
      var cap=it.style==='caption',k=-1;
      texts.some(function(t,i){
        var tied=!!t.capOf&&old.some(function(f){
          return f&&f.cap===t.capOf;});
        if(tied===cap) k=i;
        return k>=0;});
      if(k<0&&cap) k=0;
      return k<0?null:texts.splice(k,1)[0]||null;
    }
    var keep=old.filter(function(a){return stays(a)||a.k!=='cell'
      &&(a.k!=='text'||isShapeText(a));});
    /* ...and the slide's pictures, tables and charts, for the slots that
       want them, in the order they sit on the slide */
    var pools={pic:free.filter(function(a){return a.k==='image';}),
      table:free.filter(function(a){return a.k==='table';}),
      chart:free.filter(function(a){return a.k==='chart';})};
    var roles=free.filter(function(a){return a.k==='text'&&a.role;});
    var taken=new Set(),back=[];
    /* A figure panel takes what is left (a picture, a chart or a table the
       layout has no slot of its own for) once the notebook figures have
       theirs: "Title + panel" on a slide with a picture puts the picture
       in the panel. What the kinds' own slots will want is counted first,
       so a panel early in the layout cannot take the picture a later
       picture slot was made for. */
    var wantN={pic:0,table:0,chart:0},figN=0,panelN=0;
    (layout.items||[]).forEach(function(it){
      var w=slotWantOf(it);
      if(w) wantN[w==='table'?'table':(w==='chart'?'chart':'pic')]++;
      else if(it.k==='cell') panelN++;
    });
    cells.forEach(function(c){if(c.ref) figN++;});
    var spare=Math.max(0,panelN-figN);
    function panelTake(){
      var got=null;
      ['pic','chart','table'].some(function(k){
        var free=pools[k].filter(function(o){return !taken.has(o);});
        if(free.length>wantN[k]){got=free[0];return true;}
        return false;
      });
      return got;
    }
    var ci=0,next=[];
    /* a layout's master is worn by the slides made from it */
    if(layout.mast&&pres.masters&&pres.masters[layout.mast])
      s.mast=layout.mast;
    (layout.items||[]).forEach(function(it,j){
      /* which slot each box came from, so later changes to the layout
         reach it (layoutFlow) */
      var slot=layoutSlotId(layout,j);
      var want=slotWantOf(it);
      if(want){
        var pool=pools[want==='table'?'table':(want==='chart'?'chart':'pic')];
        var got=null;
        while(pool.length&&!got){var p0=pool.shift();if(!taken.has(p0)) got=p0;}
        var to=(want==='bg')?back:next;
        if(got){taken.add(got);slotFit(got,it,s);got.slot=slot;to.push(got);}
        else to.push(layoutSlotBox(it,slot,layout));
        return;
      }
      if(it.k==='text'&&it.role){
        /* a footer you typed goes to the new footer slot; the rest of
           what the old layout put down for a role is the old layout's */
        var rb=null;
        roles.forEach(function(r){
          if(!rb&&!taken.has(r)&&r.role===it.role&&!r.ph&&r.role==='footer')
            rb=r;});
        if(rb){taken.add(rb);rb.x=it.x;rb.y=it.y;rb.w=it.w;rb.slot=slot;
          delete rb.anch;
          next.push(rb);}
        else next.push(layoutSlotBox(it,slot,layout));
        return;
      }
      if(it.k==='cell'){
        if(spare>0&&!(cells[ci]&&cells[ci].ref)){
          var other=panelTake();
          if(other){
            spare--;taken.add(other);slotFit(other,it,s);other.slot=slot;
            next.push(other);return;
          }
        }
        var c=cells[ci++]||{k:'cell',ref:null};
        c.k='cell';c.x=it.x;c.y=it.y;c.w=it.w;c.h=it.h;c.slot=slot;
        delete c.want;   /* a figure panel, whatever it was for */
        delete c.anch;
        next.push(c);
      } else {
        var t=textFor(it);
        if(t){t.x=it.x;t.y=it.y;t.w=it.w;t.slot=slot;delete t.anch;
          /* a box that had nothing in it gets the slot's words as a
             placeholder, not as content, the same as a fresh one below.
             Without the flag the words would print. */
          if(!t.text){t.text=it.text||'Text';t.ph=phOf(layout,it);}
          next.push(t);
        } else {
          var nb={k:'text',x:it.x,y:it.y,w:it.w,
            /* no baked colour: the default lives in CSS so the page theme
               decides. A stamped '#ffffff' would make template text
               white-on-white on light posters. */
            text:it.text||'Text',size:it.size||2.8,
            bg:0,align:it.align||'left',b:it.b?1:0,
            /* A placeholder, not content. The words are the slot's own
               ("Title", "Body text") and remain its semantic label, but
               are not drawn on the slide or thumbnail: the box's outline
               shows its shape. One flag, set where a template's boxes are
               born, so every layout gets it. */
            ph:phOf(layout,it)};
          /* and what the slot says it is. Written straight onto the box
             rather than through applyStyleTo, which would overwrite the
             template's own size, align and weight with the style's
             defaults: the template's look wins and only the name is added.
             Guarded on the registry knowing the id, so a deck-authored
             layout cannot mint a type this deck has never heard of.
             The reuse branch above deliberately does not do this: it pairs
             old boxes to new slots by ordinal position, so stamping there
             would type a body paragraph as a Title merely because it came
             first. */
          /* ...and the style chosen for that slot, if any. A layout names
             the base type (title, h1, body), so a variation made and used
             everywhere would otherwise leave every new slide on the plain
             parent. pres.slot is the redirection, set on the type's own
             page in the Style system. */
          var sid=it.style;
          if(sid&&pres.slot&&pres.slot[sid]&&styleDef(pres.slot[sid]))
            sid=pres.slot[sid];
          if(sid&&styleDef(sid)) nb.style=sid;
          nb.slot=slot;
          next.push(nb);
        }
      }
    });
    /* don't lose placed cards / typed text beyond the template's slots */
    for(;ci<cells.length;ci++) if(cells[ci].ref) next.push(cells[ci]);
    texts.forEach(function(t){next.push(t);});
    rides.forEach(function(r){
      next.push(r.c);
      var at=(layout.items||[]).filter(function(it,j){
        return layoutSlotId(layout,j)===r.f.slot;})[0];
      if(at&&next.indexOf(r.f)>=0) capAfter(r,pageOf(s).poster?3:6,at);});
    /* a footer you typed stays where it was when the new layout has none;
       a placeholder footer and a slide number go with theirs */
    roles.forEach(function(r){
      if(!taken.has(r)&&r.role==='footer'&&!r.ph){delete r.slot;next.push(r);}});
    s.annots=back.concat(keep.filter(function(a){return !taken.has(a);}),
      next);
    retieAfter(s,old);   /* arrows come first now: their ties follow */
    if(!s.annots.length) delete s.annots;
  }
  /* ---- A layout's changes reach its slides ----
     A slot has an id (a layout of your own mints them; a built-in's slots
     are known by place), and a box a layout put down remembers it. Saving
     changes to a layout walks every slide laid out with it. A box still
     where the old slot was (the layout's, not yours) goes where the slot
     is now, and a placeholder takes the slot's words and type too. A box
     you moved keeps your place. A slot taken off the layout takes its
     placeholders with it and leaves anything typed where it is. A slot
     added comes to every slide as a placeholder. A slide from before slots
     had ids is matched by where its boxes stand. The layout's master goes
     on the slides that wore its old one. One Ctrl+Z undoes it all. */
  function layoutSlotId(layout,j){
    var it=(layout.items||[])[j];
    return (it&&it.id)?it.id:('i'+j);
  }
  function layoutSlotNear(a,it){
    function near(u,v){return Math.abs((+u||0)-(+v||0))<0.75;}
    if(!a||!it||(a.k==='text')!==(it.k==='text')) return false;
    /* a picture in a slot stands centred inside it, as large as its shape
       lets it (slotFit), so it is "where the slot put it" when it is that,
       not when it fills the rect */
    if(a.k==='image'&&it.k==='cell'){
      var f={k:'image',x:a.x,y:a.y,w:a.w,h:a.h,win:a.win};
      slotFit(f,it,pres.slides[cur]);
      return near(a.x,f.x)&&near(a.y,f.y)&&near(a.w,f.w)&&near(a.h,f.h);
    }
    return near(a.x,it.x)&&near(a.y,it.y)&&near(a.w,it.w)
      &&(a.k==='text'||near(a.h,it.h));
  }
  /* A placeholder's flag. 1: the slot's own name ("Title", "Body text"),
     a label never drawn, so an empty box shows nothing. 2: a prompt a
     poster's layout or a starting deck wrote for that box ("Why this
     matters..."), drawn faint while editing so each box says what it is
     for; never in the show, a print or an export. */
  function phOf(layout,it){
    return layout&&layout.poster&&it&&it.text?2:1;
  }
  function layoutSlotBox(it,slot,layout){
    if(it.k==='cell'){
      var fr={k:'cell',ref:null,x:it.x,y:it.y,w:it.w,h:it.h,slot:slot};
      if(slotWantOf(it)) fr.want=it.want;
      return fr;
    }
    var nb={k:'text',x:it.x,y:it.y,w:it.w,text:it.text||'Text',
      size:it.size||2.8,bg:0,align:it.align||'left',b:it.b?1:0,
      ph:phOf(layout,it),slot:slot};
    var sid=it.style;
    if(sid&&pres.slot&&pres.slot[sid]&&styleDef(pres.slot[sid]))
      sid=pres.slot[sid];
    if(sid&&styleDef(sid)) nb.style=sid;
    /* a footer is a placeholder like any slot; a slide number is real
       words: {n}, the slide's own number when it is drawn */
    if(it.role==='footer'||it.role==='num') nb.role=it.role;
    if(it.role==='num'){nb.text='{n}';delete nb.ph;}
    return nb;
  }
  function layoutFlow(layout,oldItems,oldMast){
    var oldIds={},newIds={},n=0;
    (oldItems||[]).forEach(function(it,j){
      oldIds[(it&&it.id)||('i'+j)]=it;});
    (layout.items||[]).forEach(function(it,j){
      newIds[layoutSlotId(layout,j)]=it;});
    (pres.slides||[]).forEach(function(s){
      /* (a part's slide names a layout of the part's: lk) */
      if(!s||s.lay!==layout.id||s.lk) return;
      var hit=false,have={},out=[];
      (s.annots||[]).forEach(function(a){
        if(!a){out.push(a);return;}
        var slot=a.slot;
        /* a slide from before slot ids: its box is the slot it stands on */
        if(!slot) Object.keys(oldIds).forEach(function(k){
          if(!slot&&!have[k]&&layoutSlotNear(a,oldIds[k])) slot=k;});
        if(!slot||!oldIds[slot]&&!newIds[slot]){out.push(a);return;}
        var was=oldIds[slot],now=newIds[slot];
        if(!now){
          hit=true;
          /* a placeholder goes with its slot: an empty one, or an empty
             figure frame */
          if(a.ph||(a.k==='cell'&&!a.ref)) return;
          delete a.slot;out.push(a);return;   /* words typed stay */
        }
        have[slot]=1;
        if(a.slot!==slot){a.slot=slot;hit=true;}
        if(!was||layoutSlotNear(a,was)){
          if(!layoutSlotNear(a,now)) hit=true;
          /* a picture, table or chart in a slot is fitted to it */
          if(a.k==='image'||a.k==='table'||a.k==='chart') slotFit(a,now,s);
          else {
          a.x=now.x;a.y=now.y;a.w=now.w;
          if(a.k==='cell'||now.h!=null) a.h=now.h;
          }
          if(a.k==='cell'){if(slotWantOf(now)) a.want=now.want;
            else delete a.want;}
          if(a.ph&&a.k==='text'){
            a.text=now.text||a.text;a.size=now.size||a.size;
            if(now.align) a.align=now.align;
            if(now.b) a.b=1; else delete a.b;
            var st=now.style;
            if(st&&pres.slot&&pres.slot[st]&&styleDef(pres.slot[st]))
              st=pres.slot[st];
            if(st&&styleDef(st)) a.style=st;
          }
        }
        out.push(a);
      });
      (layout.items||[]).forEach(function(it,j){
        var k=layoutSlotId(layout,j);
        if(have[k]||oldIds[k]) return;
        out.push(layoutSlotBox(it,k,layout));hit=true;
      });
      if(layout.mast!==oldMast&&(s.mast||'')===(oldMast||'')){
        if(layout.mast&&pres.masters&&pres.masters[layout.mast])
          s.mast=layout.mast;
        else delete s.mast;
        hit=true;
      }
      if(hit){s.annots=out;n++;}
    });
    return n;
  }
  function layIcon(layout){
    var ic=document.createElement('span');ic.className='layico2';
    /* a poster template previews at its own aspect — a landscape template
       drawn in a portrait box is unrecognisable */
    if(layout.poster)
      ic.style.aspectRatio=layout.land?'1189 / 841':'841 / 1189';
    (layout.items||[]).forEach(function(it){
      var b=document.createElement('span');
      /* a slot for a picture, a table or a chart looks like one */
      var wt=slotWantOf(it);
      b.className=(it.k==='text'?'li-text':'li-cell')
        +(wt?' li-'+(wt==='logo'||wt==='bg'?'picture':wt):'')
        +(it.role?' li-'+it.role:'');
      b.style.left=it.x+'%';b.style.top=it.y+'%';
      b.style.width=(it.w||20)+'%';b.style.height=(it.h||20)+'%';
      ic.appendChild(b);
    });
    return ic;
  }
  function renderLayoutPicker(){
    /* the same catalog renders twice: in the builder panel (create mode)
       and in the ribbon's Layouts dropdown (edit mode). A poster page is
       offered poster templates only and a slide page slide templates only.
       Within the poster family, the templates shaped like the current page
       come first. */
    var pg=pageOf();
    var isPoster=!!pg.poster;
    var land=pg.aw>pg.ah;
    var variant=(isPoster?'p':'s')+(land?'l':'p');
    ['#layout-row','#layout-menu-grid','#layout-strip']
      .forEach(function(sel){
      /* the family and how many layouts there are, so making one of your
         own makes the pickers draw again */
      /* ...and which layouts, not just how many. A count alone would let a
         deck opened after another with the same number of custom layouts
         keep the other deck's tiles (every deck's first layout is 'my1').
         The stamp is a signature of the custom layouts themselves, so any
         switch, load, undo or import that changes them redraws. */
      var stamp=variant+':'+((pres&&pres.layouts)||[]).map(function(l){
        return (l&&l.id)+'/'+(l&&l.label)+'/'+((l&&l.items)||[]).length;
      }).join(',');
      var row=$(sel); if(!row||row.dataset.built===stamp) return;
      row.dataset.built=stamp;row.innerHTML='';
      var list=allLayouts().filter(function(l){
        return !!l.poster===isPoster&&l.id!=='blank';});
      if(isPoster) list=list.slice().sort(function(a,b){
        return (!!a.land===land?0:1)-(!!b.land===land?0:1);});
      /* Blank goes first, and to both families. It carries no poster flag,
         so the family filter would otherwise drop it from posters, leaving
         no way to ask for an empty page. */
      var blank=null;
      LAYOUTS.forEach(function(l){if(l.id==='blank') blank=l;});
      if(blank) list=[blank].concat(list);
      /* A poster-size page is offered the slide layouts as well, so
         nothing a deck had goes missing when its page grows: a wide one
         (a big landscape page is a deck of slides as often as not) has the
         slide layouts first and the poster layouts after them; a portrait
         poster its own first. */
      var more=[],moreSays='';
      if(isPoster){
        var slides=allLayouts().filter(function(l){
          return !l.poster&&l.id!=='blank';});
        if(land){
          more=list.filter(function(l){return l.id!=='blank';});
          list=(blank?[blank]:[]).concat(slides);
          moreSays='Poster layouts';
        } else {more=slides;moreSays='Slide layouts';}
      }
      function head(words){
        var h=document.createElement('div');h.className='lay-sec';
        h.textContent=words;row.appendChild(h);
      }
      head(isPoster&&!land?'Poster layouts':'Slide layouts');
      list.concat(more).forEach(function(layout,i){
        if(more.length&&i===list.length) head(moreSays);
        var b=document.createElement('button');
        b.className='dbtn lay';b.dataset.lay=layout.id;b.type='button';
        b.title=layout.label;
        b.appendChild(layIcon(layout));
        var lb=document.createElement('span');lb.className='lay-lb';
        /* a strip tile is two short lines tall, and a poster's full name
           ("3 columns · classic") clips to its first word there. The tile
           takes the template's short name; the full one stays on the
           tooltip. */
        /* the Change layout grid's tiles are the strip's size, so they
           take the short name too; the builder panel keeps the full one */
        lb.textContent=(sel!=='#layout-row'&&layout.short)||layout.label;
        b.appendChild(lb);
        b.addEventListener('click',function(){
          /* with no page yet, make one rather than doing nothing: a layout
             button that silently ignores the click reads as broken */
          if(!pres.slides||!pres.slides.length){
            pres.slides=pres.slides||[];
            pres.slides.push(emptySlide());
            cur=0;
          }
          /* On Home, a tile makes a slide: the strip is the New slide
             gallery, and changing this slide's layout is the Design menu's
             job. */
          /* ...otherwise a tile chooses: it is highlighted as the layout
             the next New slide will use, and New slide adds it */
          if(sel==='#layout-strip'){
            lsSet(newLayKey(),layout.id);
            syncNewSlideMarks();
            return;
          }
          var s=pres.slides[cur]; if(!s) return;
          var had=(s.annots||[]).slice();
          applyLayout(s,layout);
          /* the fresh slots it made get the deck's animation rule for new
             slides, as New slide's do, in the same undo step */
          if(typeof animRuleFresh==='function') animRuleFresh(s,had);
          /* the next New slide takes this layout */
          lsSet(newLayKey(),layout.id);
          activePane=-1;markDirty();refresh();
          closeLayMenu();
        });
        row.appendChild(b);
      });
    });
      if(typeof syncSavedTiles==='function') syncSavedTiles();
    syncNewSlideMarks();
  }
  /* the strip lights the layout the next slide takes, not the one this
     slide wears. A saved layout is remembered as 'arr:<id>', by its id and
     not its index, or forgetting an earlier one would make the key point
     at the next tile along */
  function syncNewSlideMarks(){
    var dflt=newLayDefault();
    var key=lsGet(newLayKey())||dflt;
    var chosen=null,tiles=$$('#layout-strip .dbtn.lay');
    tiles.forEach(function(b){
      var on=b.classList.contains('lay-saved')
        ?(('arr:'+b.dataset.arrId)===key):(b.dataset.lay===key);
      b.setAttribute('aria-pressed',on?'true':'false');
      b.disabled=false;
      if(on) chosen=b;
    });
    /* A choice that no longer exists is the default. If the custom layout
       New slide was set to is deleted, the saved one forgotten, or a deck
       opened that never had this deck's 'my1', the key would name nothing:
       no tile lit and New slide adding a blank slide. The strip is the
       authority on what can be chosen, so a key it cannot light falls back
       to the default and is written back, so newVersion and the strip
       agree. Only once the strip has tiles to check against. */
    if(!chosen&&key!==dflt&&tiles.length){
      lsSet(newLayKey(),dflt);
      tiles.forEach(function(b){
        var on=!b.classList.contains('lay-saved')&&b.dataset.lay===dflt;
        b.setAttribute('aria-pressed',on?'true':'false');
        if(on) chosen=b;
      });
    }
    /* The button says which layout it will make. The default (Panel +
       text) sits in the strip's fourth row, out of sight behind the
       arrows, so on a fresh deck no visible tile is lit. New slide wears
       the chosen layout's name under its own, the way a chooser button
       wears its choice; the strip also scrolls the lit tile into view
       (stripMoreBoot's reveal). */
    var nb=$('#hm-newslide');
    if(nb){
      var val=nb.querySelector('.rbn-foldval');
      if(!val){
        val=document.createElement('span');val.className='rbn-foldval';
        nb.appendChild(val);
      }
      var lb=chosen?chosen.querySelector('.lay-lb'):null;
      var word=lb?lb.textContent.trim():'';
      val.textContent=word;val.hidden=!word;
      nb.classList.toggle('has-val',!!word);
      /* the whole name, for the rung that shortens the readout */
      nb.title='Add a slide'
        +(word?' laid out as '+word:' with the highlighted layout');
    }
  }
  /* a small button's readout: its current choice beside its word, in the
     readout face the tiles use (.rbn-foldval), created on first use. The
     title takes the whole name for the rung that shortens the readout. */
  function doorVal(sel,word,title){
    var b=$(sel); if(!b) return;
    var val=b.querySelector('.rbn-foldval');
    if(!val){
      val=document.createElement('span');val.className='rbn-foldval';
      b.appendChild(val);
    }
    val.textContent=word||'';val.hidden=!word;
    b.classList.toggle('has-val',!!word);
    if(typeof title==='function') b.title=title(word||'');
  }
  /* the ribbon's Layouts / Page dropdowns: open one, the other closes.
     The catalog is offered from two places now — Design ▸ Layouts and
     Home ▸ Layout — so picking from either has to shut both. */
  function closeLayMenu(){
    [['#lay-menu','#lay-btn']]
      .forEach(function(p){
        var lm=$(p[0]),lb=$(p[1]);
        if(lm&&!lm.hidden){overlayHide(lm);
          if(lb) lb.setAttribute('aria-expanded','false');}
      });
  }
  /* the page size is a strip of tiles; nothing to close */
  function closePageMenu(){}
  /* ---- Page size: slides or a poster ----
     One builder for both. The page is a preset; a poster is just a big
     page. A slide can name its own (s.page) and every other slide wears
     the deck's (pres.page). ---- */
  var PAGE_PRESETS=[
    {id:'16x9',label:'Slides 16:9',aw:16,ah:9,mm:[339,191]},
    /* a 16:10 projector's page, PowerPoint's own size for one */
    {id:'16x10',label:'Slides 16:10',aw:16,ah:10,mm:[254,158.75]},
    {id:'4x3',label:'Slides 4:3',aw:4,ah:3,mm:[254,190.5]},
    {id:'a4p',label:'A4 portrait',aw:210,ah:297,mm:[210,297]},
    {id:'a4l',label:'A4 landscape',aw:297,ah:210,mm:[297,210]},
    /* US Letter, the usual page of a Word file from the US */
    {id:'ltp',label:'Letter portrait',aw:215.9,ah:279.4,mm:[215.9,279.4]},
    {id:'ltl',label:'Letter landscape',aw:279.4,ah:215.9,mm:[279.4,215.9]},
    /* poster:1 = "this is a poster" — it selects the poster template
       family. A4 is a page, not a poster. */
    {id:'a1p',label:'Poster A1 portrait',aw:594,ah:841,mm:[594,841],
      poster:1},
    {id:'a1l',label:'Poster A1 landscape',aw:841,ah:594,mm:[841,594],
      poster:1},
    {id:'a0p',label:'Poster A0 portrait',aw:841,ah:1189,mm:[841,1189],
      poster:1},
    {id:'a0l',label:'Poster A0 landscape',aw:1189,ah:841,mm:[1189,841],
      poster:1}];
  /* A size of your own is its own id, "c250x125": millimetres, to a tenth,
     from 25 to 1422 (56 inches, the widest PowerPoint opens). One object
     per id, as a preset is one. */
  var PAGE_OWN={};
  var PAGE_OWN_MIN=25;
  var PAGE_OWN_MAX=1422;
  function pageOwnId(w,h){
    function r(v){return Math.round(Math.max(PAGE_OWN_MIN,
      Math.min(PAGE_OWN_MAX,+v||0))*10)/10;}
    return 'c'+r(w)+'x'+r(h);
  }
  function pageOwn(id){
    var m=/^c(\d{1,4}(?:\.\d)?)x(\d{1,4}(?:\.\d)?)$/.exec(String(id||''));
    if(!m) return null;
    var w=+m[1],h=+m[2];
    if(!(w>=PAGE_OWN_MIN&&w<=PAGE_OWN_MAX&&h>=PAGE_OWN_MIN&&h<=PAGE_OWN_MAX))
      return null;
    return PAGE_OWN[id]||(PAGE_OWN[id]={id:id,own:1,aw:w,ah:h,mm:[w,h],
      label:w+' \u00d7 '+h+' mm',poster:Math.max(w,h)>=500?1:0});
  }
  function pageById(id){
    for(var i=0;i<PAGE_PRESETS.length;i++)
      if(PAGE_PRESETS[i].id===id) return PAGE_PRESETS[i];
    return pageOwn(id)||PAGE_PRESETS[0];
  }
  /* keeps everything on a slide in shape on a page of another proportion:
     scaled evenly to fit, in the middle, its words with it. A slide's own
     percentages would put each thing where it was and stretch what is
     between, which is what a change of size does by itself. */
  function pageRefit(s,from,to){
    var A=from.aw/from.ah,B=to.aw/to.ah,ky=Math.min(B/A,1),kx=ky*A/B;
    var ox=(1-kx)*50,oy=(1-ky)*50;
    function X(v){return Math.round((ox+v*kx)*1000)/1000;}
    function Y(v){return Math.round((oy+v*ky)*1000)/1000;}
    function R(v,k){return Math.round(v*k*1000)/1000;}
    (s.annots||[]).forEach(function(a){
      if(!a) return;
      if(stpHas(a)&&chsOf(a).length) stpEvery(a,one); else one(a);
    });
    function one(a){
      if(typeof a.sw==='number') a.sw=Math.max(0.5,R(a.sw,ky));
      if(a.k==='arrow'){
        a.x1=X(a.x1);a.x2=X(a.x2);a.y1=Y(a.y1);a.y2=Y(a.y2);
        if(Array.isArray(a.mid)) a.mid=a.mid.map(function(q){
          return [X(q[0]),Y(q[1])].concat(q.slice(2));});
        return;
      }
      var tl=anchorPos(a,a.w,a.h);
      if(a.w!=null) a.w=R(a.w,kx);
      if(a.h!=null) a.h=R(a.h,ky);
      if(a.fh) a.fh=R(a.fh,ky);
      if(typeof a.size==='number') a.size=Math.round(a.size*ky*100)/100;
      anchorSet(a,X(tl.x),Y(tl.y),a.w,a.h);
    }
  }
  /* a size picked: every slide it reaches, and an offer to keep what is
     on them in shape when their proportion changed */
  function pagePick(id){
    var sl=pres.slides||[],was=sl.map(function(s){return pageOf(s);});
    pageSet(id);
    /* the scale was the poster sheet's; with no poster page left the
       slides take the built-in ladder back */
    if(!sl.some(function(s){return pageOf(s).poster;})) delete pres.scale;
    deckZoom=0;
    markDirty();applyPage();refresh();
    var odd=[];
    sl.forEach(function(s,i){
      var a=was[i],b=pageOf(s);
      if(a===b||Math.abs(a.aw/a.ah-b.aw/b.ah)<0.01) return;
      if(s&&(s.annots||[]).length) odd.push([s,a,b]);
    });
    if(!odd.length) return;
    toastUndo('Page size: '+pageById(id).label,'Scale what is on the slide'
      +(odd.length===1?'':'s')+' to fit',function(){
        odd.forEach(function(o){pageRefit(o[0],o[1],o[2]);});
        markDirty();refresh();
        toast('Scaled to fit');
      },9000);
  }
  /* Custom size...: width and height, in the unit you think in */
  var PAGE_UNITS=[['mm','millimetres',1],['cm','centimetres',10],
    ['in','inches',25.4],['px','pixels (96 to the inch)',25.4/96]];
  function pageOwnAsk(){
    var pg=pageOf(),u=lsGet('junoview:page-unit')||'mm';
    var unit=PAGE_UNITS.filter(function(x){return x[0]===u;})[0]||PAGE_UNITS[0];
    function show(v){return Math.round(v/unit[2]*100)/100;}
    askText({title:'Custom size',rows:[
      {k:'w',label:'Width',type:'number',value:show(pg.mm[0]),min:0.1,step:0.1},
      {k:'h',label:'Height',type:'number',value:show(pg.mm[1]),min:0.1,step:0.1},
      {k:'u',label:'In',type:'select',value:unit[0],
        options:PAGE_UNITS.map(function(x){return [x[0],x[1]];})}],
      ok:'Use this size'},function(v){
      if(!v) return;
      var k=(PAGE_UNITS.filter(function(x){return x[0]===v.u;})[0]||unit)[2];
      var w=+v.w*k,h=+v.h*k;
      if(!(w>=PAGE_OWN_MIN-0.05&&w<=PAGE_OWN_MAX+0.05
           &&h>=PAGE_OWN_MIN-0.05&&h<=PAGE_OWN_MAX+0.05)){
        toast('A page must be 25 to 1422 mm (1 to 56 in) each way',
          7000);
        return;
      }
      lsSet('junoview:page-unit',v.u,true);
      pagePick(pageOwnId(w,h));
    });
  }
  /* The page of a slide, the one on screen when none is named. Every sum
     in the editor that reads the page reads the slide you are on, so what
     only needed `cur` set already follows; a thumbnail or an export of
     another slide says which. */
  function pageOf(s){
    /* while a board is exported, its page is the whole board */
    if(typeof sbExportPg!=='undefined'&&sbExportPg) return sbExportPg;
    if(!s&&pres&&pres.slides) s=pres.slides[cur];
    return pageById((s&&s.page)||(pres&&pres.page));
  }
  /* Page size acts on the slide you are on or on every slide, and the
     button beside the tiles says which. A deck of 16:9 slides starts on
     every slide, a poster on this one, and a choice holds for the deck it
     was made in. */
  var pageScopeOf=null,pageScopeIs='';
  function pageScope(){
    if(pageScopeOf===pres&&pageScopeIs) return pageScopeIs;
    var d=(pres.slides||[]).some(function(s){return s&&s.page;});
    return (d||pageOf().poster)?'slide':'all';
  }
  function pageScopeSet(v){pageScopeOf=pres;pageScopeIs=v;}
  function pageScopeSync(){
    var b=$('#page-scope'); if(!b) return;
    var one=pageScope()==='slide';
    /* on a page alone there is nothing to choose */
    b.hidden=((pres&&pres.slides)||[]).length<2;
    var t=b.querySelector('span');
    if(t) t.textContent=one?'This slide':'Every slide';
    b.setAttribute('aria-pressed',one.toString());
    b.title=one
      ?'The page size is for this slide only. Click for every slide'
      :'The page size is for every slide. Click for this slide only';
  }
  /* The deck's page stays the one the slides share: a size every slide
     has is the deck's, and a slide stores one only when it differs. */
  function pageSet(id){
    var sl=pres.slides||[],mine=sl[cur];
    if(pageScope()==='slide'&&sl.length>1&&mine){
      mine.page=id;
      if(!sl.every(function(s){return s&&(s.page||pres.page||'16x9')===id;})){
        sl.forEach(function(s){
          if(s&&s.page===(pres.page||'16x9')) delete s.page;});
        return;
      }
    }
    sl.forEach(function(s){if(s) delete s.page;});
    if(id==='16x9') delete pres.page; else pres.page=id;
  }
  var deckZoom=0;               /* 0 = fit-to-window */
  /* Cross-slide alignment aid. Each source slide goes through the same
     renderer as the live page, in view mode and inside an inert layer.
     That keeps anchors, auto-height text, rotations, arrows, crops and
     figures honest; Show as chooses outlines or real translucent
     content. */
  var otherSlidesOn=false;
  var GHOST_COL=['#55b7ff','#f0a848','#a586e8','#46a892','#e0a5c6',
    '#39a9c0','#ff6b57','#7fd7c0'];
  /* Which slides, and what on them, for the overlay. Which slides is this
     session's (a range means something only in the deck it was set in).
     What to show, and outlines or faint copies, are this browser's, as the
     other view switches are. Read when drawn, never at load. */
  var OVL_KINDS=[['head','Headings'],['text','Text'],
    ['fig','Figures and pictures'],['table','Tables'],
    ['shape','Shapes and lines']];
  var OVL_KEY='junoview:deck:overlay';
  var ovlWhich={mode:'all',from:1,to:0,sec:''};
  function ovlPrefs(){
    var o=null;
    try{o=JSON.parse(lsGet(OVL_KEY)||'null');}catch(e){o=null;}
    var off=(o&&Array.isArray(o.off))?o.off:[],kinds={};
    OVL_KINDS.forEach(function(k){kinds[k[0]]=off.indexOf(k[0])<0;});
    return {kinds:kinds,as:(o&&o.as==='copies')?'copies':'outlines'};
  }
  function ovlPrefsSet(p){
    var off=OVL_KINDS.map(function(k){return k[0];})
      .filter(function(k){return !p.kinds[k];});
    lsSet(OVL_KEY,JSON.stringify({off:off,as:p.as}),true);
  }
  /* what kind of thing an object is, as the options name them */
  function ovlKindOf(a){
    if(!a) return 'fig';
    if(a.k==='text') return (a.style&&typeof isHeadingStyle==='function'
      &&isHeadingStyle(a.style))?'head':'text';
    if(a.k==='code') return 'text';   /* words, as a reader sees them */
    if(a.k==='table') return 'table';
    if(a.k==='rect'||a.k==='arrow'||a.k==='draw') return 'shape';
    return 'fig';
  }
  /* the slides drawn over slide `at` of `n`, in order; pure. secOf(i) is
     slide i's section id, '' for none; noOf(i) the number the strip shows
     for it (a version of a slide is not counted, so a range "slides 5 to
     7" is the strip's 5 to 7), i+1 without one */
  function ovlPick(n,at,w,secOf,noOf){
    var out=[],lo=Math.min(w.from,w.to),hi=Math.max(w.from,w.to);
    for(var i=0;i<n;i++){
      if(i===at) continue;
      var k=noOf?noOf(i):i+1;
      if(w.mode==='near'&&Math.abs(i-at)!==1) continue;
      if(w.mode==='range'&&(k<lo||k>hi)) continue;
      if(w.mode==='sec'&&secOf(i)!==w.sec) continue;
      out.push(i);
    }
    return out;
  }
  function ovlSecOf(i){
    var s=(pres.slides||[])[i];
    return (s&&s.sec)||'';
  }
  /* Which slides are drawn over this one, said once. Nothing is drawn over
     the slide itself to say it (a "Slide N" label per ghost would stack,
     and N would count every version of a slide). The overlay's options say
     it, in the strip's numbers. */
  var ovlDrawn=[];
  function ovlNums(ns){
    var parts=[],i=0;
    while(i<ns.length){
      var j=i;
      while(j+1<ns.length&&ns[j+1]===ns[j]+1) j++;
      if(j-i>=2) parts.push(ns[i]+' to '+ns[j]);
      else for(var q=i;q<=j;q++) parts.push(String(ns[q]));
      i=j+1;
    }
    return parts.length>1?parts.slice(0,-1).join(', ')+' and '
      +parts[parts.length-1]:(parts[0]||'');
  }
  /* '' while the overlay is off: the line is not there then */
  function ovlNowSay(){
    var no=(typeof slideNo==='function')?slideNo:function(i){return i+1;};
    if(!otherSlidesOn) return '';
    var ns=[];
    ovlDrawn.forEach(function(si){var k=no(si);if(ns.indexOf(k)<0) ns.push(k);});
    ns.sort(function(a,b){return a-b;});
    var here='slide '+no(cur);
    if(!ns.length) return 'Nothing to draw over '+here+'.';
    return 'Drawn over '+here+': '+(ns.length===1?'slide ':'slides ')
      +ovlNums(ns)+'.';
  }
  function ovlNowSync(){
    var e=document.querySelector('#vw-other-panel .ovl-now');
    if(e){e.textContent=ovlNowSay();e.hidden=!e.textContent;}
  }
  function syncOtherSlideGhosts(){
    var page=stage&&stage.querySelector('.slide');
    if(!page) return;
    var old=page.querySelector('.deck-ghost-layer');
    if(old) old.remove();
    ovlDrawn=[];
    if(!otherSlidesOn||mode!=='edit'){ovlNowSync();return;}
    var layer=document.createElement('div');
    layer.className='deck-ghost-layer';
    var pf=ovlPrefs(),slides=pres.slides||[];
    ovlPick(slides.length,cur,ovlWhich,ovlSecOf,
      typeof slideNo==='function'?slideNo:null).forEach(function(si){
      /* a kind that is not asked for is hidden in the copy, not taken
         out of it: an arrow tied to a box finds it by its place in the
         list (tiedRect), and a hidden box is one it lets go of */
      var sl=deep(slides[si]),shows=0;
      (sl.annots||[]).forEach(function(a){
        if(!a) return;
        if(!pf.kinds[ovlKindOf(a)]) a.hide=true;
        else if(!a.hide) shows++;
      });
      if(!shows) return;
      var gl=document.createElement('div');
      gl.className='deck-ghost-slide'+(pf.as==='copies'?' is-content':'');
      gl.dataset.slide='Slide '+slideNo(si);
      gl.style.setProperty('--ghost',GHOST_COL[si%GHOST_COL.length]);
      /* ...and with nothing selected. renderAnnots keys `sel` on the
         global selAnnot whichever slide it is drawing, so the ghost of
         every other slide would put the selection frame on its item at the
         same index. A ghost is a picture of a slide nobody is editing, so
         it is drawn the way the live layer draws a slide with no
         selection, and the selection is handed back with the mode. */
      var before=mode,selWas=selAnnot,setWas=selSet;
      try{mode='view';selAnnot=null;selSet=[];renderAnnots(gl,sl);}
      finally{mode=before;selAnnot=selWas;selSet=setWas;}
      /* The renderer quite rightly gives live controls identities. Ghosts
         are pictures of those controls, never a second set of them. */
      $$('[id],[contenteditable],[data-idx]',gl).forEach(function(n){
        n.removeAttribute('id');n.removeAttribute('contenteditable');
        n.removeAttribute('data-idx');
      });
      layer.appendChild(gl);
      ovlDrawn.push(si);
    });
    page.appendChild(layer);
    ovlNowSync();
  }
  function toggleOtherSlides(){
    otherSlidesOn=!otherSlidesOn;
    syncOtherSlideGhosts();
    if(typeof syncViewBtns==='function') syncViewBtns();
  }
  /* ---- Overlay options ----
     Under the overlay's own button. They are set once and left, so they
     are a panel and not a row: which slides, what on them, and outlines or
     faint copies. A change shows at once and turns the overlay on. The
     panel is rebuilt each time it opens, so it names this deck's slides
     and sections. Changes come by `change` and `input`, never keydown,
     because an overlay's own capture listener has the keys first. ---- */
  function ovlApply(){
    if(!otherSlidesOn) otherSlidesOn=true;
    syncOtherSlideGhosts();
    if(typeof syncViewBtns==='function') syncViewBtns();
  }
  function ovlPanelBuild(m){
    m.innerHTML='';
    /* the strip's count: a version of a slide is not one */
    var n=(typeof slideCount==='function')?slideCount()
      :(pres.slides||[]).length,pf=ovlPrefs(),secs=[];
    (pres.slides||[]).forEach(function(s){
      var id=s&&s.sec;
      if(id&&secs.indexOf(id)<0) secs.push(id);});
    if(!ovlWhich.to){ovlWhich.from=1;ovlWhich.to=Math.max(1,n);}
    ovlWhich.from=Math.min(Math.max(1,ovlWhich.from),Math.max(1,n));
    ovlWhich.to=Math.min(Math.max(1,ovlWhich.to),Math.max(1,n));
    if(ovlWhich.mode==='sec'&&secs.indexOf(ovlWhich.sec)<0)
      ovlWhich.mode='all';
    if(!ovlWhich.sec&&secs.length) ovlWhich.sec=secs[0];
    function row(kind,name,val,on,words){
      var l=document.createElement('label');l.className='ovl-opt';
      var i=document.createElement('input');i.type=kind;i.name=name;
      i.value=val;i.checked=!!on;l.appendChild(i);
      var t=document.createElement('span');t.textContent=words;
      l.appendChild(t);
      m.appendChild(l);
      return {l:l,i:i};
    }
    function num(v,label){
      var i=document.createElement('input');i.type='number';
      i.className='ovl-num';i.min='1';i.max=String(Math.max(1,n));
      i.value=String(v);i.setAttribute('aria-label',label);
      return i;
    }
    var now=document.createElement('p');now.className='ovl-now';
    now.setAttribute('role','status');now.textContent=ovlNowSay();
    now.hidden=!now.textContent;
    m.appendChild(now);
    menuHead(m,'Which slides');
    var picks=[];
    picks.push(row('radio','ovl-which','all',ovlWhich.mode==='all',
      'All the other slides'));
    picks.push(row('radio','ovl-which','near',ovlWhich.mode==='near',
      'The slides either side'));
    var rg=row('radio','ovl-which','range',ovlWhich.mode==='range',
      'Slides');
    var fromI=num(ovlWhich.from,'From slide'),toI=num(ovlWhich.to,'To slide');
    var andT=document.createElement('span');andT.textContent='to';
    rg.l.appendChild(fromI);rg.l.appendChild(andT);rg.l.appendChild(toI);
    picks.push(rg);
    var secSel=null;
    if(secs.length){
      var sr=row('radio','ovl-which','sec',ovlWhich.mode==='sec',
        'The section');
      secSel=document.createElement('select');secSel.className='ovl-sec';
      secSel.setAttribute('aria-label','Section');
      secs.forEach(function(id){
        var o=document.createElement('option');o.value=id;
        o.textContent=(typeof secName==='function'?secName(id):id)||id;
        if(id===ovlWhich.sec) o.selected=true;
        secSel.appendChild(o);});
      sr.l.appendChild(secSel);
      picks.push(sr);
    }
    menuHead(m,'What to show');
    var kinds=document.createElement('div');kinds.className='ovl-kinds';
    m.appendChild(kinds);
    var boxes=OVL_KINDS.map(function(k){
      var r=row('checkbox','ovl-kind',k[0],pf.kinds[k[0]],k[1]);
      kinds.appendChild(r.l);
      return r.i;
    });
    menuHead(m,'Show as');
    row('radio','ovl-as','outlines',pf.as==='outlines','Outlines');
    var asC=row('radio','ovl-as','copies',pf.as==='copies','Faint copies');
    function read(){
      picks.forEach(function(p){if(p.i.checked) ovlWhich.mode=p.i.value;});
      ovlWhich.from=Math.min(Math.max(1,parseInt(fromI.value,10)||1),
        Math.max(1,n));
      ovlWhich.to=Math.min(Math.max(1,parseInt(toI.value,10)||1),
        Math.max(1,n));
      if(secSel) ovlWhich.sec=secSel.value;
      var p={kinds:{},as:asC.i.checked?'copies':'outlines'};
      OVL_KINDS.forEach(function(k,j){p.kinds[k[0]]=boxes[j].checked;});
      ovlPrefsSet(p);
      ovlApply();
    }
    /* typing a number or choosing a section picks its row too */
    function pick(r){return function(){r.i.checked=true;read();};}
    fromI.addEventListener('input',pick(rg));
    toI.addEventListener('input',pick(rg));
    if(secSel) secSel.addEventListener('change',pick(picks[picks.length-1]));
    m.addEventListener('change',function(e){
      if(e.target!==secSel) read();});
    /* a click inside is the panel's: the ribbon's own outside-click
       never sees it */
    m.addEventListener('click',function(e){e.stopPropagation();});
  }
  function ovlPanelOpen(){
    var m=$('#vw-other-panel'),btn=$('#vw-other-opts');
    if(!m||!btn) return;
    if(!m.hidden){overlayHide(m);return;}
    ovlPanelBuild(m);
    overlayShow(btn,m);
    floatMenu(btn,m);
  }
  /* ---- The page's own background ----
     A light page also flips .page-light, which recolours the default text
     and frame chrome. Explicit per-item colours are never touched. ---- */
  /* ---- The background palette ----
     These are picked as presentation grounds. The darks sit around 8-12%
     lightness with a little colour in them, because a flat neutral reads
     as "no background" while a tinted one reads as a decision. The lights
     are off-white rather than white, except White itself, which stays
     because a print shop wants exactly #ffffff. There is no pure black,
     which on a projector crushes dark figures into the background. The two
     gradients are kept subtle so the background does not compete with the
     figure on top. Each entry carries its own `light` flag rather than
     making pageIsLight parse it: a gradient has no single colour to
     measure, and guessing wrong flips every default text colour on the
     page. ---- */
  var PAGE_BGS=[
    ['#0b141d','Ink',0],
    ['#12171c','Charcoal',0],
    ['#0c1a2e','Midnight',0],
    ['#0f1c18','Pine',0],
    ['#181423','Plum',0],
    ['linear-gradient(165deg,#16243a 0%,#0a1017 100%)','Dusk',0],
    ['#ffffff','White (print)',1],
    ['#f8f6f1','Paper',1],
    ['#f1f5f9','Mist',1],
    ['#f4efe6','Sand',1],
    ['linear-gradient(165deg,#ffffff 0%,#e7edf3 100%)','Dawn',1]
  ];
  var PAGE_BG_LIGHT={};
  PAGE_BGS.forEach(function(q){PAGE_BG_LIGHT[q[0]]=!!q[2];});
  function pageIsLight(bg){
    var v=String(tokVal(bg)||'').trim();
    if(PAGE_BG_LIGHT.hasOwnProperty(v)) return PAGE_BG_LIGHT[v];
    var m=/^#?([0-9a-f]{6})$/i.exec(v);
    if(!m) return false;
    var n=parseInt(m[1],16);
    return (0.2126*((n>>16)&255)+0.7152*((n>>8)&255)
      +0.0722*(n&255))/255>0.55;
  }
  /* a gradient has no single colour, and the .pptx and the PDF both want
     one - take the first stop, which is the end the eye lands on */
  function bgSolid(bg){
    var v=String(tokVal(bg)||'').trim();
    if(v.indexOf('gradient')<0) return v;
    var m=/#([0-9a-f]{3,8})/i.exec(v);
    return m?('#'+m[1]):'#0b141d';
  }
  /* One chip builder, used by the per-slide menu and by the deck-wide
     default - so the two can never drift apart */
  function bgChips(host,current,onPick,withAuto){
    if(withAuto){
      var auto=document.createElement('button');
      auto.className='sh-opt bg-auto';auto.textContent='Auto';
      auto.title='Match the presentation background';
      auto.setAttribute('aria-pressed',(!current).toString());
      auto.addEventListener('click',function(e){
        e.stopPropagation();onPick('');});
      host.appendChild(auto);
    }
    PAGE_BGS.forEach(function(q){
      var b=document.createElement('button');
      b.className='sh-opt bg-chip'+(q[2]?' is-light':'');
      b.title=q[1];
      b.style.background=q[0];
      b.dataset.bgv=q[0];
      b.setAttribute('aria-pressed',(current===q[0]).toString());
      b.addEventListener('click',function(e){
        e.stopPropagation();onPick(q[0]);});
      host.appendChild(b);
    });
  }
  /* One answer for the page's colour: the token (tokVal('@page')) is the
     store. normPres absorbs a saved pageBg into it, every writer writes
     it, and these two are the only readers. */
  function deckPageBg(){return tokVal('@page');}
  function pageBgOf(s){
    /* slide > master > deck: the slide's own colour still wins, and the
       master fills in for every wearer that set none. Under a picture or a
       pattern, the colour nearest to it is the one the words on it are lit
       for. */
    if(s&&s.bgp&&!(typeof isStarboard==='function'&&isStarboard()))
      return fpFlat(s.bgp);
    var mbg=(typeof mastOf==='function'&&mastOf(s)||{}).bg;
    return tokVal((s&&s.bg)||mbg||'@page');
  }
  function applyPageBg(){
    /* the slide's own colour wins; the deck's Page background stays the
       presentation-wide default */
    var s0=pres&&pres.slides&&pres.slides[cur];
    var bg=pageBgOf(s0);
    deckEl.style.setProperty('--page-bg',bg);
    /* and its words' colour, which a logbook's style gallery wears */
    if(typeof tokVal==='function')
      deckEl.style.setProperty('--page-ink',tokVal('@ink')||'');
    if(typeof lbLitWords==='function') lbLitWords();
    /* A class on the deck would reach every picture under it: each
       thumbnail in the strip would be lit for the slide you stand on.
       Every page is lit for itself instead: the live page and each picture
       of a slide carry their own .page-light (slideContext, at render),
       and the deck carries none. */
    var lp=stage&&stage.firstElementChild;
    if(lp&&lp.classList.contains('slide'))
      lp.classList.toggle('page-light',pageIsLight(bg));
    /* the chips live in the Background dropdown now, and it rebuilds
       itself each time it opens - nothing to sync here */
  }
  /* a size by its short name, as its tile has it */
  function pageShort(pg){
    return String(pg.label||'').replace(/^(Poster|Slides)\s+/,'');
  }
  function applyPage(){
    /* the editor dressed for the kind of deck on screen */
    if(typeof kindApply==='function') kindApply();
    /* a notes page's notes, as every render draws them */
    if(typeof jnPageSync==='function') jnPageSync();
    var pg=pageOf();
    /* the folded button names the size, not which slides it is for */
    var pz=deckEl.querySelector('.rbn-pagesize');
    if(pz) pz.setAttribute('data-say',pageShort(pg));
    deckEl.style.setProperty('--page-ar',pg.aw+' / '+pg.ah);
    deckEl.classList.toggle('custom-page',pg.id!=='16x9');
    deckEl.classList.toggle('poster-page',!!pg.poster);
    applyPageBg();
    /* the page-size tile in use is lit */
    $$('#page-strip .page-tile').forEach(function(o){
      /* the custom tile says the size in use */
      var on=o.dataset.page==='own'?!!pg.own:(o.dataset.page===pg.id);
      if(o.dataset.page==='own'){
        var ot=o.querySelector('span:not(.page-ico)'),
          ow=pg.own?pg.label:'Custom size';
        if(ot&&ot.textContent!==ow) ot.textContent=ow;
      }
      o.classList.toggle('on',on);
      o.setAttribute('aria-pressed',on.toString());});
    pageScopeSync();
    /* the group is Background, on a slide or a page; the folded button
       takes the label's word, so this is the button's too */
    var slideLab=deckEl.querySelector('.rbn-slide .rbn-lab');
    if(slideLab) slideLab.textContent='Background';
    var slideDoor=deckEl.querySelector('.rbn-slide .rbn-foldbtn>span:not(.rbn-foldval)');
    if(slideDoor&&/^(Slide|Page)/.test(slideDoor.textContent))
      slideDoor.textContent='Background ▾';
    /* the chooser's own words follow the page kind the same way */
    if(typeof window.SemDeckFilmBtn==='function') window.SemDeckFilmBtn();
    syncStripBtn();
    /* there are no Auto-build rows to hide on a poster */
    renderLayoutPicker();   /* a poster page lists poster layouts */
  }
  /* what a page of any shape comes to in the stage's room, last measured
     by sizeSlideTo: the live page's sum, for the pictures of the slides
     round it in the scroll view */
  var pageRoom=null;
  function pageFit(pg,zoom){
    /* a logbook's pages are all at one scale, as Word's are: a section's
       own paper (57h7) is as much wider or taller as the paper is, by the
       fit of the logbook's own */
    var ref=(pres&&pres.lbsp&&pres.page&&typeof isLogbook==='function'
      &&isLogbook())?pageById(pres.page):null;
    if(ref&&ref.id!==pg.id&&ref.mm&&pg.mm){
      var w0=Math.min(pageRoom[0],pageRoom[1]*ref.aw/ref.ah)*(zoom||1)
        *pg.mm[0]/ref.mm[0];
      return [w0,w0*pg.ah/pg.aw];
    }
    var w=Math.min(pageRoom[0],pageRoom[1]*pg.aw/pg.ah)*(zoom||1);
    return [w,w*pg.ah/pg.aw];
  }
  /* A zoom chosen by hand is a size on screen, not a share of the room.
     deckZoom counts in fits (1 is the page fitted to the stage), so when
     the room changes under a zoom nobody touched (a pane docks, the ribbon
     grows a line, the strip is dragged wider, the window is resized) the
     count is stated again against the new fit and the page keeps the size
     it has. Only Fit (deckZoom 0) follows the room. zoomSized is the zoom
     the page was last sized at, zoomFitW the fitted width it counted in. */
  var zoomSized=0,zoomFitW=0,zoomFitPage='';
  /* A logbook moved onto other paper (or back, by Undo) keeps its zoom as
     a percentage, so its words stay the size they are on screen; one still
     on its opening zoom is fitted to the window again (57h). */
  var zoomLb=null;
  function zoomLbKeep(){
    if(typeof isLogbook!=='function'||!isLogbook()||!deckZoom){
      zoomLb=null;return;}
    var ref=pageById(pres.page),
      k=Math.min(pageRoom[0],pageRoom[1]*ref.aw/ref.ah)/ref.mm[0];
    if(zoomLb&&zoomLb.nm===pres.name&&zoomLb.pg!==ref.id&&zoomLb.z===deckZoom){
      if(lbAutoZoom===deckZoom) lbOpenZoom();
      else deckZoom=Math.min(12,Math.max(0.1,deckZoom*zoomLb.k/k));
    }
    zoomLb={nm:pres.name,pg:ref.id,k:k,z:deckZoom};
  }
  function zoomKeepSize(fit1,pg){
    if(!deckZoom){zoomSized=0;zoomFitW=0;return;}
    var key=pg.aw+':'+pg.ah;
    if(deckZoom===zoomSized&&key===zoomFitPage&&zoomFitW>120&&fit1>120
       &&Math.abs(fit1-zoomFitW)>0.5&&!zoomAnchored){
      var was=deckZoom;
      /* (a board zooms out further than a page: SB_ZMIN, 57i) */
      var lo=(typeof isStarboard==='function'&&isStarboard()
        &&typeof SB_ZMIN==='number')?SB_ZMIN:0.1;
      deckZoom=Math.min(12,Math.max(lo,deckZoom*zoomFitW/fit1));
      /* a logbook still on its opening zoom is still on it (57h) */
      if(typeof lbAutoZoom!=='undefined'&&lbAutoZoom===was) lbAutoZoom=deckZoom;
    }
    zoomSized=deckZoom;zoomFitW=fit1;zoomFitPage=key;
    if(zoomLb) zoomLb.z=deckZoom;
  }
  /* An open shelf (rbnShelfOpen, 05) is a line the bar grows while
     something is picked from it. A fitted page keeps its size under it:
     the fit counts the room the stage had before the line came, and the
     stage gives up its top and bottom padding for the while so the page
     still sits whole in it. Opening Shapes then moves the page down a
     little and never changes the zoom. The line's height, or 0 where the
     page follows the room as usual (a zoom chosen by hand keeps its size
     through zoomKeepSize; a board is placed on its plane). */
  function shelfHold(){
    if(mode!=='edit'||deckZoom||!rbnShelfFor
       ||deckEl.classList.contains('rbn-side')
       ||(typeof isStarboard==='function'&&isStarboard())) return 0;
    var sh=$('#rbn-shelf'),bar=$('#edit-tools');
    if(!sh||sh.hidden||!bar) return 0;
    /* what the bar grew by: its one line is --rbn-bar-h tall with the
       edge under it, and the shelf's line goes in above that edge */
    var one=parseFloat(getComputedStyle(bar).getPropertyValue('--rbn-bar-h'));
    return Math.max(0,one>0?bar.offsetHeight-one:sh.offsetHeight);
  }
  function sizeSlideTo(slideEl,zoom){
    var pg=pageOf();
    /* Measure the stage's content box, not its border box. clientWidth
       includes padding, so any rule that reserves room by padding the
       stage (the side toolbar, a docked pane) would reserve nothing as far
       as the fit is concerned, and the page would be sized to the full
       width and slide underneath whatever is beside it. `gap` is the
       breathing room the padding used to provide. */
    /* the 16px of breathing room is an EDITING affordance too -- a page
       floating just clear of the chrome. In playback the page is the
       screen, so it goes with the stage padding: aw and ah become the
       whole stage, and the 1920x1029 stage that fitted the page at
       1744x981 (88px of dead canvas each side, 24px top and bottom)
       now fits it at 1829x1029 -- full height, no dead height at all. */
    /* the shelf's hold first: a stage it no longer holds has its own
       padding back before that padding is read */
    var shH=shelfHold(),held=!!stage.style.paddingTop;
    if(!shH&&held){
      stage.style.paddingTop='';stage.style.paddingBottom='';held=false;}
    var cs=window.getComputedStyle(stage),gap=(mode==='edit')?16:0;
    var padX=(parseFloat(cs.paddingLeft)||0)+(parseFloat(cs.paddingRight)||0);
    var padY=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0);
    /* (the stage's own padding, while the hold has it at 0) */
    if(held) padY=stage._padY||padY; else stage._padY=padY;
    var sw=stage.clientWidth,sh=stage.clientHeight;
    var aw=sw-padX-gap,ah=sh-padY-gap;
    if(shH){
      ah=Math.min(ah+shH,stage.clientHeight);
      if(!held){stage.style.paddingTop='0px';stage.style.paddingBottom='0px';}
    }
    if(!slideEl||aw<=60||ah<=60) return;
    pageRoom=[aw,ah];
    /* a board too: a row that opens over it (Shapes, Icons) does not
       shrink it (sbPlace keeps its middle) */
    if(mode==='edit'&&zoom===(deckZoom||1)){
      zoomLbKeep();
      zoomKeepSize(Math.min(aw,ah*pg.aw/pg.ah),pg);
      zoom=deckZoom||1;
    }
    var fit=pageFit(pg,zoom),w=fit[0],h=fit[1];
    /* the scroll view's place, read while the pages are as they were */
    var place=mode==='edit'&&typeof svHolds==='function'?svHolds(w,h):null;
    slideEl.style.width=w+'px';
    slideEl.style.height=h+'px';
    /* the stylesheet's flex:1 / max-height:100% must not fight the explicit
       page size — else zoom grows width-only (distortion) and playback
       letterboxing never bites */
    slideEl.style.flex='none';
    slideEl.style.maxWidth='none';
    slideEl.style.maxHeight='none';
    slideEl.style.margin='auto';
    /* the slide's border: an inset shadow so it costs no layout, sized
       in the same 720-page currency as line weight so it scales with the
       page instead of staying a constant screen thickness */
    var sB=pres.slides&&pres.slides[cur],bd=sB&&sB.border;
    slideEl.style.boxShadow=bd
      ?('inset 0 0 0 '+((bd.w||4)/SW_REF_H*h).toFixed(2)+'px '
        +(tokVal(bd.c||'@accent')||'#39a9c0'))
      :'';
    stage.classList.toggle('zoomed',w>aw+1||h>ah+1);
    /* a board's page is placed on its plane, not centred */
    if(typeof isStarboard==='function'&&isStarboard())
      sbPlace(slideEl,sw,sh);
    /* the scroll view's pictures are the live page's size */
    if(mode==='edit'&&typeof svSize==='function') svSize(w,h,place);
  }
  /* `rendering`: renderSlide is the caller, and paints the furniture
     itself once the annots are in -- painting it here first only to be
     torn down a moment later cost a forced layout per slide change */
  /* One render per mode switch. Entering the editor or a talk goes through
     barApply, setRibbonFold, syncPaneDock and applySideRibbon, and each
     would re-fit the page and re-render every item on it, the old slide
     included, just before renderSlide replaces it. While setUIMode holds
     `zoomHold` a fit is only noted. The renderSlide that ends the switch
     fits the page itself (applyZoom(true)) and settles the note, and
     anything still owed when the hold lets go (a switch with no slide to
     render, such as the builder) is fitted then, once. */
  var zoomHold=0,zoomOwed=false;
  /* what the stage's layer was last rendered from (see applyZoom); the
     render itself writes it, on the stage's own layer only */
  function zoomStamp(slideEl,s){
    return [slideEl.style.width,slideEl.style.height,mode,tool,deckGen,
      deckViewGen,(typeof privShown==='function'&&privShown())?1:0,
      pres.slides.indexOf(s),String(selAnnot),selSet.join(','),
      String(inGroup)].join('|');
  }
  function zoomStampMark(layer,s){
    var sl=layer&&layer.parentNode;
    if(!sl||sl.parentNode!==stage||!sl.style) return;
    layer._zoomStamp=(pres.slides[cur]===s)?zoomStamp(sl,s):null;
  }
  /* ---- A zoom carries the page, then draws it ----
     Drawing everything on a page takes longer than a frame, and a zoom
     that glides asks for a dozen. So while one is moving (zoomMoving) the
     page takes each new size, and what is drawn on it is scaled to fit as
     it stands: a transform, which lays nothing out. ZOOM_REST ms after the
     last move it is drawn once, sharp, at the size it stopped at.

     Each layer keeps the size it was drawn at for as long as it is carried
     (_carry). A place on the page is a share of the layer's rectangle,
     which a transform moves with it, so it needs nothing; a length in px
     is asked of the size the layer was drawn at (layerH). A render sets
     its layer down first (renderAnnots).

     A page with something blended into what is under it is drawn at every
     step: a scaled layer is a group of its own, and the colours would
     change for the length of the zoom. */
  var zoomMoving=false,zoomUp=false,zoomRestT=0,ZOOM_REST=120;
  var ZOOM_LAYERS=':scope>.annot-layer,:scope>.slide-mast,:scope>.slide-paper';
  /* picks the page up as it stands, before it takes its next size: w0, h0
     is the size it has, which must be the one it was drawn at. Returns
     whether it could. */
  function zoomPickUp(slideEl,w0,h0){
    var l=slideEl.querySelector(':scope>.annot-layer');
    if(!l||l._fc||slideEl.classList.contains('has-blend')) return false;
    if(l._carry) return true;
    if(String(l._zoomStamp||'').indexOf(w0+'|'+h0+'|')!==0) return false;
    /* every layer is measured before any is written to */
    var up=$$(ZOOM_LAYERS,slideEl).map(function(n){
      return {n:n,r:n.getBoundingClientRect()};
    }).filter(function(x){return x.r.width&&x.r.height;});
    up.forEach(function(x){
      var st=x.n.style;
      /* (fw, fh: the page's own frame, where it has one, is outside them) */
      x.n._carry={w:x.r.width,h:x.r.height,
        fw:parseFloat(w0)-x.r.width,fh:parseFloat(h0)-x.r.height};
      st.right=st.bottom='auto';
      st.width=x.r.width+'px';st.height=x.r.height+'px';
      st.transformOrigin='0 0';st.willChange='transform';
    });
    return !!l._carry;
  }
  function zoomCarry(slideEl,h0){
    var w=parseFloat(slideEl.style.width),h=parseFloat(slideEl.style.height);
    zoomUp=true;
    $$(ZOOM_LAYERS,slideEl).forEach(function(n){
      var c=n._carry;
      if(c) n.style.transform='scale('+((w-c.fw)/c.w).toFixed(5)+','
        +((h-c.fh)/c.h).toFixed(5)+')';
    });
    /* the header, footer, number and watermark are words sized in px */
    [].forEach.call(slideEl.children,function(n){
      if(!n.style.fontSize) return;
      if(!n._carryF) n._carryF=parseFloat(n.style.fontSize)/parseFloat(h0);
      n.style.fontSize=(n._carryF*h).toFixed(2)+'px';
    });
  }
  function zoomSetDown(n){
    if(!n._carry) return;
    n._carry=null;
    ['right','bottom','width','height','transformOrigin','willChange',
     'transform'].forEach(function(p){n.style[p]='';});
  }
  /* The zoom has stopped: the page is drawn. Not while the page is pressed
     (54b svPointer), which would lose what the press is on. */
  function zoomRestSoon(){
    clearTimeout(zoomRestT);
    zoomRestT=setTimeout(function(){
      if(svPointer||zoomFrame||sbGlideF) zoomRestSoon();
      else zoomRest();
    },ZOOM_REST);
  }
  function zoomRest(){
    clearTimeout(zoomRestT);zoomRestT=0;
    if(!zoomUp) return;
    var x=stage.scrollLeft,y=stage.scrollTop;
    /* (not a scroll to settle on another slide, 54b) */
    svIgnoreUntil=performance.now()+250;
    applyZoom();
    if(stage.scrollLeft!==x) stage.scrollLeft=x;
    if(stage.scrollTop!==y) stage.scrollTop=y;
  }
  function applyZoom(rendering){
    if(rendering) zoomOwed=false;
    else if(zoomHold){zoomOwed=true;return;}
    if(deckEl.hidden) return;
    var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
    var w0=slideEl.style.width,h0=slideEl.style.height,
      carry=zoomMoving&&!rendering&&zoomPickUp(slideEl,w0,h0);
    if(!carry&&zoomUp){
      zoomUp=false;
      $$(ZOOM_LAYERS,slideEl).forEach(zoomSetDown);
    }
    if(mode==='edit'){
      sizeSlideTo(slideEl,deckZoom||1);
      /* Always a percentage, never the word "Fit": between a - and a +,
         "Fit" reads as a button rather than the zoom level. Auto-fit still
         shows its real percentage, measured off the page, so the number
         always means the same thing. */
      var zl=$('#zoom-val');
      if(zl){
        var pg2=pageOf();
        var natural=pg2.mm[0]/25.4*96;      /* the page at 100% */
        var shown=parseFloat(slideEl.style.width)||0;
        var pct=(natural&&shown)?Math.round(shown/natural*100)
          :Math.round((deckZoom||1)*100);
        /* the word is carried on the control itself: a bare "4%" between a
           minus and a plus is honest (an A0 page really is shown at about
           4%) but says nothing about what is 4% */
        /* written only when it changed: a rewritten label is a new text
           node to restyle and lay out again, on every slide change */
        if(zl.textContent!=='Zoom '+pct+'%') zl.textContent='Zoom '+pct+'%';
        var ztt=typeof isStarboard==='function'&&isStarboard()
          ? 'Click to see everything on the board':deckZoom
          ? 'Click to fit the whole page in the window'
          : 'Click to fit the page again after scrolling';
        if(zl.title!==ztt) zl.title=ztt;
      }
    } else if(typeof isStarboard==='function'&&isStarboard()){
      /* a board's show pans and zooms like its editor */
      sizeSlideTo(slideEl,deckZoom||1);
    } else {
      /* playback letterboxes to the page, every page, 16:9 included.
         Otherwise a standard deck would be presented on a canvas with the
         window's shape while text and cell zoom key on layer height, so
         everything would scale by a different amount on every screen. */
      sizeSlideTo(slideEl,1);
    }
    if(carry){
      zoomCarry(slideEl,h0);
      syncGuides();
      if(mode==='edit') miniSoon();
      if(typeof lbHfFit==='function') lbHfFit();
      zoomRestSoon();
      return;
    }
    /* Text is sized as a percentage of the page, worked out from the
       layer's height when the annotations render. Zooming resizes the page
       but would not re-render them, so every text would keep the size it
       had at the old zoom and burst out of its box. Figure frames fit
       themselves the same way, so they need it too. */
    /* Line weight is page-relative for the same reason, so playback needs
       this too: a poster presented full screen, or a window resized
       mid-talk, would otherwise keep whatever the layer measured before
       the transition. */
    var s0=pres.slides[cur],l0=stage.querySelector('.annot-layer');
    /* ...but only when something it draws from has moved. A ribbon refit,
       a pane that docked beside a page that kept its size, or a zoom that
       came out the same would each re-render every item on the slide, with
       forced layouts. What a render draws from is the page's size and the
       mode (fontPx, strokePx, percentages), the slide, and the deck and
       what it shows (deckGen: every edit and every undo; deckViewGen: a
       notebook or a copy that changed what a frame shows), all of it in
       the stamp the layer's last render left (zoomStamp). If any of them
       moved, or the last render left no stamp, it renders. */
    if(s0&&l0&&l0._zoomStamp!==zoomStamp(slideEl,s0)){
      /* a logbook's text being typed in is kept over the redraw, its caret
         with it (57h lbKeeping): zooming rebuilds the column, and what was
         typed next would otherwise go nowhere */
      /* ...and so is a box or a title being typed in (30 keepTyping) */
      var redraw=function(){renderAnnots(l0,s0);},
        typed=mode==='edit'&&typeof liveTextEditable==='function'
          &&typeof keepTyping==='function'?liveTextEditable():null;
      if(typed&&!typed.classList.contains('lb-tx')) keepTyping(redraw);
      else if(mode==='edit'&&typeof lbKeeping==='function'
         &&typeof isLogbook==='function'&&isLogbook()) lbKeeping(redraw);
      else redraw();
      if(mode==='edit') paintSel(l0);
    }
    /* the furniture is sized in page percentages too, so it has to be
       re-measured whenever the page changes size */
    if(s0&&!rendering){
      paintFurniture(slideEl,cur);
      if(typeof flmBack==='function') flmBack(slideEl,s0);
    }
    syncGuides();   /* rulers and grid track whatever size the page ended up */
    /* the page is fitted to the dock as it is now, so the dock's own
       watcher (syncPaneDock) has nothing left to re-fit for it */
    if(typeof paneDockState==='function'){
      paneDockWas=paneDockState();dockTabsFit();}
    /* a logbook's pages: their step measured again once the scroll view
       has sized them (57h lbZoomSettle) */
    if(mode==='edit'&&typeof lbZoomSettle==='function') lbZoomSettle();
    if(typeof lbHfFit==='function') lbHfFit();
  }
  function setZoom(z){deckZoom=z;applyZoom();}
  /* Zooming glides, and the point you are looking at stays put. A wheel
     click is a 22% step, and in Scroll view svSize would put the page's
     top back in view after every one. Every zoom eases to its goal a frame
     at a time, with the page measured before and after each frame and the
     scroll corrected: rect sums survive the margin:auto centring and the
     overflow flip without reproducing either. */
  var zoomAnchored=false,zoomGoal=0,zoomFrame=0,zoomCX=0,zoomCY=0;
  /* the point held is taken once per glide: read again each frame, the
     scroll's whole pixels add up to a drift you can see */
  var zoomFX=0,zoomFY=0;
  function zoomPin(cx,cy){
    var slideEl=stage.querySelector('.slide');
    var r=slideEl&&slideEl.getBoundingClientRect();
    if(!r||!r.width||!r.height) return false;
    zoomFX=(cx-r.left)/r.width;zoomFY=(cy-r.top)/r.height;
    return true;
  }
  function zoomAt(z,cx,cy){
    if(typeof isStarboard==='function'&&isStarboard()){sbZoomAt(z,cx,cy);return;}
    var slideEl=stage.querySelector('.slide');
    if(!slideEl){setZoom(z);return;}
    var fx=zoomFX,fy=zoomFY;
    zoomAnchored=zoomMoving=true;
    try{setZoom(z);}finally{zoomAnchored=zoomMoving=false;}
    /* the scroll writes below are the zoom's, not a scroll to settle on
       another slide (54b) */
    if(typeof svIgnoreUntil==='number') svIgnoreUntil=performance.now()+250;
    /* setZoom is synchronous: .zoomed (overflow:auto) is already on when
       these land */
    var nr=slideEl.getBoundingClientRect();
    stage.scrollLeft+=(nr.left+fx*nr.width)-cx;
    stage.scrollTop+=(nr.top+fy*nr.height)-cy;
  }
  function zoomNow(){return zoomFrame?zoomGoal:(deckZoom||1);}
  var zoomCost=0;
  function zoomGlide(z,cx,cy){
    /* a board zooms out to see a lot of it, and in its show too */
    var sbz=typeof isStarboard==='function'&&isStarboard();
    if(sbz) sbGlideStop();
    if(!zoomFrame||cx!==zoomCX||cy!==zoomCY) zoomPin(cx,cy);
    zoomGoal=sbz?Math.min(SB_ZMAX,Math.max(SB_ZMIN,z))
      :Math.min(6,Math.max(0.25,z));
    zoomCX=cx;zoomCY=cy;
    if(zoomFrame) return;
    /* A page too full to redraw many times a second goes straight to the
       zoom asked for (zoomCost: what the last step took, in ms). */
    function step(){
      zoomFrame=0;
      if(deckEl.hidden||(mode!=='edit'&&!sbz)) return;
      var now=deckZoom||1,k=Math.log(zoomGoal/now);
      var next=Math.abs(k)<0.012||zoomCost>80?zoomGoal
        :now*Math.exp(k*0.4);
      var t0=performance.now();
      zoomAt(next,zoomCX,zoomCY);
      zoomCost=performance.now()-t0;
      if(next!==zoomGoal) zoomFrame=requestAnimationFrame(step);
    }
    zoomFrame=requestAnimationFrame(step);
  }
  /* the buttons and keys hold the middle of the view or, so that what is
     being worked on does not go off the screen, the caret while words are
     being written and else the middle of what is selected */
  function zoomStep(k){
    var b=stage.getBoundingClientRect(),cx=b.left+b.width/2,cy=b.top+b.height/2;
    var ed=typeof activeTextEditable==='function'?activeTextEditable():null,
      sl=window.getSelection(),on=mode==='edit'&&!ed&&zoomSelAt(b);
    if(on){cx=on.x;cy=on.y;}
    if(ed&&sl&&sl.rangeCount&&ed.contains(sl.focusNode)){
      var qs=sl.getRangeAt(0).getClientRects(),q=qs.length?qs[qs.length-1]:null;
      if(q&&q.top>=b.top&&q.bottom<=b.bottom&&q.left>=b.left&&q.right<=b.right){
        cx=q.left;cy=q.top+q.height/2;}
    }
    zoomGlide(zoomNow()*k,cx,cy);
  }
  /* the middle of what is selected, of as much of it as is in the view `b`;
     null with none of it there */
  function zoomSelAt(b){
    var l=Infinity,t=Infinity,r=-Infinity,m=-Infinity;
    selIdxs().forEach(function(i){
      var e=stage.querySelector('.annot-layer .an-item[data-idx="'+i+'"]');
      if(!e||e.classList.contains('lb-body')||!e.getClientRects().length)
        return;
      var q=e.getBoundingClientRect();
      l=Math.min(l,q.left);t=Math.min(t,q.top);
      r=Math.max(r,q.right);m=Math.max(m,q.bottom);
    });
    l=Math.max(l,b.left);t=Math.max(t,b.top);
    r=Math.min(r,b.right);m=Math.min(m,b.bottom);
    return r>=l&&m>=t?{x:(l+r)/2,y:(t+m)/2}:null;
  }
  function zoomFit(){
    if(zoomFrame){cancelAnimationFrame(zoomFrame);zoomFrame=0;}
    /* on a board, Fit is its starting point */
    if(typeof isStarboard==='function'&&isStarboard()){sbGoStart();return;}
    setZoom(0);
  }

  /* ---- page guides: rulers, a margin box and a layout grid ----------
     A poster is far bigger than the window, so "is this aligned?" cannot
     be answered by eye the way it can on a 16:9 slide. These give the
     page a frame of reference: real millimetre rulers, a printer safe
     margin, and a column grid that items snap to. All three are editing
     aids — they are excluded from playback, print and every export. */
  var GUIDE_KEY='junoview:deck:guides';
  /* `custom` is the odd one out and defaults on: the other three are
     furniture you ask for, while your own guides are things you drew and
     would not expect to have to switch back on. It lets you get them out
     of the way without deleting them. `lock` is the other way of looking
     at them, and defaults off: locked guides still show and still snap,
     they just take no pointer, so a drag that lands on one lands on the
     page under it. */
  var guides={rulers:false,grid:false,side:false,custom:true,lock:false};
  try{
    var _g=JSON.parse(localStorage.getItem(GUIDE_KEY)||'{}');
    if(_g&&typeof _g==='object'){
      guides.rulers=!!_g.rulers;guides.grid=!!_g.grid;
      guides.side=!!_g.side;
      guides.lock=!!_g.lock;
      if('custom' in _g) guides.custom=!!_g.custom;}
  }catch(e){}
  function saveGuides(){
    try{localStorage.setItem(GUIDE_KEY,JSON.stringify(guides));}catch(e){}
  }
  var MARGIN_MM=20;      /* a printer's safe area: nothing important outside */
  var BLEED_MM=5;        /* where trim marks live, outside the page */
  var GRID_COLS=12;
  function marginPct(){
    var pg=pageOf();
    return {x:Math.min(20,MARGIN_MM/pg.mm[0]*100),
            y:Math.min(20,MARGIN_MM/pg.mm[1]*100)};
  }
  /* the grid divides the area inside the margins into 12 columns, and
     rules horizontally at the same physical pitch so the cells are square
     — a 12-column poster grid people already know how to lay out against */
  function gridPct(){
    var pg=pageOf(),m=marginPct();
    var colW=(100-2*m.x)/GRID_COLS;
    var rowH=colW*(pg.mm[0]/pg.mm[1])*(100/100);
    /* colW is a % of width; convert that physical width to a % of height */
    rowH=colW/100*pg.mm[0]/pg.mm[1]*100;
    /* fit the rows exactly into the margin box: flooring would leave a
       partial band at the bottom with no lines in it. Rounding keeps every
       cell within half a pitch of square and puts the last rule on the
       bottom margin. */
    var rows=Math.max(1,Math.round((100-2*m.y)/rowH));
    rowH=(100-2*m.y)/rows;
    return {m:m,colW:colW,rowH:rowH,rows:rows};
  }
  /* extra snap lines contributed by the guides (only when shown) */
  function guideTargets(){
    if(!guides.grid) return {xs:[],ys:[]};
    var g=gridPct(),xs=[],ys=[],i;
    for(i=0;i<=GRID_COLS;i++) xs.push(g.m.x+i*g.colW);
    /* the last row now lands exactly on the bottom margin */
    for(i=0;i<=g.rows;i++) ys.push(g.m.y+i*g.rowH);
    return {xs:xs,ys:ys};
  }
  function drawGrid(slideEl){
    if(!slideEl) return;
    var host=slideEl.querySelector('.pgrid');
    if(!guides.grid||mode!=='edit'){ if(host) host.remove(); return; }
    if(!host){
      host=document.createElement('div');host.className='pgrid';
      slideEl.insertBefore(host,slideEl.firstChild);
    }
    var g=gridPct(),parts=[],i;
    /* everything below is a percentage of the slide, so only a page-size
       or margin change alters it: skip the innerHTML when nothing did */
    var gsig=g.m.x+','+g.m.y+','+g.colW+','+g.rowH+','+g.rows;
    if(host._gsig===gsig) return;
    host._gsig=gsig;
    parts.push('<div class="pgrid-margin" style="left:'+g.m.x+'%;top:'+g.m.y
      +'%;right:'+g.m.x+'%;bottom:'+g.m.y+'%;"></div>');
    for(i=0;i<GRID_COLS;i++){
      if(i%2) continue;                 /* shade alternate columns only */
      parts.push('<div class="pgrid-col" style="left:'+(g.m.x+i*g.colW)
        +'%;width:'+g.colW+'%;top:'+g.m.y+'%;bottom:'+g.m.y+'%;"></div>');
    }
    /* Row lines, with the same physical pitch as the columns so the cells
       are square. */
    for(i=1;i<g.rows;i++){
      parts.push('<div class="pgrid-rule" style="top:'+(g.m.y+i*g.rowH)
        +'%;left:'+g.m.x+'%;right:'+g.m.x+'%;"></div>');
    }
    for(i=1;i<GRID_COLS;i++){
      parts.push('<div class="pgrid-vrule" style="left:'
        +(g.m.x+i*g.colW)+'%;top:'+g.m.y+'%;bottom:'+g.m.y+'%;"></div>');
    }
    host.innerHTML='<div class="pgrid-lines">'+parts.join('')+'</div>';
  }
  function rulerStep(pxPerMm){
    var steps=[1,2,5,10,20,25,50,100,200,500,1000];
    for(var i=0;i<steps.length;i++)
      if(steps[i]*pxPerMm>=7) return steps[i];
    return steps[steps.length-1];
  }
  function fillRuler(el,lenMm,pxPerMm,vertical){
    /* the ticks depend only on the page length and the px-per-mm scale, so
       they rebuild only when those change (zoom, page size, a stage
       resize), not on every mousemove */
    var sig=lenMm+'|'+pxPerMm+(vertical?'v':'h');
    if(el._rsig===sig) return;
    el._rsig=sig;
    var step=rulerStep(pxPerMm);
    var labelEvery=(step*pxPerMm>=46)?1:(step*5*pxPerMm>=46?5:10);
    var parts=[];
    for(var mm=0;mm<=lenMm+0.5;mm+=step){
      var pos=mm*pxPerMm;
      var major=(Math.round(mm/step)%labelEvery===0);
      parts.push('<i class="rtick'+(major?' major':'')+'" style="'
        +(vertical?'top:':'left:')+pos+'px"></i>');
      if(major&&mm>0)
        parts.push('<span class="rlab" style="'+(vertical?'top:':'left:')
          +pos+'px">'+Math.round(mm)+'</span>');
    }
    el.innerHTML=parts.join('');
  }
  var rulerCursor={x:null,y:null};
  /* the slide's px size at the last full ruler placement — the light
     cursor/selection updates reuse it instead of re-reading layout */
  var rulerPx={w:0,h:0};
  /* a persistent overlay child of a ruler (the cursor line, the selection
     span): created once and repositioned forever. A tick rebuild's
     innerHTML orphans it, and then it is simply made again. */
  function rulerMark(el,cls){
    var m=el._marks&&el._marks[cls];
    if(!m||m.parentNode!==el){
      m=document.createElement('i');
      m.className=cls;
      m.style.left='0';m.style.top='0';
      el.appendChild(m);
      (el._marks=el._marks||{})[cls]=m;
    }
    return m;
  }
  /* the selected item's extent, shaded on both rulers */
  function drawRulerSel(){
    var rh=$('#ruler-h'),rv=$('#ruler-v');
    if(!rh||!rv) return;
    var hs=rulerMark(rh,'rspan'),vs=rulerMark(rv,'rspan');
    var s=pres&&pres.slides?pres.slides[cur]:null;
    var slideEl=stage?stage.querySelector('.slide'):null;
    var layer=slideEl?slideEl.querySelector('.annot-layer'):null;
    var r=(s&&layer&&typeof selAnnot==='number')
      ?annotTurnedPct(layer,s,selAnnot):null;
    if(r){
      hs.style.display='';
      hs.style.left=(r.l/100*rulerPx.w)+'px';
      hs.style.width=((r.r-r.l)/100*rulerPx.w)+'px';
      vs.style.display='';
      vs.style.top=(r.t/100*rulerPx.h)+'px';
      vs.style.height=((r.b-r.t)/100*rulerPx.h)+'px';
    } else {hs.style.display='none';vs.style.display='none';}
  }
  /* the pointer's position on both rulers — a transform, never a rebuild */
  function drawRulerCursor(){
    var rh=$('#ruler-h'),rv=$('#ruler-v');
    if(!rh||!rv) return;
    var hc=rulerMark(rh,'rcursor'),vc=rulerMark(rv,'rcursor');
    if(rulerCursor.x!=null){
      hc.style.display='';
      hc.style.transform='translateX('+(rulerCursor.x*rulerPx.w)+'px)';
    } else hc.style.display='none';
    if(rulerCursor.y!=null){
      vc.style.display='';
      vc.style.transform='translateY('+(rulerCursor.y*rulerPx.h)+'px)';
    } else vc.style.display='none';
  }
  function drawRulers(slideEl,wrap){
    var rh=$('#ruler-h'),rv=$('#ruler-v'),rc=$('#ruler-corner');
    if(!rh||!rv||!rc) return;
    var sr=slideEl.getBoundingClientRect(),wr=wrap.getBoundingClientRect();
    var left=sr.left-wr.left,top=sr.top-wr.top;
    var pg=pageOf();
    var ppmX=sr.width/pg.mm[0],ppmY=sr.height/pg.mm[1];
    rh.style.left=left+'px';rh.style.top=(top-20)+'px';
    rh.style.width=sr.width+'px';
    rv.style.top=top+'px';rv.style.left=(left-20)+'px';
    rv.style.height=sr.height+'px';
    rc.style.left=(left-20)+'px';rc.style.top=(top-20)+'px';
    fillRuler(rh,pg.mm[0],ppmX,false);
    fillRuler(rv,pg.mm[1],ppmY,true);
    rulerPx.w=sr.width;rulerPx.h=sr.height;
    drawRulerSel();
    drawRulerCursor();
  }
  function syncGuides(){
    var wrap=$('#deck-stagewrap'),rl=$('#rulers');
    var slideEl=stage?stage.querySelector('.slide'):null;
    if(rl&&wrap){
      var on=(mode==='edit'&&guides.rulers&&!!slideEl&&!deckEl.hidden);
      rl.hidden=!on;
      if(on){
        drawRulers(slideEl,wrap);
        /* they stop where the stage does: a tall page ran the side ruler
           on over the bar of tabs below it */
        var wr0=wrap.getBoundingClientRect(),st0=stage.getBoundingClientRect();
        var cutB=Math.max(0,Math.round(wr0.bottom-st0.bottom)),
          cutR=Math.max(0,Math.round(wr0.right-st0.right));
        var cp=(cutB||cutR)?'inset(-40px '+cutR+'px '+cutB+'px -40px)':'';
        if(rl.style.clipPath!==cp) rl.style.clipPath=cp;
      }
    }
    drawGrid(slideEl);
    drawCustomGuides(slideEl);
  }
  /* ---- custom guides, dragged off the rulers -------------------------
     The 12-column grid covers the common case; a real poster usually has
     one or two lines of its own (a banner depth, a column split that is
     not twelfths). Drag from a ruler onto the page to lay one down, drag
     it back onto the ruler to remove it. They belong to the PRESENTATION,
     so they are saved and re-open with it. */
  function customGuides(){
    var g=(pres&&pres.guides)||{};
    return {x:(g.x||[]).slice(),y:(g.y||[]).slice(),
            b:(g.b||[]).map(function(v){return v.slice();})};
  }
  /* Hidden means hidden, both halves. Asked in the two places that must
     agree: whether to draw the guides, and whether they still pull items
     onto themselves, because a guide you cannot see that goes on snapping
     is an invisible magnet. It is a way of looking at the page, so it
     lives in the browser's view state beside rulers and grid, not in the
     deck. */
  function guidesShown(){ return guides.custom!==false; }
  function showCustomGuides(on){
    on=!!on;
    if(guidesShown()===on) return;
    guides.custom=on;saveGuides();
    if(typeof syncViewBtns==='function') syncViewBtns();
    syncGuides();
  }
  /* Locked guides keep drawing and keep snapping, and take no pointer. A
     guide box drawn round a figure well has its edge strips right on the
     figure's own edges, so grabbing the figure's corner would grab the
     guide instead. Like hidden-or-shown it is a way of looking at the
     page, so it lives in the browser's view state and Ctrl+Z never
     touches it. Asked in the two places that must agree: the markup (a
     locked box has no handles) and the press (a locked line takes none). */
  function guidesLocked(){ return !!guides.lock; }
  function toggleGuideLock(){
    guides.lock=!guides.lock;saveGuides();
    drawCustomGuides(stage?stage.querySelector('.slide'):null);
    toast(guides.lock?'Guides locked':'Guides unlocked');
  }
  /* A guide line without the rulers: lays one where the page was
     right-clicked, rounded to the same two decimals a dragged one is, and
     goes through the one path every other guide does: un-hide, then
     setCustomGuides (one undo step). `axis` is the key customGuides()
     keeps it under: 'x' a vertical line, 'y' a horizontal one. */
  function addGuideLine(axis,pct){
    var v=Math.round(Math.max(0,Math.min(100,+pct||0))*100)/100;
    var cg=customGuides();
    cg[axis].push(v);
    showCustomGuides(true);
    setCustomGuides(cg);
    var slideEl=stage?stage.querySelector('.slide'):null;
    drawCustomGuides(slideEl);
    var mm=Math.round(v/100*pageOf().mm[axis==='x'?0:1]);
    toast((axis==='x'?'Vertical':'Horizontal')+' guide at '+mm+' mm'
      +(guides.lock?'. Guides are locked: press L to unlock them'
        :(typeof isStarboard==='function'&&isStarboard())
        ?'. Drag it out of view to remove it'
        :'. Drag it off the page to remove it'));
  }
  /* One opener for the doors onto the guide-box tool that are not the
     ribbon button (the canvas row, the ruler corner): neither of them
     can rely on the generic `.et` wiring, and neither is only reachable
     while editing. The un-hide lives in setTool, so every door gets it. */
  function armGuideBox(){
    if(mode==='edit') setTool('guide');
  }
  function setCustomGuides(g){
    if(!pres) return;
    if(guidesEmpty(g)) delete pres.guides;
    else pres.guides=liveGuides(g);
    markDirty();
  }
  /* "are there any guides at all". One function, because the answer is
     asked in two places that must agree: whether to keep pres.guides, and
     whether to keep the layer that draws them. Checking only the lines
     would tear the guide layer down for a page with guide boxes and no
     lines. */
  function guidesEmpty(g){
    return !g.x.length&&!g.y.length&&!g.b.length;
  }
  /* the shape written into `pres` — one place, because a guide drag
     writes it live on every mousemove, and a drag that forgot a field
     would quietly delete every guide of the kind it forgot (the box
     array was nearly born with exactly that bug) */
  function liveGuides(g){
    var o={x:g.x,y:g.y};
    if(g.b.length) o.b=g.b;
    return o;
  }
  function drawCustomGuides(slideEl){
    if(!slideEl) return;
    var host=slideEl.querySelector('.cguides');
    var cg=customGuides();
    if(mode!=='edit'||!guidesShown()||guidesEmpty(cg)){
      if(host) host.remove(); return;
    }
    if(!host){
      host=document.createElement('div');host.className='cguides';
      slideEl.insertBefore(host,slideEl.firstChild);
    }
    var locked=guidesLocked();
    host.classList.toggle('cg-locked',locked);
    /* guides are percentages of the slide too — rebuild only when a value
       actually changed (a guide drag repaints live; a plain mousemove or
       scroll through syncGuides skips). The lock rides in the signature
       because it changes the markup -- a locked box has no handles -- not
       only a class. */
    var csig=cg.x.join(',')+'|'+cg.y.join(',')+'|'
      +cg.b.map(function(v){return v.join(' ');}).join(',')
      +(locked?'|L':'')+'|'+gbPickedHere();
    if(host._csig===csig) return;
    host._csig=csig;
    host.innerHTML=
      cg.x.map(function(v,i){
        return '<i class="cguide cg-v" data-ax="x" data-i="'+i
          +'" style="left:'+v+'%"></i>';}).join('')
      +cg.y.map(function(v,i){
        return '<i class="cguide cg-h" data-ax="y" data-i="'+i
          +'" style="top:'+v+'%"></i>';}).join('')
      /* Edge strips and corners, not one clickable rectangle. A guide box
         is mostly empty middle, and an element taking pointer events
         across its whole area would swallow every click on the canvas
         beneath it. The handles are the only part that listens, and each
         says in `data-side` which coordinates it owns: 't'/'r'/'b'/'l'
         one side, 'tl'…'br' the two they meet at, and 'move' the grip
         that takes the whole box. */
      +cg.b.map(function(v,i){
        return '<i class="cg-box'+(v[1]<2.2?' cg-lowgrip':'')
          +(v[1]<5?' cg-lowdel':'')
          +(i===gbPickedHere()?' cg-picked':'')
          +'" data-i="'+i+'" style="left:'+v[0]
          +'%;top:'+v[1]+'%;width:'+v[2]+'%;height:'+v[3]+'%">'
          /* a locked box keeps its outline and drops every handle */
          +(locked?'':GB_SIDES.map(function(sd){
            return '<i class="cg-edge cg-e-'+sd+'" data-side="'+sd
              +'"></i>';}).join('')
          +GB_CORNERS.map(function(sd){
            return '<i class="cg-corner cg-c-'+sd+'" data-side="'+sd
              +'"></i>';}).join('')
          +'<i class="cg-grip" data-side="move" title="Guide box, not '
          +'shown in the show. Drag to move; Delete removes it"></i>'
          /* the picked box says what it is and how it goes, on the box:
             the Delete key is a shortcut nobody is told about */
          +(i===gbPickedHere()?'<button type="button" class="cg-del" '
            +'title="Delete this guide box from every slide (Ctrl+Z '
            +'brings it back)">'+bic('trash')
            +'Delete guide box</button>':''))
          +'</i>';}).join('');
  }
  var GB_SIDES=['t','r','b','l'],GB_CORNERS=['tl','tr','bl','br'];
  /* The guide box last pressed (its grip, an edge or a corner) is picked:
     drawn solid, and Delete deletes it, as a thumbnail last chosen is the
     slide Delete deletes. Its middle passes presses through, so without
     this a box had no Delete at all. Any other press on the page lets go
     of it; the deck's name rides with it, so another deck's box at the
     same place is never the one deleted. */
  var gbPicked={i:-1,deck:''};
  function gbPickedHere(){
    return (pres&&gbPicked.deck===pres.name)?gbPicked.i:-1;
  }
  function gbPick(i){
    if(gbPickedHere()===i) return;
    gbPicked={i:i,deck:i>=0&&pres?pres.name:''};
    drawCustomGuides(stage&&stage.querySelector('.slide'));
  }
  function gbDeletePicked(){
    var i=gbPickedHere(),cg=customGuides();
    gbPicked={i:-1,deck:''};
    if(i<0||!cg.b[i]) return false;
    cg.b.splice(i,1);
    setCustomGuides(cg);drawCustomGuides(stage.querySelector('.slide'));
    toast('Guide box deleted');
    return true;
  }
  /* ---- guide BOXES: a region to lay out inside ------------------------
     A guide LINE answers "is this edge where I said"; a guide BOX answers
     "does this belong in this area at all" — the title band, the figure
     well, the column a poster's text has to stay inside.

     Same contract as the lines, and the load-bearing half of it is that a
     guide is not an annotation. Nothing in s.annots means nothing to
     exclude: it cannot reach a render, a PDF, a .pptx or a saved
     standalone page by way of somebody forgetting a filter, which is the
     failure mode this feature would otherwise have. The CSS says the
     rest (.deck:not(.editing) .cguides, @media print, #print-root).

     Stored as [x,y,w,h] in page percentages, beside the lines. */
  var GBOX_MIN=1.5;      /* under this it was a click, not a drag */
  /* One normaliser for a box that has just been dragged. Rounding to the
     two decimals the model stores was already done in three places; the
     un-flip is new, and is what lets a side be pulled straight through
     its opposite the way every other resize handle in the app behaves.
     A negative width must never reach the model — it would draw nothing
     and snap items to a line left of where the box appears. */
  function gbNorm(b){
    var x=b[0],y=b[1],w=b[2],h=b[3];
    if(w<0){x+=w;w=-w;}
    if(h<0){y+=h;h=-h;}
    return [x,y,w,h].map(function(v){return Math.round(v*100)/100;});
  }
  /* Shows what you are making, while you make it. A guide box on a poster
     is a physical area ("the figure well is 380mm across"), so its size is
     shown live. Live only: four permanent labels would clutter the layout
     they describe. */
  function gbTip(i,b,kind){
    var slideEl=stage?stage.querySelector('.slide'):null;
    if(!slideEl) return;
    var el=slideEl.querySelector('.cg-box[data-i="'+i+'"]');
    if(!el) return;
    var t=el.querySelector('.cg-tip');
    if(!t){t=document.createElement('i');t.className='cg-tip';
      el.appendChild(t);}
    el.classList.add('cg-live');
    var mm=pageOf().mm;
    t.textContent=(kind==='pos')
      ?Math.round(b[0]/100*mm[0])+', '+Math.round(b[1]/100*mm[1])+' mm'
      :Math.round(Math.abs(b[2])/100*mm[0])+' \u00d7 '
        +Math.round(Math.abs(b[3])/100*mm[1])+' mm';
  }
  /* cleared by the layer, not by index: the gesture that ends may have
     just deleted the box it was describing, and `data-i` then names a
     different one */
  function gbTipClear(){
    var slideEl=stage?stage.querySelector('.slide'):null;
    if(!slideEl) return;
    $$('.cg-tip',slideEl).forEach(function(t){t.remove();});
    $$('.cg-box.cg-live',slideEl).forEach(function(el){
      el.classList.remove('cg-live');});
  }
  function startGuideBox(layer,p0){
    /* the same invariant, on the other kind of guide. Reached through
       setTool today, which already un-hides -- stated here anyway so
       the rule holds wherever a future door calls it from. */
    showCustomGuides(true);
    var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
    var cg=customGuides();
    var box=[p0.x,p0.y,0,0];
    var idx=cg.b.push(box)-1;
    function mv(e){
      var p=pctPoint(layer,e);
      box[0]=Math.min(p0.x,p.x);box[1]=Math.min(p0.y,p.y);
      box[2]=Math.abs(p.x-p0.x);box[3]=Math.abs(p.y-p0.y);
      /* live geometry only; the commit waits for mouseup — the same
         one-commit-per-gesture contract the line guides follow */
      if(pres) pres.guides=liveGuides(cg);
      drawCustomGuides(slideEl);
      gbTip(idx,box);
    }
    function up(){
      document.removeEventListener('mousemove',mv);
      document.removeEventListener('mouseup',up);
      if(box[2]<GBOX_MIN||box[3]<GBOX_MIN) cg.b.splice(idx,1);
      else cg.b[idx]=gbNorm(box);
      setCustomGuides(cg);drawCustomGuides(slideEl);gbTipClear();
      /* one box, then back to selecting. A guide is furniture you put
         down, not a mode to live in — and a tool that stays armed is a
         tool that gets left armed (cf. #et-cancel's whole reason). */
      setTool('select');
      /* a box kept (it was the last one, so it is still at idx) is picked,
         as a drawn shape is selected: its Delete button is there for a
         box drawn by mistake (B, or the rulers' corner, then a drag that
         was meant to select) */
      if(idx<cg.b.length){
        gbPick(idx);
        toast('Guide box drawn. It does not show while presenting',5000);
      }
    }
    document.addEventListener('mousemove',mv);
    document.addEventListener('mouseup',up);
  }
  function startGuideBoxMove(ev,i){
    ev.preventDefault();
    var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
    var cg=customGuides(),o=cg.b[i];
    if(!o) return;
    o=o.slice();
    var sr=slideEl.getBoundingClientRect();
    var sx=ev.clientX,sy=ev.clientY;
    function mv(e){
      if(!sr.width||!sr.height) return;
      cg.b[i]=[o[0]+(e.clientX-sx)/sr.width*100,
               o[1]+(e.clientY-sy)/sr.height*100,o[2],o[3]];
      if(pres) pres.guides=liveGuides(cg);
      drawCustomGuides(slideEl);
      gbTip(i,cg.b[i],'pos');
    }
    function up(){
      document.removeEventListener('mousemove',mv);
      document.removeEventListener('mouseup',up);
      var b=cg.b[i];
      /* dropped with its middle off the page: that is how a line guide is
         deleted, and a box has no business needing a new gesture */
      var cx=b[0]+b[2]/2,cy=b[1]+b[3]/2;
      if(cx<0||cx>100||cy<0||cy>100){cg.b.splice(i,1);gbPick(-1);}
      else cg.b[i]=gbNorm(b);
      setCustomGuides(cg);drawCustomGuides(slideEl);gbTipClear();
    }
    document.addEventListener('mousemove',mv);
    document.addEventListener('mouseup',up);
  }
  /* Resize, one side at a time. `side` names the coordinates this handle
     owns and nothing else moves: 'l' rewrites x and w so the right edge
     stays put, 'r' rewrites w alone, and a corner does one of each.
     Pulling a side through its opposite is un-flipped by gbNorm on the way
     into the model, the way a shape's handles behave. */
  function startGuideBoxResize(ev,i,side){
    ev.preventDefault();
    var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
    var cg=customGuides(),o=cg.b[i];
    if(!o) return;
    o=o.slice();
    var sr=slideEl.getBoundingClientRect();
    var sx=ev.clientX,sy=ev.clientY;
    var west=side.indexOf('l')>=0,east=side.indexOf('r')>=0;
    var north=side.indexOf('t')>=0,south=side.indexOf('b')>=0;
    function mv(e){
      if(!sr.width||!sr.height) return;
      var dx=(e.clientX-sx)/sr.width*100,dy=(e.clientY-sy)/sr.height*100;
      var b=o.slice();
      if(west){b[0]=o[0]+dx;b[2]=o[2]-dx;}
      else if(east){b[2]=o[2]+dx;}
      if(north){b[1]=o[1]+dy;b[3]=o[3]-dy;}
      else if(south){b[3]=o[3]+dy;}
      cg.b[i]=b;
      if(pres) pres.guides=liveGuides(cg);
      drawCustomGuides(slideEl);
      gbTip(i,b);
    }
    function up(){
      document.removeEventListener('mousemove',mv);
      document.removeEventListener('mouseup',up);
      var b=gbNorm(cg.b[i]);
      /* pulled shut. The initial draw treats a box this small as a click
         rather than a drag, and a guide with no area is one you can never
         get hold of again — so the same threshold ends it here. */
      if(b[2]<GBOX_MIN||b[3]<GBOX_MIN){cg.b.splice(i,1);gbPick(-1);}
      else cg.b[i]=b;
      setCustomGuides(cg);drawCustomGuides(slideEl);gbTipClear();
    }
    document.addEventListener('mousemove',mv);
    document.addEventListener('mouseup',up);
  }
  function clearGuides(boxesOnly){
    var cg=customGuides();
    var n=cg.b.length+(boxesOnly?0:cg.x.length+cg.y.length);
    if(!n) return;
    /* Ask above one guide: clearing one is a click you can obviously
       repeat, a page's worth is not. Guides are inside the undo snapshot,
       so Clear can be undone. */
    if(n>1){
      askYes({title:'Clear '+n+' guides?',
        what:(boxesOnly?'Every guide box in this presentation.'
                       :'Every guide box and every line dragged off a ruler.')
          +' Ctrl+Z brings them back.',
        ok:'Clear guides',cancel:'Keep them'},function(y){
        if(y===true) clearGuidesNow(cg,boxesOnly);});
      return;
    }
    clearGuidesNow(cg,boxesOnly);
  }
  function clearGuidesNow(cg,boxesOnly){
    cg.b=[];gbPicked={i:-1,deck:''};
    if(!boxesOnly){cg.x=[];cg.y=[];}
    setCustomGuides(cg);
    drawCustomGuides(stage.querySelector('.slide'));
    toast(boxesOnly?'Guide boxes cleared':'Guides cleared');
  }
  /* drag a NEW guide out of a ruler, or an existing one to move/remove */
  function startGuideDrag(ev,axis,existing){
    ev.preventDefault();
    /* Every path that lays a guide down turns them back on first. setTool
       covers the guide-box tool, but the rulers call this directly, and
       `guides.custom` and `guides.rulers` are separate flags, so Rulers
       can be on while guides are hidden. In that state drawCustomGuides
       would bail and tear the layer down while up() went on committing the
       guide to pres.guides: the drag would look like it did nothing, and a
       later Show guides would reveal lines the user does not remember
       placing. */
    showCustomGuides(true);
    var slideEl=stage.querySelector('.slide'); if(!slideEl) return;
    var cg=customGuides();
    var idx=(existing==null)
      ?(cg[axis].push(axis==='x'?0:0)-1):existing;
    function at(e){
      var sr=slideEl.getBoundingClientRect();
      if(!sr.width||!sr.height) return null;
      return axis==='x'?(e.clientX-sr.left)/sr.width*100
                       :(e.clientY-sr.top)/sr.height*100;
    }
    function mv(e){
      var v=at(e); if(v==null) return;
      cg[axis][idx]=Math.max(-4,Math.min(104,v));
      /* live geometry only while the mouse is down: the model updates in
         place and the guide layer repaints, but the commit (markDirty: a
         full-deck stringify, a localStorage write and one undo entry, with
         guides riding in the snapshot) waits for mouseup, the same
         one-commit-per-gesture contract item drags follow */
      if(pres) pres.guides=liveGuides(cg);
      drawCustomGuides(slideEl);
    }
    function up(e){
      document.removeEventListener('mousemove',mv);
      document.removeEventListener('mouseup',up);
      var v=cg[axis][idx];
      /* dropped back outside the page: that is how you delete one. A
         board's page is far bigger than the view, so there it is dropped
         outside the view. */
      var gone=v==null||v<0||v>100;
      if(!gone&&e&&stage&&typeof isStarboard==='function'&&isStarboard()){
        var vr=stage.getBoundingClientRect();
        gone=axis==='x'?(e.clientX<vr.left||e.clientX>vr.right)
          :(e.clientY<vr.top||e.clientY>vr.bottom);
      }
      if(gone){cg[axis].splice(idx,1);}
      else cg[axis][idx]=Math.round(v*100)/100;
      setCustomGuides(cg);drawCustomGuides(slideEl);
    }
    document.addEventListener('mousemove',mv);
    document.addEventListener('mouseup',up);
    mv(ev);
  }
  (function(){
    var rh=$('#ruler-h'),rv=$('#ruler-v');
    /* the rulers are pointer-events:none so they never block the canvas;
       they take pointer events only where a guide can be pulled from */
    if(rh) rh.addEventListener('mousedown',function(e){
      startGuideDrag(e,'y',null);});
    if(rv) rv.addEventListener('mousedown',function(e){
      startGuideDrag(e,'x',null);});
    /* the square where the two rulers meet arms the guide box, which is
       the same idea one dimension up: each ruler lays down a guide line,
       so their corner lays down a guide area */
    var rc=$('#ruler-corner');
    if(rc) rc.addEventListener('click',armGuideBox);
    if(stage) stage.addEventListener('mousedown',function(e){
      /* the picked box's Delete button: the press is its own, so the box
         stays picked and nothing under it is reached; the click deletes */
      if(e.target.closest&&e.target.closest('.cg-del')){
        e.preventDefault();e.stopPropagation();return;}
      /* Locked guides take no gesture at all: the markup dropped the box
         handles, and this is the same promise for the lines, which have
         none to drop (CSS takes their pointer too; this is the belt) */
      var gb=e.target.closest
        ?e.target.closest('.cg-edge,.cg-corner,.cg-grip'):null;
      if(!gb&&gbPickedHere()>=0) gbPick(-1);
      if(guidesLocked()) return;
      /* the primary button only: a right-click on a line must open the
         page's menu, not begin a drag */
      if(e.button) return;
      if(gb&&gb.parentNode&&gb.parentNode.classList.contains('cg-box')){
        e.stopPropagation();
        var gi=+gb.parentNode.dataset.i,sd=gb.dataset.side;
        /* the box is what is selected now, not the objects */
        var gl=stage.querySelector('.annot-layer');
        if(selIdxs().length&&gl){
          selAnnot=null;selSet=[];paintSel(gl);showFmt();}
        gbPick(gi);
        /* Two gestures on one box, and the handle decides which. The grip
           is the visible control; Alt or Shift on any handle is the
           shortcut, as with every other drag in the editor. */
        if(sd==='move'||e.altKey||e.shiftKey) startGuideBoxMove(e,gi);
        else startGuideBoxResize(e,gi,sd);
        return;
      }
      var g=e.target.closest?e.target.closest('.cguide'):null;
      if(!g) return;
      e.stopPropagation();
      startGuideDrag(e,g.dataset.ax,+g.dataset.i);
    },true);
    if(stage) stage.addEventListener('click',function(e){
      if(!(e.target&&e.target.closest&&e.target.closest('.cg-del'))) return;
      e.stopPropagation();
      gbDeletePicked();
    },true);
    /* The page's menu, from a press on a guide. The guides are siblings
       of the annotation layer (above it), not inside it, so a right-click
       on a line or a box handle never reached the layer's own listener
       and got the browser's menu instead -- right where the menu that
       lays a guide, locks them or clears them is wanted most. */
    if(stage) stage.addEventListener('contextmenu',function(e){
      if(!(e.target&&e.target.closest&&e.target.closest('.cguides'))) return;
      var layer=stage.querySelector('.annot-layer');
      if(!layer||mode!=='edit'||tool!=='select') return;
      e.preventDefault();
      var bx=e.target.closest('.cg-box');
      if(bx) gbPick(+bx.dataset.i);
      openCanvasMenu(layer,pres.slides[cur],e);
    });
  })();
  /* ---- pre-print check ------------------------------------------------
     Nothing here is new information: the DPI judgement, the margin, the
     page bounds and the page background were all already known. What was
     missing was one place that asks them all at once, before you send a
     poster to a shop that will print exactly what you gave it. */
  function rgbOf(c){
    var s=String(c||'').trim(),m;
    if((m=s.match(/^#?([0-9a-f]{3})$/i)))
      return m[1].split('').map(function(ch){
        return parseInt(ch+ch,16);});
    if((m=s.match(/^#?([0-9a-f]{6})/i)))
      return [parseInt(m[1].slice(0,2),16),parseInt(m[1].slice(2,4),16),
        parseInt(m[1].slice(4,6),16)];
    if((m=s.match(/rgba?\(\s*(\d+)\D+(\d+)\D+(\d+)/i)))
      return [+m[1],+m[2],+m[3]];
    return null;
  }
  function relLum(rgb){
    var a=rgb.map(function(v){
      v/=255;
      return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4);});
    return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2];
  }
  function contrast(c1,c2){
    var a=rgbOf(c1),b=rgbOf(c2);
    if(!a||!b) return null;
    var l1=relLum(a),l2=relLum(b);
    var hi=Math.max(l1,l2),lo=Math.min(l1,l2);
    return (hi+0.05)/(lo+0.05);
  }
  function preflight(){
    var s=pres.slides[cur],out=[];
    if(!s) return out;
    var layer=stage.querySelector('.annot-layer');
    var slideEl=stage.querySelector('.slide');
    var pg=pageOf(),m=marginPct();
    /* judged against what the slide draws (its own page and the deck's
       Body text), not white or black on the deck's page, which a theme or
       a slide's own background would make a different question */
    var lk=slideLook(s);
    var bg=lk.page,ink=lk.ink;
    function add(idx,sev,what,why){
      out.push({idx:idx,sev:sev,what:what,why:why});
    }
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide) return;
      var label=annotLabel(a);
      if(a.k==='cell'&&!a.ref){
        add(i,'err','Empty frame',
          'Nothing is in this frame yet (a figure, a picture, words), so '
          +'it prints blank.');
        return;
      }
      if(a.k==='cell'&&a.ref){
        var itc=resolveRef(a.ref);
        /* an unresolvable ref renders as nothing outside the editor —
           that silent blank was only ever discovered on the projector */
        if(!itc)
          add(i,'err',label+' cannot be shown',
            'Its notebook is not open and no copy is saved, so it shows '
            +'blank.');
        else if(itc.emb&&!cardEl(a.ref))
          add(i,'warn',label+' shows its saved copy',
            'Its notebook is not open. Open it to pick up changes.');
      }
      var r=layer?annotSeenPct(layer,s,i):null;
      if(!r&&a.w!=null&&a.h!=null)
        r={l:a.x,r:a.x+a.w,t:a.y,b:a.y+a.h};
      /* a board has no page edge: it prints whole, so nothing is off it */
      if(r&&!(typeof isStarboard==='function'&&isStarboard())){
        if(r.l<-0.5||r.t<-0.5||r.r>100.5||r.b>100.5)
          add(i,'err',label+' runs off the page',
            'Part of this is outside the page and will be cut off.');
        /* trimming is a printed poster's: a slide is shown whole */
        else if(pg.poster&&(r.l<m.x-0.5||r.t<m.y-0.5||r.r>100-m.x+0.5
                ||r.b>100-m.y+0.5))
          add(i,'warn',label+' is inside the margin',
            'Less than '+MARGIN_MM+' mm from the page edge, where a printer '
            +'may trim.');
      }
      if(a.k==='text'){
        if(!String(a.text||'').trim()&&!boxHasList(a))
          add(i,'warn','Empty text box','Nothing typed in it.');
        var fg=tokVal(a.color)||(isShapeText(a)&&shpInk(a,s))||ink;
        var against=shpGround(a,s)||((a.bg!==0&&a.bgc)?tokVal(a.bgc):bg);
        var cr=contrast(fg,against);
        if(cr!=null&&cr<4.5)
          add(i,cr<3?'err':'warn','Text is hard to read',
            'Contrast against the page is '+cr.toFixed(1)+':1. Aim for '
            +'4.5:1 or more.');
      }
    });
    /* a line thin enough to break up or vanish on press. 0.25mm is the
       usual print-shop floor for a reliable hairline; preflight is the
       only place that speaks in real millimetres, so it is the only place
       that can judge this. */
    (s.annots||[]).forEach(function(a,i){
      if(a.k!=='arrow'&&a.k!=='rect'&&a.k!=='draw') return;
      if(a.hide) return;
      var mmw=swMm(a,pg);
      if(mmw>=0.25) return;
      add(i,'warn','Line may not print ('+mmw.toFixed(2)+'mm)',
        'Under 0.25mm may not print. Thicken it with Weight.');
    });
    /* the pictures that print soft (measured here; nothing on the slide
       says so) */
    if(slideEl) figDpiList(slideEl).forEach(function(w){
      add(w.idx,'err','Figure will look blurred in print ('+w.dpi+' dpi)',
        'Save the figure at a higher dpi or as SVG, then press Home \u203a '
        +'Update.');
    });
    return out;
  }
  /* ---- The review centre ----
     "Is this ready?" in one panel. Each check (Print check, Tidy page,
     Check consistency, Words for review, Accessibility, Update) runs dry
     for its count and has one row, and a press on the row opens it. The
     checks of this slide come first, then those of the whole file. ---- */
  function renderReviewPane(){
    var list=$('#reviewpane-list'),head=$('#reviewpane-count');
    if(!list) return;
    list.innerHTML='';
    var total=0;
    function over(words){
      /* a board is one plane: nothing to divide the checks by */
      if(typeof isStarboard==='function'&&isStarboard()) return;
      var h=document.createElement('div');h.className='rv-cat-over';
      h.textContent=typeof kindTip==='function'?kindTip(words,list):words;
      list.appendChild(h);
    }
    /* `none`: what the count says when nothing is counted but the row is
       not clear either (a source Update could not read); `more`: why */
    function cat(name,count,fn,tip,none,more){
      total+=count||(none?1:0);
      var b=document.createElement('button');
      b.type='button';b.className='rv-cat';
      var nm=document.createElement('span');nm.className='rv-cat-nm';
      nm.innerHTML=name;b.appendChild(nm);
      var ct=document.createElement('span');
      ct.className='rv-cat-n'+(count||none?' has':'');
      ct.textContent=count?String(count):(none||'clear');
      b.appendChild(ct);
      if(more){
        var sc=document.createElement('span');sc.className='rv-cat-scope';
        sc.textContent=more;b.appendChild(sc);
      }
      if(tip) b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();fn();});
      list.appendChild(b);
    }
    over('This slide');
    cat(bic('flag')+' Print check',preflight().length,
      function(){showPreflight();},
      'Find blurry figures, faint words and objects off the page');
    cat(bic('align')+' Tidy page',tidyFindings().length,
      function(){showTidyPane();},
      'Find objects that nearly line up, uneven gaps and duplicates');
    over('Whole presentation');
    var r=standardise();
    cat(bic('scope')+' Check consistency',
      r.findings.filter(function(f){return f.sev==='warn';}).length+figLint().length,
      function(){var b2=$('#dsg-std'); if(b2) b2.click();},
      'Find text and figures that should match and do not');
    cat(bic('doc')+' Words for review',reviewLints().length,
      function(){var b3=$('#mi-review'); if(b3) b3.click();},
      'Read just the words, with a list of points to check');
    cat(bic('alttext')+' Accessibility',a11yFindings().length,
      function(){showA11y();},
      'Find missing alt text, headings not read first and faint words');
    /* a source the last Update could not read is "not read" here until a
       read of it succeeds, rather than "clear" beside "Could not read 1
       source" */
    var unread=(typeof updUnreadNames==='function')?updUnreadNames():[];
    /* an unloaded tab is "not compared" (its page is let go, nothing on it
       to compare), never "clear" */
    var asleep=(typeof updAsleep==='function')?updAsleep():[];
    var why=[];
    if(unread.length) why.push('Could not read '+unread.join(', '));
    if(asleep.length) why.push('The tab'+(asleep.length===1?' ':'s ')
      +asleep.map(function(x){return x.stem;}).join(', ')
      +(asleep.length===1?' is':' are')+' unloaded');
    cat(bic('reload')+' Update figures',staleFigures().length,
      function(){resyncAllFigures();},
      'Read the figures again from their notebooks and files',
      unread.length?'not read':asleep.length?'not compared':'',
      why.join('. '));
    if(head) head.textContent=total
      ?(total+' to look at')
      :'All clear';
  }
  /* ---- The accessibility check ----
     PowerPoint's Check Accessibility, for the three things it finds most:
     a picture nobody has described, a slide whose heading is not the first
     thing a screen reader reads, and words too faint against what is
     behind them. It covers the whole deck (Before you print covers this
     slide's ink), and every finding carries a one-click fix: write the alt
     text, read the heading first, or give the words the colour that reads.
     Contrast is WCAG's: 4.5:1, or 3:1 for large words (18pt, or 14pt
     bold). ---- */
  function a11yFindings(){
    var out=[];
    var deckBg=deckPageBg();
    (pres.slides||[]).forEach(function(sl,si){
      if(!sl) return;
      /* the slide's own page and the deck's Body text (slideLook) */
      var lkS=slideLook(sl);
      var bgS=lkS.page||deckBg,ink=lkS.ink;
      /* 1. a picture or a chart nobody has decided about */
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.hide||a.priv) return;
        /* figures from a notebook and clips are checked too */
        if(!(typeof altable==='function'?altable(a)
          :(a.k==='image'||a.k==='flip'||a.k==='chart'))) return;
        if(a.dec||(a.alt&&String(a.alt).trim())) return;
        out.push({sev:'err',si:si,i:i,
          what:(a.k==='chart'?'A chart':a.k==='video'?'A clip'
            :a.k==='cell'?'A figure':'A picture')+' with no alt text',
          why:'A screen reader can only say “'+(annotLabel(a)
            ||'image')+'”. Say what it shows, or mark it decorative.',
          fix:'Write alt text',
          run:function(){
            a11yGo(si,i);
            /* a draft written from what the object says about itself */
            if(typeof setAltText==='function') setAltText([i],altDraft(a,sl));
            /* the answer comes later: check again when the question
               closes, so the list says what is left */
            var ask=$('#ask-dlg');
            if(ask&&typeof MutationObserver==='function'){
              var mo=new MutationObserver(function(){
                if(!ask.hidden) return;
                mo.disconnect();setTimeout(renderA11y,0);});
              mo.observe(ask,{attributes:true,attributeFilter:['hidden']});
            }
          }});
      });
      /* 2. the heading is not read first */
      var hd=-1,hdAt=99;
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.k!=='text'||a.hide||a.ph||!String(a.text||'').trim()) return;
        if(!a.style||!isHeadingStyle(a.style)) return;
        var at=headingStyles().indexOf(a.style);
        if(at>=0&&at<hdAt){hdAt=at;hd=i;}
      });
      if(hd>=0){
        var ord=orderedIdx(sl).filter(function(j){
          var b=sl.annots[j];return b&&!b.priv&&!b.ph;});
        if(ord.length>1&&ord[0]!==hd){
          out.push({sev:'warn',si:si,i:hd,
            what:'The heading is not read first',
            why:'Read before the heading: “'+(annotLabel(
              sl.annots[ord[0]])||'another object')+'”.',
            fix:'Read the heading first',
            run:function(){
              ensureOids(sl);
              var rest=orderedIdx(sl).filter(function(j){return j!==hd;});
              sl.rord=[sl.annots[hd].oid].concat(rest.map(function(j){
                return sl.annots[j].oid;})).filter(Boolean);
              markDirty();
              a11yGo(si,hd);
              toast('The heading is now read first');
            }});
        }
      }
      /* 3. words too faint to read */
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.k!=='text'||a.hide||a.priv||a.ph) return;
        if(!String(a.text||'').trim()&&!boxHasList(a)) return;
        var fg=tokVal(a.color)||(isShapeText(a)&&shpInk(a,sl))||ink;
        var against=shpGround(a,sl)||((a.bg!==0&&a.bgc)?tokVal(a.bgc):bgS);
        var cr=contrast(fg,against);
        if(cr==null) return;
        var pt=sizePt(+a.size||2.6);
        var need=(pt>=18||(pt>=14&&a.b))?3:4.5;
        if(cr>=need) return;
        var light=contrast('#ffffff',against)||0,
            dark=contrast('#0b141d',against)||0;
        var to=light>=dark?'#ffffff':'#0b141d';
        out.push({sev:cr<3?'err':'warn',si:si,i:i,
          what:'Words too faint to read',
          why:'“'+String(a.text||'').trim().split('\n')[0].slice(0,40)
            +'” is '+cr.toFixed(1)+':1 against what is behind it; '
            +'words this size need '+need+':1.',
          fix:to==='#ffffff'?'Use white words':'Use dark words',
          run:function(){
            a.color=to;markDirty();a11yGo(si,i);
            toast('The contrast is now '+((contrast(to,against)||0)
              .toFixed(1))+':1');
          }});
      });
      /* 4. link text that does not say where it goes */
      (sl.annots||[]).forEach(function(a,i){
        if(!a||a.k!=='text'||a.hide||a.priv||a.ph) return;
        var bad=a11yLinkWords(a);
        if(!bad) return;
        out.push({sev:'warn',si:si,i:i,what:bad.what,why:bad.why,
          fix:'Go to the object',run:function(){a11yGo(si,i);}});
      });
    });
    /* check 5: slides are listed by title, so a slide a screen reader
       cannot name, or names twice, is flagged */
    var seen={};
    (pres.slides||[]).forEach(function(sl,si){
      if(!sl||sl.hide) return;
      if(typeof slideIsAlt==='function'&&slideIsAlt(si)) return;
      var t=a11yTitle(sl);
      if(!t){
        out.push({sev:'warn',si:si,i:null,what:'No title',
          why:'This slide has no title: give one line a heading style '
            +'(Home \u203a Styles).',
          fix:'Go to the slide',run:function(){a11yGo(si,null);}});
        return;
      }
      var k=t.toLowerCase();
      if(seen[k]!=null){
        out.push({sev:'warn',si:si,i:null,what:'The same title as slide '
            +(seen[k]+1),
          why:'\u201c'+t.slice(0,60)+'\u201d twice: add a word that tells '
            +'them apart.',
          fix:'Go to the slide',run:function(){a11yGo(si,null);}});
      } else seen[k]=si;
    });
    return out;
  }
  /* the title a screen reader names a slide by: its heading, or a title
     slide's title */
  function a11yTitle(sl){
    var t=(typeof slideHeading==='function')?slideHeading(sl):'';
    if(!t&&sl.layout==='title') t=String(sl.title||'').trim().split('\n')[0];
    return t;
  }
  /* link words that say nothing of where they go: "click here", or the
     address itself, read out a character at a time */
  var A11Y_VAGUE=/^(click here|click|here|link|this link|this|more|read more|learn more|see more|go|website|page)$/i;
  function a11yLinkWords(a){
    var txt=String(a.text||''),m,re=/\[([^\]]+)\]\(([^)\s]+)\)/g;
    while((m=re.exec(txt))){
      var lab=m[1].trim();
      if(A11Y_VAGUE.test(lab)) return {what:'Unclear link words',
        why:'Say where \u201c'+lab+'\u201d goes, '
          +'e.g. \u201cthe ERA5 data\u201d.'};
      if(/^(https?:\/\/|www\.)/i.test(lab)) return {what:'A web address as link words',
        why:'\u201c'+lab.slice(0,48)+'\u201d is read out letter by '
          +'letter: use words that say where it goes.'};
    }
    var bare=txt.replace(re,'').match(/(^|[\s(])(https?:\/\/[^\s<)]{24,})/);
    if(bare) return {what:'A web address as link words',
      why:'\u201c'+bare[2].slice(0,48)+'\u2026\u201d is read out letter '
        +'by letter: write [words](address) instead.'};
    if(a.link&&a.link.to==='url'){
      var w=txt.trim();
      if(A11Y_VAGUE.test(w)||/^(https?:\/\/|www\.)/i.test(w))
        return {what:'Unclear link words',
          why:'This box links to '+String(a.link.href||'a page').slice(0,48)
            +', but the box\u2019s words do not say where.'};
    }
    return null;
  }
  /* ---- Alt text drafted from a figure ----
     Drafts alt text from what a figure says about itself. A chart uses its
     kind, series, categories and peak; a notebook figure uses the title
     and axis labels from its cell's code; a flip book uses its figures;
     every kind adds its caption. The draft is a suggestion and is never
     applied without being asked. */
  function altDraft(a,sl){
    if(!a) return '';
    var bits=[];
    if(a.k==='chart'){
      var d=null,ch=chsStart(a);
      try{d=chartParse(ch);}catch(e){d=null;}
      if(d){
        /* use the gallery's names: a histogram, a box plot and a
           waterfall are not "a histogram chart" */
        var kind=ch.ct?chartKindName(ch).toLowerCase():'';
        var whole=/^(hist|box)$/.test(ch.ct||'');
        var series=(d.series||[]).filter(function(se){return se&&se.name;});
        var cats=(d.cats||[]).map(String);
        var t=String(a.name||'').trim();
        var s1=(/^a/.test(kind)?'An ':'A ')+(kind?kind+(whole?'':' '):'')
          +(whole?'':'chart')+(t?' of '+t:'');
        if((ch.ct==='pie'||ch.ct==='doughnut')&&cats.length)
          s1+=' in '+cats.length+' slices: '+cats.slice(0,6).join(', ')
            +(cats.length>6?' and more':'');
        else {
          if(series.length) s1+=' of '+series.slice(0,4).map(function(se){
            return se.name;}).join(', ')+(series.length>4?' and more':'');
          if(cats.length>1&&!whole)
            s1+=', from '+cats[0]+' to '+cats[cats.length-1];
        }
        bits.push(s1+'.');
        var top=null;
        series.forEach(function(se){
          (se.ys||[]).forEach(function(y,j){
            var v=+y;
            if(y!=null&&isFinite(v)&&(!top||v>top.v)) top={v:v,se:se.name,c:cats[j]};
          });
        });
        if(top&&series.length&&!/^(pie|doughnut|waterfall)$/.test(ch.ct||'')
          &&!whole)
          bits.push('Highest: '+top.v+(top.c!=null?' ('+(series.length>1
            ?top.se+', ':'')+top.c+')':'')+'.');
      }
    } else if(a.k==='flip'){
      var n=(a.frames||a.imgs||a.items||[]).length;
      bits.push('A flip book'+(n?' of '+n+' figures':'')+'.');
    } else {
      var it=(a.k==='cell'&&a.ref&&typeof resolveRef==='function')
        ?resolveRef(a.ref):null;
      var code=String((it&&it.code)||'');
      var lab={};
      var re=/(?:set_|plt\.|fig\.|\b)(xlabel|ylabel|title|suptitle)\(\s*[rfbu]*(['"])((?:\\.|(?!\2).)*?)\2/g,m;
      while((m=re.exec(code))){if(!lab[m[1]]) lab[m[1]]=m[3];}
      var ttl=lab.title||lab.suptitle||(it&&it.title)||'';
      if(ttl&&!/^(figure|output|image|plot)\s*\d*$/i.test(ttl))
        bits.push(String(ttl).replace(/\$/g,'')+'.');
      if(lab.ylabel&&lab.xlabel)
        bits.push(lab.ylabel.replace(/\$/g,'')+' against '
          +lab.xlabel.replace(/\$/g,'')+'.');
      else if(lab.ylabel||lab.xlabel)
        bits.push('Axis: '+(lab.ylabel||lab.xlabel).replace(/\$/g,'')+'.');
      if(a.k==='video') bits.unshift('A clip.');
    }
    /* ...and its caption, which says what the author meant by it */
    if(sl&&typeof capOfFig==='function'){
      var ci=capOfFig(sl,a),cap=ci>=0?sl.annots[ci]:null;
      var ct=cap?String(cap.text||'').trim().replace(/\s+/g,' '):'';
      if(ct) bits.push(ct.replace(/^(figure|fig\.?|table)\s*\d+[.:]?\s*/i,'')
        .replace(/([^.!?])$/,'$1.'));
    }
    return bits.join(' ').trim();
  }
  /* ---- Colour-blindness view ----
     Applies the Machado, Oliveira and Fernandes matrices (2009, severity
     1) for the three kinds as SVG filters on the slide; "No colour" is
     greyscale. Only the slide being edited is filtered, and the filter is
     removed when the panel closes. */
  var A11Y_CVD={
    deut:'0.367322 0.860646 -0.227968 0 0 0.280085 0.672501 0.047413 0 0 '
      +'-0.011820 0.042940 0.968881 0 0 0 0 0 1 0',
    prot:'0.152286 1.052583 -0.204868 0 0 0.114503 0.786281 0.099216 0 0 '
      +'-0.003882 -0.048116 1.051998 0 0 0 0 0 1 0',
    trit:'1.255528 -0.076749 -0.178779 0 0 -0.078411 0.930809 0.147602 0 0 '
      +'0.004733 0.691367 0.303900 0 0 0 0 0 1 0'};
  function a11yCvdSet(v){
    var st=$('#deck-stage'); if(!st) return;
    if(v&&A11Y_CVD[v]&&!document.getElementById('jv-cvd-defs')){
      var ns='http://www.w3.org/2000/svg';
      var svg=document.createElementNS(ns,'svg');svg.id='jv-cvd-defs';
      svg.setAttribute('aria-hidden','true');
      svg.style.cssText='position:absolute;width:0;height:0;overflow:hidden';
      Object.keys(A11Y_CVD).forEach(function(k){
        var f=document.createElementNS(ns,'filter');f.id='jv-cvd-'+k;
        f.setAttribute('color-interpolation-filters','linearRGB');
        var cm=document.createElementNS(ns,'feColorMatrix');
        cm.setAttribute('type','matrix');cm.setAttribute('values',A11Y_CVD[k]);
        f.appendChild(cm);svg.appendChild(f);
      });
      deckEl.appendChild(svg);
    }
    st.style.filter=!v?'':v==='grey'?'grayscale(1)'
      :A11Y_CVD[v]?'url(#jv-cvd-'+v+')':'';
    deckEl.classList.toggle('a11y-cvd-on',!!v);
    var sel=$('#a11y-cvd'); if(sel&&sel.value!==(v||'')) sel.value=v||'';
  }
  /* go to the finding: its slide, with the object selected */
  function a11yGo(si,i){
    if(si!==cur){cur=si;activePane=-1;}
    selAnnot=(i==null?null:i);selSet=(i==null?[]:[i]);
    refresh();
  }
  function renderA11y(){
    var list=$('#a11ypane-list'),head=$('#a11ypane-count');
    if(!list) return;
    var found=a11yFindings();
    var errs=found.filter(function(f){return f.sev==='err';}).length;
    if(head) head.textContent=found.length
      ?(found.length+' to look at'+(errs?', '+errs+' serious':''))
      :'Nothing to fix';
    list.innerHTML='';
    /* nothing found: the count line above already says so */
    if(!found.length) return;
    found.forEach(function(f){
      var row=document.createElement('div');
      row.className='pf-row pf-'+f.sev+' a11y-row';
      var go=document.createElement('button');
      go.type='button';go.className='a11y-go';
      go.title='Go to slide '+slideNoSay(f.si);
      go.innerHTML='<span class="pf-what">'+esc('Slide '+slideNoSay(f.si)+': '
        +f.what)+'</span><span class="pf-why">'+esc(f.why)+'</span>';
      go.addEventListener('click',function(){a11yGo(f.si,f.i);});
      row.appendChild(go);
      var fx=document.createElement('button');
      fx.type='button';fx.className='dbtn a11y-fix';
      fx.textContent=f.fix;
      fx.addEventListener('click',function(e){
        e.stopPropagation();f.run();
        setTimeout(renderA11y,0);});
      row.appendChild(fx);
      list.appendChild(row);
    });
  }
  /* the findings and the drafts, for the browser suites */
  window.SemDeckA11y=function(){
    return a11yFindings().map(function(f){
      return {si:f.si,i:f.i,what:f.what,why:f.why,fix:f.fix};});};
  window.SemDeckA11yShow=function(){showA11y();};
  window.SemDeckAltDraft=function(si,i){
    var sl=(pres.slides||[])[si];
    return altDraft(sl&&sl.annots[i],sl);};
  function showA11y(){
    var p=$('#a11ypane'); if(!p) return;
    paneShow('a11ypane');renderA11y();
    /* the colour-blind view chosen here is removed with the panel */
    var sel=$('#a11y-cvd');
    if(sel&&!sel._wired){
      sel._wired=true;
      sel.addEventListener('change',function(){a11yCvdSet(sel.value);});
      if(typeof MutationObserver==='function')
        new MutationObserver(function(){if(p.hidden) a11yCvdSet('');})
          .observe(p,{attributes:true,attributeFilter:['hidden']});
    }
  }
  /* a check that found nothing is its title row alone: the count beside
     the name has said so, and the window is as wide as that row */
  function ovBare(list,on){
    list.hidden=on;
    var ov=list.closest('.img-ov');
    if(ov) ov.classList.toggle('ov-bare',on);
  }
  function renderPreflightInto(list,head){
    if(!list) return;
    var issues=preflight();
    var errs=issues.filter(function(x){return x.sev==='err';}).length;
    if(head) head.textContent=issues.length
      ?(issues.length+' to look at'+(errs?', '+errs+' serious':''))
      :'Ready to print';
    list.innerHTML='';
    ovBare(list,!issues.length);
    issues.forEach(function(x){
      var row=document.createElement('button');
      row.className='pf-row pf-'+x.sev;
      row.innerHTML='<span class="pf-what">'+esc(x.what)+'</span>'
        +'<span class="pf-why">'+esc(x.why)+'</span>';
      if(x.idx!=null) row.addEventListener('click',function(){
        var l=stage.querySelector('.annot-layer');
        if(l) selectAnnot(l,x.idx);
      });
      list.appendChild(row);
    });
  }
  function renderPreflightOverview(){
    renderPreflightInto($('#pf-ov-body'),$('#pf-ov-sub'));
  }
  function renderPreflight(){
    renderPreflightInto($('#preflight-list'),$('#preflight-count'));
    var ov=$('#pf-ov');
    if(ov&&!ov.hidden) renderPreflightOverview();
  }
  /* ---- Page at reading size ----
     100% is the page at its printed size (applyZoom: mm/25.4*96 CSS px),
     so Actual size is that width. A page read from d metres looks as it
     does on a screen an arm's length away (0.6 m), scaled by 0.6/d. The
     view is removed, the page stays zoomed, and the zoom box shows the
     level. */
  function pfSeeAt(d){
    var ov=$('#pf-ov');
    if(ov&&!ov.hidden) overlayHide(ov);
    /* the zoom is the page's share of the window (pageFit): 100% of the
       printed size is the page's natural width over its fitted one */
    var pg=pageOf();
    var natural=pg.mm[0]/25.4*96;
    var fitW=Math.min(pageRoom[0],pageRoom[1]*pg.aw/pg.ah)||natural;
    setZoom((natural/fitW)*(d>0?0.6/d:1));
    toast(d>0?'This is how the page looks from '+d+' m away'
      :'This is about the printed size'+(pg&&pg.mm?', '+pg.mm[0]+' \u00d7 '
        +pg.mm[1]+' mm':'')+'. Scroll to see the rest',7000);
  }
  /* opens the full-screen view; the pane is kept for the pane owner */
  function showPreflight(){
    var ov=$('#pf-ov');
    if(ov){
      if(!ov.hidden){overlayHide(ov);return;}
      renderPreflightOverview();overlayShow($('#vw-preflight'),ov);return;
    }
    paneShow('preflight');renderPreflight();
  }
  (function(){
    var pf=$('#vw-preflight');
    if(pf) pf.addEventListener('click',function(e){
      e.stopPropagation();showPreflight();});
    var pov=$('#pf-ov');
    $$('#pf-see [data-pf-d]').forEach(function(b){
      b.addEventListener('click',function(){pfSeeAt(+b.dataset.pfD||0);});});
    var poc=$('#pf-ov-close');
    if(poc) poc.addEventListener('click',function(){overlayHide(pov);});
    var por=$('#pf-ov-rerun');
    if(por) por.addEventListener('click',renderPreflightOverview);
    if(pov) pov.addEventListener('click',function(e){
      if(e.target.closest&&e.target.closest('.pf-row'))
        setTimeout(function(){overlayHide(pov);},0);
    });
    var btn=$('#vw-check'),pane=$('#reviewpane');
    if(btn) btn.addEventListener('click',function(){
      if(!pane) return;
      if(pane.hidden){paneShow('reviewpane');renderReviewPane();}
      else paneHide('reviewpane');
    });
    var rvc=$('#reviewpane-close');
    if(rvc) rvc.addEventListener('click',function(){
      paneHide('reviewpane');
    });
    var rvr=$('#reviewpane-rerun');
    if(rvr) rvr.addEventListener('click',renderReviewPane);
    var axc=$('#a11ypane-close');
    if(axc) axc.addEventListener('click',function(){paneHide('a11ypane');});
    var axr=$('#a11ypane-rerun');
    if(axr) axr.addEventListener('click',renderA11y);
    var cl=$('#preflight-close');
    if(cl) cl.addEventListener('click',function(){
      paneHide('preflight');
    });
    var re=$('#preflight-rerun');
    if(re) re.addEventListener('click',renderPreflight);
  })();
  /* ---- Object history ----
     Per-object history, built on three rules.

     1. The history is derived, not recorded. undoStack holds a full
        snapshot of the deck at every step, so an object's past is those
        snapshots read through the object's identity. There is no second
        log to keep in step with Ctrl+Z.

     2. Restoring a past state is an edit, not a rewind. It writes that
        state onto the object as it is now and adds one ordinary undo
        entry. Nothing is popped off the global stack, and Ctrl+Z undoes
        the restore.

     3. Identity is lazy. An index is not identity, because an insert or
        delete shifts later objects. Objects carry an `oid`, minted by
        ensureOids on first sight. It is idempotent and re-mints a
        duplicate, which is what a copied annot arrives with.

     The scope is one slide. */
  var oidSeq=0;
  function mintOid(){
    return 'o'+(oidSeq++).toString(36)
      +Math.random().toString(36).slice(2,6);
  }
  function ensureOids(s){
    if(!s||!s.annots) return;
    var seen={};
    s.annots.forEach(function(a){
      if(!a) return;
      if(!a.oid||seen[a.oid]) a.oid=mintOid();
      seen[a.oid]=1;
    });
  }
  /* the things worth naming when they change. A caption saying "x, y, w"
     is a diff; one saying "moved, resized" is a sentence. */
  var OH_WORDS={x:'moved',y:'moved',w:'resized',h:'resized',
    x1:'moved',y1:'moved',x2:'moved',y2:'moved',mid:'re-routed',
    size:'text size',color:'colour',bg:'background',bgc:'background',
    txcol:'colour',bgcol:'background',
    font:'typeface',style:'text style',text:'text',rot:'rotation',
    fill:'fill',fillc:'fill',grad:'fill',fp:'fill',sw:'line weight',
    blend:'blend',pfx:'picture corrections',cw:'column widths',
    align:'alignment',lh:'line spacing',pspace:'paragraph spacing',
    ref:'figure',crop:'crop',op:'opacity',
    lock:'lock',hide:'hidden',grp:'grouping',anim:'animation',
    b:'bold',i:'italic',u:'underline',strike:'strike'};
  function ohChanges(prev,now){
    if(!prev) return 'created';
    var words=[],seen={};
    var keys={};
    Object.keys(prev).forEach(function(k){keys[k]=1;});
    Object.keys(now).forEach(function(k){keys[k]=1;});
    Object.keys(keys).forEach(function(k){
      if(k==='oid') return;
      if(JSON.stringify(prev[k])===JSON.stringify(now[k])) return;
      /* a key with no word of its own is never shown raw */
      var w=OH_WORDS[k]||'other settings';
      if(!seen[w]){seen[w]=1;words.push(w);}
    });
    if(!words.length) return 'no visible change';
    return words.slice(0,4).join(', ')
      +(words.length>4?' and more':'');
  }
  /* How far back to look. The undo stack is 50 deep and each entry is the
     whole deck as a string, so reading it means parsing up to 50 decks.
     That is done only while the pane is open, and only over the recent
     end of the stack. */
  var OH_DEPTH=24;
  function objHistory(oid){
    if(!oid) return [];
    var snaps=undoStack.slice(-OH_DEPTH).concat([histState()]);
    var out=[];
    snaps.forEach(function(js){
      var d;try{d=histParse(js);}catch(e){return;}
      var sl=(d.slides||[])[cur];
      if(!sl||!sl.annots) return;
      var hit=null;
      sl.annots.forEach(function(a){if(a&&a.oid===oid) hit=a;});
      if(!hit) return;
      var sig=JSON.stringify(hit);
      if(out.length&&out[out.length-1].sig===sig) return;
      out.push({a:hit,sig:sig});
    });
    /* newest first: the state you are looking at is the one you are
       asking about, and the interesting rows are the ones near it */
    out.reverse();
    out.forEach(function(e,k){
      e.what=ohChanges(out[k+1]?out[k+1].a:null,e.a);
      e.now=(k===0);
    });
    return out;
  }
  /* a schematic of a past state, not a render of it. Rendering an
     arbitrary historical annot would mean running renderAnnots against a
     slide that does not exist; the thing a person actually needs off a
     timeline row is "which one was this" — the shape, the colour, and
     the words if it had any. */
  /* big enough that a 38px schematic would be a lie about it */
  function ohIsBig(a){
    if(!a) return false;
    if(a.k==='table'||a.k==='cell'||a.k==='flip'||a.k==='chart')
      return true;
    return ((a.w||0)*(a.h||0))>=1200;
  }
  function ohThumb(a){
    var d=document.createElement('div'),words=a.k==='text';
    d.className='oh-thumb';
    var w=Math.max(6,Math.min(100,a.w||18));
    var h=Math.max(6,Math.min(100,a.h||(isShapeText(a)&&a.fh)||12));
    /* (a width is a share of the page's width, a height of its height) */
    var pg=pageOf(pres.slides[cur]);
    d.style.setProperty('--oh-ar',(w*pg.aw/(h*pg.ah)).toFixed(3));
    if(isShp(a)){
      var col=strokeCol(a);
      if((a.shape||'rect')!=='rect'){
        /* its own outline, as a thumbnail draws it */
        d.classList.add('oh-shape');
        d.appendChild(drawShapeSvg(a.shape,col,1,a,'oh'+(miniSeq++),null));
      } else {
        d.style.borderColor=col;
        if(a.fill||a.grad) d.style.background=cssFill(a,col);
      }
      words=words&&!!String(a.text||'').trim();
    } else if(words&&a.bg!==0&&a.bgc) d.style.background=tokVal(a.bgc);
    if(words){
      d.classList.add('oh-text');
      var t=document.createElement('span');
      t.textContent=String(a.text||'').trim().slice(0,40)||'(empty)';
      d.appendChild(t);
      if(a.color) d.style.color=tokVal(a.color);
    } else if(a.k==='arrow'){
      d.classList.add('oh-line');
      d.style.borderColor=strokeCol(a);
    } else if(!isShp(a)){
      d.classList.add('oh-block');
      d.textContent=annotLabel(a);
    }
    return d;
  }
  var ohOid=null;
  /* draws the same states into whichever host asks: the dock pane or the
     full-screen view */
  function renderObjHistInto(list,head,ttl){
    if(!list) return;
    list.innerHTML='';
    /* Deselecting or moving to a title is not deletion. The pane follows
       the current selection now, so give that state its own honest empty
       message instead of claiming the last object disappeared. */
    if(!ohOid){
      ovBare(list,false);
      if(ttl) ttl.textContent='This object';
      if(head) head.textContent='';
      var empty=document.createElement('div');
      empty.className='pf-ok';
      empty.textContent='Select an object to see its recent history.';
      list.appendChild(empty);
      return;
    }
    var s=pres.slides[cur];
    var live=null;
    (s&&s.annots||[]).forEach(function(a,i){
      if(a&&a.oid===ohOid) live={a:a,i:i};});
    if(ttl) ttl.textContent=live?annotLabel(live.a):'This object';
    var hist=objHistory(ohOid);
    if(head) head.textContent=!live
      ?'this object is gone'
      :(hist.length===1?'No changes yet'
        :hist.length+' states');
    /* with nothing earlier to go back to, the count has said it all */
    ovBare(list,!!live&&hist.length<2);
    if(list.hidden) return;
    if(!live){
      var g=document.createElement('div');
      g.className='pf-ok';
      g.textContent='This object is no longer on the page.';
      list.appendChild(g);
      return;
    }
    /* ---- A table of rows ----
       Four columns: when, what changed, what it looked like, and the way
       back. A small object draws its schematic in the row; a large one (a
       table, a figure, a flip book) gets a preview button instead, because
       a small schematic of it says nothing. */
    var head=document.createElement('div');
    head.className='oh-head';
    ['When','What changed','Looked like',''].forEach(function(t){
      var c=document.createElement('div');
      c.className='oh-hc';c.textContent=t;head.appendChild(c);
    });
    list.appendChild(head);
    hist.forEach(function(e,k){
      var row=document.createElement('div');
      row.className='oh-row'+(e.now?' oh-now':'');
      var when=document.createElement('div');
      when.className='oh-c oh-when';
      when.textContent=e.now?'now':(k===hist.length-1?'earliest kept'
        :(k+' step'+(k===1?'':'s')+' ago'));
      row.appendChild(when);
      var what=document.createElement('div');
      what.className='oh-c oh-what';what.textContent=e.what;
      what.title=e.what;
      row.appendChild(what);
      var look=document.createElement('div');
      look.className='oh-c oh-look';
      if(ohIsBig(e.a)){
        var pb=document.createElement('button');
        pb.className='dbtn oh-prev';
        pb.textContent='Preview';
        pb.title='See this state bigger';
        pb.addEventListener('click',function(ev){
          ev.stopPropagation();
          var open=row.classList.toggle('oh-open');
          pb.textContent=open?'Hide':'Preview';
          if(open){
            var big=ohThumb(e.a);
            big.classList.add('oh-big');
            row.appendChild(big);
          } else {
            var b2=row.querySelector('.oh-big');
            if(b2) b2.remove();
          }
        });
        look.appendChild(pb);
      } else look.appendChild(ohThumb(e.a));
      row.appendChild(look);
      var act=document.createElement('div');
      act.className='oh-c oh-act';
      if(!e.now){
        var b=document.createElement('button');
        b.className='dbtn oh-do';b.textContent='Revert';
        b.title='Go back to this state';
        b.addEventListener('click',function(){ohRestore(e.a);});
        act.appendChild(b);
      }
      row.appendChild(act);
      list.appendChild(row);
    });
  }
  function renderObjHist(){
    renderObjHistInto($('#objhist-list'),$('#objhist-count'),
      $('#objhist-t'));
  }
  function renderObjHistOverview(){
    renderObjHistInto($('#oh-ov-body'),$('#oh-ov-sub'),$('#oh-ov-t'));
  }
  /* the ribbon button on the Object tab; opens the full-screen view the
     other reviews use */
  function ohOverviewBoot(){
    var btn=$('#fmt-hist'),ov=$('#oh-ov');
    if(!btn||!ov) return;
    btn.addEventListener('click',function(e){
      e.stopPropagation();
      var s=pres.slides[cur],a=annotByIdx(s,selAnnot);
      if(!a){toast('Select something first');return;}
      ensureOids(s);
      ohOid=a.oid;
      renderObjHistOverview();
      overlayShow(btn,ov);
    });
    var cl=$('#oh-ov-close');
    if(cl) cl.addEventListener('click',function(){overlayHide(ov);});
  }
  function ohRestore(past){
    var s=pres.slides[cur];
    var at=-1;
    (s&&s.annots||[]).forEach(function(a,i){
      if(a&&a.oid===ohOid) at=i;});
    if(at<0){renderObjHist();return;}
    /* replace the object's fields wholesale, keeping its identity and
       its place in the array — the array position is the stacking order,
       and restoring a look must not send it to the front */
    var keep=s.annots[at].oid;
    s.annots[at]=deep(past);
    s.annots[at].oid=keep;
    markDirty();
    var l=stage.querySelector('.annot-layer');
    if(l){renderAnnots(l,s);selectAnnot(l,at);}
    toast('Earlier state put back');
    renderObjHist();
  }
  function showObjHist(){
    var s=pres.slides[cur];
    /* selAnnot is the primary (clicked) item. A group's last array member
       is not necessarily that item, so using selIdxs().at(-1) made the
       pane jump to a different group member on its next refresh. */
    var a=s&&typeof selAnnot==='number'&&(s.annots||[])[selAnnot];
    if(!a){toast('Select an object first');return;}
    var pane=$('#objhist'); if(!pane) return;
    paneShow('objhist');
    syncInspectorPanes(true);
  }
  (function(){
    var cl=$('#objhist-close');
    if(cl) cl.addEventListener('click',function(){
      var p=$('#objhist'); if(p) p.hidden=true;
      syncPaneDock();
    });
  })();
  /* ---- Tidy up this page ----
     A third check beside preflight() (does the page survive a printer)
     and standardise() (does the deck agree with itself). This one asks
     whether the page is sloppy: everything is individually fine but
     collectively untidy.

     It only reports. Nothing moves until a button is pressed, and each
     button fixes one finding.

     Two tolerances:
       near    an edge out by less than this counts as aligned.
       Apart   out by more than this is a decision, not a slip.
     Between them is the band where someone meant to line things up and
     missed. */
  var TIDY_NEAR=0.12, TIDY_APART=1.6;
  /* gaps: uneven by more than this fraction of the mean is deliberate
     (a wide gutter between two blocks), under it is a wobble */
  var TIDY_GAP_REL=0.28;
  function tidyRects(layer,s){
    var out=[];
    (s.annots||[]).forEach(function(a,i){
      if(!a||a.hide||a.k==='arrow') return;
      /* an empty box of the layout shows nothing, so nothing of it can be
         out of line */
      if(a.ph||(a.k==='cell'&&!a.ref&&a.slot)) return;
      /* a pinned object is not moved by anything else on the canvas, so
         offering to move it here would be a button that lies (T3) */
      if(pinned(a)) return;
      var r=annotTurnedPct(layer,s,i);
      if(r) out.push({i:i,a:a,r:r});
    });
    return out;
  }
  /* group values that are nearly-but-not-exactly equal. Returns only the
     clusters worth reporting: two or more members, and a spread inside
     the "meant to line up and missed" band. */
  function tidyClusters(items,read){
    var v=items.map(function(x){return {x:x,v:read(x.r)};});
    v.sort(function(p,q){return p.v-q.v;});
    var out=[],run=[v[0]];
    for(var k=1;k<v.length;k++){
      if(v[k].v-run[run.length-1].v<=TIDY_APART) run.push(v[k]);
      else {out.push(run);run=[v[k]];}
    }
    out.push(run);
    return out.filter(function(r){
      if(r.length<2) return false;
      var sp=r[r.length-1].v-r[0].v;
      return sp>TIDY_NEAR&&sp<=TIDY_APART;
    });
  }
  function tidyMedian(v){
    var a=v.slice().sort(function(p,q){return p-q;});
    return a[Math.floor(a.length/2)];
  }
  /* what makes two objects the same thing rather than two like things.
     Geometry alone is not enough — two equal-sized swatches side by side
     are a design, not a mistake — so content has to agree too. */
  function tidySig(a){
    if(a.k==='text') return 'text:'+String(a.text||'').trim().slice(0,80);
    if(a.k==='cell') return 'cell:'+(a.ref||'');
    if(a.k==='image') return 'image:'+String(a.src||'').slice(0,64);
    if(a.k==='video') return 'video:'+String(a.vkey||'');
    if(a.k==='web') return 'web:'+String(a.url||'');
    if(a.k==='code') return 'code:'+String(a.text||'').trim().slice(0,80);
    if(a.k==='html') return 'html:'+String(a.html||'').trim().slice(0,80);
    if(a.k==='rect')
      return 'rect:'+(a.shape||'box')+':'+(a.color||'')+':'+(a.fillc||'');
    if(a.k==='table') return 'table:'+JSON.stringify(a.rows||[]).slice(0,80);
    return a.k;
  }
  var TIDY_EDGES=[
    ['l','left edges',function(r){return r.l;},true],
    ['cx','centres',function(r){return (r.l+r.r)/2;},true],
    ['r','right edges',function(r){return r.r;},true],
    ['t','top edges',function(r){return r.t;},false],
    ['cy','middles',function(r){return (r.t+r.b)/2;},false],
    ['b','bottom edges',function(r){return r.b;},false]
  ];
  /* One of the objects `all`, moved by its own amount. A figure's caption
     goes along with it, unless the caption is one of them too. */
  function tidyShift(x,all,dx,dy){
    _capMoving=all.some(function(y){
      return x.a.cap&&y.a.capOf===x.a.cap;})?1:0;
    try{shiftAnnot(x.a,dx,dy);}finally{_capMoving=0;}
  }
  function tidyFindings(){
    var s=pres.slides[cur];
    var layer=stage?stage.querySelector('.annot-layer'):null;
    if(!s||!layer) return [];
    var items=tidyRects(layer,s);
    var out=[];
    if(items.length<2) return out;

    /* ---- 1. nearly aligned ---- */
    var seen={};
    TIDY_EDGES.forEach(function(e){
      tidyClusters(items,e[2]).forEach(function(cl){
        /* one physical near-miss shows up on l, cx and r at once when the
           widths match. Report it once, on whichever edge it is tightest
           — that is the one the eye is reading. */
        var sig=e[3]+'|'+cl.map(function(m){return m.x.i;}).sort().join(',');
        var sp=cl[cl.length-1].v-cl[0].v;
        if(seen[sig]&&seen[sig].sp<=sp) return;
        var target=tidyMedian(cl.map(function(m){return m.v;}));
        var f={kind:'align',sev:'warn',sp:sp,
          list:cl.map(function(m){return {si:cur,ai:m.x.i,a:m.x.a};}),
          head:cl.length+' objects are not quite lined up',
          why:'Their '+e[1]+' are '+gapMm(sp,e[3])+' apart.',
          act:'Line up the '+e[1],
          fix:(function(cl2,rd,horiz,tgt){return function(){
            var all=cl2.map(function(m){return m.x;});
            cl2.forEach(function(m){
              var d=tgt-rd(m.x.r);
              tidyShift(m.x,all,horiz?d:0,horiz?0:d);
            });
            return cl2.length;
          };})(cl,e[2],e[3],target)};
        seen[sig]=f;
      });
    });
    Object.keys(seen).forEach(function(k){out.push(seen[k]);});

    /* ---- 2. gaps that wobble ---- */
    [true,false].forEach(function(horiz){
      var done={};
      items.forEach(function(x){
        var run=bandMates(layer,s,x.i,horiz)
          .filter(function(i){
            return items.some(function(y){return y.i===i;});});
        if(run.length<3) return;
        var key=run.slice().sort().join(',');
        if(done[key]) return;
        done[key]=1;
        var rs=run.map(function(i){
          return items.filter(function(y){return y.i===i;})[0];})
          .filter(Boolean);
        rs.sort(function(p,q){
          return horiz?(p.r.l-q.r.l):(p.r.t-q.r.t);});
        var gaps=[];
        for(var k=1;k<rs.length;k++)
          gaps.push(horiz?(rs[k].r.l-rs[k-1].r.r)
                         :(rs[k].r.t-rs[k-1].r.b));
        if(gaps.some(function(g){return g<0;})) return;
        var mean=gaps.reduce(function(a,b){return a+b;},0)/gaps.length;
        var sp=Math.max.apply(null,gaps)-Math.min.apply(null,gaps);
        if(!(mean>0)||sp<=TIDY_NEAR||sp>mean*TIDY_GAP_REL) return;
        out.push({kind:'gaps',sev:'warn',sp:sp,
          list:rs.map(function(y){return {si:cur,ai:y.i,a:y.a};}),
          head:rs.length+' objects '+(horiz?'across':'down')
            +' with uneven gaps',
          why:'Gaps: '+gaps.map(function(g){
            return gapMm(g,horiz);}).join(', ')+'.',
          act:'Space the objects evenly',
          fix:(function(rs2,horiz2){return function(){
            /* the outer two do not move: distributing between them is
               what "even" means, and moving the ends would slide the
               whole run somewhere nobody asked for */
            var first=rs2[0],last=rs2[rs2.length-1];
            var lo=horiz2?first.r.r:first.r.b;
            var hi=horiz2?last.r.l:last.r.t;
            var inner=rs2.slice(1,-1);
            var span=inner.reduce(function(t,y){
              return t+(horiz2?(y.r.r-y.r.l):(y.r.b-y.r.t));},0);
            var g=(hi-lo-span)/(inner.length+1);
            var pos=lo+g;
            inner.forEach(function(y){
              var d=pos-(horiz2?y.r.l:y.r.t);
              tidyShift(y,rs2,horiz2?d:0,horiz2?0:d);
              pos+=(horiz2?(y.r.r-y.r.l):(y.r.b-y.r.t))+g;
            });
            return inner.length;
          };})(rs,horiz)});
      });
    });

    /* ---- 3. the same thing, twice ---- */
    for(var i=0;i<items.length;i++) for(var j=i+1;j<items.length;j++){
      var A=items[i],B=items[j];
      if(A.a.k!==B.a.k) continue;
      if(tidySig(A.a)!==tidySig(B.a)) continue;
      var aw=A.r.r-A.r.l,ah=A.r.b-A.r.t;
      var bw=B.r.r-B.r.l,bh=B.r.b-B.r.t;
      if(!(aw>0&&ah>0)) continue;
      if(Math.abs(aw-bw)>aw*0.05||Math.abs(ah-bh)>ah*0.05) continue;
      var dx=Math.abs((A.r.l+A.r.r)/2-(B.r.l+B.r.r)/2);
      var dy=Math.abs((A.r.t+A.r.b)/2-(B.r.t+B.r.b)/2);
      if(dx>4||dy>4) continue;
      out.push({kind:'dup',sev:'warn',sp:Math.max(dx,dy),
        list:[{si:cur,ai:A.i,a:A.a},{si:cur,ai:B.i,a:B.a}],
        head:'Two copies of '+annotLabel(A.a),
        why:'Pasted twice, one on top of the other.',
        act:'Delete the copy on top',
        fix:(function(k){return function(){
          var sl=pres.slides[cur];
          if(sl&&sl.annots&&sl.annots[k]){
            var was=sl.annots.slice(),ends=tiedEnds(sl);
            sl.annots.splice(k,1);retieAfter(sl,was,ends);
          }
          selAnnot=null;selSet=[];
          return 1;
        };})(Math.max(A.i,B.i))});
    }
    /* worst first: the further out of true, the more it shows */
    out.sort(function(p,q){return q.sp-p.sp;});
    return out;
  }
  function tidyRow(f){
    var box=document.createElement('div');
    box.className='std-find std-'+f.sev;
    var h=document.createElement('div');
    h.className='std-h';h.textContent=f.head;box.appendChild(h);
    var w=document.createElement('div');
    w.className='std-why';w.textContent=f.why;box.appendChild(w);
    var who=document.createElement('div');who.className='std-who';
    f.list.slice(0,12).forEach(function(p){
      var c=document.createElement('button');
      c.className='std-chip';
      c.textContent=annotLabel(p.a);
      c.title='Select this object';
      c.addEventListener('click',function(){
        var l=stage.querySelector('.annot-layer');
        if(l) selectAnnot(l,p.ai);
      });
      who.appendChild(c);
    });
    box.appendChild(who);
    var act=document.createElement('button');
    act.className='dbtn std-do';
    act.textContent=f.act;
    act.addEventListener('click',function(){
      var n=f.fix()||0;
      markDirty();
      var l=stage.querySelector('.annot-layer');
      if(l){renderAnnots(l,pres.slides[cur]);paintSel(l);}
      /* Some fixes remove the selected object without going through
         selectAnnot. Keep every selection-dependent surface honest. */
      showFmt();
      toast(n+' object'+(n===1?'':'s')+' tidied');
      renderTidyPane();
    });
    box.appendChild(act);
    return box;
  }
  function renderTidyInto(list,head){
    if(!list) return;
    var f=tidyFindings();
    if(head) head.textContent=f.length
      ?(f.length+' to look at')
      :'Nothing to tidy';
    list.innerHTML='';
    ovBare(list,!f.length);
    f.forEach(function(x){list.appendChild(tidyRow(x));});
  }
  function renderTidyOverview(){
    renderTidyInto($('#tidy-ov-body'),$('#tidy-ov-sub'));
  }
  function renderTidyPane(){
    renderTidyInto($('#tidypane-list'),$('#tidypane-count'));
    var ov=$('#tidy-ov');
    if(ov&&!ov.hidden) renderTidyOverview();
  }
  /* every entry point opens the full-screen view; the pane stays wired
     for the pane owner */
  function showTidyPane(){
    var ov=$('#tidy-ov');
    if(ov){
      if(!ov.hidden){overlayHide(ov);return;}
      renderTidyOverview();overlayShow($('#dsg-tidy'),ov);return;
    }
    var pane=$('#tidypane'); if(!pane) return;
    paneShow('tidypane');
    renderTidyPane();
  }
  (function(){
    var cl=$('#tidypane-close');
    if(cl) cl.addEventListener('click',function(){
      var p=$('#tidypane'); if(p) p.hidden=true;
      syncPaneDock();
    });
    var rr=$('#tidypane-rerun');
    if(rr) rr.addEventListener('click',renderTidyPane);
    var open=$('#dsg-tidy');
    if(open) open.addEventListener('click',showTidyPane);
    var ov=$('#tidy-ov');
    var oc=$('#tidy-ov-close');
    if(oc) oc.addEventListener('click',function(){overlayHide(ov);});
    var orr=$('#tidy-ov-rerun');
    if(orr) orr.addEventListener('click',renderTidyOverview);
    if(ov) ov.addEventListener('click',function(e){
      if(e.target.closest&&e.target.closest('.std-chip'))
        setTimeout(function(){overlayHide(ov);},0);
    });
  })();
