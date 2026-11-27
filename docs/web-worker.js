/* Parsing runs here so a large notebook cannot block editor input or
   animation. Only stored notebook outputs are read; no cells execute. */
var PYODIDE_BASE='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
var ready=(async function(){
  var packageBytes=fetch('junoview.zip').then(function(r){
    if(!r.ok) throw new Error('Could not load the reader (HTTP '+r.status+')');
    return r.arrayBuffer();
  });
  packageBytes.catch(function(){});
  importScripts(PYODIDE_BASE+'pyodide.js');
  var py=await loadPyodide({indexURL:PYODIDE_BASE});
  py.unpackArchive(await packageBytes,'zip');
  py.runPython('import junoview as sr');
  self.postMessage({type:'ready'});
  return py;
})();
ready.catch(function(e){self.postMessage({type:'fatal',error:String(e.message||e)});});
/* A notebook's pictures do not go through Python. Python only copies a
   figure's base64 into the page (outputs.py, after _b64 keeps the base64
   alphabet), yet every byte of it would cross into Python, be scanned and
   cross back, which is far slower here than in desktop Python. So a
   picture past 4 KB is set aside before Python sees the notebook, a token
   in its place (base64 letters, a fresh nonce each time, so a notebook
   cannot contain it), and put back in the page Python made, cleaned to
   the same alphabet _b64 keeps, so the page is the same. It is cut out of
   the text, never parsed and written out again: a round trip through JSON
   would turn 1.0 into 1 and round a big integer. Only a value of
   "image/png", "image/jpeg" or "image/gif" (one string, or a list of
   them) is taken; a key quoted inside a cell's text has its quotes
   escaped and is not one. */
var IMG_RE=new RegExp('("image/(?:png|jpeg|gif)"\\s*:\\s*)'
  +'("(?:[A-Za-z0-9+/=]|\\\\[nr/])*"'
  +'|\\[\\s*"(?:[A-Za-z0-9+/=]|\\\\[nr/])*"'
  +'(?:\\s*,\\s*"(?:[A-Za-z0-9+/=]|\\\\[nr/])*")*\\s*\\])','g');
function setImagesAside(name,text){
  if(!/\.ipynb$/i.test(name)||text.length<65536) return null;
  var nonce='JVQ'+Math.random().toString(36).slice(2,12)+'N',kept=[];
  var out=text.replace(IMG_RE,function(all,key,val){
    if(val.length<4096) return all;
    var s;
    try{
      var v=JSON.parse(val);
      s=Array.isArray(v)?v.join(''):String(v);
    }catch(e){return all;}
    var tok=nonce+kept.length+'Z';
    kept.push(s.replace(/[^A-Za-z0-9+\/=]/g,''));
    return key+'"'+tok+'"';
  });
  if(!kept.length) return null;
  return {text:out,nonce:nonce,kept:kept};
}
function putImagesBack(html,aside){
  var re=new RegExp(aside.nonce+'(\\d+)Z','g');
  return html.replace(re,function(all,i){
    var s=aside.kept[+i];
    return s===undefined?all:s;
  });
}
var queue=ready;
self.onmessage=function(event){
  var job=event.data;
  /* Python globals belong to exactly one request at a time. A failed
     document must not poison the next request in the queue. */
  queue=queue.catch(function(){return ready;}).then(function(py){
    try{
      /* repoTrace: one step of a trace into a repository's files; its
         request is the JSON in `text`, and nothing else is passed */
      var methods={parse:'web_parse',parseB64:'web_parse_b64',
        importPptx:'web_import_pptx_b64',repoTrace:'web_repo_trace'};
      if(!Object.prototype.hasOwnProperty.call(methods,job.method))
        throw new Error('Unknown reader operation');
      var text=String(job.text);
      var aside=job.method==='parse'?setImagesAside(String(job.name),text):null;
      py.globals.set('_wname',String(job.name));
      py.globals.set('_wtext',aside?aside.text:text);
      py.globals.set('_wtaken',JSON.stringify(job.taken||[]));
      py.globals.set('_wheld',String(job.held||''));
      var args=job.method==='importPptx'?'_wname,_wtext'
        :job.method==='repoTrace'?'_wtext':'_wname,_wtext,_wtaken,_wheld';
      var result=py.runPython('sr.'+methods[job.method]+'('+args+')');
      if(aside) result=putImagesBack(String(result),aside);
      self.postMessage({id:job.id,result:result});
    }catch(e){self.postMessage({id:job.id,error:String(e.message||e)});}
    return py;
  });
  queue.catch(function(){});
};
