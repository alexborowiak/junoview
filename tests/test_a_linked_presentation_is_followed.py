"""A talk goes on following a presentation linked in, slide by slide.

The link keeps a mark for each slide: what is on it, and each setting it has.
So a slide hidden in the talk still shows what its file has on it, a slide
changed here keeps the change while the others follow, and a change made here
is written into the linked file without taking back what was changed there.
Where both changed the same slide, the talk keeps its own and the file's is
put in that file's History.

The marks, the two put together (against random edits on both sides), the
following and the writing back run here against stubs
(test_one_talk_made_of_parts.py's harness). In a browser, and between two
windows: tests/test_a_linked_presentation_is_followed_in_a_browser.py.
"""

from __future__ import annotations

from test_one_talk_made_of_parts import _MODEL, _run

_FNS = _MODEL + ("partWriteBack", "partsWriteBack", "histLinkBare")

#: a presentation of three slides linked into a talk between two of its own.
#: `out(…)` is what a test looks at; `typed` changes a slide's words;
#: KEPT and SAID are what went to a History and what was said
_STUB = """
  var out=[],DRAFTS={},KEPT=[],SAID=[],OWED=[],mode='edit',deckEl=null;
  var document={activeElement:null};
  function setTimeout(){}
  function toast(m){SAID.push(m);}
  function partsTellUpdated(l){SAID.push('Updated '+l.join());}
  function histKeepCopy(n,d,br,alone,why){
    KEPT.push([n,said(d),why]);return Promise.resolve();}
  function draftGet(n){return DRAFTS[n]||'';}
  function draftSet(n,j){DRAFTS[n]=j;DECKS[n]=JSON.parse(j);return true;}
  function deckMetaSet(){}
  function said(d){return (d||pres).slides.map(function(s){
    return s.annots[0].text+(s.hide?' (hidden)':'');});}
  function typed(d,i,w){d.slides[i].annots[0].text=w;}
  function part(){return partState.s9.why;}
  function look(force){return partsRefresh(force);}
  DECKS.Methods={name:'Methods',masters:{m1:{name:'Dark',bg:'#000'}},
    slides:[T('m1'),T('m2'),T('m3')]};
  DECKS.Methods.slides.forEach(function(s,i){s.sid='x'+(i+1);});
  DECKS.Methods.slides[1].mast='m1';DECKS.Methods.slides[1].notes='Slowly';
  pres={name:'Talk',slides:[T('title')],
    sections:{s9:{name:'Methods',link:{deck:'Methods',sig:'',at:0}}}};
  partApply('s9',partLook('s9'));
  pres.slides.push(T('questions'));
  var theirs=DECKS.Methods,link=pres.sections.s9.link;
"""


def _follow(script: str, edit: bool = False):
    on = """
      link.edit=1;pres.slides.forEach(function(s){
        if(s.lk) s.annots.forEach(partUnlockAnnot);});""" if edit else ""
    return _run(_STUB + on + script + "\nconsole.log(JSON.stringify(out));",
                _FNS)


# --------------------------------------------------------------- the marks


def test_a_mark_is_what_is_on_a_slide_and_each_setting_by_itself():
    got = _follow("""
      function mark(fn){var s=T('one');s.sid='s1';if(fn) fn(s);
        return partSigs([s],{})[0];}
      var was=mark();
      function kind(fn){
        var m=mark(fn);
        return m===was?'same'
          :m.slice(0,was.length)===was?m.slice(was.length).replace(/\\..*/,'')
          :'on it';}
      out=[mark()===mark(),
        kind(function(s){s.hide=1;}),kind(function(s){s.notes='Say this';}),
        kind(function(s){s.trans='';}),kind(function(s){s.bg='#111';}),
        kind(function(s){s.annots[0].text='two';}),
        kind(function(s){s.layout='title';}),
        /* the keys of an object in another order */
        kind(function(s){var a=s.annots[0],b={};
          Object.keys(a).reverse().forEach(function(k){b[k]=a[k];});
          s.annots[0]=b;}),
        /* the lock a read-only copy has, and one of the slide's own */
        kind(function(s){s.annots[0].lock=1;s.annots[0].lkLock=1;}),
        kind(function(s){s.annots[0].lock=1;}),
        kind(function(s){s.annots[0].lock='pos';})
          ===kind(function(s){s.annots[0].lock=1;s.annots[0].lkLock='pos';}),
        /* the talk's custom shows and what it calls an object */
        kind(function(s){s.cuts=['k1'];s.annots[0].lid='l1';}),
        kind(function(s){s.annots[0].lbl='fig:one';})];""")
    assert got == [True, "~hide", "~notes", "~trans", "~bg", "on it",
                   "on it", "same", "same", "on it", True, "same", "~lbl"]


