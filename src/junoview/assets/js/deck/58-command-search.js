/* 58-command-search.js: find any command by name and run it.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Search the commands ----
     PowerPoint's "Tell me" box (Alt+Q): it finds a command when you know
     it exists but not where, which matters on a ribbon of nine tabs with
     folded groups and shelves.

     1. The index is the ribbon, read live. Every worded control in the
        editing tools, including those inside a folded group or the
        shelf, plus the File menu, the Present menu and the top bar.
        Nothing is written down twice, so a new button is findable under
        its own name and its own tooltip.
     2. Only what would work now. A control the selection has hidden (a
        table's rows with a figure selected) or disabled is left out. The
        tab a control is on is not a reason to leave it out.
     3. Running a command shows where it lives. The tab is switched to, a
        folded group is opened, and the real control is pressed and
        outlined for a moment.
     4. PowerPoint's names find ours: "format painter" finds the
        paintbrush, "selection pane" Layers, "slide number" Page
        numbers. */
  var CMD_ALIASES={
    'fmt-txcol-btn':'eye dropper eyedropper pipette colour picker color '
      +'hex rgb text colour text color font colour font color highlighter '
      +'highlight marker',
    'fmt-fillcol-btn':'eye dropper eyedropper pipette colour picker color '
      +'hex rgb fill colour shading shape fill background colour '
      +'highlight box',
    'vw-links':'show all links link lines filter only width height '
      +'position see links visible',
    'hm-copylook':'format painter copy formatting',
    'hm-paste-look':'format painter paste formatting',
    'vw-format':'format panel pane properties inspector side panel all '
      +'options settings bullet bullets dot points list numbering symbol '
      +'indent spacing highlight text shape warp curve gradient picture '
      +'fill and stroke attributes customise customize',
    'objects-btn':'selection pane layers list objects',
    'hm-layers':'selection pane layers list objects',
    'comments-btn':'comments comment review note feedback new comment',
    'ot-files-side':'vertical tabs side list sidebar left open files '
      +'layout tab layout',
    'pr-files-top':'horizontal tabs top open files layout tab layout',
    'mi-open-nb':'open notebook ipynb jupyter load markdown latex csv',
    'pz-split':'split presentation divide break up separate smaller '
      +'cut into parts pieces every slides size megabytes mb',
    'pr-narrate':'record narration narrate voice over voiceover record '
      +'slide show microphone mic audio',
    'pr-video':'save as video export video mp4 webm movie film create a '
      +'video with narration recording youtube',
    'mi-video':'video mp4 webm movie export to video',
    'mi-pdffile':'pdf file save as pdf download pdf no print dialog '
      +'without printing export pdf',
    'dc-chart':'chart graph bar chart column chart line chart pie chart '
      +'plot insert chart turn table into chart scatter horizontal bar '
      +'stacked area histogram distribution box plot box and whisker '
      +'boxplot doughnut donut waterfall bridge',
    'anim-code':'moves movement motion bounce swing pendulum roll orbit '
      +'pulse grow shrink wobble spin rotate flip blink flash jelly ta-da '
      +'dim emphasis emphasise '
      +'spiral spring drop fall leaf throw rocket shake heartbeat wave '
      +'shuffle swap domino newton cradle explode fly apart deal gravity '
      +'physics random walk code animation programmed script javascript js '
      +'python custom',
    'anim-point':'point out emphasis emphasise highlight highlighter '
      +'circle ring underline box round arrow bracket tick cross out strike '
      +'scribble mark draw on annotate zoom in magnify magnifying glass '
      +'spotlight blur the rest focus glow shine pulse grow wobble shake '
      +'jump spin blink draw attention words cell part',
    'anim-steps':'steps morph transform magic move turn into another '
      +'chart steps one chart into another build up race sort grow animate '
      +'chart bell curve equation steps derivation line by line solve '
      +'algebra maths animate equation shape steps one shape into another '
      +'animate shape progress bar countdown count up scramble decode words '
      +'text',
    'anim-mop':'motion path move along a path line curve arc circle loop '
      +'fly draw a path custom path',
    'fmt-chart':'chart type change kind legend position axis limits minimum '
      +'maximum least most log axis bins hole',
    'dc-diagram':'smartart diagram process cycle list hierarchy org chart '
      +'organisation flow chart steps tree mermaid flowchart sequence class '
      +'state entity gantt mind map timeline git graph',
    'cb-walk':'code walkthrough walk through line by line highlight lines '
      +'steps step through code dim lines spotlight lines',
    'anim-walk':'code walkthrough line by line highlight lines steps',
    'cb-sliders':'slider sliders on the slide drag a value interactive '
      +'parameter widget live figure change a number while presenting',
    'fmt-mmd':'edit mermaid text diagram source flowchart',
    'et-film':'animated drawing animation simulation physics maths wave '
      +'pendulum fourier orbit globe planet 3d surface particles fireworks '
      +'moving picture gif manim p5 processing sketch',
    'anim-film':'animated drawing animation simulation physics maths wave '
      +'moving picture gif manim',
    'fmt-film':'edit animated drawing sliders on the slide interactive '
      +'code play speed loop',
    'dc-html':'html box embed iframe custom html web code widget snippet '
      +'css render html markup',
    /* Motion is in the animation panel, so its words find it */
    'vw-anim':'animation pane animations list '
      +'motion movement wobble float pulse spin sway shake',
    'anim-rule':'animation rule apply animations to all slides every slide '
      +'selected slides same animation default animation animate slides '
      +'animate all slides new slides',
    'anim-out':'disappear exit animation hide leave go away fade out '
      +'remove from slide vanish',
    'tx-link':'hyperlink insert link url web address jump to slide',
    'tx-autocorrect':'autocorrect auto correct smart quotes curly quotes '
      +'dashes autoformat as you type replace text own words abbreviations',
    'fmt-clear':'clear formatting clear all formatting remove formatting '
      +'plain text reset',
    'fmt-case-btn':'change case uppercase lowercase sentence case '
      +'capitalise capitalize title case toggle case capitals',
    /* PowerPoint's and Word's names for a paragraph's level */
    'fmt-indent':'increase list level increase indent demote indent '
      +'paragraph tab sub point sub bullet',
    'fmt-outdent':'decrease list level decrease indent promote outdent '
      +'paragraph shift tab',
    'fmt-bigger':'font size text size make text bigger larger grow '
      +'increase',
    'fmt-smaller':'font size text size make text smaller shrink decrease '
      +'reduce',
    'fmt-al-center':'center text centre text middle',
    'fmt-bullets':'bullets bullet points dot points unordered list',
    'fmt-numbers':'numbering numbered list ordered list auto number',
    'fmt-cmp-link':'link objects match size match style linked objects',
    'fmt-lnk-lines':'link lines show links arrows what is linked',
    'fmt-lnk-graph':'link graph linked objects map tree of links',
    'fmt-lnk-snip':'snip links cut links remove link scissors',
    /* what the Paragraph window holds, by PowerPoint's names */
    'fmt-para':'indent curve curved text arc level paragraph',
    /* the box's own settings, under Text box */
    'fmt-box':'autofit auto fit shrink text on overflow do not autofit '
      +'resize shape to fit text columns column gap vertical alignment '
      +'top middle bottom anchor text box format shape margins',
    'dc-nums':'slide number slide numbers numbering',
    'dc-pzlabel':'presentation name label part name corner',
    'dc-head':'header footer date',
    'dc-foot':'header footer date',
    'vw-grid':'gridlines grid lines',
    'vw-rulers':'ruler',
    /* the overlay's earlier names, Other slides and Ghost fills */
    'vw-other-slides':'other slides ghost onion skin compare slides line up '
      +'overlay previous next slide outlines',
    'vw-other-opts':'overlay options ghost fills faint copies which slides '
      +'section range headings text figures pictures tables shapes',
    'dsg-masters':'slide master master slide',
    'pr-newversion':'custom slide show custom show shorter talk',
    /* what is inside the three doors, by the words people ask
       with */
    'fmt-shd':'shadow drop shadow shape effects picture effects outer '
      +'shadow shadow colour shadow angle shadow distance shadow blur '
      +'shadow opacity',
    'fmt-pic':'picture corrections brightness contrast colour saturation '
      +'saturation greyscale grayscale adjust picture',
    'fmt-fillstyle':'fill gradient gradient fill gradient stops gradient '
      +'angle radial gradient',
    'fmt-rot':'rotate flip horizontal flip vertical mirror rotate right '
      +'90 rotate left 90 quarter turn straighten',
    'vw-check':'check accessibility accessibility checker alt text '
      +'contrast reading order review inspect',
    'pr-hide':'hide slide hidden slide skip slide unhide show slide',
    'pr-timing':'rehearse timings rehearsal timer',
    'hm-notes':'speaker notes notes pane',
    'hm-lay-ideas':'designer design ideas layout suggestions',
    'dsg-sets':'themes theme variants design',
    'dsg-tokens':'theme colours palette colors',
    'dsg-kit':'brand kit house style logo logos corporate identity fonts colours',
    'dc-play':'slide show slideshow start presenting from beginning',
    'dc-draw':'pen pencil ink highlighter eraser rubber freehand sketch '
      +'scribble handwriting',
    'fmt-font':'font typeface font family change font',
    'vw-sorter':'overview map every slide as a tile reorder slides',
    'lb-toc':'table of contents toc',
    'lb-lof':'table of figures',
    'ref-import':'zotero mendeley endnote references file',
    'sb-fit':'fit whole board fit to window zoom to fit',
    /* the earlier words for these, and the words people ask with */
    'pl-here':'from this slide present play from here',
    'pr-here':'from this slide present play from here',
    'pl-start':'from the start present play from the beginning',
    'pr-start':'from the start present play from the beginning',
    'pl-scroll':'infinite scroll continuous scroll view scrolling page '
      +'scroll through every slide long page',
    'pr-scroll':'infinite scroll continuous scroll view scrolling page '
      +'scroll through every slide long page',
    'pl-window':'windowed not full screen zoom teams meet call share window '
      +'browsed by an individual',
    'pr-window':'windowed not full screen zoom teams meet call share window '
      +'browsed by an individual',
    'vw-scroll':'infinite scroll continuous scroll view scroll through '
      +'slides one under another long page vertical stack',
    'vw-scroll-lines':'lines between slides separator divider faint strong '
      +'spaced gap',
    'vw-scroll-dir':'horizontal scroll across sideways side by side left to '
      +'right scroll view carousel infinite scroll row',
    'vw-scroll-rail':'thumbnails along the bottom filmstrip slide strip '
      +'bottom auto hide auto-hide navigator',
    'rbn-layouts':'ribbon layouts arrangement customise customize ribbon '
      +'toolbar layout',
    'zoom-val':'zoom in zoom out fit to window fit page zoom level bigger '
      +'smaller closer',
    /* (its words carry the browser's own spelling marks) */
    'dsg-alltext':'spell check spelling typos words proofread',
    'fmt-align-btn':'align distribute space evenly line up',
    'hm-newslide':'insert slide insert new slide add slide',
    'hm-dupslide':'duplicate slide copy slide',
    'hm-delslide':'delete slide remove slide',
    'et-image':'insert picture image photo',
    'et-media':'insert video audio sound movie',
    'et-table':'insert table',
    'dc-maths':'insert equation formula latex maths math',
    'vw-full':'full screen',
    'rbn-auto':'auto hide autohide ribbon roll up toolbar',
    'vw-compact':'compact dense density smaller shorter ribbon less space',
    'fmt-group':'group objects',
    'fmt-merge':'merge shapes union combine subtract intersect exclude '
      +'fragment join shapes cut shapes boolean',
    'et-camera':'camera webcam web cam live video of me presenter cameo',
    /* a caption's verbs and Pinned to */
    'fmt-captie':'tie caption make caption figure caption link text',
    'fmt-capnum':'number caption figure number figure n numbering',
    'fmt-capuntie':'untie caption unlink caption remove tie',
    'fmt-capref':'reference cross-reference cross reference refer figure '
      +'number insert reference',
    'fmt-pin':'pin pinned anchor corner stick stay keep top bottom left '
      +'right centre center edge',
    'fmt-ungroup':'ungroup',
    'fmt-front':'bring to front',
    'fmt-back':'send to back',
    'fmt-crop':'crop picture trim',
    /* Justify, by Word's and PowerPoint's names */
    'fmt-al-justify':'justify justified align both edges full justification',
    'mi-pdf':'export pdf print save as pdf export pdf print handout '
      +'notes pages',
    'et-notes':'notes note paste in link in insert note keep sticky',
    'jn-new-note':'take a note new note',
    'jn-new-list':'new checklist to do list todo tasks',
    'jn-imp-keep':'google keep import notes takeout',
    'jn-today':'today daily note journal diary day note',
    'jn-cal':'calendar daily notes month days',
    'jn-link':'link to note wiki link [[ obsidian connect notes',
    'jn-backlinks':'backlinks linked from mentions linked mentions '
      +'unlinked mentions references to this note',
    'jn-vw-graph':'graph view network map of notes links obsidian graph',
    'rbn-search-adv':'find and replace search words change words swap '
      +'match case whole words ctrl+f ctrl+h',
    'jn-vw-board':'board kanban columns status tasks swimlanes',
    'jn-sort':'sort order arrange newest first last edited title a to z '
      +'reminder',
    'jn-c-fold':'collapse expand headings only arrange',
    'jn-f-lab':'filter label tag','jn-f-type':'filter type',
    'jn-f-has':'filter checklist picture link reminder',
    'jn-f-col':'filter colour color',
    'jn-f-views':'saved views filter bookmark',
    'jn-tag':'tag hashtag # label tags in the words',
    'jn-nq':'notes list query dataview list of notes kept up to date '
      +'capacities',
    'jn-vw-table':'table type properties columns spreadsheet database '
      +'person meeting book project idea to do',
    'jn-types-group':'group by type sections',
    'jn-types-edit':'edit types properties new type object types fields',
    'jn-tpl-new':'template templates new from a template meeting daily',
    'jn-embed':'embed note transclude show a note in a note',
    'jn-goto':'go to note open a note quick switcher jump to note find a '
      +'note by its name search',
    'mi-pptx':'export powerpoint pptx save as export pptx export to '
      +'powerpoint',
    /* The File rows have no verbs ("Open a presentation..." is
       "Presentation..." under the heading "open"), so the words people
       still type find them. */
    'mi-open':'open presentation library recent junoview file powerpoint '
      +'pptx import',
    'mi-review':'export for review markdown md',
    'mi-tex':'export latex tex overleaf journal template article ',
    'mi-html':'export standalone html web page',
    'adv-s':'advance slide after seconds automatic timing auto advance '
      +'next slide by itself timed slide duration',
    'adv-b':'animation click after seconds automatic clicks by themselves',
    'adv-click':'on mouse click advance slide on click',
    'pr-loop':'run by itself kiosk loop continuously until esc self running '
      +'automatic show unattended repeat',
    'pr-hoh':'hide in handouts fill in the blanks worksheet students '
      +'answers gap blank out hidden in handout ',
    'pr-handouts':'handouts print notes pages students blanks answers '
      +'copy worksheet ',
    'pr-lecink':'lecture ink pdf annotations drawn during the show '
      +'whiteboard boards students ',
    'lb-tbl-height':'row height table row taller exactly at least distribute '
      +'rows evenly ',
    'lb-abbr':'list of abbreviations acronyms glossary nomenclature '
      +'abbreviation list definitions ',
    'lb-tb-row-above':'insert a new row table ',
    'lb-tb-row-below':'insert a new row table ',
    'lb-tb-col-left':'insert a new column table ',
    'lb-tb-col-right':'insert a new column table ',
    'lb-tb-total':'table total sum average count formula add up column '
      +'sum above autosum calculate smallest largest ',
    'lb-vals':'named values variables fields placeholders write once '
      +'reuse a number change everywhere document property merge field ',
    'lb-headings':'navigation pane headings outline first sentences reverse '
      +'outline topic sentences structure document map ',
    'lb-focus':'focus mode distraction free typewriter scrolling dim '
      +'sentence paragraph writing mode zen ',
    'lb-count':'word count words characters pages paragraphs word limit '
      +'target goal exclude references leave out count selection ',
    'lb-proof':'proofread check writing spelling grammar editor consistency '
      +'hyphenation british american abbreviations acronyms long sentences '
      +'readability passive voice repeated words todo style check ',
    'lb-tfx':'text effects character spacing letter spacing outline '
      +'shadow glow words ',
    'fmt-tfx':'text effects character spacing letter spacing kerning tracking '
      +'expanded condensed text outline stroke text shadow glow wordart',
    'trans-dir':'transition direction effect options from left from right '
      +'from top from bottom corner split in out',
    'trans-black':'fade through black transition',
    'mi-pic':'export picture image png svg save slide as picture save as '
      +'image jpeg screenshot vector illustrator inkscape',
    'mi-pic-copy':'copy as picture copy slide as image screenshot '
      +'clipboard png',
    'mi-dl':'download a copy save a copy backup back up junoview',
    /* File size, by the words people ask with, and by none that name
       another command: "indent" with nothing selected would put File size
       above Indent, and Enter would open the dialog. */
    'sv-size':'file size how big megabytes mb kb weight large smaller '
      +'shrink pictures written once',
    'mi-live':'live share collaborate together server link passcode',
    'mi-weblink':'share a link url web address online github website send '
      +'view only publish',
    'deck-howto':'how to use help docs documentation keyboard shortcuts '
      +'keys hotkeys report a problem bug issue feedback contact',
    'deck-scheme':'dark mode light mode dark theme light theme change theme '
      +'colour scheme color scheme appearance night',
    'rbn-guides':'tour tutorial learn lesson getting started',
    'pr-talk':'talk settings before presenting',
    'pr-tap':'click to enlarge figures zoom',
    'pl-tap':'click to enlarge figures zoom',
    'pl-trace':'show code trail',
    'hm-lay-give':'copy layout to slides give layout',
    /* what Overleaf and LaTeX call it, and what Word calls it */
    'mi-parts':'parts include input subfile master document linked '
      +'presentations chapters combine talks join decks',
    /* a deck and a collection, two views of the same boxes */
    'mi-tocol':'collection from slides convert to collection cards notes '
      +'boxes back to the collection',
    'mi-colupd':'update from collection sync refresh collection linked '
      +'boxes'
  };
  /* what people call a command, as good as its own name: "picture" is
     Image, before a flip book's greyed Picture */
  var CMD_NAMES={'et-image':'picture photo','shape-all':'shape shapes',
    'dc-draw':'pen pencil','dc-play':'slideshow','fmt-font':'font'};
  /* The right-click menu is searched too, and a command the selection does
     not allow says what to select. Turn into a chart, Paste with links,
     Pinned to, and a caption's tie and reference are right-click only, so
     searching for them would otherwise find nothing. Two parts:
     5. The menu, built unshown. openCanvasMenu(..., dry) builds the menu a
        right-click on this selection would open and hands it back; its
        rows are commands, "Right-click > <flyout>", pressed as they are.
        The page's own menu, a right-click beside the object, comes after.
        A row the menu greys (Paste with links with nothing linked copied)
        is greyed here too, with the menu's own reason.
     6. What to select. A ribbon control the selection has put away (a
        table's Table pane with a picture selected) and a right-click
        command from CMD_CTX below whose selection is not there are listed
        greyed after the live ones, with "Select a table first" where the
        place would be, never offered as if it would work. */
  var CMD_KIND_WORDS={arrow:'a line or arrow',rect:'a shape',draw:'a drawing',
    table:'a table',image:'a picture',cell:'a notebook figure',
    flip:'a flip book',web:'a web page',video:'a video',chart:'a chart',
    code:'a code box',text:'a text box'};
  /* [label, the words people ask with, what to select, and the live rows
     that are this command (by default its own label)] */
  var CMD_CTX=[
    ['Turn into a chart','table to chart graph plot convert numbers',
      'Select a table first'],
    ['Add a caption','caption figure picture label title under',
      'Select a picture first'],
    ['Attach as caption','tie make this the figure’s caption text box',
      'Select a picture and a text box first'],
    ['Add the figure number',
      'number caption figure numbering figure n','Select a caption first'],
    ['Detach this caption','untie caption unlink figure',
      'Select a caption first',/^detach this/],
    ['Insert a reference to a figure',
      'reference cross-reference cross reference refer figure number',
      'Select a text box first. The figure needs a numbered caption',
      /^insert a reference to/],
    ['Pinned to a corner','pin pinned anchor corner stick stay keep top '
      +'bottom left right centre center','Select one object first',
      /^not pinned$/],
    ['Paste with links','paste links linked keep links',
      'Copy an object first'],
    ['Add a web link','hyperlink link url web address jump to slide',
      'Select one object first',/^(add a|change the) web link$/],
    ['Alt text','alt text alternative description screen reader decorative '
      +'accessibility','Select a picture first',/^alt text/],
    ['Edit the equation','equation formula latex maths math edit',
      'Select an equation first'],
    ['Add a page','flip book page pages text box','Select one text box first',
      /^add a page/],
    ['Refresh from the table','refresh chart table update linked chart',
      'Select a chart made from a table first'],
    ['Edit numbers','chart data numbers edit','Select a chart first'],
    ['Turn into something else on a click','steps morph transform magic '
      +'move chart equation shape words build up race one into another',
      'Select a chart, an equation, a shape or a text box first',
      /^(turn into (another|other) |steps \()/],
    ['Chart type','change chart type kind bar line area pie doughnut '
      +'histogram box plot waterfall','Select a chart first'],
    ['Disappear on a click','exit disappear hide go away leave',
      'Select one object first',/^(disappear on a click|stay on the slide)$/],
    ['All other slides','repeat on slides every slide all slides copy to',
      'Select an object first'],
    ['Duplicate without the notebook link',
      'duplicate source copy without figure',
      'Select a notebook figure first'],
    ['Link these objects','link objects connect join',
      'Select two or more objects first',/^link these/],
    ['History of this object','history versions object changes',
      'Select an object first'],
    ['Use this look for new boxes','default style look new boxes',
      'Select one text box first'],
    ['Show only to me','private only me hidden audience who sees it presenter',
      'Select an object first',/^show only to me$/]
  ];
  var CMD_CTX_SLIDES=['Disappear on a click','All other slides'];
  function cmdCtxSame(e,lab){
    lab=lab.toLowerCase();
    return e[3]?e[3].test(lab):lab===e[0].toLowerCase();
  }
  /* controls whose required selection is more than a kind say so */
  var CMD_NEED_BY_ID={'fmt-captie':'Select a picture and a text box first',
    'fmt-capnum':'Select a caption first','fmt-capuntie':'Select a caption first',
    'fmt-capref':'Select a text box first','fmt-pin':'Select one object first',
    'lb-tb-merge':'Select two or more cells first'};
  var CMD_NEED_GRPS='.rbn-anim,.rbn-point,.rbn-exit,.rbn-mop,.rbn-motion,.rbn-timing';
  /* the kind a hidden ribbon control is for, from showFmt's own table */
  function cmdNeedOf(b){
    if(typeof FMT_KINDS==='undefined') return '';
    if(CMD_NEED_BY_ID[b.id]){
      for(var h=b;h&&h.id!=='edit-tools';h=h.parentNode)
        if(h.hidden||h.disabled) return CMD_NEED_BY_ID[b.id];
      return '';
    }
    /* an animation is greyed with nothing selected, and so is Paint style:
       looked for by name, each is found, with what to do first */
    if(b.disabled&&!selIdxs().length
       &&((kindHere()==='deck'&&b.closest(CMD_NEED_GRPS))
        ||(cmdOnSlide()&&b.id==='hm-copylook'))) return 'Select an object first';
    var gov=fmtGovernedSet();
    for(var a=b;a&&a!==document.body&&a.id!=='edit-tools';a=a.parentNode){
      if(!(a.id&&gov['#'+a.id])) continue;
      /* (shown itself, it can still be in a row that is put away) */
      if(!a.hidden) continue;
      var ks=(FMT_KINDS['#'+a.id]||'').split(' ').filter(Boolean);
      var s0=pres.slides[cur],sel=selIdxs();
      if(!sel.length) return ks.length?cmdNeedSay(ks):'Select an object first';
      var a0=s0&&(s0.annots||[])[sel[0]];
      if(!ks.length||(a0&&ks.indexOf(a0.k)>=0)) return '';
      return cmdNeedSay(ks);
    }
    return '';
  }
  function cmdNeedSay(ks){
    var w=[];
    ks.forEach(function(k){var t=CMD_KIND_WORDS[k];
      if(t&&w.indexOf(t)<0) w.push(t);});
    if(!w.length) return 'Select an object first';
    return 'Select '+(w.length>1?w.slice(0,-1).join(', ')+' or '+w[w.length-1]
      :w[0])+' first';
  }
  /* the right-click menu is a slide's or a board's: a notes page has cards,
     a logbook has words, and a page of the project's own has files */
  function cmdOnSlide(){
    var k=kindHere();
    return k==='deck'||k==='starboard';
  }
  /* a logbook, a notes page and an empty project have no show: the top bar
     has no Present there */
  function cmdHasShow(){
    var b=$('#dc-play'),g=b&&b.closest('.qat-playgrp');
    return !!b&&!kindHides(b)&&!(g&&getComputedStyle(g).display==='none');
  }
  /* 5. the right-click menu for this selection, built and not shown */
  function cmdCtxIndex(out){
    if(mode!=='edit'||typeof openCanvasMenu!=='function'||!cmdOnSlide())
      return;
    var layer=stage&&stage.querySelector('.annot-layer'),s0=pres.slides[cur];
    if(!layer||!s0) return;
    var r=layer.getBoundingClientRect();
    var ev={clientX:r.left+r.width/2,clientY:r.top+r.height/2,target:layer,
      preventDefault:function(){},stopPropagation:function(){}};
    var rows=[];
    [openCanvasMenu,selIdxs().length?openPageMenu:null].forEach(function(open){
      try{if(open) rows=rows.concat($$('button',open(layer,s0,ev,true)));}
      catch(e){}
    });
    var have={};
    out.forEach(function(c){if(!c.need) have[c.lab]=1;});
    rows.forEach(function(b){
      if(b.classList.contains('cm-flyt')) return;
      var lab=cmdLabel(b);
      if(!lab||lab.length<2||have[lab.toLowerCase()]) return;
      have[lab.toLowerCase()]=1;
      var head=cmdCtxPlace(b),where='Right-click'+(head?' › '+head:'');
      var words='';
      CMD_CTX.forEach(function(e){if(cmdCtxSame(e,lab)) words+=' '+e[1];});
      var c={el:b,label:lab,where:where,tab:null,g:null,ctx:1,
        lab:lab.toLowerCase(),
        hay:(lab+' '+(b.title||'')+' '+where+words).toLowerCase()};
      if(b.disabled) c.need=b.title||'Not available now';
      out.push(c);
    });
  }
  /* where a row of that menu is: the heading over it, the run of controls
     it is in, or the flyout */
  function cmdCtxPlace(b){
    var run=b.closest('.cm-run,.cm-fly'),h=run&&run.matches('.cm-run')?null:b;
    while(h&&!h.classList.contains('hd-lab')
          &&!h.classList.contains('cm-line')) h=h.previousElementSibling;
    return h&&h.classList.contains('hd-lab')?h.textContent
      :run?run.getAttribute('aria-label')||'':'';
  }
  /* 6. the right-click commands this selection does not offer */
  function cmdCtxNeeds(out){
    if(!cmdOnSlide()) return;
    CMD_CTX.forEach(function(e){
      /* (a starboard is one page, with no clicks to build it) */
      if(isStarboard()&&CMD_CTX_SLIDES.indexOf(e[0])>=0) return;
      if(out.some(function(c){return cmdCtxSame(e,c.label);})) return;
      out.push({el:null,label:e[0],where:'Right-click',need:e[2],ctx:1,
        lab:e[0].toLowerCase(),
        hay:(e[0]+' '+e[1]+' right-click').toLowerCase()});
    });
  }
  function cmdLabel(b){
    /* (a list's words are its choices; its tip is its name) */
    if(b.tagName==='SELECT') return b.title;
    var c=b.cloneNode(true);
    $$('kbd,.rbn-foldval,.fx-val',c).forEach(function(n){n.remove();});
    var t=c.textContent.replace(/[▾▴]/g,' ').replace(/\s+/g,' ').trim();
    /* a sign on it (B, x2, A+) or only an icon: its name for a screen
       reader, or the start of its tip */
    if(t.length<3) t=b.getAttribute('aria-label')
      ||(b.title||'').split(/ — |[.:] | \(/)[0]||t;
    return t.replace(/\s+/g,' ').replace(/…$/,'').trim();
  }
  /* a control the selection has put away is not a command right now; a
     group hidden because its tab is not showing, or a door that is
     simply closed, is */
  function cmdLive(b){
    if(b.hidden||b.disabled) return false;
    for(var a=b.parentNode;a&&a!==document.body;a=a.parentNode){
      if(a.id==='edit-tools'||a.id==='deck-qat'||a.id==='rbn-shelf') break;
      if(a.hidden&&!(a.classList&&(a.classList.contains('rbn-grp')
         ||a.classList.contains('rbn-foldmenu')
         ||a.classList.contains('dc-menu')))) return false;
    }
    /* ...nor is a control that a stylesheet hides: with copies off
       (.live-nocopy) Download, Print and the exports are hidden by CSS
       alone, and the search would list and press them. This checks the
       control's own display, not its box: a row of the closed File menu and
       a group on another tab have no box either, and are meant to be
       found. A button put away in the ribbon's customiser (.rbn-hid) is
       still found. */
    return b.classList.contains('rbn-hid')
      ||getComputedStyle(b).display!=='none';
  }
  function cmdGroupOf(b){
    var g=b.closest('.rbn-grp');
    if(!g&&typeof rbnShelfFor!=='undefined'&&rbnShelfFor){
      var sh=$('#rbn-shelf'); if(sh&&sh.contains(b)) g=rbnShelfFor;}
    return g;
  }
  /* A menu row's place is its menu and the heading above it: "File ›
     open" tells "Presentation..." (open one) from "Presentation" (make
     one) under "new". */
  function cmdHeadOf(b){
    /* a row of File's choices (.dc-mchips) is under the heading before the
       row */
    var par=b.parentNode;
    if(par&&par.classList&&par.classList.contains('dc-mchips')) b=par;
    for(var p=b.previousElementSibling;p;p=p.previousElementSibling){
      var c=p.classList;
      if(c&&(c.contains('dc-mhead')||c.contains('hd-lab')))
        return p.textContent.replace(/\s+/g,' ').trim();
    }
    return '';
  }
  /* a row of a ribbon menu is found under the button that opens it:
     "Automatic" is Layout › Hyphenation, which its group's name (Page)
     does not say */
  function cmdDoorOf(b){
    var m=b.closest('.dc-menu'),d=m&&m.parentNode&&m.parentNode.querySelector
      ?m.parentNode.querySelector('button[aria-haspopup]'):null;
    return d&&!m.contains(d)&&!d.classList.contains('tx-caret')?cmdLabel(d):'';
  }
  /* A control this kind of file has none of: a logbook's paragraph styles
     in a presentation, a slide's layouts in a logbook. The ribbon puts its
     group away (57g kindHides), and it is no command here either, live or
     greyed: "indent" in a presentation listed the logbook's Code block,
     whose tooltip says Tab indents, above Indent, and Enter pressed it. */
  function cmdOtherKind(b,g){
    if(typeof kindHides!=='function') return false;
    if(g&&kindHides(g)) return true;
    for(var a=b;a&&a!==document.body&&a.id!=='edit-tools';a=a.parentNode)
      if(kindHides(a)) return true;
    return false;
  }
  function cmdIndex(){
    var out=[],seen=[],needs=[];
    function add(b,where,tab,g){
      if(!b||seen.indexOf(b)>=0||!cmdLive(b)) return;
      var lab=cmdLabel(b); if(!lab||lab.length<2) return;
      seen.push(b);
      /* one command with two doors on the ribbon (a logbook's
         Cross-reference on Insert and on References) is listed once:
         the same words with the same icon or the same tip */
      var icn=b.querySelector&&b.querySelector('[data-ic]');
      var ic=icn?icn.getAttribute('data-ic'):'';
      if(tab&&out.some(function(o){
        return o.tab&&o.lab===lab.toLowerCase()&&((ic&&o.ic===ic)
          ||(b.title&&o.el.title===b.title));})) return;
      /* a gallery tile's data-find is the words people use for it:
         "lightbulb" finds the Idea icon */
      var hay=(lab+' '+(b.title||'')+' '+where+' '
        +(CMD_ALIASES[b.id]||'')+' '+((b.dataset&&b.dataset.find)||''))
        .toLowerCase();
      out.push({el:b,label:lab,where:where,tab:tab,g:g,hay:hay,
        lab:lab.toLowerCase(),ic:ic,also:(CMD_NAMES[b.id]||'').split(' ')});
    }
    /* File's rows say what is on screen as the menu opens */
    if(typeof kindMenuWords==='function') kindMenuWords();
    /* a page of the project's own: File control's ribbon, and no more */
    var up=projUp();
    var bar=up==='page'?null:$('#edit-tools');
    if(bar) $$('button',bar).concat($$('#rbn-shelf button'))
      .concat($$('#fmt-font',bar)).forEach(function(b){
      var c=b.classList;
      if(c.contains('strip-prev')||c.contains('strip-next')
         ||c.contains('strip-more')||c.contains('tx-caret')
         ||c.contains('qk-sw')||c.contains('sw')||c.contains('rbn-foldbtn')
         ||c.contains('cellpartbtn')) return;
      if(!(b.id||c.contains('fx-tile')||c.contains('dc-mi'))) return;
      var g=cmdGroupOf(b);
      if(cmdOtherKind(b,g)) return;
      /* (the Animation panel's own, which only slides have) */
      var pan=!!g&&g.getAttribute('data-tab')==='panel';
      if(pan&&kindHere()!=='deck') return;
      var tab=g&&g.getAttribute('data-tab');
      if(up&&!fdpTab(tab)&&!(g&&/^pr-(folder|look)$/.test(g.id))) return;
      var tb=tab&&$('#rbn-tab-'+tab);
      var where=(tb?tb.textContent.replace(/\s+/g,' ').trim()
        :pan?'Animation panel':'Ribbon')
        +(g?' › '+(cmdDoorOf(b)||rbnGroupName(g)):'');
      /* a tab only a selection brings out: with the caret in a logbook's
         words, Duplicate and Lock position have nothing to act on */
      var away=!!tb&&/^(object|style|lbtable)$/.test(tab)
        &&getComputedStyle(tb).display==='none';
      if(away||!cmdLive(b)){
        /* put away by the selection: greyed, saying what to select */
        var nd=away&&tab==='lbtable'?'Click in a table first'
            :!cmdOnNotes()&&(cmdNeedOf(b)||(away?'Select an object first':'')),
          nl=nd&&cmdLabel(b);
        if(nl&&nl.length>1&&seen.indexOf(b)<0){
          seen.push(b);needs.push({el:b,label:nl,where:where,tab:tab,g:g,
            need:nd,lab:nl.toLowerCase(),
            also:(CMD_NAMES[b.id]||'').split(' '),
            hay:(nl+' '+(b.title||'')+' '+where+' '+(CMD_ALIASES[b.id]||''))
              .toLowerCase()});
        }
        return;
      }
      add(b,where,tab,g);
    });
    $$('#dc-menu .dc-mi').forEach(function(b){
      var h=cmdHeadOf(b);
      add(b,'File'+(h?' \u203a '+h:''),null,null);});
    if(!up&&cmdHasShow())
      $$('#play-menu .dc-mi').forEach(function(b){
        var h=cmdHeadOf(b);
        add(b,'Present ▾'+(h?' \u203a '+h:''),null,null);});
    ['#dc-save','#dc-play','#rbn-search-adv','#rbn-guides']
      .forEach(function(id){
        if(id==='#dc-play'&&!cmdHasShow()) return;
        add($(id),'Top bar',null,null);});
    ['#dc-undo','#dc-redo'].forEach(function(id){
      var b=$(id); if(!b) return;
      add(b,'Bottom bar',null,null);
      /* greyed where there is nothing to take back, so that Enter never
         runs the next command found ("undo" finds Clear all output too) */
      if(b.disabled) needs.push({el:b,label:cmdLabel(b),where:'Bottom bar',
        need:'Nothing to '+cmdLabel(b).toLowerCase(),plain:1,
        lab:cmdLabel(b).toLowerCase(),hay:cmdLabel(b).toLowerCase()});
    });
    if(!up) add($('#zoom-val'),'Bottom bar',null,null);
    /* the open files' layout controls, on the list */
    ['#ot-files-side','#pr-files-top'].forEach(function(id){
      add($(id),'Open files',null,null);});
    /* the right-click menu's rows, then what wants a selection; a greyed
       control only where no live one has its name */
    cmdCtxIndex(out);
    cmdCtxNeeds(out);
    needs.forEach(function(c){
      if(!out.some(function(o){return o.lab===c.lab;})) out.push(c);});
    return out;
  }
  /* ---- Keys, recent commands and typos ----
     A command's keys are what its own button says: a <kbd> in it, or a
     chord in its title ("Bold (Ctrl+B)"). Recent is the last eight
     commands run from here, kept in this browser and shown when the box is
     empty. A typo is a word one letter off (two in a long word) from a
     word of the command's ("algin", "bakground", "duplciate"); it is tried
     only when the words as typed find little, and ranks below them. */
  var CMD_RECENT_KEY='jv-cmd-recent';
  function cmdRecentList(){
    try{var a=JSON.parse(localStorage.getItem(CMD_RECENT_KEY)||'[]');
      return Array.isArray(a)?a.filter(function(x){
        return typeof x==='string';}):[];}
    catch(e){return [];}
  }
  function cmdRecentKey(c){
    return (c.el&&c.el.id)?('#'+c.el.id):('L:'+c.lab+'|'+c.where);
  }
  function cmdRecentNote(c){
    if(!c||c.need) return;
    var k=cmdRecentKey(c);
    var a=cmdRecentList().filter(function(x){return x!==k;});
    a.unshift(k);
    try{localStorage.setItem(CMD_RECENT_KEY,JSON.stringify(a.slice(0,8)));}
    catch(e){}
  }
  function cmdRecentHits(idx){
    var out=[];
    cmdRecentList().forEach(function(k){
      var hit=null;
      idx.forEach(function(c){if(!hit&&!c.need&&cmdRecentKey(c)===k) hit=c;});
      if(hit&&out.indexOf(hit)<0) out.push(hit);
    });
    return out.slice(0,8);
  }
  var CMD_KEY_RE=/\b((?:Ctrl|Alt|Shift|Cmd)(?:\s*\+\s*(?:Ctrl|Alt|Shift))*\s*\+\s*(?:F\d{1,2}|Enter|Space|Tab|Delete|Esc|Home|End|[A-Z0-9]|[=\-\[\]\/;',.]))(?![A-Za-z0-9])/;
  function cmdKeysOf(c){
    var b=c&&c.el; if(!b) return '';
    var k=b.querySelector&&b.querySelector('kbd');
    if(k&&k.textContent.trim()) return k.textContent.trim();
    var m=CMD_KEY_RE.exec(b.title||'');
    return m?m[1].replace(/\s+/g,''):'';
  }
  /* PURE: is `a` within `lim` edits of `b` (insert, delete, change, or
     two letters swapped)? */
  function cmdNear(a,b,lim){
    if(Math.abs(a.length-b.length)>lim) return false;
    var prev2=null,prev=[],i,j;
    for(j=0;j<=b.length;j++) prev.push(j);
    for(i=1;i<=a.length;i++){
      var row=[i],best=i;
      for(j=1;j<=b.length;j++){
        var cost=a.charAt(i-1)===b.charAt(j-1)?0:1;
        var v=Math.min(prev[j]+1,row[j-1]+1,prev[j-1]+cost);
        if(prev2&&i>1&&j>1&&a.charAt(i-1)===b.charAt(j-2)
           &&a.charAt(i-2)===b.charAt(j-1)) v=Math.min(v,prev2[j-2]+1);
        row.push(v);if(v<best) best=v;
      }
      if(best>lim) return false;
      prev2=prev;prev=row;
    }
    return prev[b.length]<=lim;
  }
  /* PURE: a typed word against a command's words -- the word itself, or
     the start of one of them, a letter or two off */
  function cmdFuzzy(w,hay){
    if(hay.indexOf(w)>=0) return true;
    var lim=w.length>=7?2:(w.length>=4?1:0);
    if(!lim) return false;
    var toks=hay.split(/[^a-z0-9]+/);
    for(var i=0;i<toks.length;i++){
      var t=toks[i]; if(t.length<3) continue;
      if(cmdNear(w,t,lim)) return true;
      if(t.length>w.length&&cmdNear(w,t.slice(0,w.length),lim)) return true;
    }
    return false;
  }
  function cmdMatch(q,idx){
    var words=q.toLowerCase().split(/\s+/).filter(Boolean);
    if(!words.length) return [];
    /* "add a table" is Insert's Table: the small words name nothing, and
       what is added or made is inserted, or new */
    var said=words.filter(function(w){
      return !/^(a|an|the|to|my|of|how|i)$/.test(w);});
    if(said.length) words=said;
    var phrase=words.join(' ');
    /* one thing by two words, or in the other spelling */
    var SAME={color:'colour',colors:'colours',center:'centre',gray:'grey',
      image:'picture',images:'pictures',photo:'picture',photos:'pictures',
      picture:'image',pictures:'images','delete':'remove',remove:'delete'};
    var ADDS=/^(add|make|create|insert)$/;
    function same(w){
      return Object.prototype.hasOwnProperty.call(SAME,w)?SAME[w]:w;}
    function says(c,w){
      return c.hay.indexOf(w)>=0||c.hay.indexOf(same(w))>=0
        ||(ADDS.test(w)&&/\b(insert|new|add)\b/.test(c.hay));}
    /* does a word of `s` start with `w`? ("pen" is no part of "Open") */
    function starts(s,w){
      for(var i=s.indexOf(w);i>=0;i=s.indexOf(w,i+1))
        if(!i||!/[a-z0-9]/.test(s.charAt(i-1))) return true;
      return false;
    }
    var hits=idx.filter(function(c){
      return words.every(function(w){return says(c,w);});});
    /* none has them all: the name without the words around it ("add page
       numbers", "change slide size", "full screen mode") */
    if(!hits.length){
      var around=new RegExp('^(add|make|create|insert|put|change|set|turn|use'
        +'|do|can|show|start|go|in|on|off|into|at|for|with|and|from|this|it|is'
        +'|mode|button)$');
      var core=words.filter(function(w){return !around.test(w);});
      if(core.length&&core.length<words.length)
        return cmdMatch(core.join(' '),idx);
    }
    var q1=q.toLowerCase().trim(),q2=q1.split(/\s+/).map(same).join(' ');
    function named(c){
      return c.lab===q1||c.lab===q2||(c.also||[]).indexOf(q1)>=0;}
    /* a typo, when the words as typed find little and name no command */
    if(hits.length<4&&!hits.some(named)){
      idx.forEach(function(c){
        if(hits.indexOf(c)>=0) return;
        if(words.every(function(w){return cmdFuzzy(w,c.hay);})){
          c.fuzzy=1;hits.push(c);}
      });
    }
    function score(c){
      var s=0,q0=c.lab.indexOf(q1)<0&&c.lab.indexOf(q2)>=0?q2:q1;
      if(c.lab===q0) s+=100;
      if(c.lab.indexOf(q0)===0) s+=60;
      else if(starts(c.lab,q0)) s+=40;
      else if(c.lab.indexOf(q0)>=0) s+=5;
      words.forEach(function(w0){
        var w=c.hay.indexOf(w0)<0?same(w0):w0;
        if(ADDS.test(w0)&&/^(add|insert|new)\b/.test(c.lab)
           &&words.every(function(o){return ADDS.test(o)||starts(c.lab,o)
             ||starts(c.lab,same(o));})) s+=10;
        if(starts(c.lab,w)) s+=10;
        else if(c.lab.indexOf(w)>=0) s+=2;
        if(starts(c.hay,w)) s+=8;
        if(c.where.toLowerCase().indexOf(w)>=0) s+=2;});
      /* its own words, side by side as typed: "copy slide" */
      if(words.length>1&&c.hay.indexOf(phrase)>=0) s+=15;
      if(c.fuzzy) s-=50;   /* below every word as typed */
      return s;
    }
    /* the one with that very name first, greyed or not: no live command
       has the name of a greyed one */
    hits.sort(function(a,b){
      return (named(b)?1:0)-(named(a)?1:0)
        ||(a.need?1:0)-(b.need?1:0)||score(b)-score(a);});
    /* a word met only inside another ("row" in "arrow"), or guessed at,
       comes last, under the greyed ones that do say the word */
    function whole(c){
      return !c.fuzzy&&words.every(function(w){
        return ADDS.test(w)||starts(c.hay,w)||starts(c.hay,same(w));});
    }
    var sure=hits.filter(whole);
    var live=sure.filter(function(c){return !c.need;}).slice(0,12);
    var dim=sure.filter(function(c){return c.need;})
      .slice(0,Math.max(2,Math.min(4,12-live.length)));
    var rest=hits.filter(function(c){return !whole(c);})
      .slice(0,Math.max(0,12-live.length-dim.length));
    return (dim.length&&named(dim[0])&&!(live.length&&named(live[0]))
      ?[dim[0]].concat(live,dim.slice(1)):live.concat(dim)).concat(rest);
  }
  /* the tab it is on, a folded door opened, the control pressed and
     outlined for a moment */
  function cmdRun(c){
    var b=c.el;
    cmdRecentNote(c);
    /* greyed: what to select, and where the command then is */
    if(c.need){
      toast(c.plain?c.need:c.need+(c.ctx?', then right-click it for '+c.label
        :'. '+c.label+' is '
          +(c.where.indexOf('Animation panel')?'on ':'in the ')+c.where));
      cmdKeptPut();
      return;
    }
    if(c.ctx){
      /* a row of the unshown menu: its own handler, as the menu's click */
      setTimeout(function(){paraHint=cmdHint;cmdHint=null;b.click();
        paraHint=null;},40);
      return;
    }
    if(c.tab&&typeof setTab==='function') setTab(c.tab);
    var g=c.g;
    if(g&&g.classList.contains('rbn-folded')&&!(b.getClientRects().length)){
      var door=g.querySelector('.rbn-foldbtn');
      if(door) door.click();
    }
    setTimeout(function(){
      /* the words or the paragraphs you were in, for this one command only */
      cmdKeptPut();
      paraHint=cmdHint;cmdHint=null;
      if(b.tagName==='SELECT'){
        b.focus();
        try{b.showPicker();}catch(e){}   /* (its list, where that opens) */
      } else b.click();
      paraHint=null;
      if(b.getClientRects().length){
        b.classList.add('cmd-found');
        setTimeout(function(){b.classList.remove('cmd-found');},1400);
      }
    },40);
  }
  var cmdHits=[],cmdAt=0;
  /* the row the arrow keys are on: a command, the words in this file, or a
     file of the project */
  function cmdMark(){
    var list=$('#rbn-search-list');
    $$('.rbn-search-row',list).forEach(function(r,i){
      r.classList.toggle('on',i===cmdAt);
      r.setAttribute('aria-selected',(i===cmdAt).toString());
      if(i===cmdAt) r.scrollIntoView({block:'nearest'});
    });
  }
  function cmdPaint(){
    var list=$('#rbn-search-list'),inp=$('#rbn-search-in');
    if(!list||!inp) return;
    list.innerHTML='';
    var q=inp.value.trim();
    var named=q&&cmdOnFiles()?cmdNameRows(list,q):0;
    /* the empty box lists what was run lately */
    if(!q&&cmdHits.length){
      var rh=document.createElement('div');
      rh.className='rbn-search-head';rh.textContent='Recently used';
      list.appendChild(rh);
    }
    if(!cmdHits.length){
      if(q){
        var none=document.createElement('div');
        none.className='rbn-search-none';
        none.textContent=cmdOnFiles()?'Nothing is called that':'No command';
        if(!named) list.appendChild(none);
        if(!cmdOnFiles()) list.appendChild(cmdFindRow(q));
        if(!cmdOnFiles()) cmdNameRows(list,q);
        cmdProjRows(list,q);
        cmdPlace(list,inp);
        cmdMark();
      } else list.hidden=true;
      inp.setAttribute('aria-expanded',(!list.hidden).toString());
      return;
    }
    if(named){
      var ch=document.createElement('div');
      ch.className='rbn-search-head';ch.textContent='Commands';
      list.appendChild(ch);
    }
    cmdHits.forEach(function(c){
      var r=document.createElement('button');
      r.type='button';r.className='rbn-search-row'+(c.need?' is-need':'');
      r.setAttribute('role','option');
      var ic=c.el&&c.el.querySelector('svg');
      if(ic) r.appendChild(ic.cloneNode(true));
      else {var sp=document.createElement('span');sp.className='rbn-search-noic';
        r.appendChild(sp);}
      var t=document.createElement('span');t.className='rbn-search-t';
      t.textContent=c.label;r.appendChild(t);
      /* its keys, where it has some */
      var ks=c.need?'':cmdKeysOf(c);
      if(ks){var kb=document.createElement('kbd');kb.className='rbn-search-k';
        kb.textContent=ks;r.appendChild(kb);}
      var w=document.createElement('span');w.className='rbn-search-w';
      w.textContent=c.need||c.where;r.appendChild(w);
      if(c.need){r.setAttribute('aria-disabled','true');
        r.title=c.where;}
      else if(c.el.title) r.title=c.el.title;
      r.addEventListener('mousedown',function(e){e.preventDefault();});
      r.addEventListener('click',function(e){
        e.stopPropagation();cmdClose();cmdRun(c);});
      list.appendChild(r);
    });
    /* and the words in the slides, and in the project's other files */
    if(q){
      if(!cmdOnFiles()) list.appendChild(cmdFindRow(q));
      if(!cmdOnFiles()) cmdNameRows(list,q);
      cmdProjRows(list,q);
    }
    cmdPlace(list,inp);
    inp.setAttribute('aria-expanded','true');
    cmdMark();
  }
  /* The paragraphs you were in. The search box takes the focus and the box
     being typed in closes behind it, so "indent" would otherwise act on
     the whole box. The paragraphs the caret was in are noted as the search
     opens, and a paragraph command run from it acts on those (paraCmd);
     running anything clears them. */
  /* the last row: the same words, looked for in the slides (Find &
     replace, with them in it) */
  /* On a notes page the words are the notes': Search notes, on its Home,
     takes what was typed. */
  function cmdOnNotes(){
    return typeof isNotesPage==='function'&&isNotesPage();
  }
  /* On File control the words are the project's: the rows below find them
     in its files. Find & replace is of the file behind the page, out of
     sight, so it is not offered there. */
  function cmdOnFiles(){
    return typeof histOnFiles==='function'&&histOnFiles();
  }
  function cmdFindWords(q){
    if(cmdOnFiles()){
      var fi=$('#rbn-search-in');
      if(fi){fi.focus();fi.value=q||'';
        fi.dispatchEvent(new Event('input',{bubbles:true}));}
      return;
    }
    if(cmdOnNotes()&&typeof jnPageFind==='function'&&jnPageFind(q)) return;
    if(window.SemDeckFind) window.SemDeckFind(q);
  }
  /* ---- A file of the project by its name ----
     Every typed word is somewhere in the name, in any order. On File control
     these rows come first, so Enter opens the first file found. */
  function cmdNameHits(rows,q){
    var ws=q.toLowerCase().split(/\s+/).filter(Boolean);
    return rows.filter(function(it){
      var n=String(it.name||'').toLowerCase();
      return it.k!=='dir'&&!it.missing&&!!ws.length
        &&ws.every(function(w){return n.indexOf(w)>=0;});});
  }
  function cmdNameKind(it){
    return it.k==='album'?'Photo album':it.k==='deck'?fdpKindName(it.kind)
      :it.kind==='image'?'Picture':it.kind==='bib'?'References':'Text file';
  }
  function cmdNameRows(list,q){
    var bn=typeof projOn==='function'?projOn():'',b=bn&&projRec(bn);
    if(!b) return 0;
    var hits=cmdNameHits(projTreeModel(b,{here:binderMemberHere,
      kindOf:function(d){var f=presFacts(d);return f?presKind(f):'';}}),q)
      .slice(0,8);
    if(!hits.length) return 0;
    var hd=document.createElement('div');
    hd.className='rbn-search-head';hd.textContent='Files of “'+bn+'”';
    list.appendChild(hd);
    hits.forEach(function(it){
      var r=document.createElement('button');
      r.type='button';r.className='rbn-search-row';
      r.setAttribute('role','option');
      r.innerHTML=pjtIcon(it);
      var t=document.createElement('span');t.className='rbn-search-t';
      t.textContent=it.name;r.appendChild(t);
      var w=document.createElement('span');w.className='rbn-search-w';
      w.textContent=cmdNameKind(it);r.appendChild(w);
      r.title='Open “'+it.name+'”';
      r.addEventListener('mousedown',function(e){e.preventDefault();});
      r.addEventListener('click',function(e){
        e.stopPropagation();cmdClose();projTabShow(bn,it.key);});
      list.appendChild(r);
    });
    return hits.length;
  }
  /* ---- Words in every file of the project ----
     In a project, what is typed is also looked for in the words of all its
     files: slides and their notes, a logbook's text, notes cards, and its
     text and references files. A row per file found goes to the file and
     finds the words there. The words are read once a few seconds. */
  var cmdProjMemo=null;
  function cmdPlainOf(h){
    return String(h||'').replace(/<[^>]+>/g,' ').replace(/&nbsp;/g,' ')
      .replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&quot;/g,'"')
      .replace(/&amp;/g,'&').replace(/\s+/g,' ');
  }
  function cmdProjTexts(bn){
    var now=Date.now();
    if(cmdProjMemo&&cmdProjMemo.bn===bn&&now-cmdProjMemo.t<8000)
      return cmdProjMemo.list;
    var b=typeof projRec==='function'?projRec(bn):null,list=[];
    if(!b) return list;
    (b.members||[]).forEach(function(m){
      var d=(pres&&pres.name===m.deck)?pres
        :(typeof folderDeck==='function'?folderDeck(m.deck):null);
      if(!d) return;
      var parts=[];
      (d.slides||[]).forEach(function(s){
        (s.annots||[]).forEach(function(a){parts.push(a.html||a.text||'');});
        if(s.notes) parts.push(s.notes);
      });
      if(d.flow) parts.push(d.flow.html||d.flow.text||'');
      if(d.flows&&typeof d.flows==='object') Object.keys(d.flows)
        .forEach(function(k){var f=d.flows[k];
          if(f) parts.push(f.html||f.text||'');});
      (d.cards||[]).forEach(function(c){
        if(c.bin) return;
        parts.push((c.title||'')+' '+(c.html||c.text||'')
          +(c.items||[]).map(function(i){return ' \n '+(i.t||'');}).join(''));});
      list.push({key:'d:'+m.deck,deck:1,kind:presKind(d),name:binderShort(bn,m),
        text:cmdPlainOf(parts.join(' \n '))});
    });
    (b.files||[]).forEach(function(f){
      if(typeof f.text==='string') list.push({key:'f:'+f.id,
        name:projBase(f.path),text:f.text.replace(/\s+/g,' ')});
    });
    cmdProjMemo={bn:bn,t:now,list:list};
    return list;
  }
  function cmdProjRows(list,q){
    var bn=typeof projOn==='function'?projOn():'';
    if(!bn||q.length<2) return;
    var ql=q.toLowerCase(),hits=[];
    cmdProjTexts(bn).forEach(function(f){
      var tl=f.text.toLowerCase(),at=tl.indexOf(ql),n=0,i=at;
      if(at<0) return;
      while(i>=0){n++;i=tl.indexOf(ql,i+ql.length);}
      hits.push({f:f,at:at,n:n});
    });
    if(!hits.length) return;
    var hd=document.createElement('div');
    hd.className='rbn-search-head';hd.textContent='In the files of “'+bn+'”';
    list.appendChild(hd);
    hits.slice(0,8).forEach(function(h){
      var r=document.createElement('button');
      r.type='button';r.className='rbn-search-row rbn-search-file';
      r.innerHTML=(h.f.kind&&kindIconOf(h.f.kind))
        ||bic(h.f.deck?'present':'text')||bic('find');
      var t=document.createElement('span');t.className='rbn-search-t';
      var nm=document.createElement('b');nm.textContent=h.f.name;
      t.appendChild(nm);
      /* the words around, from the start of a word */
      var a=Math.max(0,h.at-28),sp0=a?h.f.text.indexOf(' ',a):-1;
      if(sp0>=0&&sp0<h.at) a=sp0+1;
      var sn=h.f.text.slice(a,h.at+q.length+48).trim();
      var sp=document.createElement('span');sp.className='rbn-search-snip';
      sp.textContent=(a?'…':'')+sn+'…';
      t.appendChild(sp);r.appendChild(t);
      var w=document.createElement('span');w.className='rbn-search-w';
      w.textContent=h.n===1?'Found once':'Found '+h.n+' times';r.appendChild(w);
      r.title='Open '+h.f.name+' and find “'+q+'” there';
      r.addEventListener('mousedown',function(e){e.preventDefault();});
      r.addEventListener('click',function(e){
        e.stopPropagation();cmdClose();
        if(typeof projTabShow==='function') projTabShow(bn,h.f.key);
        if(h.f.deck) setTimeout(function(){cmdFindWords(q);},700);
      });
      list.appendChild(r);
    });
  }
  function cmdFindRow(q){
    var r=document.createElement('button');
    r.type='button';r.className='rbn-search-row rbn-search-find';
    r.innerHTML=bic('find');
    var t=document.createElement('span');t.className='rbn-search-t';
    t.textContent='Find “'+q+'” in the '
      +(cmdOnNotes()?'notes':kindWord(presKind(pres))||'slides');
    r.appendChild(t);
    var w=document.createElement('span');w.className='rbn-search-w';
    w.textContent=cmdOnNotes()?'Search notes':'Find & replace';r.appendChild(w);
    r.addEventListener('mousedown',function(e){e.preventDefault();});
    r.addEventListener('click',function(e){
      e.stopPropagation();cmdClose();
      cmdFindWords(q);
    });
    return r;
  }
  function cmdPlace(list,inp){
    list.hidden=false;
    var rr=inp.getBoundingClientRect();
    list.style.top=Math.round(rr.bottom+4)+'px';
    list.style.left=Math.round(Math.max(8,
      Math.min(rr.left,window.innerWidth-list.offsetWidth-8)))+'px';
  }
  /* The words highlighted as the search opened, or the caret in a
     logbook's or a note's text: put back before a command runs, so that
     Bold is of those words and a footnote comes at the caret, and on Esc. */
  var cmdHint=null,cmdKept=null;
  function cmdKeptPut(){
    var k=cmdKept;cmdKept=null;
    if(!k) return;
    fontRunPut(k);
    if(k.cells) lbTblPickBack(k.cells);
  }
  function paraHintNote(){
    /* (a press in the box while it is open: what was noted stays) */
    if(document.activeElement===$('#rbn-search-in')) return;
    cmdKept=fontRunKeep(true);
    if(cmdKept&&isLogbook()) cmdKept.cells=lbTblKeep(lbTblPick());
    var ed=activeTextEditable();
    if(!ed){cmdHint=null;return;}
    var all=paraEls(ed),s0=pres.slides[cur],a0=annotByIdx(s0,selAnnot);
    var n0=a0?textAt(s0,a0):0;
    cmdHint=a0?{a:a0,n:(n0>0?n0:0),t:Date.now(),
      set:paraTouched(ed).map(function(e){return all.indexOf(e);})}:null;
  }
  function cmdClose(){
    var list=$('#rbn-search-list'),inp=$('#rbn-search-in');
    if(list) list.hidden=true;
    if(inp){inp.value='';inp.setAttribute('aria-expanded','false');inp.blur();}
    cmdHits=[];cmdAt=0;
    keptUnmark();
  }
  function cmdSearchBoot(){
    var inp=$('#rbn-search-in'),list=$('#rbn-search-list');
    if(!inp||!list) return;
    /* the list lives with the editor's other floating surfaces, so the
       tab strip's clip never cuts it */
    deckEl.appendChild(list);
    inp.addEventListener('input',function(){
      var idx=cmdIndex();
      cmdHits=inp.value.trim()?cmdMatch(inp.value,idx):cmdRecentHits(idx);
      cmdAt=0;cmdPaint();});
    /* the empty box, as it takes the focus, shows the recent commands */
    inp.addEventListener('focus',function(){
      if(inp.value.trim()) return;
      cmdHits=cmdRecentHits(cmdIndex());cmdAt=0;
      if(cmdHits.length) cmdPaint();
    });
    inp.addEventListener('keydown',function(e){
      keysHeld(e,true);
      /* Ctrl+F here is Find with what is typed; left alone, it would open
         the browser's own find, because no key leaves this box */
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey
         &&(e.key==='f'||e.key==='F')){
        e.preventDefault();
        var fq=inp.value.trim();cmdClose();cmdFindWords(fq);
        return;
      }
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();
        var rn=list.hidden?0:$$('.rbn-search-row',list).length;
        if(!rn) return;
        cmdAt=(cmdAt+(e.key==='ArrowDown'?1:-1)+rn)%rn;
        cmdMark();
      } else if(e.key==='Enter'){
        e.preventDefault();
        var row=list.hidden?null:$$('.rbn-search-row',list)[cmdAt];
        if(row) row.click(); else cmdClose();
      } else if(e.key==='Escape'){
        e.preventDefault();cmdClose();cmdKeptPut();
      }
    });
    inp.addEventListener('blur',function(){
      setTimeout(function(){
        if(document.activeElement!==inp) list.hidden=true;},150);
    });
    /* Alt+Q, PowerPoint's own chord for this box, from anywhere in the
       editor -- even with a caret in a text box */
    document.addEventListener('keydown',function(e){
      if(deckEl.hidden||mode!=='edit') return;
      if(e.altKey&&!e.ctrlKey&&!e.metaKey&&(e.key==='q'||e.key==='Q'
         ||e.code==='KeyQ')&&!sheetHolds(e)){
        e.preventDefault();e.stopPropagation();
        paraHintNote();
        inp.focus();inp.select();
      }
    },true);
    /* ...and by the mouse, before the box being typed in loses the focus */
    inp.addEventListener('mousedown',paraHintNote);
    /* Find & replace, with what is typed */
    var adv=$('#rbn-search-adv');
    if(adv){
      adv.addEventListener('mousedown',function(e){e.preventDefault();});
      adv.addEventListener('click',function(e){
        e.stopPropagation();
        var q=inp.value.trim();cmdClose();
        cmdFindWords(q);
      });
    }
  }
