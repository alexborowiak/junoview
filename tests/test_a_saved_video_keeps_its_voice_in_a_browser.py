"""A narrated talk saved as a video: each voice starts with its slide.

A recorder counts the pictures from the first picture and the sound from the
first sound, and a page's sound can take seconds to begin after it says it is
running. The editor's sound begins a second and a half late here, so slides
and voices come apart unless the recorder waits for it. The video is played
as a viewer plays it, noting when the slide changes and when the voice does.

Opt-in like every Chromium check (``JUNOVIEW_BROWSER_TESTS=1``).
"""

from __future__ import annotations

import os

import pytest

# the editor's sound: says it is running at once, and begins 1.5 s after it is
# asked to
LATE = """()=>{const Real=window.AudioContext;window.RealSound=Real;
  window.AudioContext=class extends Real{
    constructor(...a){super(...a);super.suspend();}
    get state(){return super.state==='closed'?'closed':'running';}
    resume(){setTimeout(()=>{if(super.state!=='closed') super.resume();},1500);
      return Promise.resolve();}};}"""

# three slides, red, green and blue, each with a tone of its own for a voice
TALK = """()=>{
  const tone=(hz,secs)=>{
    const R=16000,n=R*secs,b=new DataView(new ArrayBuffer(44+n*2)),
      word=(at,w)=>[...w].forEach((c,i)=>b.setUint8(at+i,c.charCodeAt(0)));
    word(0,'RIFF');b.setUint32(4,36+n*2,true);word(8,'WAVEfmt ');
    b.setUint32(16,16,true);b.setUint16(20,1,true);b.setUint16(22,1,true);
    b.setUint32(24,R,true);b.setUint32(28,R*2,true);b.setUint16(32,2,true);
    b.setUint16(34,16,true);word(36,'data');b.setUint32(40,n*2,true);
    for(let i=0;i<n;i++)
      b.setInt16(44+i*2,12000*Math.sin(2*Math.PI*hz*i/R),true);
    let s='';new Uint8Array(b.buffer).forEach(c=>s+=String.fromCharCode(c));
    return 'data:audio/wav;base64,'+btoa(s);};
  [500,1000,2000].forEach((hz,i)=>{
    SemDeckMedia.store['med:t'+i]={src:tone(hz,1.5),type:'audio/wav'};});
  SemDeckImport(JSON.stringify({name:'Voices',slides:
    ['#ff0000','#00ff00','#0000ff'].map((c,i)=>({sid:'s'+i,layout:'blank',
      bg:c,narr:{vkey:'med:t'+i,dur:1.5}}))}),false);}"""

# save it, then play it: [which, when] for every change of slide and of voice
WATCH = """async mime=>{
  const v=await SemDeckVideo({long:320,mime:mime||undefined});
  const e=document.createElement('video');
  e.style.cssText='position:fixed;left:0;top:0;width:320px;z-index:99999';
  document.body.appendChild(e);
  await new Promise((ok,no)=>{e.oncanplaythrough=ok;
    e.onerror=()=>no(new Error('it does not play'));
    e.src=URL.createObjectURL(v.blob);});
  const says=e.duration,ac=new RealSound(),an=ac.createAnalyser();
  an.fftSize=1024;an.smoothingTimeConstant=0;
  const from=ac.createMediaElementSource(e);
  from.connect(an);an.connect(ac.destination);await ac.resume();
  const cv=document.createElement('canvas');cv.width=cv.height=8;
  const g=cv.getContext('2d',{willReadFrequently:true}),
    bins=new Float32Array(an.frequencyBinCount),slides=[],voices=[];
  const note=(list,i)=>{if(i>=0&&(!list.length||list[list.length-1][0]!==i))
    list.push([i,e.currentTime]);};
  const look=()=>{
    g.drawImage(e,0,0,8,8);
    const d=[...g.getImageData(4,4,1,1).data].slice(0,3),top=Math.max(...d);
    note(slides,top>100?d.indexOf(top):-1);
    an.getFloatFrequencyData(bins);
    let k=0;bins.forEach((x,i)=>{if(x>bins[k]) k=i;});
    note(voices,bins[k]<-50?-1:Math.round(Math.log2(
      k*ac.sampleRate/an.fftSize/500)));};
  const every=setInterval(look,15);
  await e.play();
  await new Promise(done=>{e.onended=done;});
  clearInterval(every);
  const end=e.currentTime;e.remove();ac.close();
  return {slides,voices,says,end,told:v.secs};}"""


@pytest.fixture
def pg(out, tmp_path):
    if os.environ.get("JUNOVIEW_BROWSER_TESTS") != "1":
        pytest.skip("set JUNOVIEW_BROWSER_TESTS=1 for the real-browser checks")
    sync_api = pytest.importorskip("playwright.sync_api")
    path = tmp_path / "page.html"
    path.write_text(out, encoding="utf-8")
    with sync_api.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:   # no browser installed for playwright
            pytest.skip(f"Chromium unavailable: {e}")
        ctx = browser.new_context(viewport={"width": 1300, "height": 800})
        ctx.add_init_script(
            "try{localStorage.setItem('plotline-tour','1');"
            "localStorage.setItem('plotline-tour-editor','1');}catch(e){}")
        page = ctx.new_page()
        page.goto(path.as_uri())
        page.wait_for_function("!!window.SemDeckVideo&&!!window.SemDeckMedia")
        try:
            yield page
        finally:
            browser.close()


@pytest.mark.parametrize("mime", ["", "video/webm"])
def test_each_voice_starts_with_its_slide(pg, mime):
    pg.evaluate(TALK)
    pg.wait_for_function("(SemApp.deckState()||{}).name==='Voices'")
    pg.wait_for_timeout(600)
    # a press of the person's own, which lets the page play a sound
    pg.mouse.click(700, 440)
    pg.evaluate(LATE)
    r = pg.evaluate(WATCH, mime)
    assert [i for i, _ in r["slides"]] == [0, 1, 2], r
    assert [i for i, _ in r["voices"]] == [0, 1, 2], r
    for slide in (1, 2):
        seen, heard = r["slides"][slide][1], r["voices"][slide][1]
        assert abs(seen - heard) < 0.4, r
    # the length it gives, in the file and in the message, is the length it
    # runs
    assert abs(r["says"] - r["end"]) < 0.4, r
    assert abs(r["told"] - r["end"]) < 0.4, r