def test_a_mark_is_of_the_slide_as_a_file_gives_it_back():
    """what the reader leaves out of a file (notes with nothing in them) is
    no change, on the talk's side as on the file's"""
    got = _follow("""
      function normPres(p){var d=deep(p);d.slides.forEach(function(s){
        ['notes','comments','hide'].forEach(function(k){
          if(!s[k]||!String(s[k])) delete s[k];});});return d;}
      pres.slides[1].notes='';pres.slides[1].comments=[];
      out=[look(false),part()];
      pres.slides[1].hide=0;out.push(look(false),part());""")
    assert got == [[], "current", [], "current"]


# ------------------------------------------------------ the two put together


_RANDOM = """
  var seed=11,uid=0,KEYS=['hide','notes','trans','comments'],bad=[],
    seen={came:0,clash:0,runs:0};
  function R(n){seed=(seed+0x6D2B79F5)|0;var t=Math.imul(seed^(seed>>>15),
    1|seed);t=(t+Math.imul(t^(t>>>7),61|t))^t;
    return ((t^(t>>>14))>>>0)%n;}
  function mk(s){return s.id+':'+s.on+Object.keys(s.own).sort()
    .map(function(k){return '~'+k+'.'+s.own[k];}).join('');}
  function edited(L,n){
    L=deep(L);
    for(;n>0;n--){
      var w=R(10),j=L.length?R(L.length):-1,k=KEYS[R(4)];
      if(w<3&&j>=0) L[j].on='h'+(++uid)+'.a';
      else if(w<6&&j>=0){
        if(L[j].own[k]&&R(2)) delete L[j].own[k];
        else L[j].own[k]='v'+(++uid)+'.b';}
      else if(w<7&&L.length>1) L.splice(j,1);
      else if(w<8) L.splice(R(L.length+1),0,
        {id:'n'+(++uid),on:'h'+uid+'.c',own:{}});
      else if(j>=0) L.splice(R(L.length),0,L.splice(j,1)[0]);
    }
    return L;}
  /* what the slides are after it, as partPut puts them */
  function done(m,a,b){return m.put.map(function(r){
    var s=deep(r.from==='b'?b[r.b]:a[r.a]),o=r.from==='b'?a[r.a]:b[r.b];
    if(o) KEYS.forEach(function(k){
      if((r.own.indexOf(k)>=0)===(r.from==='b')) return;
      if(o.own[k]) s.own[k]=o.own[k]; else delete s.own[k];});
    return s;});}
  function S(L){return JSON.stringify(L.map(function(s){
    return mk(s).replace(/^[^:]*/,'');}));}
  function by(L,id){return L.filter(function(s){return s.id===id;})[0];}
  function one(){
    var o=[],i,how=R(5),a,b,m,x,ids={};
    function no(why){if(bad.length<3) bad.push([why,o.map(mk),a.map(mk),
      b.map(mk),x.map(mk),m]);}
    for(i=1+R(5);i>0;i--) o.push({id:'s'+i,on:'c'+i+'.0',
      own:R(3)?{}:{hide:'h.1'}});
    a=how===0?deep(o):edited(o,1+R(3));
    b=how===1?deep(o):how===2?deep(a):edited(o,1+R(3));
    m=partMix(o.map(mk),a.map(mk),b.map(mk));x=done(m,a,b);
    seen.runs++;seen.came+=!!m.came;seen.clash+=!!m.clash;
    if(how===0&&(S(x)!==S(b)||m.clash)) no('nothing here: as the file');
    if(how===1&&(S(x)!==S(a)||m.clash||m.came)) no('nothing there');
    if(how===2&&(S(x)!==S(a)||m.clash||m.came)) no('the same on both');
    o.concat(a,b).forEach(function(s){ids[s.id]=1;});
    Object.keys(ids).forEach(function(id){
      var p=by(o,id),y=by(a,id),z=by(b,id),r=by(x,id);
      if(p&&y&&z){
        if(!r||r.on!==(y.on===p.on?z.on:y.on)) return no('what is on '+id);
        KEYS.forEach(function(k){
          if(r.own[k]!==(y.own[k]===p.own[k]?z.own[k]:y.own[k]))
            no(k+' of '+id);});
      } else if(p&&!y&&r) no('deleted here, and back: '+id);
      else if(!p&&!r) no('put in, and gone: '+id);
    });
    /* once more with nothing changed since brings nothing, and once it is
       written there the two are the same */
    if(partMix(m.was,x.map(mk),b.map(mk)).came) no('again');
    if(partMix(m.was,x.map(mk),x.map(mk)).clash) no('written');
  }
  for(var n=0;n<4000;n++) one();
  out=[bad,seen.runs,seen.came>1000,seen.clash>300];
"""


