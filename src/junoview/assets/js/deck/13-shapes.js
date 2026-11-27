/* 13-shapes.js: the shapes PowerPoint has, as PowerPoint draws them.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- The shape table ----
     Each shape is PowerPoint's own preset geometry, written as the
     standard writes it (ECMA-376, presetShapeDefinitions): the values a
     person can drag, the guides worked out from them, the rectangle its
     words sit in, its paths and its handles. One table, so the slide, the
     strip, the show, the exports, the .pptx and the handles cannot
     disagree. Numbers are checked against PowerPoint's drawing
     (tests/test_more_shapes*.py).

     An id is PowerPoint's name for the preset, so a .pptx needs no list of
     its own. Six of those names were already the editor's, for shapes
     drawn a little inside their box, so those six presets have an id of
     their own here and SHP_PRST says which preset they are. The older
     shapes are drawn as before (SHAPE_PATHS) and are not in the picker;
     shpNow says which of these each one is now.

     A row: [name, group, search words, values, guides, text rectangle,
     paths, handles, the values' names]. In a path: M L C Q as in SVG, A is
     PowerPoint's arcTo (radii, start, sweep, in 60000ths of a degree), Z;
     before a | come its flags: N no fill, S no line, l/L lighter (a fifth,
     two fifths), d/D darker, and #w,h a coordinate box of its own. A
     handle: where it is, then X, Y, A (an angle) or R (a radius), the
     value it moves and its limits. A name ending in a degree sign is an
     angle; an empty one has no number (a callout's pointer). A row whose
     values are '=' is another shape's drawing mirrored (x across, y up and
     down) or turned over its diagonal (t); a tenth entry does the same to
     the row's own. */
  var SHP_PRST={isoTriangle:'triangle',rhombus:'diamond',
    pentagonReg:'pentagon',hexagonReg:'hexagon',heartShape:'heart',
    cloudShape:'cloud'};
  var SHP_GROUPS=[['rect','Rectangles'],['basic','Basic shapes'],
    ['arrow','Block arrows'],['flow','Flowchart'],['call','Callouts'],
    ['star','Stars and banners'],['eq','Equation shapes'],
    ['brk','Brackets and marks']];
  /* an ellipse's inner rectangle, which a score of shapes share */
  var SHP_IDX='idx cos wd2 2700000;idy sin hd2 2700000;il +- hc 0 idx;'
    +'ir +- hc idx 0;it +- vc 0 idy;ib +- vc idy 0';
  var SHP_OVAL='M l vc A wd2 hd2 cd2 cd4 A wd2 hd2 3cd4 cd4 A wd2 hd2 0 cd4 '
    +'A wd2 hd2 cd4 cd4 Z';
  var SHP_CLOUD='M 3900 14370 A 6753 9190 -11429249 7426832 '
    +'A 5333 7267 -8646143 5396714 A 4365 5945 -8748475 5983381 '
    +'A 4857 6595 -7859164 7034504 A 5333 7273 -4722533 6541615 '
    +'A 6775 9220 -2776035 7816140 A 5785 7867 37501 6842000 '
    +'A 6752 9215 1347096 6910353 A 7720 10543 3974558 4542661 '
    +'A 4360 5918 -16496525 8804134 A 4345 5945 -14809710 9151131 Z';
  var SHP_CLOUDIN='N#43200,43200|M 4693 26177 A 4345 5945 5204520 1585770 '
    +'M 6928 34899 A 4360 5918 4416628 686848 '
    +'M 16478 39090 A 6752 9215 8257449 844866 '
    +'M 28827 34751 A 6752 9215 387196 959901 '
    +'M 34129 22954 A 5785 7867 -4217541 4255042 '
    +'M 41798 15354 A 5333 7273 1819082 1665090 '
    +'M 38324 5426 A 4857 6595 -824660 891534 '
    +'M 29078 3952 A 4857 6595 -8950887 1091722 '
    +'M 22141 4720 A 4365 5945 -9809656 1061181 '
    +'M 14000 5192 A 6753 9190 -4002417 739161 '
    +'M 4127 15789 A 6753 9190 9459261 711490';
  /* a pie's two ends, which an arc, a chord and a block arc also have */
  var SHP_ENDS='stAng pin 0 adj1 21599999;enAng pin 0 adj2 21599999;'
    +'sw1 +- enAng 0 stAng;sw2 +- sw1 21600000 0;swAng ?: sw1 sw1 sw2;'
    +'wt1 sin wd2 stAng;ht1 cos hd2 stAng;dx1 cat2 wd2 ht1 wt1;'
    +'dy1 sat2 hd2 ht1 wt1;x1 +- hc dx1 0;y1 +- vc dy1 0;'
    +'wt2 sin wd2 enAng;ht2 cos hd2 enAng;dx2 cat2 wd2 ht2 wt2;'
    +'dy2 sat2 hd2 ht2 wt2;x2 +- hc dx2 0;y2 +- vc dy2 0';
  var SHP_ENDH=['x1 y1 A adj1 0 21599999','x2 y2 A adj2 0 21599999'];
  /* the arms of an arrow in a callout, across (h) and up and down (v) */
  var SHP_CALLA='maxAdj2 */ 50000 h ss;a2 pin 0 adj2 maxAdj2;'
    +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;';
  var SHP_CALLV='maxAdj2 */ 50000 w ss;a2 pin 0 adj2 maxAdj2;'
    +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;';
  var SHP_CALLY='dy1 */ ss a2 100000;dy2 */ ss a1 200000;y1 +- vc 0 dy1;'
    +'y2 +- vc 0 dy2;y3 +- vc dy2 0;y4 +- vc dy1 0;';
  var SHP_CALLX='dx1 */ ss a2 100000;dx2 */ ss a1 200000;x1 +- hc 0 dx1;'
    +'x2 +- hc 0 dx2;x3 +- hc dx2 0;x4 +- hc dx1 0;';
  var SHP_CALLN=['Shaft thickness','Head width','Head length','Box size'];
  /* a wedge callout's pointer, and the box it grows out of */
  var SHP_PTR='dxPos */ w adj1 100000;dyPos */ h adj2 100000;'
    +'xPos +- hc dxPos 0;yPos +- vc dyPos 0;';
  var SHP_WEDGE=SHP_PTR+'dq */ dxPos h w;ady abs dyPos;adq abs dq;'
    +'dz +- ady 0 adq;xg1 ?: dxPos 7 2;xg2 ?: dxPos 10 5;x1 */ w xg1 12;'
    +'x2 */ w xg2 12;yg1 ?: dyPos 7 2;yg2 ?: dyPos 10 5;y1 */ h yg1 12;'
    +'y2 */ h yg2 12;t1 ?: dxPos l xPos;xl ?: dz l t1;t2 ?: dyPos x1 xPos;'
    +'xt ?: dz t2 x1;t3 ?: dxPos xPos r;xr ?: dz r t3;t4 ?: dyPos xPos x1;'
    +'xb ?: dz t4 x1;t5 ?: dxPos y1 yPos;yl ?: dz y1 t5;t6 ?: dyPos t yPos;'
    +'yt ?: dz t6 t;t7 ?: dxPos yPos y1;yr ?: dz y1 t7;t8 ?: dyPos yPos b;'
    +'yb ?: dz t8 b';
  var SHP_PTRH='xPos yPos X adj1 - - Y adj2 - -';
  var SHP_HEAD2='a1 pin 0 adj1 100000;a2 pin 0 adj2 maxAdj2;';
  var SHP_ARROWN=['Shaft thickness','Head length'];
  /* the four curved arrows are one drawing, mirrored and turned */
  var SHP_CURVED='maxAdj2 */ 50000 h ss;a2 pin 0 adj2 maxAdj2;'
    +'a1 pin 0 adj1 a2;th */ ss a1 100000;aw */ ss a2 100000;q1 +/ th aw 4;'
    +'hR +- hd2 0 q1;q7 */ hR 2 1;q8 */ q7 q7 1;q9 */ th th 1;'
    +'q10 +- q8 0 q9;q11 sqrt q10;idx */ q11 w q7;maxAdj3 */ 100000 idx ss;'
    +'a3 pin 0 adj3 maxAdj3;ah */ ss a3 100000;y3 +- hR th 0;q2 */ w w 1;'
    +'q3 */ ah ah 1;q4 +- q2 0 q3;q5 sqrt q4;dy */ q5 hR w;y5 +- hR dy 0;'
    +'y7 +- y3 dy 0;q6 +- aw 0 th;dh */ q6 1 2;y4 +- y5 0 dh;y8 +- y7 dh 0;'
    +'aw2 */ aw 1 2;y6 +- b 0 aw2;x1 +- r 0 ah;swAng at2 ah dy;'
    +'stAng +- cd2 0 swAng;mswAng +- 0 0 swAng;q12 */ th 1 2;'
    +'dang2 at2 idx q12;swAng2 +- dang2 0 cd4;swAng3 +- cd4 dang2 0;'
    +'stAng3 +- cd2 0 dang2;swIn +- swAng 0 dang2;stIn +- cd2 dang2 0;'
    +'swOut +- mswAng 0 dang2';
  /* ...but for which band is in front: the dark one of the left and the up
     arrow, the light one of the other two */
  var SHP_CURVEB=['S|M r y6 L x1 y4 L x1 y5 A w hR stAng swIn '
    +'A w hR stIn swOut L x1 y8 Z','Sd|M l y3 A w hR cd2 cd4 L r t '
    +'A w hR 3cd4 -5400000 Z','N|M l y3 A w hR cd2 cd4 L r t '
    +'A w hR 3cd4 -5400000 L l y3 A w hR cd2 mswAng L x1 y8 L r y6 L x1 y4 '
    +'L x1 y5 A w hR stAng swIn'];
  var SHP_CURVEH=['x1 y5 Y adj1 0 a2','r y8 Y adj2 0 maxAdj2',
    'x1 b X adj3 0 maxAdj3'];
  var SHP_CURVEN=['Shaft thickness','Head width','Head length'];
  var SHP_BOX='M l t L r t L r b L l b Z';
  var SHP_DISK='M 0 1 A 3 1 cd2 cd2 L 6 5 A 3 1 0 cd2 Z';
  var SHP_DRUM='M 1 0 L 5 0 A 1 3 3cd4 cd2 L 1 6 A 1 3 cd4 cd2 Z';
  var SHP_MULTI='M 0 3675 L 18595 3675 L 18595 18022 C 9298 18022 9298 23542 '
    +'0 20782 Z M 1532 3675 L 1532 1815 L 20000 1815 L 20000 16252 '
    +'C 19298 16252 18595 16352 18595 16352';
  var SHP_MULTI2=' M 2972 1815 L 2972 0 L 21600 0 L 21600 14392 '
    +'C 20800 14392 20000 14467 20000 14467';
  var SHP={
    rect:['Rectangle','rect','square box','','','l t r b',[SHP_BOX]],
    roundRect:['Rounded rectangle','rect','round corner box','adj 16667',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1;'
      +'il */ x1 29289 100000;ir +- r 0 il;ib +- b 0 il','il il ir ib',
      ['M l x1 A x1 x1 cd2 cd4 L x2 t A x1 x1 3cd4 cd4 L r y2 A x1 x1 0 cd4 '
      +'L x1 b A x1 x1 cd4 cd4 Z'],['x1 t X adj 0 50000'],['Corner radius']],
    round1Rect:['Round corner','rect','round single','adj 16667',
      'a pin 0 adj 50000;dx1 */ ss a 100000;x1 +- r 0 dx1;'
      +'idx */ dx1 29289 100000;ir +- r 0 idx','l t ir b',
      ['M l t L x1 t A dx1 dx1 3cd4 cd4 L r b L l b Z'],
      ['x1 t X adj 0 50000'],['Corner radius']],
    round2SameRect:['Round top corners','rect','round same side tab',
      'adj1 16667 adj2 0','a1 pin 0 adj1 50000;a2 pin 0 adj2 50000;'
      +'tx1 */ ss a1 100000;tx2 +- r 0 tx1;bx1 */ ss a2 100000;'
      +'bx2 +- r 0 bx1;by1 +- b 0 bx1;d +- tx1 0 bx1;tdx */ tx1 29289 100000;'
      +'bdx */ bx1 29289 100000;il ?: d tdx bdx;ir +- r 0 il;ib +- b 0 bdx',
      'il tdx ir ib',['M tx1 t L tx2 t A tx1 tx1 3cd4 cd4 L r by1 '
      +'A bx1 bx1 0 cd4 L bx1 b A bx1 bx1 cd4 cd4 L l tx1 '
      +'A tx1 tx1 cd2 cd4 Z'],['tx2 t X adj1 0 50000','bx2 b X adj2 0 50000'],
      ['Top corners','Bottom corners']],
    round2DiagRect:['Round opposite corners','rect','round opposite leaf',
      'adj1 16667 adj2 0','a1 pin 0 adj1 50000;a2 pin 0 adj2 50000;'
      +'x1 */ ss a1 100000;y1 +- b 0 x1;a */ ss a2 100000;x2 +- r 0 a;'
      +'y2 +- b 0 a;dx1 */ x1 29289 100000;dx2 */ a 29289 100000;'
      +'d +- dx1 0 dx2;dx ?: d dx1 dx2;ir +- r 0 dx;ib +- b 0 dx',
      'dx dx ir ib',['M x1 t L x2 t A a a 3cd4 cd4 L r y1 A x1 x1 0 cd4 '
      +'L a b A a a cd4 cd4 L l x1 A x1 x1 cd2 cd4 Z'],
      ['x1 t X adj1 0 50000','x2 t X adj2 0 50000'],
      ['Top left corner','Top right corner']],
    snip1Rect:['Snipped corner','rect','cut single','adj 16667',
      'a pin 0 adj 50000;dx1 */ ss a 100000;x1 +- r 0 dx1;it */ dx1 1 2;'
      +'ir +/ x1 r 2','l it ir b',['M l t L x1 t L r dx1 L r b L l b Z'],
      ['x1 t X adj 0 50000'],['Corner']],
    snip2SameRect:['Snipped top corners','rect','cut same side',
      'adj1 16667 adj2 0','a1 pin 0 adj1 50000;a2 pin 0 adj2 50000;'
      +'tx1 */ ss a1 100000;tx2 +- r 0 tx1;bx1 */ ss a2 100000;'
      +'bx2 +- r 0 bx1;by1 +- b 0 bx1;d +- tx1 0 bx1;dx ?: d tx1 bx1;'
      +'il */ dx 1 2;ir +- r 0 il;it */ tx1 1 2;ib +/ by1 b 2',
      'il it ir ib',['M tx1 t L tx2 t L r tx1 L r by1 L bx2 b L bx1 b '
      +'L l by1 L l tx1 Z'],['tx2 t X adj1 0 50000','bx2 b X adj2 0 50000'],
      ['Top corners','Bottom corners']],
    snip2DiagRect:['Snipped opposite corners','rect','cut opposite',
      'adj1 0 adj2 16667','a1 pin 0 adj1 50000;a2 pin 0 adj2 50000;'
      +'lx1 */ ss a1 100000;lx2 +- r 0 lx1;ly1 +- b 0 lx1;'
      +'rx1 */ ss a2 100000;rx2 +- r 0 rx1;ry1 +- b 0 rx1;d +- lx1 0 rx1;'
      +'dx ?: d lx1 rx1;il */ dx 1 2;ir +- r 0 il;ib +- b 0 il',
      'il il ir ib',['M lx1 t L rx2 t L r rx1 L r ly1 L lx2 b L rx1 b '
      +'L l ry1 L l lx1 Z'],['lx1 t X adj1 0 50000','rx2 t X adj2 0 50000'],
      ['Top left corner','Top right corner']],
    snipRoundRect:['Snipped and round corner','rect','cut round',
      'adj1 16667 adj2 16667','a1 pin 0 adj1 50000;a2 pin 0 adj2 50000;'
      +'x1 */ ss a1 100000;dx2 */ ss a2 100000;x2 +- r 0 dx2;'
      +'il */ x1 29289 100000;ir +/ x2 r 2','il il ir b',
      ['M x1 t L x2 t L r dx2 L r b L l b L l x1 A x1 x1 cd2 cd4 Z'],
      ['x1 t X adj1 0 50000','x2 t X adj2 0 50000'],
      ['Rounded corner','Snipped corner']],
    /* ---- basic shapes ---- */
    ellipse:['Ellipse','basic','oval circle','',SHP_IDX,'il it ir ib',
      [SHP_OVAL]],
    isoTriangle:['Triangle','basic','isosceles warning','adj 50000',
      'a pin 0 adj 100000;x1 */ w a 200000;x2 */ w a 100000;x3 +- x1 wd2 0',
      'x1 vc x3 b',['M l b L x2 t L r b Z'],['x2 t X adj 0 100000'],
      ['Point']],
    rtTriangle:['Right triangle','basic','right-angled corner','',
      'it */ h 7 12;ir */ w 7 12;ib */ h 11 12','wd12 it ir ib',
      ['M l b L l t L r b Z']],
    parallelogram:['Parallelogram','basic','slanted skew','adj 25000',
      'maxAdj */ 100000 w ss;a pin 0 adj maxAdj;x2 */ ss a 100000;'
      +'x5 +- r 0 x2;q1 */ 5 a maxAdj;q2 +/ 1 q1 12;il */ q2 w 1;'
      +'it */ q2 h 1;ir +- r 0 il;ib +- b 0 it','il it ir ib',
      ['M l b L x2 t L r t L x5 b Z'],['x2 t X adj 0 maxAdj'],['Slant']],
    trapezoid:['Trapezium','basic','trapezoid','adj 25000',
      'maxAdj */ 50000 w ss;a pin 0 adj maxAdj;x2 */ ss a 100000;'
      +'x3 +- r 0 x2;il */ wd3 a maxAdj;it */ hd3 a maxAdj;ir +- r 0 il',
      'il it ir b',['M l b L x2 t L x3 t L r b Z'],['x2 t X adj 0 maxAdj'],
      ['Slant']],
    rhombus:['Diamond','basic','rhombus','',
      'ir */ w 3 4;ib */ h 3 4','wd4 hd4 ir ib',
      ['M l vc L hc t L r vc L hc b Z']],
    pentagonReg:['Pentagon','basic','five sides','hf 105146 vf 110557',
      'swd2 */ wd2 hf 100000;shd2 */ hd2 vf 100000;svc */ vc vf 100000;'
      +'dx1 cos swd2 1080000;dx2 cos swd2 18360000;dy1 sin shd2 1080000;'
      +'dy2 sin shd2 18360000;x1 +- hc 0 dx1;x2 +- hc 0 dx2;x3 +- hc dx2 0;'
      +'x4 +- hc dx1 0;y1 +- svc 0 dy1;y2 +- svc 0 dy2;it */ y1 dx2 dx1',
      'x2 it x3 y2',['M x1 y1 L hc t L x4 y1 L x3 y2 L x2 y2 Z']],
    hexagonReg:['Hexagon','basic','six sides','adj 25000 vf 115470',
      'maxAdj */ 50000 w ss;a pin 0 adj maxAdj;shd2 */ hd2 vf 100000;'
      +'x1 */ ss a 100000;x2 +- r 0 x1;dy1 sin shd2 3600000;y1 +- vc 0 dy1;'
      +'y2 +- vc dy1 0;q1 */ maxAdj -1 2;q2 +- a q1 0;q3 ?: q2 4 2;'
      +'q4 ?: q2 3 2;q5 ?: q2 q1 0;q6 +/ a q5 q1;q7 */ q6 q4 -1;'
      +'q8 +- q3 q7 0;il */ w q8 24;it */ h q8 24;ir +- r 0 il;ib +- b 0 it',
      'il it ir ib',['M l vc L x1 y1 L x2 y1 L r vc L x2 y2 L x1 y2 Z'],
      ['x1 y1 X adj 0 maxAdj'],['Slant']],
    heptagon:['Heptagon','basic','seven sides','hf 102572 vf 105210',
      'swd2 */ wd2 hf 100000;shd2 */ hd2 vf 100000;svc */ vc vf 100000;'
      +'dx1 */ swd2 97493 100000;dx2 */ swd2 78183 100000;'
      +'dx3 */ swd2 43388 100000;dy1 */ shd2 62349 100000;'
      +'dy2 */ shd2 22252 100000;dy3 */ shd2 90097 100000;x1 +- hc 0 dx1;'
      +'x2 +- hc 0 dx2;x3 +- hc 0 dx3;x4 +- hc dx3 0;x5 +- hc dx2 0;'
      +'x6 +- hc dx1 0;y1 +- svc 0 dy1;y2 +- svc dy2 0;y3 +- svc dy3 0;'
      +'ib +- b 0 y1','x2 y1 x5 ib',
      ['M x1 y2 L x2 y1 L hc t L x5 y1 L x6 y2 L x4 y3 L x3 y3 Z']],
    octagon:['Octagon','basic','eight sides stop','adj 29289',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1;'
      +'il */ x1 1 2;ir +- r 0 il;ib +- b 0 il','il il ir ib',
      ['M l x1 L x1 t L x2 t L r x1 L r y2 L x2 b L x1 b L l y2 Z'],
      ['x1 t X adj 0 50000'],['Corner']],
    decagon:['Decagon','basic','ten sides','vf 105146',
      'shd2 */ hd2 vf 100000;dx1 cos wd2 2160000;dx2 cos wd2 4320000;'
      +'x1 +- hc 0 dx1;x2 +- hc 0 dx2;x3 +- hc dx2 0;x4 +- hc dx1 0;'
      +'dy1 sin shd2 4320000;dy2 sin shd2 2160000;y1 +- vc 0 dy1;'
      +'y2 +- vc 0 dy2;y3 +- vc dy2 0;y4 +- vc dy1 0','x1 y2 x4 y3',
      ['M l vc L x1 y2 L x2 y1 L x3 y1 L x4 y2 L r vc L x4 y3 L x3 y4 '
      +'L x2 y4 L x1 y3 Z']],
    dodecagon:['Dodecagon','basic','twelve sides','',
      'x1 */ w 2894 21600;x2 */ w 7906 21600;x3 */ w 13694 21600;'
      +'x4 */ w 18706 21600;y1 */ h 2894 21600;y2 */ h 7906 21600;'
      +'y3 */ h 13694 21600;y4 */ h 18706 21600','x1 y1 x4 y4',
      ['M l y2 L x1 y1 L x2 t L x3 t L x4 y1 L r y2 L r y3 L x4 y4 L x3 b '
      +'L x2 b L x1 y4 L l y3 Z']],
    pie:['Pie','basic','wedge slice sector','adj1 0 adj2 16200000',
      SHP_ENDS+';'+SHP_IDX,'il it ir ib',
      ['M x1 y1 A wd2 hd2 stAng swAng L hc vc Z'],SHP_ENDH,
      ['Start°','End°']],
    chord:['Chord','basic','segment circle','adj1 2700000 adj2 16200000',
      SHP_ENDS+';'+SHP_IDX,'il it ir ib',['M x1 y1 A wd2 hd2 stAng swAng Z'],
      SHP_ENDH,['Start°','End°']],
    teardrop:['Teardrop','basic','drop water pin','adj 100000',
      'a pin 0 adj 200000;r2 sqrt 2;tw */ wd2 r2 1;th */ hd2 r2 1;'
      +'sw */ tw a 100000;sh */ th a 100000;dx1 cos sw 2700000;'
      +'dy1 sin sh 2700000;x1 +- hc dx1 0;y1 +- vc 0 dy1;x2 +/ hc x1 2;'
      +'y2 +/ vc y1 2;'+SHP_IDX,'il it ir ib',
      ['M l vc A wd2 hd2 cd2 cd4 Q x2 t x1 y1 Q r y2 r vc A wd2 hd2 0 cd4 '
      +'A wd2 hd2 cd4 cd4 Z'],['x1 t X adj 0 200000'],['Point']],
    frame:['Frame','basic','border picture','adj1 12500',
      'a1 pin 0 adj1 50000;x1 */ ss a1 100000;x4 +- r 0 x1;y4 +- b 0 x1',
      'x1 x1 x4 y4',['M l t L r t L r b L l b Z M x1 x1 L x1 y4 L x4 y4 '
      +'L x4 x1 Z'],['x1 t X adj1 0 50000'],['Thickness']],
    halfFrame:['Half frame','basic','corner border','adj1 33333 adj2 33333',
      'maxAdj2 */ 100000 w ss;a2 pin 0 adj2 maxAdj2;x1 */ ss a2 100000;'
      +'g1 */ h x1 w;g2 +- h 0 g1;maxAdj1 */ 100000 g2 ss;'
      +'a1 pin 0 adj1 maxAdj1;y1 */ ss a1 100000;dx2 */ y1 w h;x2 +- r 0 dx2;'
      +'dy2 */ x1 h w;y2 +- b 0 dy2','l t r b',
      ['M l t L r t L x2 y1 L x1 y1 L x1 y2 L l b Z'],
      ['l y1 Y adj1 0 maxAdj1','x1 t X adj2 0 maxAdj2'],
      ['Top thickness','Side thickness']],
    corner:['L-shape','basic','corner elbow','adj1 50000 adj2 50000',
      'maxAdj1 */ 100000 h ss;maxAdj2 */ 100000 w ss;a1 pin 0 adj1 maxAdj1;'
      +'a2 pin 0 adj2 maxAdj2;x1 */ ss a2 100000;dy1 */ ss a1 100000;'
      +'y1 +- b 0 dy1;d +- w 0 h;it ?: d y1 t;ir ?: d r x1','l it ir b',
      ['M l t L x1 t L x1 y1 L r y1 L r b L l b Z'],
      ['l y1 Y adj1 0 maxAdj1','x1 t X adj2 0 maxAdj2'],
      ['Foot thickness','Side thickness']],
    diagStripe:['Diagonal stripe','basic','band sash','adj 50000',
      'a pin 0 adj 100000;x2 */ w a 100000;x3 +/ x2 r 2;y2 */ h a 100000;'
      +'y3 +/ y2 b 2','l t x3 y3',['M l y2 L x2 t L r t L l b Z'],
      ['l y2 Y adj 0 100000'],['Thickness']],
    plus:['Plus','basic','cross add medical','adj 25000',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1;'
      +'d +- w 0 h;il ?: d l x1;ir ?: d r x2;it ?: d x1 t;ib ?: d y2 b',
      'il it ir ib',['M l x1 L x1 x1 L x1 t L x2 t L x2 x1 L r x1 L r y2 '
      +'L x2 y2 L x2 b L x1 b L x1 y2 L l y2 Z'],['x1 t X adj 0 50000'],
      ['Arm thickness']],
    plaque:['Plaque','basic','ticket scooped','adj 16667',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1;'
      +'il */ x1 70711 100000;ir +- r 0 il;ib +- b 0 il','il il ir ib',
      ['M l x1 A x1 x1 cd4 -5400000 L x2 t A x1 x1 cd2 -5400000 L r y2 '
      +'A x1 x1 3cd4 -5400000 L x1 b A x1 x1 0 -5400000 Z'],
      ['x1 t X adj 0 50000'],['Corner radius']],
    can:['Cylinder','basic','can database drum','adj 25000',
      'maxAdj */ 50000 h ss;a pin 0 adj maxAdj;y1 */ ss a 200000;'
      +'y2 +- y1 y1 0;y3 +- b 0 y1','l y2 r y3',
      ['S|M l y1 A wd2 y1 cd2 -10800000 L r y3 A wd2 y1 0 cd2 Z',
      'SL|M l y1 A wd2 y1 cd2 cd2 A wd2 y1 0 cd2 Z',
      'N|M r y1 A wd2 y1 0 cd2 A wd2 y1 cd2 cd2 L r y3 A wd2 y1 0 cd2 '
      +'L l y1'],['hc y2 Y adj 0 maxAdj'],['Lid height']],
    cube:['Cube','basic','box block','adj 25000',
      'a pin 0 adj 100000;y1 */ ss a 100000;y4 +- b 0 y1;x4 +- r 0 y1',
      'l y1 x4 b',['S|M l y1 L x4 y1 L x4 b L l b Z',
      'Sd|M x4 y1 L r t L r y4 L x4 b Z','Sl|M l y1 L y1 t L r t L x4 y1 Z',
      'N|M l y1 L y1 t L r t L r y4 L x4 b L l b Z M l y1 L x4 y1 L r t '
      +'M x4 y1 L x4 b'],['l y1 Y adj 0 100000'],['Depth']],
    bevel:['Bevel','basic','button raised','adj 12500',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1',
      'x1 x1 x2 y2',['S|M x1 x1 L x2 x1 L x2 y2 L x1 y2 Z',
      'Sl|M l t L r t L x2 x1 L x1 x1 Z','Sd|M l b L x1 y2 L x2 y2 L r b Z',
      'SL|M l t L x1 x1 L x1 y2 L l b Z','SD|M r t L r b L x2 y2 L x2 x1 Z',
      'N|M l t L r t L r b L l b Z M x1 x1 L x2 x1 L x2 y2 L x1 y2 Z '
      +'M l t L x1 x1 M l b L x1 y2 M r t L x2 x1 M r b L x2 y2'],
      ['x1 t X adj 0 50000'],['Edge']],
    donut:['Ring','basic','donut circle hole','adj 25000',
      'a pin 0 adj 50000;dr */ ss a 100000;iwd2 +- wd2 0 dr;'
      +'ihd2 +- hd2 0 dr;'+SHP_IDX,'il it ir ib',
      [SHP_OVAL+' M dr vc A iwd2 ihd2 cd2 -5400000 A iwd2 ihd2 cd4 -5400000 '
      +'A iwd2 ihd2 0 -5400000 A iwd2 ihd2 3cd4 -5400000 Z'],
      ['dr vc X adj 0 50000'],['Thickness']],
    noSmoking:['No symbol','basic','forbidden prohibited ban','adj 18750',
      'a pin 0 adj 50000;dr */ ss a 100000;iwd2 +- wd2 0 dr;'
      +'ihd2 +- hd2 0 dr;ang at2 w h;ct cos ihd2 ang;st sin iwd2 ang;'
      +'m mod ct st 0;n */ iwd2 ihd2 m;drd2 */ dr 1 2;dang at2 n drd2;'
      +'dang2 */ dang 2 1;swAng +- -10800000 dang2 0;'
      +'stAng1 +- ang 0 dang;stAng2 +- stAng1 0 cd2;ct1 cos ihd2 stAng1;'
      +'st1 sin iwd2 stAng1;m1 mod ct1 st1 0;n1 */ iwd2 ihd2 m1;'
      +'dx1 cos n1 stAng1;dy1 sin n1 stAng1;x1 +- hc dx1 0;y1 +- vc dy1 0;'
      +'x2 +- hc 0 dx1;y2 +- vc 0 dy1;'+SHP_IDX,'il it ir ib',
      [SHP_OVAL+' M x1 y1 A iwd2 ihd2 stAng1 swAng Z '
      +'M x2 y2 A iwd2 ihd2 stAng2 swAng Z'],['dr vc X adj 0 50000'],
      ['Thickness']],
    blockArc:['Block arc','basic','arch rainbow gauge',
      'adj1 10800000 adj2 0 adj3 25000',
      'stAng pin 0 adj1 21599999;istAng pin 0 adj2 21599999;'
      +'a3 pin 0 adj3 50000;sw11 +- istAng 0 stAng;sw12 +- sw11 21600000 0;'
      +'swAng ?: sw11 sw11 sw12;iswAng +- 0 0 swAng;wt1 sin wd2 stAng;'
      +'ht1 cos hd2 stAng;wt3 sin wd2 istAng;ht3 cos hd2 istAng;'
      +'dx1 cat2 wd2 ht1 wt1;dy1 sat2 hd2 ht1 wt1;dx3 cat2 wd2 ht3 wt3;'
      +'dy3 sat2 hd2 ht3 wt3;x1 +- hc dx1 0;y1 +- vc dy1 0;x3 +- hc dx3 0;'
      +'y3 +- vc dy3 0;dr */ ss a3 100000;iwd2 +- wd2 0 dr;'
      +'ihd2 +- hd2 0 dr;wt2 sin iwd2 istAng;ht2 cos ihd2 istAng;'
      +'wt4 sin iwd2 stAng;ht4 cos ihd2 stAng;dx2 cat2 iwd2 ht2 wt2;'
      +'dy2 sat2 ihd2 ht2 wt2;dx4 cat2 iwd2 ht4 wt4;dy4 sat2 ihd2 ht4 wt4;'
      +'x2 +- hc dx2 0;y2 +- vc dy2 0;x4 +- hc dx4 0;y4 +- vc dy4 0;'
      +'sw0 +- 21600000 0 stAng;da1 +- swAng 0 sw0;g1 max x1 x2;'
      +'g2 max x3 x4;g3 max g1 g2;ir ?: da1 r g3;sw1 +- cd4 0 stAng;'
      +'sw2 +- 27000000 0 stAng;sw3 ?: sw1 sw1 sw2;da2 +- swAng 0 sw3;'
      +'g5 max y1 y2;g6 max y3 y4;g7 max g5 g6;ib ?: da2 b g7;'
      +'sw4 +- cd2 0 stAng;sw5 +- 32400000 0 stAng;sw6 ?: sw4 sw4 sw5;'
      +'da3 +- swAng 0 sw6;g9 min x1 x2;g10 min x3 x4;g11 min g9 g10;'
      +'il ?: da3 l g11;sw7 +- 3cd4 0 stAng;sw8 +- 37800000 0 stAng;'
      +'sw9 ?: sw7 sw7 sw8;da4 +- swAng 0 sw9;g13 min y1 y2;g14 min y3 y4;'
      +'g15 min g13 g14;it ?: da4 t g15','il it ir ib',
      ['M x1 y1 A wd2 hd2 stAng swAng L x2 y2 A iwd2 ihd2 istAng iswAng Z'],
      ['x1 y1 A adj1 0 21599999','x2 y2 A adj2 0 21599999 R adj3 0 50000'],
      ['Start°','End°','Thickness']],
    foldedCorner:['Folded corner','basic','note page paper sticky',
      'adj 16667','a pin 0 adj 50000;dy2 */ ss a 100000;dy1 */ dy2 1 5;'
      +'x1 +- r 0 dy2;x2 +- x1 dy1 0;y2 +- b 0 dy2;y1 +- y2 dy1 0',
      'l t r y2',['S|M l t L r t L r y2 L x1 b L l b Z',
      'Sd|M x1 b L x2 y1 L r y2 Z','N|M x1 b L x2 y1 L r y2 L x1 b L l b '
      +'L l t L r t L r y2'],['x1 b X adj 0 50000'],['Corner']],
    smileyFace:['Smiley face','basic','smile happy sad','adj 4653',
      'a pin -4653 adj 4653;x1 */ w 4969 21699;x2 */ w 6215 21600;'
      +'x3 */ w 13135 21600;x4 */ w 16640 21600;y1 */ h 7570 21600;'
      +'y3 */ h 16515 21600;dy2 */ h a 100000;y2 +- y3 0 dy2;'
      +'y4 +- y3 dy2 0;dy3 */ h a 50000;y5 +- y4 dy3 0;wR */ w 1125 21600;'
      +'hR */ h 1125 21600;'+SHP_IDX,'il it ir ib',['S|'+SHP_OVAL,
      'd|M x2 y1 A wR hR cd2 21600000 Z M x3 y1 A wR hR cd2 21600000 Z',
      'N|M x1 y2 Q hc y5 x4 y2','N|'+SHP_OVAL],
      ['hc y4 Y adj -4653 4653'],['Smile']],
    heartShape:['Heart','basic','love like','',
      'dx1 */ w 49 48;dx2 */ w 10 48;x1 +- hc 0 dx1;x2 +- hc 0 dx2;'
      +'x3 +- hc dx2 0;x4 +- hc dx1 0;y1 +- t 0 hd3;il */ w 1 6;'
      +'ir */ w 5 6;ib */ h 2 3','il hd4 ir ib',
      ['M hc hd4 C x3 y1 x4 hd4 hc b C x1 hd4 x2 y1 hc hd4 Z']],
    lightningBolt:['Lightning bolt','basic','flash power energy','',
      'x4 */ w 8757 21600;x9 */ w 13917 21600;y4 */ h 7437 21600;'
      +'y10 */ h 14277 21600','x4 y4 x9 y10',['#21600,21600|M 8472 0 '
      +'L 12860 6080 L 11050 6797 L 16577 12007 L 14767 12877 L 21600 21600 '
      +'L 10012 14915 L 12222 13987 L 5022 9705 L 7602 8382 L 0 3890 Z']],
    sun:['Sun','basic','weather bright','adj 25000',
      'a pin 12500 adj 46875;g0 +- 50000 0 a;g1 */ g0 30274 32768;'
      +'g2 */ g0 12540 32768;g5 +- 50000 0 g1;g6 +- 50000 0 g2;'
      +'g7 */ g0 23170 32768;g8 +- 50000 g7 0;g9 +- 50000 0 g7;'
      +'g10 */ g5 3 4;g11 */ g6 3 4;g12 +- g10 3662 0;g13 +- g11 3662 0;'
      +'g14 +- g11 12500 0;g15 +- 100000 0 g10;g16 +- 100000 0 g12;'
      +'g17 +- 100000 0 g13;g18 +- 100000 0 g14;ox1 */ w 18436 21600;'
      +'oy1 */ h 3163 21600;ox2 */ w 3163 21600;oy2 */ h 18436 21600;'
      +'x8 */ w g8 100000;x9 */ w g9 100000;x10 */ w g10 100000;'
      +'x12 */ w g12 100000;x13 */ w g13 100000;x14 */ w g14 100000;'
      +'x15 */ w g15 100000;x16 */ w g16 100000;x17 */ w g17 100000;'
      +'x18 */ w g18 100000;x19 */ w a 100000;wR */ w g0 100000;'
      +'hR */ h g0 100000;y8 */ h g8 100000;y9 */ h g9 100000;'
      +'y10 */ h g10 100000;y12 */ h g12 100000;y13 */ h g13 100000;'
      +'y14 */ h g14 100000;y15 */ h g15 100000;y16 */ h g16 100000;'
      +'y17 */ h g17 100000;y18 */ h g18 100000','x9 y9 x8 y8',
      ['M r vc L x15 y18 L x15 y14 Z M ox1 oy1 L x16 y13 L x17 y12 Z '
      +'M hc t L x18 y10 L x14 y10 Z M ox2 oy1 L x13 y12 L x12 y13 Z '
      +'M l vc L x10 y14 L x10 y18 Z M ox2 oy2 L x12 y17 L x13 y16 Z '
      +'M hc b L x14 y15 L x18 y15 Z M ox1 oy2 L x17 y16 L x16 y17 Z '
      +'M x19 vc A wR hR cd2 21600000 Z'],['x19 vc X adj 12500 46875'],
      ['Rays']],
    moon:['Moon','basic','crescent night','adj 50000',
      'a pin 0 adj 87500;g0 */ ss a 100000;g0w */ g0 w ss;g1 +- ss 0 g0;'
      +'g2 */ g0 g0 g1;g3 */ ss ss g1;g4 */ g3 2 1;g5 +- g4 0 g2;'
      +'g6 +- g5 0 g0;g6w */ g6 w ss;g7 */ g5 1 2;g8 +- g7 0 g0;'
      +'dy1 */ g8 hd2 ss;g12 */ g0 9598 32768;g12w */ g12 w ss;'
      +'g13 +- ss 0 g12;q1 */ ss ss 1;q2 */ g13 g13 1;q3 +- q1 0 q2;'
      +'q4 sqrt q3;dy4 */ q4 hd2 ss;g15h +- vc 0 dy4;g16h +- vc dy4 0;'
      +'g17 +- g6w 0 g0w;g18 */ g17 1 2;cx +- g0w g18 0;dxm +- w 0 cx;'
      +'nh */ hd2 -1 1;stAng1 at2 dxm nh;enAng1 at2 dxm hd2;'
      +'sw1 +- enAng1 0 stAng1;swAng1 +- sw1 0 21600000',
      'g12w g15h g0w g16h',['M r b A w hd2 cd4 cd2 '
      +'A g18 dy1 stAng1 swAng1 Z'],['g0w vc X adj 0 87500'],['Thickness']],
    cloudShape:['Cloud','basic','weather thought','',
      'il */ w 2977 21600;it */ h 3262 21600;ir */ w 17087 21600;'
      +'ib */ h 17337 21600','il it ir ib',['#43200,43200|'+SHP_CLOUD,
      SHP_CLOUDIN]],
    arc:['Arc','basic','curve line','adj1 16200000 adj2 0',
      SHP_ENDS+';sw0 +- 21600000 0 stAng;da1 +- swAng 0 sw0;g1 max x1 x2;'
      +'ir ?: da1 r g1;sw3 +- cd4 0 stAng;sw4 +- 27000000 0 stAng;'
      +'sw5 ?: sw3 sw3 sw4;da2 +- swAng 0 sw5;g5 max y1 y2;ib ?: da2 b g5;'
      +'sw6 +- cd2 0 stAng;sw7 +- 32400000 0 stAng;sw8 ?: sw6 sw6 sw7;'
      +'da3 +- swAng 0 sw8;g9 min x1 x2;il ?: da3 l g9;'
      +'sw9 +- 3cd4 0 stAng;sw10 +- 37800000 0 stAng;sw11 ?: sw9 sw9 sw10;'
      +'da4 +- swAng 0 sw11;g13 min y1 y2;it ?: da4 t g13','il it ir ib',
      ['S|M x1 y1 A wd2 hd2 stAng swAng L hc vc Z',
      'N|M x1 y1 A wd2 hd2 stAng swAng'],SHP_ENDH,
      ['Start°','End°']],
    /* ---- block arrows ---- */
    rightArrow:['Right arrow','arrow','next block','adj1 50000 adj2 50000',
      'maxAdj2 */ 100000 w ss;'+SHP_HEAD2+'dx1 */ ss a2 100000;'
      +'x1 +- r 0 dx1;dy1 */ h a1 200000;y1 +- vc 0 dy1;y2 +- vc dy1 0;'
      +'dx2 */ y1 dx1 hd2;x2 +- x1 dx2 0','l y1 x2 y2',
      ['M l y1 L x1 y1 L x1 t L r vc L x1 b L x1 y2 L l y2 Z'],
      ['l y1 Y adj1 0 100000','x1 t X adj2 0 maxAdj2'],SHP_ARROWN],
    leftArrow:['Left arrow','arrow','back block','adj1 50000 adj2 50000',
      'maxAdj2 */ 100000 w ss;'+SHP_HEAD2+'x2 */ ss a2 100000;'
      +'dy1 */ h a1 200000;y1 +- vc 0 dy1;y2 +- vc dy1 0;dx1 */ y1 x2 hd2;'
      +'x1 +- x2 0 dx1','x1 y1 r y2',
      ['M l vc L x2 t L x2 y1 L r y1 L r y2 L x2 y2 L x2 b Z'],
      ['r y1 Y adj1 0 100000','x2 t X adj2 0 maxAdj2'],SHP_ARROWN],
    upArrow:['Up arrow','arrow','block','adj1 50000 adj2 50000',
      'maxAdj2 */ 100000 h ss;'+SHP_HEAD2+'y2 */ ss a2 100000;'
      +'dx1 */ w a1 200000;x1 +- hc 0 dx1;x2 +- hc dx1 0;dy1 */ x1 y2 wd2;'
      +'y1 +- y2 0 dy1','x1 y1 x2 b',
      ['M l y2 L hc t L r y2 L x2 y2 L x2 b L x1 b L x1 y2 Z'],
      ['x1 b X adj1 0 100000','l y2 Y adj2 0 maxAdj2'],SHP_ARROWN],
    downArrow:['Down arrow','arrow','block','adj1 50000 adj2 50000',
      'maxAdj2 */ 100000 h ss;'+SHP_HEAD2+'dy1 */ ss a2 100000;'
      +'y1 +- b 0 dy1;dx1 */ w a1 200000;x1 +- hc 0 dx1;x2 +- hc dx1 0;'
      +'dy2 */ x1 dy1 wd2;y2 +- y1 dy2 0','x1 t x2 y2',
      ['M l y1 L x1 y1 L x1 t L x2 t L x2 y1 L r y1 L hc b Z'],
      ['x1 t X adj1 0 100000','l y1 Y adj2 0 maxAdj2'],SHP_ARROWN],
    leftRightArrow:['Left and right arrow','arrow','both ways double',
      'adj1 50000 adj2 50000','maxAdj2 */ 50000 w ss;'+SHP_HEAD2
      +'x2 */ ss a2 100000;x3 +- r 0 x2;dy */ h a1 200000;y1 +- vc 0 dy;'
      +'y2 +- vc dy 0;dx1 */ y1 x2 hd2;x1 +- x2 0 dx1;x4 +- x3 dx1 0',
      'x1 y1 x4 y2',['M l vc L x2 t L x2 y1 L x3 y1 L x3 t L r vc L x3 b '
      +'L x3 y2 L x2 y2 L x2 b Z'],['x3 y1 Y adj1 0 100000',
      'x2 t X adj2 0 maxAdj2'],SHP_ARROWN],
    upDownArrow:['Up and down arrow','arrow','both ways double',
      'adj1 50000 adj2 50000','maxAdj2 */ 50000 h ss;'+SHP_HEAD2
      +'y2 */ ss a2 100000;y3 +- b 0 y2;dx1 */ w a1 200000;x1 +- hc 0 dx1;'
      +'x2 +- hc dx1 0;dy1 */ x1 y2 wd2;y1 +- y2 0 dy1;y4 +- y3 dy1 0',
      'x1 y1 x2 y4',['M l y2 L hc t L r y2 L x2 y2 L x2 y3 L r y3 L hc b '
      +'L l y3 L x1 y3 L x1 y2 Z'],['x1 y3 X adj1 0 100000',
      'l y2 Y adj2 0 maxAdj2'],SHP_ARROWN],
    quadArrow:['Four-way arrow','arrow','quad move compass',
      'adj1 22500 adj2 22500 adj3 22500','a2 pin 0 adj2 50000;'
      +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;q1 +- 100000 0 maxAdj1;'
      +'maxAdj3 */ q1 1 2;a3 pin 0 adj3 maxAdj3;x1 */ ss a3 100000;'
      +'dx2 */ ss a2 100000;x2 +- hc 0 dx2;x5 +- hc dx2 0;'
      +'dx3 */ ss a1 200000;x3 +- hc 0 dx3;x4 +- hc dx3 0;x6 +- r 0 x1;'
      +'y2 +- vc 0 dx2;y5 +- vc dx2 0;y3 +- vc 0 dx3;y4 +- vc dx3 0;'
      +'y6 +- b 0 x1;il */ dx3 x1 dx2;ir +- r 0 il','il y3 ir y4',
      ['M l vc L x1 y2 L x1 y3 L x3 y3 L x3 x1 L x2 x1 L hc t L x5 x1 '
      +'L x4 x1 L x4 y3 L x6 y3 L x6 y2 L r vc L x6 y5 L x6 y4 L x4 y4 '
      +'L x4 y6 L x5 y6 L hc b L x2 y6 L x3 y6 L x3 y4 L x1 y4 L x1 y5 Z'],
      ['x3 x1 X adj1 0 maxAdj1','x2 t X adj2 0 50000','r x1 Y adj3 0 maxAdj3'],
      ['Shaft thickness','Head width','Head length']],
    leftRightUpArrow:['Three-way arrow','arrow','left right up',
      'adj1 25000 adj2 25000 adj3 25000','a2 pin 0 adj2 50000;'
      +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;q1 +- 100000 0 maxAdj1;'
      +'maxAdj3 */ q1 1 2;a3 pin 0 adj3 maxAdj3;x1 */ ss a3 100000;'
      +'dx2 */ ss a2 100000;x2 +- hc 0 dx2;x5 +- hc dx2 0;'
      +'dx3 */ ss a1 200000;x3 +- hc 0 dx3;x4 +- hc dx3 0;x6 +- r 0 x1;'
      +'dy2 */ ss a2 50000;y2 +- b 0 dy2;y4 +- b 0 dx2;y3 +- y4 0 dx3;'
      +'y5 +- y4 dx3 0;il */ dx3 x1 dx2;ir +- r 0 il','il y3 ir y5',
      ['M l y4 L x1 y2 L x1 y3 L x3 y3 L x3 x1 L x2 x1 L hc t L x5 x1 '
      +'L x4 x1 L x4 y3 L x6 y3 L x6 y2 L r y4 L x6 b L x6 y5 L x1 y5 '
      +'L x1 b Z'],['x3 x1 X adj1 0 maxAdj1','x2 t X adj2 0 50000',
      'r x1 Y adj3 0 maxAdj3'],['Shaft thickness','Head width','Head length']],
    bentArrow:['Bent arrow','arrow','turn corner',
      'adj1 25000 adj2 25000 adj3 25000 adj4 43750','a2 pin 0 adj2 50000;'
      +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;a3 pin 0 adj3 50000;'
      +'th */ ss a1 100000;aw2 */ ss a2 100000;th2 */ th 1 2;'
      +'dh2 +- aw2 0 th2;ah */ ss a3 100000;bw +- r 0 ah;bh +- b 0 dh2;'
      +'bs min bw bh;maxAdj4 */ 100000 bs ss;a4 pin 0 adj4 maxAdj4;'
      +'bd */ ss a4 100000;bd3 +- bd 0 th;bd2 max bd3 0;x3 +- th bd2 0;'
      +'x4 +- r 0 ah;y3 +- dh2 th 0;y4 +- y3 dh2 0;y5 +- dh2 bd 0;'
      +'y6 +- y3 bd2 0','l t r b',['M l b L l y5 A bd bd cd2 cd4 L x4 dh2 '
      +'L x4 t L r aw2 L x4 y4 L x4 y3 L x3 y3 A bd2 bd2 3cd4 -5400000 '
      +'L th b Z'],['th b X adj1 0 maxAdj1','r y4 Y adj2 0 50000',
      'x4 t X adj3 0 50000','bd t X adj4 0 maxAdj4'],
      ['Shaft thickness','Head width','Head length','Bend radius']],
    uturnArrow:['U-turn arrow','arrow','return back',
      'adj1 25000 adj2 25000 adj3 25000 adj4 43750 adj5 75000',
      'a2 pin 0 adj2 25000;maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;'
      +'q2 */ a1 ss h;q3 +- 100000 0 q2;maxAdj3 */ q3 h ss;'
      +'a3 pin 0 adj3 maxAdj3;q1 +- a3 a1 0;minAdj5 */ q1 ss h;'
      +'a5 pin minAdj5 adj5 100000;th */ ss a1 100000;aw2 */ ss a2 100000;'
      +'th2 */ th 1 2;dh2 +- aw2 0 th2;y5 */ h a5 100000;ah */ ss a3 100000;'
      +'y4 +- y5 0 ah;x9 +- r 0 dh2;bw */ x9 1 2;bs min bw y4;'
      +'maxAdj4 */ bs 100000 ss;a4 pin 0 adj4 maxAdj4;bd */ ss a4 100000;'
      +'bd3 +- bd 0 th;bd2 max bd3 0;x3 +- th bd2 0;x8 +- r 0 aw2;'
      +'x6 +- x8 0 aw2;x7 +- x6 dh2 0;x4 +- x9 0 bd;x5 +- x7 0 bd2',
      'l t r b',['M l b L l bd A bd bd cd2 cd4 L x4 t A bd bd 3cd4 cd4 '
      +'L x9 y4 L r y4 L x8 y5 L x6 y4 L x7 y4 L x7 x3 '
      +'A bd2 bd2 0 -5400000 L x3 th A bd2 bd2 3cd4 -5400000 L th b Z'],
      ['th b X adj1 0 maxAdj1','x6 b X adj2 0 25000','x6 y4 Y adj3 0 maxAdj3',
      'bd t X adj4 0 maxAdj4','r y5 Y adj5 minAdj5 100000'],
      ['Shaft thickness','Head width','Head length','Bend radius','Length']],
    leftUpArrow:['Left and up arrow','arrow','corner two heads',
      'adj1 25000 adj2 25000 adj3 25000','a2 pin 0 adj2 50000;'
      +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;maxAdj3 +- 100000 0 maxAdj1;'
      +'a3 pin 0 adj3 maxAdj3;x1 */ ss a3 100000;dx2 */ ss a2 50000;'
      +'x2 +- r 0 dx2;y2 +- b 0 dx2;dx4 */ ss a2 100000;x4 +- r 0 dx4;'
      +'y4 +- b 0 dx4;dx3 */ ss a1 200000;x3 +- x4 0 dx3;x5 +- x4 dx3 0;'
      +'y3 +- y4 0 dx3;y5 +- y4 dx3 0;il */ dx3 x1 dx4','il y3 x4 y5',
      ['M l y4 L x1 y2 L x1 y3 L x3 y3 L x3 x1 L x2 x1 L x4 t L r x1 '
      +'L x5 x1 L x5 y5 L x1 y5 L x1 b Z'],['x3 y3 X adj1 0 maxAdj1',
      'x2 t X adj2 0 50000','x3 x1 Y adj3 0 maxAdj3'],
      ['Shaft thickness','Head width','Head length']],
    bentUpArrow:['Bent-up arrow','arrow','corner turn',
      'adj1 25000 adj2 25000 adj3 25000','a1 pin 0 adj1 50000;'
      +'a2 pin 0 adj2 50000;a3 pin 0 adj3 50000;y1 */ ss a3 100000;'
      +'dx1 */ ss a2 50000;x1 +- r 0 dx1;dx3 */ ss a2 100000;x3 +- r 0 dx3;'
      +'dx2 */ ss a1 200000;x2 +- x3 0 dx2;x4 +- x3 dx2 0;'
      +'dy2 */ ss a1 100000;y2 +- b 0 dy2','l y2 x4 b',
      ['M l y2 L x2 y2 L x2 y1 L x1 y1 L x3 t L r y1 L x4 y1 L x4 b L l b Z'],
      ['l y2 Y adj1 0 50000','x1 t X adj2 0 50000','r y1 Y adj3 0 50000'],
      ['Shaft thickness','Head width','Head length']],
    curvedRightArrow:['Curved right arrow','arrow','swoosh turn',
      'adj1 25000 adj2 50000 adj3 25000',SHP_CURVED,'l t r b',
      ['S|M l hR A w hR cd2 mswAng L x1 y4 L r y6 L x1 y8 L x1 y7 '
      +'A w hR stAng swAng Z','Sd|M r th A w hR 3cd4 swAng2 '
      +'A w hR stAng3 swAng3 Z','N|M l hR A w hR cd2 mswAng L x1 y4 L r y6 '
      +'L x1 y8 L x1 y7 A w hR stAng swAng L l hR A w hR cd2 cd4 L r th '
      +'A w hR 3cd4 swAng2'],SHP_CURVEH,SHP_CURVEN],
    curvedLeftArrow:['Curved left arrow','arrow','swoosh turn',
      'adj1 25000 adj2 50000 adj3 25000',SHP_CURVED,'l t r b',SHP_CURVEB,
      SHP_CURVEH,SHP_CURVEN,'x'],
    curvedUpArrow:['Curved up arrow','arrow','swoosh turn','=',
      'curvedLeftArrow','ty'],
    curvedDownArrow:['Curved down arrow','arrow','swoosh turn','=',
      'curvedRightArrow','t'],
    stripedRightArrow:['Striped arrow','arrow','right speed',
      'adj1 50000 adj2 50000','maxAdj2 */ 84375 w ss;'+SHP_HEAD2
      +'x4 */ ss 5 32;dx5 */ ss a2 100000;x5 +- r 0 dx5;dy1 */ h a1 200000;'
      +'y1 +- vc 0 dy1;y2 +- vc dy1 0;dx6 */ dy1 dx5 hd2;x6 +- r 0 dx6',
      'x4 y1 x6 y2',['M l y1 L ssd32 y1 L ssd32 y2 L l y2 Z '
      +'M ssd16 y1 L ssd8 y1 L ssd8 y2 L ssd16 y2 Z '
      +'M x4 y1 L x5 y1 L x5 t L r vc L x5 b L x5 y2 L x4 y2 Z'],
      ['x4 y1 Y adj1 0 100000','x5 t X adj2 0 maxAdj2'],SHP_ARROWN],
    notchedRightArrow:['Notched arrow','arrow','right',
      'adj1 50000 adj2 50000','maxAdj2 */ 100000 w ss;'+SHP_HEAD2
      +'dx2 */ ss a2 100000;x2 +- r 0 dx2;dy1 */ h a1 200000;y1 +- vc 0 dy1;'
      +'y2 +- vc dy1 0;x1 */ dy1 dx2 hd2;x3 +- r 0 x1','x1 y1 x3 y2',
      ['M l y1 L x2 y1 L x2 t L r vc L x2 b L x2 y2 L l y2 L x1 vc Z'],
      ['r y1 Y adj1 0 100000','x2 t X adj2 0 maxAdj2'],SHP_ARROWN],
    homePlate:['Pentagon arrow','arrow','process step home plate','adj 50000',
      'maxAdj */ 100000 w ss;a pin 0 adj maxAdj;dx1 */ ss a 100000;'
      +'x1 +- r 0 dx1;ir +/ x1 r 2','l t ir b',
      ['M l t L x1 t L r vc L x1 b L l b Z'],['x1 t X adj 0 maxAdj'],
      ['Point length']],
    chevron:['Chevron','arrow','process step','adj 50000',
      'maxAdj */ 100000 w ss;a pin 0 adj maxAdj;x1 */ ss a 100000;'
      +'x2 +- r 0 x1;dx +- x2 0 x1;il ?: dx x1 l;ir ?: dx x2 r',
      'il t ir b',['M l t L x2 t L r vc L x2 b L l b L x1 vc Z'],
      ['x2 t X adj 0 maxAdj'],['Point length']],
    rightArrowCallout:['Right arrow box','arrow','callout',
      'adj1 25000 adj2 25000 adj3 25000 adj4 64977',SHP_CALLA
      +'maxAdj3 */ 100000 w ss;a3 pin 0 adj3 maxAdj3;q2 */ a3 ss w;'
      +'maxAdj4 +- 100000 0 q2;a4 pin 0 adj4 maxAdj4;'+SHP_CALLY
      +'dx3 */ ss a3 100000;x3 +- r 0 dx3;x2 */ w a4 100000','l t x2 b',
      ['M l t L x2 t L x2 y2 L x3 y2 L x3 y1 L r vc L x3 y4 L x3 y3 L x2 y3 '
      +'L x2 b L l b Z'],['x2 y2 Y adj1 0 maxAdj1','r y1 Y adj2 0 maxAdj2',
      'x3 t X adj3 0 maxAdj3','x2 b X adj4 0 maxAdj4'],SHP_CALLN],
    downArrowCallout:['Down arrow box','arrow','callout',
      'adj1 25000 adj2 25000 adj3 25000 adj4 64977',SHP_CALLV
      +'maxAdj3 */ 100000 h ss;a3 pin 0 adj3 maxAdj3;q2 */ a3 ss h;'
      +'maxAdj4 +- 100000 0 q2;a4 pin 0 adj4 maxAdj4;'+SHP_CALLX
      +'dy3 */ ss a3 100000;y3 +- b 0 dy3;y2 */ h a4 100000','l t r y2',
      ['M l t L r t L r y2 L x3 y2 L x3 y3 L x4 y3 L hc b L x1 y3 L x2 y3 '
      +'L x2 y2 L l y2 Z'],['x2 y2 X adj1 0 maxAdj1','x1 b X adj2 0 maxAdj2',
      'r y3 Y adj3 0 maxAdj3','l y2 Y adj4 0 maxAdj4'],SHP_CALLN],
    leftArrowCallout:['Left arrow box','arrow','callout',
      'adj1 25000 adj2 25000 adj3 25000 adj4 64977',SHP_CALLA
      +'maxAdj3 */ 100000 w ss;a3 pin 0 adj3 maxAdj3;q2 */ a3 ss w;'
      +'maxAdj4 +- 100000 0 q2;a4 pin 0 adj4 maxAdj4;'+SHP_CALLY
      +'x1 */ ss a3 100000;dx2 */ w a4 100000;x2 +- r 0 dx2','x2 t r b',
      ['M l vc L x1 y1 L x1 y2 L x2 y2 L x2 t L r t L r b L x2 b L x2 y3 '
      +'L x1 y3 L x1 y4 Z'],['x1 y2 Y adj1 0 maxAdj1','l y1 Y adj2 0 maxAdj2',
      'x1 t X adj3 0 maxAdj3','x2 b X adj4 0 maxAdj4'],SHP_CALLN],
    upArrowCallout:['Up arrow box','arrow','callout',
      'adj1 25000 adj2 25000 adj3 25000 adj4 64977',SHP_CALLV
      +'maxAdj3 */ 100000 h ss;a3 pin 0 adj3 maxAdj3;q2 */ a3 ss h;'
      +'maxAdj4 +- 100000 0 q2;a4 pin 0 adj4 maxAdj4;'+SHP_CALLX
      +'y1 */ ss a3 100000;dy2 */ h a4 100000;y2 +- b 0 dy2','l y2 r b',
      ['M l y2 L x2 y2 L x2 y1 L x1 y1 L hc t L x4 y1 L x3 y1 L x3 y2 L r y2 '
      +'L r b L l b Z'],['x2 y1 X adj1 0 maxAdj1','x1 t X adj2 0 maxAdj2',
      'r y1 Y adj3 0 maxAdj3','l y2 Y adj4 0 maxAdj4'],SHP_CALLN],
    leftRightArrowCallout:['Left and right arrow box','arrow','callout',
      'adj1 25000 adj2 25000 adj3 25000 adj4 48123',SHP_CALLA
      +'maxAdj3 */ 50000 w ss;a3 pin 0 adj3 maxAdj3;q2 */ a3 ss wd2;'
      +'maxAdj4 +- 100000 0 q2;a4 pin 0 adj4 maxAdj4;'+SHP_CALLY
      +'x1 */ ss a3 100000;x4 +- r 0 x1;dx2 */ w a4 200000;x2 +- hc 0 dx2;'
      +'x3 +- hc dx2 0','x2 t x3 b',['M l vc L x1 y1 L x1 y2 L x2 y2 L x2 t '
      +'L x3 t L x3 y2 L x4 y2 L x4 y1 L r vc L x4 y4 L x4 y3 L x3 y3 L x3 b '
      +'L x2 b L x2 y3 L x1 y3 L x1 y4 Z'],['x1 y2 Y adj1 0 maxAdj1',
      'l y1 Y adj2 0 maxAdj2','x1 t X adj3 0 maxAdj3','x2 b X adj4 0 maxAdj4'],
      SHP_CALLN],
    upDownArrowCallout:['Up and down arrow box','arrow','callout','=',
      'leftRightArrowCallout','t'],
    quadArrowCallout:['Four-way arrow box','arrow','callout quad',
      'adj1 18515 adj2 18515 adj3 18515 adj4 48123','a2 pin 0 adj2 50000;'
      +'maxAdj1 */ a2 2 1;a1 pin 0 adj1 maxAdj1;maxAdj3 +- 50000 0 a2;'
      +'a3 pin 0 adj3 maxAdj3;q2 */ a3 2 1;maxAdj4 +- 100000 0 q2;'
      +'a4 pin a1 adj4 maxAdj4;dx2 */ ss a2 100000;dx3 */ ss a1 200000;'
      +'ah */ ss a3 100000;dx1 */ w a4 200000;dy1 */ h a4 200000;'
      +'x8 +- r 0 ah;x2 +- hc 0 dx1;x7 +- hc dx1 0;x3 +- hc 0 dx2;'
      +'x6 +- hc dx2 0;x4 +- hc 0 dx3;x5 +- hc dx3 0;y8 +- b 0 ah;'
      +'y2 +- vc 0 dy1;y7 +- vc dy1 0;y3 +- vc 0 dx2;y6 +- vc dx2 0;'
      +'y4 +- vc 0 dx3;y5 +- vc dx3 0','x2 y2 x7 y7',
      ['M l vc L ah y3 L ah y4 L x2 y4 L x2 y2 L x4 y2 L x4 ah L x3 ah '
      +'L hc t L x6 ah L x5 ah L x5 y2 L x7 y2 L x7 y4 L x8 y4 L x8 y3 '
      +'L r vc L x8 y6 L x8 y5 L x7 y5 L x7 y7 L x5 y7 L x5 y8 L x6 y8 '
      +'L hc b L x3 y8 L x4 y8 L x4 y7 L x2 y7 L x2 y5 L ah y5 L ah y6 Z'],
      ['x4 ah X adj1 0 maxAdj1','x3 t X adj2 0 50000','r ah Y adj3 0 maxAdj3',
      'l y2 Y adj4 a1 maxAdj4'],SHP_CALLN],
    /* ---- flowchart ---- */
    flowChartProcess:['Process','flow','step box','','','l t r b',[SHP_BOX]],
    flowChartAlternateProcess:['Alternate process','flow','rounded step','',
      'x2 +- r 0 ssd6;y2 +- b 0 ssd6;il */ ssd6 29289 100000;ir +- r 0 il;'
      +'ib +- b 0 il','il il ir ib',['M l ssd6 A ssd6 ssd6 cd2 cd4 L x2 t '
      +'A ssd6 ssd6 3cd4 cd4 L r y2 A ssd6 ssd6 0 cd4 L ssd6 b '
      +'A ssd6 ssd6 cd4 cd4 Z']],
    flowChartDecision:['Decision','flow','choice yes no diamond','',
      'ir */ w 3 4;ib */ h 3 4','wd4 hd4 ir ib',
      ['M l vc L hc t L r vc L hc b Z']],
    flowChartInputOutput:['Data','flow','input output','',
      'x3 */ w 2 5;x5 */ w 4 5','wd5 t x5 b',
      ['#5,5|M 0 5 L 1 0 L 5 0 L 4 5 Z']],
    flowChartPredefinedProcess:['Predefined process','flow','subroutine','',
      'x2 */ w 7 8','wd8 t x2 b',['S|'+SHP_BOX,
      'N#8,8|M 1 0 L 1 8 M 7 0 L 7 8','N|'+SHP_BOX]],
    flowChartInternalStorage:['Internal storage','flow','memory','','',
      'wd8 hd8 r b',['S|'+SHP_BOX,'N#8,8|M 1 0 L 1 8 M 0 1 L 8 1',
      'N|'+SHP_BOX]],
    flowChartDocument:['Document','flow','page report','',
      'y1 */ h 17322 21600','l t r y1',['#21600,21600|M 0 0 L 21600 0 '
      +'L 21600 17322 C 10800 17322 10800 23922 0 20172 Z']],
    flowChartMultidocument:['Several documents','flow','multidocument pages',
      '','y2 */ h 3675 21600;y8 */ h 20782 21600;x5 */ w 18595 21600',
      'l y2 x5 y8',['S#21600,21600|'+SHP_MULTI+' L 18595 3675 Z'
      +SHP_MULTI2+' L 20000 1815 Z','N#21600,21600|'+SHP_MULTI+SHP_MULTI2]],
    flowChartTerminator:['Start or end','flow','terminator pill stadium','',
      'il */ w 1018 21600;ir */ w 20582 21600;it */ h 3163 21600;'
      +'ib */ h 18437 21600','il it ir ib',['#21600,21600|M 3475 0 '
      +'L 18125 0 A 3475 10800 3cd4 cd2 L 3475 21600 A 3475 10800 cd4 cd2 Z']],
    flowChartPreparation:['Preparation','flow','hexagon set up','',
      'x2 */ w 4 5','wd5 t x2 b',
      ['#10,10|M 0 5 L 2 0 L 8 0 L 10 5 L 8 10 L 2 10 Z']],
    flowChartManualInput:['Manual input','flow','keyboard','','',
      'l hd5 r b',['#5,5|M 0 1 L 5 0 L 5 5 L 0 5 Z']],
    flowChartManualOperation:['Manual operation','flow','by hand','',
      'x3 */ w 4 5','wd5 t x3 b',['#5,5|M 0 0 L 5 0 L 4 5 L 1 5 Z']],
    flowChartConnector:['Connector','flow','circle join','',SHP_IDX,
      'il it ir ib',[SHP_OVAL]],
    flowChartOffpageConnector:['Off-page connector','flow','next page','',
      'y1 */ h 4 5','l t r y1',
      ['#10,10|M 0 0 L 10 0 L 10 8 L 5 10 L 0 8 Z']],
    flowChartPunchedCard:['Card','flow','punched','','','l hd5 r b',
      ['#5,5|M 0 1 L 1 0 L 5 0 L 5 5 L 0 5 Z']],
    flowChartPunchedTape:['Punched tape','flow','paper','',
      'ib */ h 4 5','l hd5 r ib',['#20,20|M 0 2 A 5 2 cd2 -10800000 '
      +'A 5 2 cd2 cd2 L 20 18 A 5 2 0 -10800000 A 5 2 0 cd2 Z']],
    flowChartSummingJunction:['Summing junction','flow','cross circle','',
      SHP_IDX,'il it ir ib',['S|'+SHP_OVAL,
      'N|M il it L ir ib M ir it L il ib','N|'+SHP_OVAL]],
    flowChartOr:['Or','flow','plus circle','',SHP_IDX,'il it ir ib',
      ['S|'+SHP_OVAL,'N|M hc t L hc b M l vc L r vc','N|'+SHP_OVAL]],
    flowChartCollate:['Collate','flow','hourglass','',
      'ir */ w 3 4;ib */ h 3 4','wd4 hd4 ir ib',
      ['#2,2|M 0 0 L 2 0 L 1 1 L 2 2 L 0 2 L 1 1 Z']],
    flowChartSort:['Sort','flow','diamond order','',
      'ir */ w 3 4;ib */ h 3 4','wd4 hd4 ir ib',
      ['S#2,2|M 0 1 L 1 0 L 2 1 L 1 2 Z','N#2,2|M 0 1 L 2 1',
      'N#2,2|M 0 1 L 1 0 L 2 1 L 1 2 Z']],
    flowChartExtract:['Extract','flow','triangle','','x2 */ w 3 4',
      'wd4 vc x2 b',['#2,2|M 0 2 L 1 0 L 2 2 Z']],
    flowChartMerge:['Merge','flow','triangle down','','x2 */ w 3 4',
      'wd4 t x2 vc',['#2,2|M 0 0 L 2 0 L 1 2 Z']],
    flowChartOnlineStorage:['Stored data','flow','online storage','',
      'x2 */ w 5 6','wd6 t x2 b',['#6,6|M 1 0 L 6 0 A 1 3 3cd4 -10800000 '
      +'L 1 6 A 1 3 cd4 cd2 Z']],
    flowChartDelay:['Delay','flow','wait half round','',SHP_IDX,
      'l it ir ib',['M l t L hc t A wd2 hd2 3cd4 cd2 L l b Z']],
    flowChartMagneticTape:['Sequential storage','flow','magnetic tape','',
      SHP_IDX+';ang1 at2 w h','il it ir ib',['M hc b A wd2 hd2 cd4 cd4 '
      +'A wd2 hd2 cd2 cd4 A wd2 hd2 3cd4 cd4 A wd2 hd2 0 ang1 L r ib '
      +'L r b Z']],
    flowChartMagneticDisk:['Magnetic disk','flow','database cylinder','',
      'y3 */ h 5 6','l hd3 r y3',['S#6,6|'+SHP_DISK,
      'N#6,6|M 6 1 A 3 1 0 cd2','N#6,6|'+SHP_DISK]],
    flowChartMagneticDrum:['Direct access storage','flow','drum cylinder','',
      'x2 */ w 2 3','wd6 t x2 b',['S#6,6|'+SHP_DRUM,
      'N#6,6|M 5 6 A 1 3 cd4 cd2','N#6,6|'+SHP_DRUM]],
    flowChartDisplay:['Display','flow','screen','','x2 */ w 5 6',
      'wd6 t x2 b',['#6,6|M 0 3 L 1 0 L 5 0 A 1 3 3cd4 cd2 L 1 6 Z']],
    /* ---- callouts ---- */
    wedgeRectCallout:['Speech bubble','call','rectangle balloon comment say',
      'adj1 -20833 adj2 62500',SHP_WEDGE,'l t r b',
      ['M l t L x1 t L xt yt L x2 t L r t L r y1 L xr yr L r y2 L r b L x2 b '
      +'L xb yb L x1 b L l b L l y2 L xl yl L l y1 Z'],[SHP_PTRH],['','']],
    wedgeRoundRectCallout:['Rounded speech bubble','call',
      'balloon comment say','adj1 -20833 adj2 62500 adj3 16667',
      SHP_WEDGE+';u1 */ ss adj3 100000;u2 +- r 0 u1;v2 +- b 0 u1;'
      +'il */ u1 29289 100000;ir +- r 0 il;ib +- b 0 il','il il ir ib',
      ['M l u1 A u1 u1 cd2 cd4 L x1 t L xt yt L x2 t L u2 t '
      +'A u1 u1 3cd4 cd4 L r y1 L xr yr L r y2 L r v2 A u1 u1 0 cd4 L x2 b '
      +'L xb yb L x1 b L u1 b A u1 u1 cd4 cd4 L l y2 L xl yl L l y1 Z'],
      [SHP_PTRH],['','','Corner radius']],
    wedgeEllipseCallout:['Oval speech bubble','call','balloon comment say',
      'adj1 -20833 adj2 62500',SHP_PTR+'sdx */ dxPos h 1;sdy */ dyPos w 1;'
      +'pang at2 sdx sdy;stAng +- pang 660000 0;enAng +- pang 0 660000;'
      +'dx1 cos wd2 stAng;dy1 sin hd2 stAng;x1 +- hc dx1 0;y1 +- vc dy1 0;'
      +'dx2 cos wd2 enAng;dy2 sin hd2 enAng;stAng1 at2 dx1 dy1;'
      +'enAng1 at2 dx2 dy2;sw1 +- enAng1 0 stAng1;sw2 +- sw1 21600000 0;'
      +'swAng ?: sw1 sw1 sw2;'+SHP_IDX,'il it ir ib',
      ['M xPos yPos L x1 y1 A wd2 hd2 stAng1 swAng Z'],[SHP_PTRH],['','']],
    cloudCallout:['Thought bubble','call','cloud think balloon',
      'adj1 -20833 adj2 62500',SHP_PTR+'ht cat2 hd2 dxPos dyPos;'
      +'wt sat2 wd2 dxPos dyPos;g2 cat2 wd2 ht wt;g3 sat2 hd2 ht wt;'
      +'g4 +- hc g2 0;g5 +- vc g3 0;g6 +- g4 0 xPos;g7 +- g5 0 yPos;'
      +'g8 mod g6 g7 0;g9 */ ss 6600 21600;g10 +- g8 0 g9;g11 */ g10 1 3;'
      +'g12 */ ss 1800 21600;g13 +- g11 g12 0;g14 */ g13 g6 g8;'
      +'g15 */ g13 g7 g8;g16 +- g14 xPos 0;g17 +- g15 yPos 0;'
      +'g18 */ ss 4800 21600;g19 */ g11 2 1;g20 +- g18 g19 0;'
      +'g21 */ g20 g6 g8;g22 */ g20 g7 g8;g23 +- g21 xPos 0;'
      +'g24 +- g22 yPos 0;g25 */ ss 1200 21600;g26 */ ss 600 21600;'
      +'x23 +- xPos g26 0;x24 +- g16 g25 0;x25 +- g23 g12 0;'
      +'il */ w 2977 21600;it */ h 3262 21600;ir */ w 17087 21600;'
      +'ib */ h 17337 21600','il it ir ib',['#43200,43200|'+SHP_CLOUD,
      'M x23 yPos A g26 g26 0 21600000 Z','M x24 g17 A g25 g25 0 21600000 Z',
      'M x25 g24 A g12 g12 0 21600000 Z',SHP_CLOUDIN],[SHP_PTRH],['','']],
    /* ---- stars and banners ---- */
    irregularSeal1:['Explosion','star','burst bang','',
      'x5 */ w 4627 21600;x12 */ w 16702 21600;y3 */ h 6320 21600;'
      +'y12 */ h 13937 21600','x5 y3 x12 y12',['#21600,21600|M 10800 5800 '
      +'L 14522 0 L 14155 5325 L 18380 4457 L 16702 7315 L 21097 8137 '
      +'L 17607 10475 L 21600 13290 L 16837 12942 L 18145 18095 L 14020 14457 '
      +'L 13247 19737 L 10532 14935 L 8485 21600 L 7715 15627 L 4762 17617 '
      +'L 5667 13937 L 135 14587 L 3722 11775 L 0 8615 L 4627 7617 L 370 2295 '
      +'L 7312 6320 L 8352 2295 Z']],
    irregularSeal2:['Big explosion','star','burst bang','',
      'x4 */ w 5372 21600;x9 */ w 14640 21600;y4 */ h 6382 21600;'
      +'y9 */ h 15935 21600','x4 y4 x9 y9',['#21600,21600|M 11462 4342 '
      +'L 14790 0 L 14525 5777 L 18007 3172 L 16380 6532 L 21600 6645 '
      +'L 16985 9402 L 18270 11290 L 16380 12310 L 18877 15632 L 14640 14350 '
      +'L 14942 17370 L 12180 15935 L 11612 18842 L 9872 17370 L 8700 19712 '
      +'L 7527 18125 L 4917 21600 L 4805 18240 L 1285 17825 L 3330 15370 '
      +'L 0 12877 L 3935 11592 L 1172 8270 L 5372 7817 L 4502 3625 '
      +'L 8550 6382 L 9722 1887 Z']],
    star4:['Four-point star','star','sparkle','*4'],
    star5:['Star','star','five point favourite rating',
      'adj 19098 hf 105146 vf 110557','a pin 0 adj 50000;'
      +'swd2 */ wd2 hf 100000;shd2 */ hd2 vf 100000;svc */ vc vf 100000;'
      +'dx1 cos swd2 1080000;dx2 cos swd2 18360000;dy1 sin shd2 1080000;'
      +'dy2 sin shd2 18360000;x1 +- hc 0 dx1;x2 +- hc 0 dx2;x3 +- hc dx2 0;'
      +'x4 +- hc dx1 0;y1 +- svc 0 dy1;y2 +- svc 0 dy2;iwd2 */ swd2 a 50000;'
      +'ihd2 */ shd2 a 50000;sdx1 cos iwd2 20520000;sdx2 cos iwd2 3240000;'
      +'sdy1 sin ihd2 3240000;sdy2 sin ihd2 20520000;sx1 +- hc 0 sdx1;'
      +'sx2 +- hc 0 sdx2;sx3 +- hc sdx2 0;sx4 +- hc sdx1 0;'
      +'sy1 +- svc 0 sdy1;sy2 +- svc 0 sdy2;sy3 +- svc ihd2 0;'
      +'yAdj +- svc 0 ihd2','sx1 sy1 sx4 sy3',
      ['M x1 y1 L sx2 sy1 L hc t L sx3 sy1 L x4 y1 L sx4 sy2 L x3 y2 L hc sy3 '
      +'L x2 y2 L sx1 sy2 Z'],['hc yAdj Y adj 0 50000'],['Point depth']],
    star6:['Six-point star','star','','adj 28868 hf 115470',
      'a pin 0 adj 50000;swd2 */ wd2 hf 100000;dx1 cos swd2 1800000;'
      +'x1 +- hc 0 dx1;x2 +- hc dx1 0;y2 +- vc hd4 0;iwd2 */ swd2 a 50000;'
      +'ihd2 */ hd2 a 50000;sdx2 */ iwd2 1 2;sx1 +- hc 0 iwd2;'
      +'sx2 +- hc 0 sdx2;sx3 +- hc sdx2 0;sx4 +- hc iwd2 0;'
      +'sdy1 sin ihd2 3600000;sy1 +- vc 0 sdy1;sy2 +- vc sdy1 0;'
      +'yAdj +- vc 0 ihd2','sx1 sy1 sx4 sy2',
      ['M x1 hd4 L sx2 sy1 L hc t L sx3 sy1 L x2 hd4 L sx4 vc L x2 y2 '
      +'L sx3 sy2 L hc b L sx2 sy2 L x1 y2 L sx1 vc Z'],
      ['hc yAdj Y adj 0 50000'],['Point depth']],
    star7:['Seven-point star','star','','adj 34601 hf 102572 vf 105210',
      'a pin 0 adj 50000;swd2 */ wd2 hf 100000;shd2 */ hd2 vf 100000;'
      +'svc */ vc vf 100000;dx1 */ swd2 97493 100000;dx2 */ swd2 78183 100000;'
      +'dx3 */ swd2 43388 100000;dy1 */ shd2 62349 100000;'
      +'dy2 */ shd2 22252 100000;dy3 */ shd2 90097 100000;x1 +- hc 0 dx1;'
      +'x2 +- hc 0 dx2;x3 +- hc 0 dx3;x4 +- hc dx3 0;x5 +- hc dx2 0;'
      +'x6 +- hc dx1 0;y1 +- svc 0 dy1;y2 +- svc dy2 0;y3 +- svc dy3 0;'
      +'iwd2 */ swd2 a 50000;ihd2 */ shd2 a 50000;sdx1 */ iwd2 97493 100000;'
      +'sdx2 */ iwd2 78183 100000;sdx3 */ iwd2 43388 100000;'
      +'sx1 +- hc 0 sdx1;sx2 +- hc 0 sdx2;sx3 +- hc 0 sdx3;sx4 +- hc sdx3 0;'
      +'sx5 +- hc sdx2 0;sx6 +- hc sdx1 0;sdy1 */ ihd2 90097 100000;'
      +'sdy2 */ ihd2 22252 100000;sdy3 */ ihd2 62349 100000;'
      +'sy1 +- svc 0 sdy1;sy2 +- svc 0 sdy2;sy3 +- svc sdy3 0;'
      +'sy4 +- svc ihd2 0;yAdj +- svc 0 ihd2','sx2 sy1 sx5 sy3',
      ['M x1 y2 L sx1 sy2 L x2 y1 L sx3 sy1 L hc t L sx4 sy1 L x5 y1 '
      +'L sx6 sy2 L x6 y2 L sx5 sy3 L x4 y3 L hc sy4 L x3 y3 L sx2 sy3 Z'],
      ['hc yAdj Y adj 0 50000'],['Point depth']],
    star8:['Eight-point star','star','','*8'],
    star10:['Ten-point star','star','','adj 42533 hf 105146',
      'a pin 0 adj 50000;swd2 */ wd2 hf 100000;dx1 */ swd2 95106 100000;'
      +'dx2 */ swd2 58779 100000;x1 +- hc 0 dx1;x2 +- hc 0 dx2;'
      +'x3 +- hc dx2 0;x4 +- hc dx1 0;dy1 */ hd2 80902 100000;'
      +'dy2 */ hd2 30902 100000;y1 +- vc 0 dy1;y2 +- vc 0 dy2;'
      +'y3 +- vc dy2 0;y4 +- vc dy1 0;iwd2 */ swd2 a 50000;'
      +'ihd2 */ hd2 a 50000;sdx1 */ iwd2 80902 100000;'
      +'sdx2 */ iwd2 30902 100000;sdy1 */ ihd2 95106 100000;'
      +'sdy2 */ ihd2 58779 100000;sx1 +- hc 0 iwd2;sx2 +- hc 0 sdx1;'
      +'sx3 +- hc 0 sdx2;sx4 +- hc sdx2 0;sx5 +- hc sdx1 0;sx6 +- hc iwd2 0;'
      +'sy1 +- vc 0 sdy1;sy2 +- vc 0 sdy2;sy3 +- vc sdy2 0;sy4 +- vc sdy1 0;'
      +'yAdj +- vc 0 ihd2','sx2 sy2 sx5 sy3',
      ['M x1 y2 L sx2 sy2 L x2 y1 L sx3 sy1 L hc t L sx4 sy1 L x3 y1 '
      +'L sx5 sy2 L x4 y2 L sx6 vc L x4 y3 L sx5 sy3 L x3 y4 L sx4 sy4 '
      +'L hc b L sx3 sy4 L x2 y4 L sx2 sy3 L x1 y3 L sx1 vc Z'],
      ['hc yAdj Y adj 0 50000'],['Point depth']],
    star12:['Twelve-point star','star','seal','*12'],
    star16:['Sixteen-point star','star','seal badge','*16'],
    star24:['Twenty-four-point star','star','seal badge','*24'],
    star32:['Thirty-two-point star','star','seal badge','*32'],
    ribbon2:['Ribbon','star','banner up','adj1 16667 adj2 50000',
      'a1 pin 0 adj1 33333;a2 pin 25000 adj2 75000;x10 +- r 0 wd8;'
      +'dx2 */ w a2 200000;x2 +- hc 0 dx2;x9 +- hc dx2 0;x3 +- x2 wd32 0;'
      +'x8 +- x9 0 wd32;x5 +- x2 wd8 0;x6 +- x9 0 wd8;x4 +- x5 0 wd32;'
      +'x7 +- x6 wd32 0;dy1 */ h a1 200000;y1 +- b 0 dy1;dy2 */ h a1 100000;'
      +'y2 +- b 0 dy2;y4 +- t dy2 0;y3 +/ y4 b 2;hR */ h a1 400000;'
      +'y6 +- b 0 hR;y7 +- y1 0 hR','x2 t x9 y2',
      ['S|M l b L x4 b A wd32 hR cd4 -10800000 L x3 y1 A wd32 hR cd4 cd2 '
      +'L x8 y2 A wd32 hR 3cd4 cd2 L x7 y1 A wd32 hR 3cd4 -10800000 L r b '
      +'L x10 y3 L r y4 L x9 y4 L x9 hR A wd32 hR 0 -5400000 L x3 t '
      +'A wd32 hR 3cd4 -5400000 L x2 y4 L l y4 L wd8 y3 Z',
      'Sd|M x5 y6 A wd32 hR 0 -5400000 L x3 y1 A wd32 hR cd4 cd2 L x5 y2 Z '
      +'M x6 y6 A wd32 hR cd2 cd4 L x8 y1 A wd32 hR cd4 -10800000 L x6 y2 Z',
      'N|M l b L wd8 y3 L l y4 L x2 y4 L x2 hR A wd32 hR cd2 cd4 L x8 t '
      +'A wd32 hR 3cd4 cd4 L x9 y4 L r y4 L x10 y3 L r b L x7 b '
      +'A wd32 hR cd4 cd2 L x8 y1 A wd32 hR cd4 -10800000 L x3 y2 '
      +'A wd32 hR 3cd4 -10800000 L x4 y1 A wd32 hR 3cd4 cd2 Z '
      +'M x5 y2 L x5 y6 M x6 y6 L x6 y2 M x2 y7 L x2 y4 M x9 y4 L x9 y7'],
      ['hc y2 Y adj1 0 33333','x2 t X adj2 25000 75000'],
      ['Fold','Middle width']],
    ribbon:['Ribbon, hanging','star','banner down','=','ribbon2','y'],
    verticalScroll:['Vertical scroll','star','parchment','adj 12500',
      'a pin 0 adj 25000;ch */ ss a 100000;ch2 */ ch 1 2;ch4 */ ch 1 4;'
      +'x3 +- ch ch2 0;x4 +- ch ch 0;x6 +- r 0 ch;x7 +- r 0 ch2;'
      +'x5 +- x6 0 ch2;y3 +- b 0 ch;y4 +- b 0 ch2','ch ch x6 y4',
      ['S|M r ch2 A ch2 ch2 0 cd4 L x6 ch L x6 y4 A ch2 ch2 0 cd4 L ch2 b '
      +'A ch2 ch2 cd4 -10800000 L ch y3 L ch ch2 A ch2 ch2 cd2 cd4 L x7 t '
      +'A ch2 ch2 3cd4 cd4 Z M x4 ch2 A ch2 ch2 0 cd4 '
      +'A ch4 ch4 cd4 cd2 Z',
      'Sd|M x4 ch2 A ch2 ch2 0 cd4 A ch4 ch4 cd4 cd2 Z '
      +'M ch y4 A ch2 ch2 0 3cd4 A ch4 ch4 3cd4 cd2 Z',
      'N|M ch y3 L ch ch2 A ch2 ch2 cd2 cd4 L x7 t A ch2 ch2 3cd4 cd2 '
      +'L x6 ch L x6 y4 A ch2 ch2 0 cd4 L ch2 b A ch2 ch2 cd4 cd2 Z '
      +'M x3 t A ch2 ch2 3cd4 cd2 A ch4 ch4 cd4 cd2 L x4 ch2 M x6 ch '
      +'L x3 ch M ch2 y3 A ch4 ch4 3cd4 cd2 L ch y4 '
      +'M ch2 b A ch2 ch2 cd4 -5400000 L ch y3'],
      ['l ch Y adj 0 25000'],['Roll size']],
    horizontalScroll:['Horizontal scroll','star','parchment','=',
      'verticalScroll','t'],
    wave:['Wave','star','flag banner','adj1 12500 adj2 0',
      'a1 pin 0 adj1 20000;a2 pin -10000 adj2 10000;y1 */ h a1 100000;'
      +'dy2 */ y1 10 3;y2 +- y1 0 dy2;y3 +- y1 dy2 0;y4 +- b 0 y1;'
      +'y5 +- y4 0 dy2;y6 +- y4 dy2 0;dx1 */ w a2 100000;of2 */ w a2 50000;'
      +'x1 abs dx1;dx2 ?: of2 0 of2;x2 +- l 0 dx2;dx5 ?: of2 of2 0;'
      +'x5 +- r 0 dx5;dx3 +/ dx2 x5 3;x3 +- x2 dx3 0;x4 +/ x3 x5 2;'
      +'x6 +- l dx5 0;x10 +- r dx2 0;x7 +- x6 dx3 0;x8 +/ x7 x10 2;'
      +'x9 +- r 0 x1;xAdj +- hc dx1 0;il max x2 x6;ir min x5 x10;'
      +'it */ h a1 50000;ib +- b 0 it','il it ir ib',
      ['M x2 y1 C x3 y2 x4 y3 x5 y1 L x10 y4 C x8 y6 x7 y5 x6 y4 Z'],
      ['l y1 Y adj1 0 20000','xAdj b X adj2 -10000 10000'],
      ['Wave height','Slant']],
    doubleWave:['Double wave','star','flag banner','adj1 6250 adj2 0',
      'a1 pin 0 adj1 12500;a2 pin -10000 adj2 10000;y1 */ h a1 100000;'
      +'dy2 */ y1 10 3;y2 +- y1 0 dy2;y3 +- y1 dy2 0;y4 +- b 0 y1;'
      +'y5 +- y4 0 dy2;y6 +- y4 dy2 0;dx1 */ w a2 100000;of2 */ w a2 50000;'
      +'dx2 ?: of2 0 of2;x2 +- l 0 dx2;dx8 ?: of2 of2 0;x8 +- r 0 dx8;'
      +'dx3 +/ dx2 x8 6;x3 +- x2 dx3 0;dx4 +/ dx2 x8 3;x4 +- x2 dx4 0;'
      +'x5 +/ x2 x8 2;x6 +- x5 dx3 0;x7 +/ x6 x8 2;x9 +- l dx8 0;'
      +'x15 +- r dx2 0;x10 +- x9 dx3 0;x11 +- x9 dx4 0;x12 +/ x9 x15 2;'
      +'x13 +- x12 dx3 0;x14 +/ x13 x15 2;xAdj +- hc dx1 0;il max x2 x9;'
      +'ir min x8 x15;it */ h a1 50000;ib +- b 0 it','il it ir ib',
      ['M x2 y1 C x3 y2 x4 y3 x5 y1 C x6 y2 x7 y3 x8 y1 L x15 y4 '
      +'C x14 y6 x13 y5 x12 y4 C x11 y6 x10 y5 x9 y4 Z'],
      ['l y1 Y adj1 0 12500','xAdj b X adj2 -10000 10000'],
      ['Wave height','Slant']],
    /* ---- equation shapes ---- */
    mathPlus:['Plus sign','eq','add','adj1 23520',
      'a1 pin 0 adj1 73490;dx1 */ w 73490 200000;dy1 */ h 73490 200000;'
      +'dx2 */ ss a1 200000;x1 +- hc 0 dx1;x2 +- hc 0 dx2;x3 +- hc dx2 0;'
      +'x4 +- hc dx1 0;y1 +- vc 0 dy1;y2 +- vc 0 dx2;y3 +- vc dx2 0;'
      +'y4 +- vc dy1 0','x1 y2 x4 y3',['M x1 y2 L x2 y2 L x2 y1 L x3 y1 '
      +'L x3 y2 L x4 y2 L x4 y3 L x3 y3 L x3 y4 L x2 y4 L x2 y3 L x1 y3 Z'],
      ['l y2 Y adj1 0 73490'],['Thickness']],
    mathMinus:['Minus sign','eq','subtract','adj1 23520',
      'a1 pin 0 adj1 100000;dy1 */ h a1 200000;dx1 */ w 73490 200000;'
      +'y1 +- vc 0 dy1;y2 +- vc dy1 0;x1 +- hc 0 dx1;x2 +- hc dx1 0',
      'x1 y1 x2 y2',['M x1 y1 L x2 y1 L x2 y2 L x1 y2 Z'],
      ['l y1 Y adj1 0 100000'],['Thickness']],
    mathMultiply:['Multiplication sign','eq','times cross','adj1 23520',
      'a1 pin 0 adj1 51965;th */ ss a1 100000;a at2 w h;sa sin 1 a;'
      +'ca cos 1 a;ta tan 1 a;dl mod w h 0;rw */ dl 51965 100000;'
      +'lM +- dl 0 rw;xM */ ca lM 2;yM */ sa lM 2;dxAM */ sa th 2;'
      +'dyAM */ ca th 2;xA +- xM 0 dxAM;yA +- yM dyAM 0;xB +- xM dxAM 0;'
      +'yB +- yM 0 dyAM;xBC +- hc 0 xB;yBC */ xBC ta 1;yC +- yBC yB 0;'
      +'xD +- r 0 xB;xE +- r 0 xA;yFE +- vc 0 yA;xFE */ yFE 1 ta;'
      +'xF +- xE 0 xFE;xL +- xA xFE 0;yG +- b 0 yA;yH +- b 0 yB;'
      +'yI +- b 0 yC','xA yB xE yH',['M xA yA L xB yB L hc yC L xD yB '
      +'L xE yA L xF vc L xE yG L xD yH L hc yI L xB yH L xA yG L xL vc Z'],
      ['l th Y adj1 0 51965'],['Thickness']],
    mathDivide:['Division sign','eq','divide','adj1 23520 adj2 5880 adj3 11760',
      'a1 pin 1000 adj1 36745;ma1 +- 0 0 a1;ma3h +/ 73490 ma1 4;'
      +'ma3w */ 36745 w h;maxAdj3 min ma3h ma3w;a3 pin 1000 adj3 maxAdj3;'
      +'m4a3 */ -4 a3 1;maxAdj2 +- 73490 m4a3 a1;a2 pin 0 adj2 maxAdj2;'
      +'dy1 */ h a1 200000;yg */ h a2 100000;rad */ h a3 100000;'
      +'dx1 */ w 73490 200000;y3 +- vc 0 dy1;y4 +- vc dy1 0;a +- yg rad 0;'
      +'y2 +- y3 0 a;y1 +- y2 0 rad;y5 +- b 0 y1;x1 +- hc 0 dx1;'
      +'x3 +- hc dx1 0;x2 +- hc 0 rad','x1 y3 x3 y4',
      ['M hc y1 A rad rad 3cd4 21600000 Z M hc y5 A rad rad cd4 21600000 Z '
      +'M x1 y3 L x3 y3 L x3 y4 L x1 y4 Z'],['l y3 Y adj1 1000 36745',
      'r y2 Y adj2 0 maxAdj2','x2 t X adj3 1000 maxAdj3'],
      ['Bar thickness','Gap','Dot size']],
    mathEqual:['Equals sign','eq','same','adj1 23520 adj2 11760',
      'a1 pin 0 adj1 36745;a12 */ a1 2 1;mAdj2 +- 100000 0 a12;'
      +'a2 pin 0 adj2 mAdj2;dy1 */ h a1 100000;dy2 */ h a2 200000;'
      +'dx1 */ w 73490 200000;y2 +- vc 0 dy2;y3 +- vc dy2 0;y1 +- y2 0 dy1;'
      +'y4 +- y3 dy1 0;x1 +- hc 0 dx1;x2 +- hc dx1 0','x1 y1 x2 y4',
      ['M x1 y1 L x2 y1 L x2 y2 L x1 y2 Z M x1 y3 L x2 y3 L x2 y4 L x1 y4 Z'],
      ['l y1 Y adj1 0 36745','r y2 Y adj2 0 mAdj2'],['Bar thickness','Gap']],
    mathNotEqual:['Not equal sign','eq','different',
      'adj1 23520 adj2 6600000 adj3 11760','a1 pin 0 adj1 50000;'
      +'crAng pin 4200000 adj2 6600000;a12 */ a1 2 1;maxAdj3 +- 100000 0 a12;'
      +'a3 pin 0 adj3 maxAdj3;dy1 */ h a1 100000;dy2 */ h a3 200000;'
      +'dx1 */ w 73490 200000;x1 +- hc 0 dx1;x8 +- hc dx1 0;y2 +- vc 0 dy2;'
      +'y3 +- vc dy2 0;y1 +- y2 0 dy1;y4 +- y3 dy1 0;cadj2 +- crAng 0 cd4;'
      +'xadj2 tan hd2 cadj2;len mod xadj2 hd2 0;bhw */ len dy1 hd2;'
      +'bhw2 */ bhw 1 2;x7 +- hc xadj2 bhw2;dx67 */ xadj2 y1 hd2;'
      +'x6 +- x7 0 dx67;dx57 */ xadj2 y2 hd2;x5 +- x7 0 dx57;'
      +'dx47 */ xadj2 y3 hd2;x4 +- x7 0 dx47;dx37 */ xadj2 y4 hd2;'
      +'x3 +- x7 0 dx37;dx27 */ xadj2 2 1;x2 +- x7 0 dx27;rx7 +- x7 bhw 0;'
      +'rx6 +- x6 bhw 0;rx5 +- x5 bhw 0;rx4 +- x4 bhw 0;rx3 +- x3 bhw 0;'
      +'rx2 +- x2 bhw 0;dx7 */ dy1 hd2 len;rxt +- x7 dx7 0;lxt +- rx7 0 dx7;'
      +'rx ?: cadj2 rxt rx7;lx ?: cadj2 x7 lxt;dy3 */ dy1 xadj2 len;'
      +'dy4 +- 0 0 dy3;ry ?: cadj2 dy3 t;ly ?: cadj2 t dy4;dlx +- w 0 rx;'
      +'drx +- w 0 lx;dly +- h 0 ry;dry +- h 0 ly','x1 y1 x8 y4',
      ['M x1 y1 L x6 y1 L lx ly L rx ry L rx6 y1 L x8 y1 L x8 y2 L rx5 y2 '
      +'L rx4 y3 L x8 y3 L x8 y4 L rx3 y4 L drx dry L dlx dly L x3 y4 '
      +'L x1 y4 L x1 y3 L x4 y3 L x5 y2 L x1 y2 Z'],['l y1 Y adj1 0 50000',
      'lx ly A adj2 4200000 6600000','r y2 Y adj3 0 maxAdj3'],
      ['Bar thickness','Bar angle°','Gap']],
    /* ---- brackets and marks ---- */
    leftBracket:['Left bracket','brk','square','adj 8333',
      'maxAdj */ 50000 h ss;a pin 0 adj maxAdj;y1 */ ss a 100000;'
      +'y2 +- b 0 y1;dx1 cos w 2700000;dy1 sin y1 2700000;il +- r 0 dx1;'
      +'it +- y1 0 dy1;ib +- b dy1 y1','il it r ib',
      ['S|M r b A w y1 cd4 cd4 L l y1 A w y1 cd2 cd4 Z',
      'N|M r b A w y1 cd4 cd4 L l y1 A w y1 cd2 cd4'],
      ['l y1 Y adj 0 maxAdj'],['Curve']],
    rightBracket:['Right bracket','brk','square','=','leftBracket','x'],
    leftBrace:['Left brace','brk','curly','adj1 8333 adj2 50000',
      'a2 pin 0 adj2 100000;q1 +- 100000 0 a2;q2 min q1 a2;q3 */ q2 1 2;'
      +'maxAdj1 */ q3 h ss;a1 pin 0 adj1 maxAdj1;y1 */ ss a1 100000;'
      +'y3 */ h a2 100000;y2 +- y3 0 y1;y4 +- y3 y1 0;dx1 cos wd2 2700000;'
      +'dy1 sin y1 2700000;il +- r 0 dx1;it +- y1 0 dy1;ib +- b dy1 y1',
      'il it r ib',['S|M r b A wd2 y1 cd4 cd4 L hc y4 A wd2 y1 0 -5400000 '
      +'A wd2 y1 cd4 -5400000 L hc y1 A wd2 y1 cd2 cd4 Z',
      'N|M r b A wd2 y1 cd4 cd4 L hc y4 A wd2 y1 0 -5400000 '
      +'A wd2 y1 cd4 -5400000 L hc y1 A wd2 y1 cd2 cd4'],
      ['hc y1 Y adj1 0 maxAdj1','l y3 Y adj2 0 100000'],['Curve','Point']],
    rightBrace:['Right brace','brk','curly','=','leftBrace','x'],
    bracketPair:['Pair of brackets','brk','square both','adj 16667',
      'a pin 0 adj 50000;x1 */ ss a 100000;x2 +- r 0 x1;y2 +- b 0 x1;'
      +'il */ x1 29289 100000;ir +- r 0 il;ib +- b 0 il','il il ir ib',
      ['S|M l x1 A x1 x1 cd2 cd4 L x2 t A x1 x1 3cd4 cd4 L r y2 '
      +'A x1 x1 0 cd4 L x1 b A x1 x1 cd4 cd4 Z',
      'N|M x1 b A x1 x1 cd4 cd4 L l x1 A x1 x1 cd2 cd4 M x2 t '
      +'A x1 x1 3cd4 cd4 L r y2 A x1 x1 0 cd4'],['l x1 Y adj 0 50000'],
      ['Corner radius']],
    bracePair:['Pair of braces','brk','curly both','adj 8333',
      'a pin 0 adj 25000;x1 */ ss a 100000;x2 */ ss a 50000;x3 +- r 0 x2;'
      +'x4 +- r 0 x1;y2 +- vc 0 x1;y3 +- vc x1 0;y4 +- b 0 x1;'
      +'it */ x1 29289 100000;il +- x1 it 0;ir +- r 0 il;ib +- b 0 it',
      'il il ir ib',['S|M x2 b A x1 x1 cd4 cd4 L x1 y3 A x1 x1 0 -5400000 '
      +'A x1 x1 cd4 -5400000 L x1 x1 A x1 x1 cd2 cd4 L x3 t '
      +'A x1 x1 3cd4 cd4 L x4 y2 A x1 x1 cd2 -5400000 '
      +'A x1 x1 3cd4 -5400000 L x4 y4 A x1 x1 0 cd4 Z',
      'N|M x2 b A x1 x1 cd4 cd4 L x1 y3 A x1 x1 0 -5400000 '
      +'A x1 x1 cd4 -5400000 L x1 x1 A x1 x1 cd2 cd4 M x3 t '
      +'A x1 x1 3cd4 cd4 L x4 y2 A x1 x1 cd2 -5400000 '
      +'A x1 x1 3cd4 -5400000 L x4 y4 A x1 x1 0 cd4'],
      ['l x1 Y adj 0 25000'],['Curve']]
  };
  /* the twelve line callouts: a box, with or without its border and an
     accent bar, and a line of one, two or three pieces to what it points
     at. Their ends are the handles. */
  var SHP_LINEC=[['borderCallout','Line callout','',1,0],
    ['accentCallout','Bar callout','accent bar no border',0,1],
    ['callout','Plain callout','no border',0,0],
    ['accentBorderCallout','Border and bar callout','accent bar',1,1]];
  var SHP_LINEP=['18750 -8333 112500 -38333',
    '18750 -8333 18750 -16667 112500 -46667',
    '18750 -8333 18750 -16667 100000 -16667 112963 -8333'];
  function shpLineCallout(id){
    var m=/^(borderCallout|accentCallout|callout|accentBorderCallout)([123])$/
      .exec(id);
    if(!m) return null;
    var k=null,n=+m[2];
    SHP_LINEC.forEach(function(r){if(r[0]===m[1]) k=r;});
    var v=SHP_LINEP[n-1].split(' '),av=[],g=[],d='',hs=[];
    for(var i=0;i<v.length/2;i++){
      var y='adj'+(2*i+1),x='adj'+(2*i+2);
      av.push(y+' '+v[2*i],x+' '+v[2*i+1]);
      g.push('y'+(i+1)+' */ h '+y+' 100000','x'+(i+1)+' */ w '+x+' 100000');
      d+=(i?' L':'M')+' x'+(i+1)+' y'+(i+1);
      hs.push('x'+(i+1)+' y'+(i+1)+' X '+x+' - - Y '+y+' - -');
    }
    return [k[1]+(n===2?', bent':n===3?', bent twice':''),'call',
      'line pointer label '+k[2],av.join(' '),g.join(';'),'l t r b',
      [(k[3]?'':'S|')+SHP_BOX].concat(k[4]?['N|M x1 t L x1 b']:[],['N|'+d]),
      hs,v.map(function(){return '';})];
  }
  /* a star of n points round the box's own ellipse, starting at the left */
  function shpStarRow(row){
    var n=+row[3].slice(1),d='',g=['a pin 0 adj 50000','iwd2 */ wd2 a 50000',
      'ihd2 */ hd2 a 50000','yAdj +- vc 0 ihd2'],U=21600000;
    for(var k=0;k<n;k++){
      var o=Math.round((10800000+k*U/n)%U),i=Math.round((10800000+(k+0.5)*U/n)%U);
      g.push('u'+k+' cos wd2 '+o,'v'+k+' sin hd2 '+o,'ox'+k+' +- hc u'+k+' 0',
        'oy'+k+' +- vc v'+k+' 0','p'+k+' cos iwd2 '+i,'q'+k+' sin ihd2 '+i,
        'ix'+k+' +- hc p'+k+' 0','iy'+k+' +- vc q'+k+' 0');
      d+=(k?' L ':'M ')+'ox'+k+' oy'+k+' L ix'+k+' iy'+k;
    }
    /* (PowerPoint's eight-point star keeps a wider rectangle: 22.5 degrees) */
    if(n===8) g.push('idx */ iwd2 92388 100000','idy */ ihd2 92388 100000');
    else g.push('idx cos iwd2 2700000','idy sin ihd2 2700000');
    g.push('il +- hc 0 idx',
      'ir +- hc idx 0','it +- vc 0 idy','ib +- vc idy 0');
    return [row[0],row[1],row[2],n===4?'adj 12500':'adj 37500',g.join(';'),
      'il it ir ib',[d+' Z'],['hc yAdj Y adj 0 50000'],['Point depth']];
  }
  /* ---- Read once each ---- */
  var shpCache=null;
  function shpIds(){
    var out=[];
    SHP_GROUPS.forEach(function(g){
      Object.keys(SHP).forEach(function(id){
        if(SHP[id][1]===g[0]) out.push(id);});
      if(g[0]==='call') ['borderCallout','accentBorderCallout','callout',
        'accentCallout'].forEach(function(k){
          [1,2,3].forEach(function(n){out.push(k+n);});});
      if(g[0]==='brk') out.push('langle','rangle','exclaim','question');
    });
    return out;
  }
  function shpRow(id){
    if(typeof id!=='string') return null;
    if(Object.prototype.hasOwnProperty.call(SHP,id)) return SHP[id];
    return shpLineCallout(id);
  }
  function shpHas(id){return !!shpRow(id);}
  /* the definition of one shape, compiled: {name, group, find, av, g, rect,
     paths, hands, names, tf} */
  function shpDef(id){
    if(!shpCache) shpCache=Object.create(null);
    if(id in shpCache) return shpCache[id];
    var row=shpRow(id); if(!row) return (shpCache[id]=null);
    var head=row,tf=row[9]||'';
    if(row[3]==='='){tf=row[5];row=SHP[row[4]];}
    if(row[3].charAt(0)==='*') row=shpStarRow(row);
    var av=[],t=row[3]?row[3].split(' '):[];
    for(var i=0;i<t.length;i+=2) av.push([t[i],+t[i+1]]);
    var names=row[8]||[];
    return (shpCache[id]={id:id,name:head[0],group:head[1],find:head[2],
      av:av,tf:tf,
      g:row[4]?row[4].split(';').map(function(x){return x.split(' ');}):[],
      rect:row[5].split(' '),
      paths:row[6].map(function(p){
        var m=/^([NSlLdD]*)(?:#([\d.]+),([\d.]+))?\|(.*)$/.exec(p);
        return {f:m?m[1]:'',w:m&&m[2]?+m[2]:0,h:m&&m[3]?+m[3]:0,
          c:(m?m[4]:p).split(' ')};}),
      hands:(row[7]||[]).map(function(h){
        var p=h.split(' '),o={x:p[0],y:p[1],m:[]};
        for(var k=2;k<p.length;k+=4)
          o.m.push({k:p[k],v:p[k+1],lo:p[k+2],hi:p[k+3]});
        return o;}),
      /* the values a person gives a number to */
      nums:av.map(function(v,n){
        var nm=names[n]||'';
        return {v:v[0],d:v[1],deg:/°$/.test(nm),
          name:nm.replace('°','')};})
        .filter(function(q){return !!q.name;})});
  }
  function shpName(id){var d=shpDef(id);return d?d.name:'';}
  /* which preset a shape is in PowerPoint, and back */
  function shpPrst(id){return SHP_PRST[id]||id;}
  function shpFromPrst(p){
    for(var k in SHP_PRST) if(SHP_PRST[k]===p) return k;
    return shpHas(p)?p:'';
  }
  /* the shape each older one is now (Replace shape marks it, and a .pptx
     takes its preset) */
  var SHP_OLD={triangle:'isoTriangle',diamond:'rhombus',
    pentagon:'pentagonReg',hexagon:'hexagonReg',star:'star5',cross:'plus',
    arrow:'rightArrow',heart:'heartShape',cloud:'cloudShape',
    bubble:'wedgeRectCallout',lightning:'lightningBolt',
    lbracket:'leftBracket',rbracket:'rightBracket',lbrace:'leftBrace',
    rbrace:'rightBrace'};
  function shpNow(id){return SHP_OLD[id]||id||'rect';}
  /* a shape that is a line, born with no fill (it can be given one) */
  var SHP_LINES={arc:1,leftBracket:1,rightBracket:1,leftBrace:1,
    rightBrace:1,bracketPair:1,bracePair:1,langle:1,rangle:1};
  /* ---- Worked out for a box of a size ---- */
  function shpEnv(def,adj,W,H){
    if(/t/.test(def.tf)){var q=W;W=H;H=q;}
    var ss=Math.min(W,H),ls=Math.max(W,H),C=21600000;
    var e={l:0,t:0,r:W,b:H,w:W,h:H,hc:W/2,vc:H/2,ss:ss,ls:ls,
      cd2:C/2,cd4:C/4,cd8:C/8,'3cd4':C*3/4,'3cd8':C*3/8,'5cd8':C*5/8,
      '7cd8':C*7/8};
    function val(k){
      var v=e[k]; if(v!==undefined) return v;
      var m=/^(w|h|ss|ls)d(\d+)$/.exec(k);
      if(m) return (e[k]=e[m[1]]/+m[2]);
      v=+k;
      return isFinite(v)?v:0;
    }
    e._v=val;
    def.av.forEach(function(p){
      var v=adj&&adj[p[0]];
      e[p[0]]=(typeof v==='number'&&isFinite(v))?v:p[1];});
    var R=Math.PI/10800000;
    def.g.forEach(function(s){
      var a=val(s[2]),b=s[3]!==undefined?val(s[3]):0,
        c=s[4]!==undefined?val(s[4]):0,o=0,x;
      switch(s[1]){
      case '*/': o=c?a*b/c:0;break;
      case '+-': o=a+b-c;break;
      case '+/': o=c?(a+b)/c:0;break;
      case '?:': o=a>0?b:c;break;
      case 'abs': o=Math.abs(a);break;
      case 'at2': o=Math.atan2(b,a)/R;break;
      case 'cat2': o=a*Math.cos(Math.atan2(c,b));break;
      case 'sat2': o=a*Math.sin(Math.atan2(c,b));break;
      case 'cos': o=a*Math.cos(b*R);break;
      case 'sin': o=a*Math.sin(b*R);break;
      case 'tan': o=a*Math.tan(b*R);break;
      case 'max': o=Math.max(a,b);break;
      case 'min': o=Math.min(a,b);break;
      case 'mod': o=Math.sqrt(a*a+b*b+c*c);break;
      case 'pin': x=b;o=x<a?a:x>c?c:x;break;
      case 'sqrt': o=Math.sqrt(Math.max(0,a));break;
      case 'val': o=a;break;
      }
      e[s[0]]=o;
    });
    return e;
  }
  /* a point of the base drawing, where the shape's mirror puts it */
  function shpTf(def,e,x,y){
    var tf=def.tf; if(!tf) return [x,y];
    if(/x/.test(tf)) x=e.w-x;
    if(/t/.test(tf)){var q=x;x=y;y=q;}
    if(/y/.test(tf)) y=(/t/.test(tf)?e.w:e.h)-y;
    return [x,y];
  }
  function shpUntf(def,e,x,y){
    var tf=def.tf; if(!tf) return [x,y];
    if(/y/.test(tf)) y=(/t/.test(tf)?e.w:e.h)-y;
    if(/t/.test(tf)){var q=x;x=y;y=q;}
    if(/x/.test(tf)) x=e.w-x;
    return [x,y];
  }
  /* one path as SVG, its arcs as cubics: [[cmd, numbers...]] joined */
  function shpPathD(def,e,p){
    var out='',c=p.c,i=0,x=0,y=0,sx=0,sy=0;
    var kx=p.w?e.w/p.w:1,ky=p.h?e.h/p.h:1;
    function n(v){return Math.round(v*100)/100;}
    function pt(px,py){
      var q=shpTf(def,e,px*kx,py*ky);
      return n(q[0])+' '+n(q[1]);
    }
    while(i<c.length){
      var k=c[i++];
      if(k==='Z'){out+='Z';x=sx;y=sy;continue;}
      if(k==='A'){
        var wR=e._v(c[i++]),hR=e._v(c[i++]),st=e._v(c[i++]),sw=e._v(c[i++]);
        if(!(wR>0)||!(hR>0)||!sw) continue;
        var R=Math.PI/10800000,a0=st*R,a1=(st+sw)*R,S=sw*R;
        /* PowerPoint's angle is the ray's: the ellipse's own comes of it */
        var t0=Math.atan2(wR*Math.sin(a0),hR*Math.cos(a0));
        var t1=Math.atan2(wR*Math.sin(a1),hR*Math.cos(a1));
        var d=t1-t0;
        d+=2*Math.PI*Math.round((S-d)/(2*Math.PI));
        if(Math.abs(S)>=2*Math.PI-1e-9) d=S;
        var cx=x-wR*Math.cos(t0),cy=y-hR*Math.sin(t0);
        var m=Math.max(1,Math.ceil(Math.abs(d)/(Math.PI/2)-1e-9)),dd=d/m;
        var f=4/3*Math.tan(dd/4);
        for(var j=0;j<m;j++){
          var u=t0+j*dd,v=u+dd;
          var x1=cx+wR*(Math.cos(u)-f*Math.sin(u)),
            y1=cy+hR*(Math.sin(u)+f*Math.cos(u)),
            x2=cx+wR*(Math.cos(v)+f*Math.sin(v)),
            y2=cy+hR*(Math.sin(v)-f*Math.cos(v));
          x=cx+wR*Math.cos(v);y=cy+hR*Math.sin(v);
          out+='C'+pt(x1,y1)+' '+pt(x2,y2)+' '+pt(x,y);
        }
        continue;
      }
      var np=k==='C'?3:k==='Q'?2:1,s='';
      for(var q=0;q<np;q++){
        x=e._v(c[i++]);y=e._v(c[i++]);
        s+=(q?' ':'')+pt(x,y);
      }
      if(k==='M'){sx=x;sy=y;}
      out+=k+s;
    }
    return out;
  }
  /* everything a drawing of it needs: {paths:[{d, f}], rect:[l,t,r,b],
     hands:[[x,y]]}, in the box's own units */
  function shpGeo(id,adj,W,H){
    var def=shpDef(id); if(!def) return null;
    W=W>0?W:1;H=H>0?H:1;
    var e=shpEnv(def,adj,W,H);
    var rc=def.rect.map(e._v);
    var p=shpTf(def,e,rc[0],rc[1]),q=shpTf(def,e,rc[2],rc[3]);
    function cl(v,hi){return v<0?0:v>hi?hi:v;}
    return {
      paths:def.paths.map(function(x){
        return {d:shpPathD(def,e,x),f:x.f};}),
      rect:[cl(Math.min(p[0],q[0]),W),cl(Math.min(p[1],q[1]),H),
        cl(Math.max(p[0],q[0]),W),cl(Math.max(p[1],q[1]),H)],
      hands:def.hands.map(function(h){
        return shpTf(def,e,e._v(h.x),e._v(h.y));})};
  }
  /* ---- A handle, dragged ------------------------------------------------
     The value that puts the handle nearest the pointer. Found by looking
     rather than by turning each guide round: where the handle stands is
     worked out as it is drawn, so no handle can disagree with its shape. */
  function shpDrag(id,adj,W,H,hi,px,py){
    var def=shpDef(id),h=def&&def.hands[hi]; if(!h) return adj;
    var now={};
    Object.keys(adj||{}).forEach(function(k){now[k]=adj[k];});
    var e0=shpEnv(def,now,W,H),b=shpUntf(def,e0,px,py);
    function at(o){
      var e=shpEnv(def,o,W,H);
      return [e._v(h.x),e._v(h.y),e];
    }
    h.m.forEach(function(m){
      var e=at(now)[2],open=m.lo==='-',lo=open?0:e._v(m.lo),hi2=open?0:e._v(m.hi);
      function gap(v){
        var o={};
        Object.keys(now).forEach(function(k){o[k]=now[k];});
        o[m.v]=v;
        var p=at(o),dx=p[0]-b[0],dy=p[1]-b[1];
        if(m.k==='X') return Math.abs(dx);
        if(m.k==='Y') return Math.abs(dy);
        if(m.k==='R'){
          return Math.abs(Math.sqrt(Math.pow(p[0]-e.hc,2)+Math.pow(p[1]-e.vc,2))
            -Math.sqrt(Math.pow(b[0]-e.hc,2)+Math.pow(b[1]-e.vc,2)));
        }
        var d=Math.atan2(p[1]-e.vc,p[0]-e.hc)-Math.atan2(b[1]-e.vc,b[0]-e.hc);
        while(d>Math.PI) d-=2*Math.PI;
        while(d<-Math.PI) d+=2*Math.PI;
        return Math.abs(d);
      }
      if(open){
        /* a pointer's end is a straight line of its value */
        var o0={},o1={};
        Object.keys(now).forEach(function(k){o0[k]=now[k];o1[k]=now[k];});
        o0[m.v]=0;o1[m.v]=100000;
        var i=m.k==='X'?0:1,p0=at(o0)[i],p1=at(o1)[i];
        if(p1!==p0) now[m.v]=Math.round((b[i]-p0)/(p1-p0)*100000);
        return;
      }
      if(!(hi2>lo)){now[m.v]=Math.round(lo);return;}
      var best=lo,bd=Infinity,N=48,step=(hi2-lo)/N;
      for(var k=0;k<=N;k++){
        var v=lo+k*step,g=gap(v);
        if(g<bd){bd=g;best=v;}
      }
      var a=Math.max(lo,best-step),z=Math.min(hi2,best+step);
      for(k=0;k<32;k++){
        var u=a+(z-a)*0.382,w=a+(z-a)*0.618;
        if(gap(u)<=gap(w)) z=w; else a=u;
      }
      now[m.v]=Math.round((a+z)/2);
    });
    return now;
  }
  /* a value's least and most, as its handle has them, at this size */
  function shpLimits(id,adj,W,H,name){
    var def=shpDef(id),out=null;
    if(!def) return null;
    var e=shpEnv(def,adj,W,H);
    def.hands.forEach(function(h){h.m.forEach(function(m){
      if(m.v===name&&m.lo!=='-') out=[e._v(m.lo),e._v(m.hi)];});});
    return out||[0,100000];
  }
  /* what a shape keeps of its own values: whole numbers, PowerPoint's
     defaults left out, nothing that is not one of its values */
  function shpAdjNorm(id,adj){
    if(!adj||typeof adj!=='object') return null;
    var def=shpDef(id),out={},n=0;
    if(!def) return null;
    def.av.forEach(function(p){
      var v=adj[p[0]];
      if(typeof v!=='number'||!isFinite(v)) return;
      v=Math.round(Math.max(-2147483647,Math.min(2147483647,v)));
      if(v!==p[1]){out[p[0]]=v;n++;}
    });
    return n?out:null;
  }