def test_two_copies_put_together_keep_what_each_side_changed():
    """whatever was done on the two sides, slide by slide: words, settings,
    a slide deleted, put in or moved"""
    assert _follow(_RANDOM) == [[], 4000, True, True]


def test_slides_without_ids_are_known_by_what_is_on_them():
    """a file made by a script has no ids: the talk's copies are given some
    and the file's others"""
    got = _follow("""
      function mix(o,a,b){var m=partMix(o,a,b);
        return [m.put.map(function(r){
          return r.from+(r.from==='b'?r.b:r.a);}).join(' '),m.came,m.clash,
          m.was.join(' ')];}
      out=[
        /* one hidden here, the next one changed there */
        mix([':a',':b',':c'],['s1:a~hide.1','s2:b','s3:c'],
          ['z1:a','z2:B','z3:c']),
        /* two with the same on them, moved here and there alike */
        mix(['s1:a','s2:b','s3:a'],['s2:b','s1:a','s3:a'],
          ['z2:b','z1:a','z3:a']),
        /* other slides altogether: none of them is one of those */
        mix(['s1:a'],['s1:a~notes.1'],['z1:b','z2:c'])];""")
    assert got[0] == ["a0 b1 a2", 1, 0, "s1,z1:a s2,z2:B s3,z3:c"]
    assert got[1] == ["a0 a1 a2", 0, 0, "s2,z2:b s1,z1:a s3,z3:a"]
    # (the talk's note is kept, and the question asked)
    assert got[2][0] == "b0 b1 a0" and got[2][2] == 1


# ----------------------------------------------------------- the following


def test_a_slide_hidden_here_still_shows_what_its_file_has_on_it():
    got = _follow("""
      pres.slides[1].hide=1;pres.slides[2].notes='For this talk';
      out.push([look(false),part()]);
      typed(theirs,0,'m1!');typed(theirs,2,'m3!');
      out.push([look(false),part(),said(),pres.slides[2].notes]);
      theirs.slides[2].hide=1;
      out.push([look(false),said()]);
      out.push([look(false),part()]);
      /* discarded: as its file has it */
      out.push([look(true),said(),pres.slides[2].notes]);""")
    assert got == [
        [[], "here"],
        [["Methods"], "here", ["title", "m1! (hidden)", "m2", "m3!",
                               "questions"], "For this talk"],
        [["Methods"], ["title", "m1! (hidden)", "m2", "m3! (hidden)",
                       "questions"]],
        [[], "here"],
        [["Methods"], ["title", "m1!", "m2", "m3! (hidden)", "questions"],
         "Slowly"]]


def test_what_both_changed_is_as_it_is_here_and_the_rest_follows():
    got = _follow("""
      typed(pres,1,'mine');typed(theirs,0,'theirs');typed(theirs,1,'m2!');
      theirs.slides.push(T('m4'));
      out.push([look(false),part(),said()]);
      out.push([look(false),part()]);""")
    assert got == [
        [["Methods"], "both", ["title", "mine", "m2!", "m3", "m4",
                               "questions"]],
        [[], "both"]]


def test_the_talks_own_names_for_a_slide_go_over_to_its_fresh_copy():
    """its custom shows, and its links to what is on the slide"""
    got = _follow("""
      pres.slides[1].cuts=['short'];pres.slides[1].annots[0].lid='l1';
      out.push([look(false),part()]);
      typed(theirs,0,'m1!');look(false);
      out.push([said()[1],pres.slides[1].cuts,pres.slides[1].annots[0].lid,
        pres.slides[1].annots[0].lkLock]);""")
    assert got == [[[], "current"], ["m1!", ["short"], "l1", 1]]


def test_a_link_an_older_build_made_is_read_by_the_side_that_still_fits():
    """it has one hash for all the slides, so it can say that a side is as
    it was, and not which slide was changed"""
    old = "link.sig='1rguvo4.8u';"
    got = _follow(old + "out=[partSigOne(partCopies(theirs,'s9'),"
                  "theirs.masters),look(false),part(),"
                  "link.sig.charAt(0)];")
    assert got == ["1rguvo4.8u", [], "current", "/"]
    got = _follow(old + """
      typed(theirs,0,'m1!');out.push([look(false),part(),said()[1]]);""")
    assert got == [[["Methods"], "updated", "m1!"]]
    got = _follow(old + """
      pres.slides[1].hide=1;out.push([look(false),part()]);
      typed(theirs,0,'m1!');out.push([look(false),part(),said()[1]]);""")
    assert got == [[[], "here"], [["Methods"], "here", "m1! (hidden)"]]
    # both were changed since: nothing says where, so the talk's stay
    got = _follow(old + """
      pres.slides[1].hide=1;typed(theirs,1,'m2!');
      out.push([look(false),part(),said(),link.sig]);""")
    assert got == [[[], "both", ["title", "m1 (hidden)", "m2", "m3",
                                 "questions"], "1rguvo4.8u"]]


def test_a_link_brought_up_to_date_is_no_undo_step():
    got = _run("""
      var a={name:'Methods',link:{deck:'Methods',sig:'/x:1',at:5,edit:1}},
        b=deep(a);
      b.link.sig='/x:2';b.link.at=9;
      function bare(v){return JSON.stringify(histLinkBare('link',v));}
      var c=deep(a);delete c.link.edit;
      console.log(JSON.stringify([bare(a.link)===bare(b.link),
        bare(a.link)===bare(c.link),
        /* a box's link to a page is all of it */
        histLinkBare('link',{to:'url',href:'u'}),
        histLinkBare('sig','words')]));""", _FNS)
    assert got == [True, False, {"to": "url", "href": "u"}, "words"]


# ----------------------------------------------------------- written back


def test_a_change_here_leaves_the_files_other_slides_as_they_are():
    """whatever they have that this talk does not: their headings, their
    custom shows, a slide the linked file itself shows from a third"""
    got = _follow("""
      theirs.sections={q:{name:'One'},t:{name:'Third',
        link:{deck:'Third',sig:'/',at:1}}};
      theirs.slides[0].sec='q';theirs.slides[0].cuts=['k'];
      theirs.slides[2].sec='t';theirs.slides[2].lk='t';
      theirs.slides[2].annots[0].lock=1;theirs.slides[2].annots[0].lkLock=1;
      theirs.slides[2].annots.push({k:'rect',x:1,y:1,w:2,h:2,lock:1});
      look(false);link.edit=1;
      pres.slides.forEach(function(s){s.annots.forEach(partUnlockAnnot);});
      partNorm();
      var was=JSON.stringify(theirs.slides);
      typed(pres,2,'changed');pres.slides[1].cuts=['mine'];
      out.push(partsWriteBack());
      var now=DECKS.Methods.slides;
      out.push([said(DECKS.Methods),JSON.stringify(now[0])
        ===JSON.stringify(JSON.parse(was)[0]),JSON.stringify(now[2])
        ===JSON.stringify(JSON.parse(was)[2])]);
      /* one of the third's changed here is still the third's there */
      typed(pres,3,'and this');partsWriteBack();
      var s=DECKS.Methods.slides[2];
      out.push([said(DECKS.Methods)[2],s.lk,s.annots.map(function(a){
        return [a.lock,a.lkLock||0];})]);
      out.push([partsWriteBack(),look(false),part()]);""")
    assert got == [
        ["Methods"],
        [["m1", "changed", "m3"], True, True],
        ["and this", "t", [[1, 1], [1, 0]]],
        [[], [], "current"]]


def test_what_was_changed_there_meanwhile_is_not_written_over():
    """the linked file is open in another window: its change comes in here
    first, and both are in the file"""
    got = _follow("""
      typed(theirs,0,'theirs');
      typed(pres,3,'mine');
      out.push([partsWriteBack(),said(DECKS.Methods),said(),part(),KEPT,
        SAID]);
      out.push([partsWriteBack(),look(false),part()]);""", edit=True)
    assert got == [
        [["Methods"], ["theirs", "m2", "mine"],
         ["title", "theirs", "m2", "mine", "questions"], "current", [],
         ["Updated Methods"]],
        [[], [], "current"]]


def test_a_slide_both_changed_is_kept_in_the_files_history():
    got = _follow("""
      typed(theirs,0,'theirs');theirs.slides[1].hide=1;
      typed(pres,1,'mine');
      out.push([partsWriteBack(),said(DECKS.Methods),KEPT,SAID.length,
        SAID[0].indexOf('“Methods” was changed in its own file too')]);""",
                  edit=True)
    assert got == [[["Methods"], ["mine", "m2 (hidden)", "m3"],
                    [["Methods", ["theirs", "m2 (hidden)", "m3"],
                      "before the changes made in “Talk”"]], 1, 0]]


def test_a_question_left_open_writes_nothing_until_something_is_changed():
    """changed in both when the talk is opened: typing on the talk's own
    slides leaves the linked file as it is"""
    got = _follow("""
      typed(theirs,0,'theirs');typed(pres,1,'mine');
      out.push([look(false),part()]);
      typed(pres,0,'my title');
      out.push([partsWriteBack(),said(DECKS.Methods),KEPT.length]);
      typed(pres,2,'and this');
      out.push([partsWriteBack(),said(DECKS.Methods),KEPT.length]);""",
                  edit=True)
    assert got == [[[], "both"], [[], ["theirs", "m2", "m3"], 0],
                   [["Methods"], ["mine", "and this", "m3"], 1]]


def test_not_while_a_show_runs_nor_under_the_words_being_typed():
    """nothing comes in then, so nothing is written there either"""
    got = _follow("""
      var heard=[],box={isContentEditable:true,
        addEventListener:function(n){heard.push(n);}};
      typed(theirs,0,'theirs');typed(pres,3,'mine');
      mode='view';out.push([partsWriteBack(),said(DECKS.Methods),said()[1]]);
      mode='edit';deckEl={contains:function(){return true;}};
      document.activeElement=box;
      /* typing on the slide that is another there */
      cur=1;pres.slides[1].annots[0].x=2;
      typed(theirs,0,'m1');theirs.slides[0].annots[0].x=1;
      theirs.slides.splice(0,1);
      pres.slides[1].annots[0].x=1;
      out.push([partsWriteBack(),said(DECKS.Methods),heard]);
      document.activeElement=null;
      out.push([partsWriteBack(),said(DECKS.Methods),said()]);""",
                  edit=True)
    assert got == [
        [[], ["theirs", "m2", "m3"], "m1"],
        [[], ["m2", "m3"], ["blur"]],
        [["Methods"], ["m2", "mine"], ["title", "m2", "mine", "questions"]]]


def test_a_file_made_without_ids_is_written_to_the_right_slide():
    """its slides are given ids where it is opened, and others in the talk;
    a slide moved here moves there, and the marks know both names"""
    got = _follow("""
      theirs.slides.forEach(function(s,i){s.sid='z'+(i+1);});
      typed(pres,1,'mine');
      pres.slides.splice(1,0,pres.slides.splice(3,1)[0]);
      out.push([partsWriteBack(),said(DECKS.Methods),
        DECKS.Methods.slides.map(function(s){return s.sid;}),
        link.sig.slice(1).split('/').map(function(m){
          return m.split(':')[0];})]);
      typed(DECKS.Methods,2,'theirs');
      out.push([look(false),said()]);""", edit=True)
    assert got == [
        [["Methods"], ["m3", "mine", "m2"], ["z3", "z1", "z2"],
         ["x3,z3", "x1,z1", "x2,z2"]],
        [["Methods"], ["title", "m3", "mine", "theirs", "questions"]]]


def test_a_lock_set_here_goes_to_its_file_and_the_links_own_does_not():
    got = _follow("""
      pres.slides[1].annots[0].lock='pos';
      out.push([partsWriteBack(),DECKS.Methods.slides[0].annots[0].lock]);
      out.push([partsWriteBack(),look(false),part()]);""", edit=True)
    assert got == [[["Methods"], "pos"], [[], [], "current"]]
