/* 53c-code-run.js: running a Python, R or JavaScript code box.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- Running a code box ----
     A Python or JavaScript box (53b) gets Run on its label and on the Code
     tab, and Shift+Enter while typing in it. Its output is drawn inside the
     box and kept with the deck (see "The output, inside the box" below).
     A run is stopped after CB_RUN_LIMIT (CB_PY_LIMIT for Python). A
     presentation's boxes share their variables, Python fetches the packages
     a box imports, and its plots come back as pictures.

     Where it runs. On the viewer's own machine, in the browser, and never on
     this page. Each language has a hidden <iframe sandbox="allow-scripts">
     whose origin is opaque, so code in a deck someone sent you cannot read
     this origin's saved decks, localStorage or IndexedDB. The code itself
     runs in a Web Worker the frame starts (a blob worker starts inside such
     a frame, from a file:// page too, and Pyodide loads in it), so an
     endless loop freezes neither the editor nor the frame, and stopping it
     means removing the frame. Python is Pyodide, the same pinned build the
     web reader parses with (web-worker.js), started once a session on the
     first Python run. What a box imports is fetched inside the same sandbox
     before its run, and input() says it has no keyboard to read from (the
     worker has none, and Pyodide's own answer is a bare OSError).
     JavaScript gets one worker per presentation, kept, with the shared
     variables as its globals, or a fresh one per run when sharing is off. A
     script's top-level `var` and functions stay on the worker's global for
     the next run, which is the point. A worker has no DOM: `document` is not
     defined there, and console output is what shows.

     The worker sources below are functions turned back into text
     (Function.prototype.toString), so they are checked as JavaScript by the
     same gate as the rest of the deck. They must not use anything from this
     closure, because they run in another realm. */
  var CB_RUN_LIMIT=10000,CB_LOAD_LIMIT=120000;
  /* Python's run may import pandas or fit a model, which take seconds in
     the browser, so its limit is longer than JavaScript's */
  var CB_PY_LIMIT=30000;
  /* R has Python's longer limit, and is downloaded as Python is */
  function cbLimit(lang){return lang==='javascript'?CB_RUN_LIMIT:CB_PY_LIMIT;}
  /* A box stopped by its limit is given five minutes from its next run on
     (the stop says so): a long fit can finish, and a loop that never ends
     is still stopped. cbTimedOut holds the runs the limit stopped. */
  var CB_LONG_LIMIT=300000,cbLong=new WeakSet(),cbTimedOut={};
  function cbBig(lang){return lang!=='javascript';}
  var CB_PY_BASE='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
  var CB_R_BASE='https://webr.r-wasm.org/v0.5.9/';
  var CB_RUNS={python:'Python',javascript:'JavaScript',r:'R'};
  /* code that runs (cbExe: Insert > Runnable code) in a language that
     runs; a plain code box never does */
  function cbRunnable(a){return cbExe(a)&&!!CB_RUNS[cbLangOr(a.lang).id];}

  /* Python's side: one function a run. The last line, when it is an
     expression, is shown as its repr, as a notebook does. Output and errors
     go to one buffer, in the order they were written. A traceback starts at
     the box's own lines (this function's frame is dropped) and a
     SyntaxError is shown on its own.
     A run names its namespace, ns: one per presentation, so its boxes share
     variables as a notebook's cells do. An empty ns is a fresh one.
     _jv_reset empties one.
     A run's plots come back as pictures: every matplotlib figure left open
     is drawn to a PNG (the Agg backend, since a worker has no page to draw
     on) and closed, as a notebook's inline backend does. _jv_missing names
     the imports Python cannot find, for the worker to fetch before the
     run. */
  var CB_PY_RUNNER=[
    'import ast, base64, io, json, os, sys, traceback, warnings',
    'os.environ["MPLBACKEND"] = "Agg"',
    /* plt.show() under Agg: "...is non-interactive, and thus cannot be
       shown" (newer matplotlib), "...a non-GUI backend, so cannot show
       the figure" (the matplotlib in Pyodide) -- a notebook shows the
       plot, and so does this, so neither is said */
    'warnings.filterwarnings("ignore", message=".*(non-interactive|cannot show the figure).*")',
    /* pandas 2.2 warns, on its first import, that Pyarrow will be needed by
       pandas 3, which a code box cannot act on; the message starts with a
       newline, so the pattern lets the dot match one (?s) */
    'warnings.filterwarnings("ignore", message="(?s).*Pyarrow will become a required dependency.*")',
    'def _jv_missing(src):',
    '    import importlib.util',
    '    try:',
    '        from pyodide.code import find_imports',
    '        names = find_imports(src)',
    '    except Exception:',
    '        return "[]"',
    '    out = []',
    '    for n in names:',
    '        try:',
    '            if importlib.util.find_spec(n) is None:',
    '                out.append(n)',
    '        except Exception:',
    '            out.append(n)',
    '    return json.dumps(out)',
    'def _jv_figs():',
    '    plt = sys.modules.get("matplotlib.pyplot")',
    '    if plt is None:',
    '        return []',
    '    figs = []',
    '    for num in plt.get_fignums():',
    '        b = io.BytesIO()',
    '        try:',
    '            plt.figure(num).savefig(b, format="png", dpi=110,',
    '                                    bbox_inches="tight")',
    '        except Exception as e:',
    '            print("The plot could not be drawn:", e)',
    '            continue',
    '        data = b.getvalue()',
    '        figs.append({"png": base64.b64encode(data).decode("ascii"),',
    '                     "w": int.from_bytes(data[16:20], "big"),',
    '                     "h": int.from_bytes(data[20:24], "big")})',
    '    plt.close("all")',
    '    return figs',
    /* what is printed, up to a million characters: a loop that prints
       without end meets the time limit, not the end of the memory (which
       takes every shared variable with it). `whole` is for an answer the
       editor itself asked for (48g, 47e): half of one is of no use */
    'class _JvOut(io.StringIO):',
    '    left = 1000000',
    '    def write(self, s):',
    '        if self.left > 0:',
    '            super().write(s[:self.left])',
    '            self.left -= len(s)',
    '        return len(s)',
    '    def whole(self, s):',
    '        super().write(s + chr(10))',
    'class _JvNoInput(Exception):',
    '    pass',
    'def _jv_input(prompt=""):',
    '    raise _JvNoInput()',
    /* Tables, Plotly and the scripts. A pandas table (the last line value,
       or display(df)) comes back as rows of words (the first 50 rows and 15
       columns, each cell cut to 60 characters), drawn as a table in the
       box. A Plotly figure (fig.show(), display(fig) or the last line)
       comes back as its JSON and is drawn to a picture in the runner frame
       (cbRunFrame), so it is kept and exported as a plot is. The .py
       scripts of the presentation are written as modules into a folder on
       the Python path before each run (_jv_mods), so `import helpers` finds
       helpers.py, and a changed script is imported afresh. No comment in
       this array may hold an apostrophe: tests read the lines back by
       their quotes. */
    'sys.dont_write_bytecode = True',
    '_jv_tabs = []',
    '_jv_plots = []',
    'def _jv_cell(x):',
    '    import numbers',
    '    if isinstance(x, numbers.Real) and not isinstance(x, numbers.Integral):',
    '        t = "%.6g" % x',
    '    else:',
    '        t = str(x)',
    '    return t if len(t) <= 60 else t[:57] + "..."',
    'def _jv_table(v):',
    '    mod = getattr(type(v), "__module__", "") or ""',
    '    if not mod.startswith("pandas"):',
    '        return None',
    '    if not hasattr(v, "columns") and hasattr(v, "to_frame"):',
    '        v = v.to_frame()',
    '    if not (hasattr(v, "columns") and hasattr(v, "iloc") and hasattr(v, "shape")):',
    '        return None',
    '    try:',
    '        R, C = v.shape',
    '        sub = v.iloc[:50, :15]',
    '        return {"cols": [_jv_cell(c) for c in sub.columns],',
    '                "idx": [_jv_cell(i) for i in sub.index],',
    '                "rows": [[_jv_cell(x) for x in r]',
    '                         for r in sub.itertuples(index=False, name=None)],',
    '                "R": int(R), "C": int(C)}',
    '    except Exception:',
    '        return None',
    'def _jv_plotly(v):',
    '    mod = getattr(type(v), "__module__", "") or ""',
    '    if not mod.startswith("plotly") or not hasattr(v, "to_json"):',
    '        return False',
    '    try:',
    '        j = v.to_json()',
    '    except Exception as e:',
    '        print("The Plotly figure could not be read:", e)',
    '        return True',
    '    if len(j) > 4000000:',
    '        print("The Plotly figure is too big to draw here (%d MB)." % (len(j) // 1000000))',
    '    elif len(_jv_plots) < 6:',
    '        _jv_plots.append(j)',
    '    return True',
    /* what a plotting call gives back (its lines, its axes) is not said: the
       plot itself is drawn under the code */
    'def _jv_drawn(v):',
    '    if isinstance(v, (list, tuple)):',
    '        return any(_jv_drawn(x) for x in v)',
    '    if type(v).__name__ == "ndarray" and v.dtype == object:',
    '        return any(_jv_drawn(x) for x in v.flat)',
    '    mod = getattr(type(v), "__module__", "") or ""',
    '    if mod.startswith(("matplotlib.colors", "matplotlib.cm")):',
    '        return False',
    '    return mod.startswith(("matplotlib.", "mpl_toolkits.", "xarray.plot."))',
    'def _jv_show_value(v):',
    '    t = _jv_table(v)',
    '    if t is not None:',
    '        if len(_jv_tabs) < 6:',
    '            _jv_tabs.append(t)',
    '        return',
    '    if _jv_plotly(v):',
    '        return',
    '    if (getattr(type(v), "__module__", "") or "").startswith("matplotlib.figure"):',
    '        return',
    '    plt = sys.modules.get("matplotlib.pyplot")',
    '    if plt is not None and plt.get_fignums() and _jv_drawn(v):',
    '        return',
    '    print(repr(v))',
    'def _jv_display(*objs, **kw):',
    '    for o in objs:',
    '        _jv_show_value(o)',
    'def _jv_pio_show(fig, *a, **k):',
    '    _jv_plotly(fig)',
    'def _jv_hook_plotly(src):',
    '    if "plotly" not in sys.modules and "plotly" not in src:',
    '        return',
    '    try:',
    '        import plotly.io as pio',
    '        pio.show = _jv_pio_show',
    '    except Exception:',
    '        pass',
    '_jv_mod_seen = {}',
    '_jv_mod_root = "/jvscripts"',
    'def _jv_mods(js):',
    '    import importlib',
    '    root = _jv_mod_root',
    '    os.makedirs(root, exist_ok=True)',
    '    if root not in sys.path:',
    '        sys.path.insert(0, root)',
    '    want = {}',
    '    for m in json.loads(js):',
    '        want[m["n"]] = m["t"]',
    '    for n in list(_jv_mod_seen):',
    '        if n not in want:',
    '            try:',
    '                os.remove(os.path.join(root, n))',
    '            except OSError:',
    '                pass',
    '            _jv_mod_seen.pop(n, None)',
    '            sys.modules.pop(n[:-3], None)',
    '    changed = False',
    '    for n, t in want.items():',
    '        if _jv_mod_seen.get(n) == t:',
    '            continue',
    '        with open(os.path.join(root, n), "w", encoding="utf-8") as fh:',
    '            fh.write(t)',
    '        _jv_mod_seen[n] = t',
    '        sys.modules.pop(n[:-3], None)',
    '        changed = True',
    '    if changed:',
    '        importlib.invalidate_caches()',
    '_jv_spaces = {}',
    'def _jv_reset(ns):',
    '    _jv_spaces.pop(ns, None)',
    'def _jv_run(src, ns=""):',
    '    del _jv_tabs[:]',
    '    del _jv_plots[:]',
    '    buf = _JvOut()',
    '    old = sys.stdout, sys.stderr',
    '    sys.stdout = sys.stderr = buf',
    '    ok = True',
    '    try:',
    '        tree = ast.parse(src, "<code box>", "exec")',
    '        last = None',
    '        if tree.body and isinstance(tree.body[-1], ast.Expr):',
    '            last = ast.Expression(tree.body.pop().value)',
    '        if ns:',
    '            env = _jv_spaces.setdefault(ns, {"__name__": "__main__"})',
    '        else:',
    '            env = {"__name__": "__main__"}',
    '        env["input"] = _jv_input',
    '        env.setdefault("display", _jv_display)',
    '        _jv_hook_plotly(src)',
    '        exec(compile(tree, "<code box>", "exec"), env)',
    '        if last is not None:',
    '            value = eval(compile(last, "<code box>", "eval"), env)',
    '            if value is not None:',
    '                _jv_show_value(value)',
    '    except _JvNoInput as e:',
    '        ok = False',
    '        line = traceback.extract_tb(e.__traceback__)[-2].lineno',
    '        print("input() cannot ask for an answer in a code box (line %d): "',
    '              "there is no keyboard to read from." % line)',
    '    except SystemExit as e:',
    '        ok = e.code in (None, 0)',
    '        if not ok:',
    '            print("SystemExit:", e.code)',
    '    except BaseException as e:',
    '        ok = False',
    '        tb = None if isinstance(e, SyntaxError) else e.__traceback__.tb_next',
    '        traceback.print_exception(type(e), e, tb)',
    '    figs = []',
    '    try:',
    '        figs = _jv_figs()',
    '    finally:',
    '        sys.stdout, sys.stderr = old',
    '    return json.dumps([ok, buf.getvalue(), figs, _jv_tabs, _jv_plots])',
    ''].join('\n');

  /* the Python worker: Pyodide once, then one run per message, in order */
  function cbPyWorker(BASE,RUNNER){
    var ready=null;
    function boot(){
      if(!ready) ready=(async function(){
        /* through the page (cbFileRelay), so it is kept offline */
        if(self.jvFiles)
          await self.jvFiles.prime([BASE+'pyodide.js',BASE+'pyodide.asm.js']);
        importScripts(BASE+'pyodide.js');
        var py=await loadPyodide({indexURL:BASE});
        /* input() has nobody to ask: say so rather than hang */
        py.setStdin({error:true});
        py.runPython(RUNNER);
        return {py:py,run:py.globals.get('_jv_run'),
          reset:py.globals.get('_jv_reset'),
          mods:py.globals.get('_jv_mods'),
          missing:py.globals.get('_jv_missing')};
      })();
      return ready;
    }
    /* What the code imports is fetched first, before the run (and its time
       limit) starts: Pyodide's own builds of numpy, pandas, matplotlib,
       scipy, scikit-learn and the rest, and then anything still missing from
       PyPI through micropip (seaborn is plain Python and comes that way).
       Each says what it is fetching. A package that cannot be had is
       reported at the head of the output, and the import then fails as
       Python's own ModuleNotFoundError. */
    async function fetchFor(f,job){
      var notes=[];
      function say(t){self.postMessage({id:job.id,type:'status',text:t});}
      try{
        await f.py.loadPackagesFromImports(String(job.src),{
          messageCallback:function(m){if(/^Loading /.test(m)) say(m+'…');},
          errorCallback:function(m){notes.push(String(m));}});
      }catch(err){notes.push(String(err&&err.message||err));}
      /* with no network every package says "Failed to fetch" in a line of
         its own: one plain line says it instead */
      var NET=/failed to fetch|networkerror|load failed|network request failed/i;
      if(notes.some(function(n){return NET.test(n);})){
        notes=notes.filter(function(n){return !NET.test(n);});
        notes.unshift('No internet connection: the packages this code '
          +'imports could not be downloaded. A package works offline once '
          +'it has been used here online.');
      }
      var miss=[];
      try{miss=JSON.parse(f.missing(String(job.src)));}catch(err){}
      if(miss.length){
        say('Installing '+miss.join(', ')+' from PyPI…');
        try{
          await f.py.loadPackage('micropip');
          var mp=f.py.pyimport('micropip');
          for(var i=0;i!==miss.length;i++){
            try{await mp.install(miss[i]);}
            catch(err){
              /* micropip's own words are for programmers: a package with
                 no pure Python build cannot run in a browser at all */
              var em=String(err&&err.message||err);
              notes.push(NET.test(em)
                ?miss[i]+' could not be downloaded: no internet connection.'
                :/wheel|keep_going/i.test(em)
                ?miss[i]+' does not work in the browser: it has no build '
                  +'that runs here.'
                :/metadata|not found|404/i.test(em)
                  ?miss[i]+' was not found on PyPI.'
                  :'Could not install '+miss[i]+': '
                    +em.split('\n').filter(Boolean).pop());
            }
          }
        }catch(err){
          var pe=String(err&&err.message||err);
          notes.push(NET.test(pe)
            ?'Could not reach PyPI: no internet connection.'
            :'Could not reach PyPI: '+pe);
        }
      }
      return notes;
    }
    self.onmessage=function(e){
      var job=e.data;
      if(job&&job.type==='file') return;   /* cbFileRelay's answer */
      /* Restart: that presentation's variables go (nothing to answer) */
      if(job.type==='reset'){
        if(ready) ready.then(function(f){f.reset(String(job.ns||''));},
          function(){});
        return;
      }
      boot().then(function(f){
        /* the data folder's files that changed, in place first */
        var said=[];
        if(job.data){
          try{cbPyData(f.py,job.data);}
          catch(err){
            said.push('The data folder could not be put in place: '
              +String(err&&err.message||err));
          }
        }
        /* the presentation's scripts, as importable modules */
        if(job.mods){
          try{f.mods(JSON.stringify(job.mods));}
          catch(err){
            said.push('The scripts could not be put in place: '
              +String(err&&err.message||err));
          }
        }
        return fetchFor(f,job).then(function(notes){
          return [f,said.concat(notes)];});
      }).then(function(fn){
        var f=fn[0],notes=fn[1];
        self.postMessage({id:job.id,type:'start'});
        var r,t0=Date.now();
        try{r=JSON.parse(f.run(String(job.src),String(job.ns||'')));}
        catch(err){
          /* past _jv_run's own except: the interpreter itself failed (a
             recursion deeper than the browser's stack). It may not run
             again, so the page starts a new one for the next run. */
          self.postMessage({id:job.id,type:'done',ok:false,fatal:true,
            out:'Python stopped: '+String(err&&err.message||err)
              .split('\n').filter(Boolean).pop()});
          return;
        }
        /* the files the run wrote into the data folder, when requested */
        var files=[];
        if(job.dataOut){
          try{files=cbPyDataOut(f.py,job.dataOut.root,t0,job.dataOut.files,
            job.dataOut.bytes);}
          catch(err){files=[];}
        }
        self.postMessage({id:job.id,type:'done',ok:r[0],
          out:(notes.length?notes.join('\n')+'\n':'')+r[1],figs:r[2]||[],
          tabs:r[3]||[],plots:r[4]||[],files:files},
          files.map(function(x){return x.b;}));
      },function(err){
        /* a failed start is kept by this worker: the page starts anew */
        var le=String(err&&err.message||err);
        var off=(self.navigator&&navigator.onLine===false)
          ||/failed to fetch|networkerror|load failed|importScripts/i.test(le);
        self.postMessage({id:job.id,type:'done',ok:false,fatal:true,
          out:off?'Python could not load: no internet connection. '
              +'Python works offline once it has run here online.'
            :'Python could not load: '+le});
      });
    };
  }

  /* ---- R ----
     R runs as webR (R compiled to WebAssembly), pinned at CB_R_BASE and
     fetched the first time an R box runs, inside the same sandbox as
     Python. It is the only extra language that runs in a browser.

     One function per run, as with Python: each top-level expression is
     evaluated in turn and a visible value is printed, as R's console
     does. An error prints "Error in <call> : <message>" and stops the
     run; a warning is printed where it happens. Output and errors are one
     stream, in the order written. Namespaces are environments, one per
     presentation, each a child of the global one so library() reaches
     them all; "" is a fresh one. Plots drawn on R's graphics device come
     back as pictures, as matplotlib's do.
     No backslash or apostrophe may appear in these lines (the tests read
     them as they are). */
  var CB_R_FIG_W=504,CB_R_FIG_H=360;
  var CB_R_RUNNER=[
    '.jv_spaces <- new.env()',
    '.jv_ok <- TRUE',
    '.jv_env <- function(ns) {',
    '  if (!nzchar(ns)) return(new.env(parent = globalenv()))',
    '  if (!exists(ns, envir = .jv_spaces, inherits = FALSE))',
    '    assign(ns, new.env(parent = globalenv()), envir = .jv_spaces)',
    '  get(ns, envir = .jv_spaces, inherits = FALSE)',
    '}',
    '.jv_reset <- function(ns) {',
    '  if (exists(ns, envir = .jv_spaces, inherits = FALSE))',
    '    rm(list = ns, envir = .jv_spaces)',
    '  invisible(NULL)',
    '}',
    '.jv_said <- function(kind, cond) {',
    '  call <- conditionCall(cond)',
    /* stop() on a line of its own was raised in .jv_run's own eval():
       said as R's console says it, with no call */
    '  if (is.call(call) && identical(call[[1L]], quote(eval))) call <- NULL',
    '  at <- if (is.null(call)) ": " else',
    '    paste0(" in ", paste(deparse(call, nlines = 1L), collapse = ""), " : ")',
    '  writeLines(paste0(kind, at, conditionMessage(cond)), stderr())',
    '}',
    '.jv_run <- function(src, ns) {',
    '  .jv_ok <<- TRUE',
    '  env <- .jv_env(ns)',
    '  exprs <- tryCatch(parse(text = src, keep.source = FALSE),',
    '    error = function(e) {',
    '      writeLines(conditionMessage(e), stderr())',
    '      .jv_ok <<- FALSE',
    '      NULL',
    '    })',
    '  for (e in exprs) {',
    '    ok <- withCallingHandlers(',
    '      tryCatch({',
    '        r <- withVisible(eval(e, env))',
    '        if (r$visible) print(r$value)',
    '        TRUE',
    '      }, error = function(err) {',
    '        .jv_said("Error", err)',
    '        FALSE',
    '      }),',
    '      warning = function(w) {',
    '        .jv_said("Warning", w)',
    '        invokeRestart("muffleWarning")',
    '      })',
    '    if (!ok) {',
    '      .jv_ok <<- FALSE',
    '      break',
    '    }',
    '  }',
    '  invisible(NULL)',
    '}',
    '.jv_missing <- function(want) {',
    '  paste(setdiff(want, rownames(installed.packages())), collapse = " ")',
    '}',
    ''].join('\n');

  /* the R worker: webR once, then one run per message, in order */
  function cbRWorker(BASE,RUNNER,FIG_W,FIG_H){
    var ready=null;
    function boot(){
      if(!ready) ready=(async function(){
        /* webR asks whether its own files are on another origin with
           new URL(file, location.origin), and this sandbox's origin is
           the opaque "null" -- no base at all, so it threw. They are on
           another origin; a placeholder origin says so, and webR takes
           its way for that (it fetches its worker's script and starts it
           from a blob). Checked: nothing else in webR reads location
           but a file system kind this never mounts. */
        Object.defineProperty(self,'location',{configurable:true,
          value:{href:'https://junoview.invalid/',
            origin:'https://junoview.invalid'}});
        var m=await import(BASE+'webr.mjs');
        /* PostMessage: the channel that needs no cross-origin isolation
           (the page has none); not interactive, so readline() answers
           at once rather than waiting for a keyboard there is not */
        var R=new m.WebR({baseUrl:BASE,interactive:false,
          channelType:m.ChannelType.PostMessage});
        await R.init();
        await R.evalRVoid(RUNNER);
        return R;
      })();
      return ready;
    }
    function q(s){return JSON.stringify(String(s));}
    /* Fetch what the code loads first, as for Python: a package named by
       library(), require(), requireNamespace() or pkg:: and not installed
       comes from webR's own package repository */
    async function fetchFor(R,job){
      var notes=[],names={},m;
      var src=String(job.src);
      var re=/\b(?:library|require|requireNamespace)\(\s*["']?([A-Za-z][\w.]*)/g;
      while((m=re.exec(src))) names[m[1]]=1;
      var re2=/\b([A-Za-z][\w.]*):::?/g;
      while((m=re2.exec(src))) names[m[1]]=1;
      var want=Object.keys(names);
      if(!want.length) return notes;
      var vec='c('+want.map(q).join(',')+')';
      var miss=String(await R.evalRString('.jv_missing('+vec+')'))
        .split(' ').filter(Boolean);
      if(!miss.length) return notes;
      self.postMessage({id:job.id,type:'status',
        text:'Installing '+miss.join(', ')+' for R…'});
      try{await R.installPackages(miss,{quiet:true});}
      catch(err){notes.push('Could not install '+miss.join(', ')+': '
        +String(err&&err.message||err));}
      var left=String(await R.evalRString('.jv_missing(c('
        +miss.map(q).join(',')+'))')).split(' ').filter(Boolean);
      left.forEach(function(n){
        notes.push('Could not install '+n+': it is not in the webR '
          +'package repository.');});
      return notes;
    }
    /* a plot, from the bitmap R drew to a PNG the page keeps */
    async function png(b){
      var c=new OffscreenCanvas(b.width,b.height);
      c.getContext('bitmaprenderer').transferFromImageBitmap(b);
      var u=new Uint8Array(await (await c.convertToBlob({type:'image/png'}))
        .arrayBuffer()),s='';
      for(var i=0;i<u.length;i+=0x8000)
        s+=String.fromCharCode.apply(null,u.subarray(i,i+0x8000));
      return {png:btoa(s),w:c.width,h:c.height};
    }
    async function run(R,job){
      var sh=await new R.Shelter();
      try{
        var res=await sh.captureR('.jv_run('+q(job.src)+','+q(job.ns||'')+')',{
          captureConditions:false,throwJsException:false,
          /* on white paper, as matplotlib draws: the device's own
             transparent ground leaves black axes on a dark slide */
          captureGraphics:{width:FIG_W,height:FIG_H,bg:'white'}});
        var out=res.output.filter(function(o){
          return o.type==='stdout'||o.type==='stderr';
        }).map(function(o){return String(o.data)+'\n';}).join('');
        var figs=[];
        for(var i=0;i!==res.images.length;i++) figs.push(await png(res.images[i]));
        return {ok:await R.evalRBoolean('.jv_ok'),out:out,figs:figs};
      } finally {await sh.purge();}
    }
    self.onmessage=function(e){
      var job=e.data;
      /* Restart: that presentation's variables go (nothing to answer) */
      if(job.type==='reset'){
        if(ready) ready.then(function(R){
          return R.evalRVoid('.jv_reset('+q(job.ns||'')+')');
        }).catch(function(){});
        return;
      }
      boot().then(function(R){
        return fetchFor(R,job).then(function(notes){return [R,notes];});
      }).then(function(rn){
        self.postMessage({id:job.id,type:'start'});
        return run(rn[0],job).then(function(r){
          self.postMessage({id:job.id,type:'done',ok:r.ok,
            out:(rn[1].length?rn[1].join('\n')+'\n':'')+r.out,figs:r.figs});
        },function(err){
          /* past .jv_run's own handlers: R itself failed, and the page
             starts a new one for the next run */
          self.postMessage({id:job.id,type:'done',ok:false,fatal:true,
            out:'R stopped: '+String(err&&err.message||err)});
        });
      },function(err){
        /* a failed start is kept by this worker (its import too), so the
           page throws the runner away and the next run starts afresh */
        var le=String(err&&err.message||err);
        var off=(self.navigator&&navigator.onLine===false)
          ||/failed to fetch|networkerror|load failed|importScripts|dynamically imported/i
            .test(le);
        self.postMessage({id:job.id,type:'done',ok:false,fatal:true,
          out:off?'R could not load: no internet connection. '
              +'R is downloaded each session, so it needs one.'
            :'R could not load: '+le});
      });
    };
  }

  /* JavaScript's side: a value as the console would write it -- a
     string bare at the top and quoted inside, an object's own keys, a
     cycle named rather than followed, a long array cut short */
  function cbJsShow(v,depth,seen){
    depth=depth||0;seen=seen||[];
    var t=typeof v;
    if(t==='string') return depth?JSON.stringify(v):v;
    if(t==='bigint') return String(v)+'n';
    if(t==='symbol') return v.toString();
    if(t==='function') return '[Function'+(v.name?': '+v.name:' (anonymous)')+']';
    if(v===null||t!=='object') return Object.is(v,-0)?'-0':String(v);
    if(v instanceof Error) return cbJsErr(v);
    if(seen.indexOf(v)>=0) return '[Circular]';
    if(v instanceof Date) return isNaN(v)?'Invalid Date':v.toISOString();
    if(v instanceof RegExp) return String(v);
    if(depth>3) return Array.isArray(v)?'[Array]':'[Object]';
    seen=seen.concat([v]);
    function sub(x){return cbJsShow(x,depth+1,seen);}
    function cut(list,n){
      return list.slice(0,100).join(', ')+(n>100?', \u2026 '+(n-100)+' more':'');}
    if(Array.isArray(v))
      return '['+cut(v.slice(0,100).map(sub),v.length)+']';
    if(v instanceof Map){
      var m=[];v.forEach(function(x,k){if(m.length<100) m.push(sub(k)+' => '+sub(x));});
      return 'Map('+v.size+') {'+cut(m,v.size)+'}';
    }
    if(v instanceof Set){
      var s=[];v.forEach(function(x){if(s.length<100) s.push(sub(x));});
      return 'Set('+v.size+') {'+cut(s,v.size)+'}';
    }
    var ctor=v.constructor&&v.constructor.name,ks=Object.keys(v);
    var body=cut(ks.slice(0,100).map(function(k){
      return (/^[A-Za-z_$][\w$]*$/.test(k)?k:JSON.stringify(k))+': '+sub(v[k]);
    }),ks.length);
    return (ctor&&ctor!=='Object'?ctor+' ':'')+(body?'{ '+body+' }':'{}');
  }
  /* an error, with the box's line when the stack names one: code run by
     eval is "<anonymous>:line:column" in V8's stack */
  function cbJsErr(e){
    if(!(e instanceof Error)) return 'Uncaught '+cbJsShow(e,0);
    var m=/<anonymous>:(\d+):\d+\)/.exec(String(e.stack||''));
    return (e.name||'Error')+': '+e.message+(m?' (line '+m[1]+')':'');
  }
  /* one run: the console caught, the script evaluated globally (its last
     expression is the result, as in a console), a promise waited for.
     done(ok,text) is called once. */
  function cbJsCore(src,con,done){
    var out=[],ok=true,result;
    function say(args){
      out.push(Array.prototype.map.call(args,function(x){
        return cbJsShow(x,0);}).join(' '));
    }
    ['log','info','debug','warn','error','trace','dir'].forEach(function(k){
      con[k]=function(){say(arguments);};
    });
    con.table=function(x){say([x]);};
    try{result=(0,eval)(String(src));}
    catch(e){ok=false;out.push(cbJsErr(e));}
    Promise.resolve(ok?result:undefined).then(function(v){
      if(ok&&v!==undefined) out.push(cbJsShow(v,0));
    },function(e){ok=false;out.push(cbJsErr(e));}).then(function(){
      done(ok,out.join('\n')+(out.length?'\n':''));
    });
  }
  /* A shared run keeps its names. A script evaluated globally leaves its
     `var`s and functions on the worker for the next box, but a top-level
     `let`, `const` or `class` is gone after that evaluation. So, as in a
     browser console, a line that starts with one at the left margin (the
     top level) declares a `var` instead. Indented lines are left alone. */
  function cbJsHoist(src){
    return String(src).split('\n').map(function(l){
      var m=/^class\s+([A-Za-z_$][\w$]*)/.exec(l);
      if(m) return 'var '+m[1]+' = '+l;
      return l.replace(/^(let|const)(\s)/,'var$2');
    }).join('\n');
  }
  function cbJsWorker(){
    self.onmessage=function(e){
      var job=e.data;
      self.postMessage({id:job.id,type:'start'});
      cbJsCore(job.ns?cbJsHoist(job.src):job.src,self.console,function(ok,out){
        self.postMessage({id:job.id,type:'done',ok:ok,out:out});
      });
    };
  }
  /* ---- Data folder ----
     A presentation's Python code can read the files in a folder on this
     computer, linked from Code > Data folder. Nothing is copied into the
     presentation: it keeps the folder's name and an id (pres.cbDir =
     {id, name}), and the browser keeps the link itself (a
     FileSystemDirectoryHandle in IndexedDB under 'cbdir:'+id).

     The code runs in an opaque-origin sandbox that cannot be handed the
     folder, so this page reads it before every Python run and sends the
     files that changed since the runner last had them (size and modified
     time; cbDataDiff). They are written under CB_DATA_ROOT in Python's
     in-memory file system, which is the working directory, so
     open("sales.csv") and pd.read_csv("data/sales.csv") read the folder's
     files, re-read on each run. What the code writes stays in memory for
     the session. */
  var CB_DATA_ROOT='/data',CB_DATA_HOME='/home/pyodide';
  var CB_DATA_MAX_FILES=2000,CB_DATA_MAX_BYTES=500*1024*1024;
  /* a folder's own clutter is never read: version control, hidden
     files, environments and caches */
  function cbDataSkip(p){
    return String(p).split('/').some(function(n){
      return /^\./.test(n)||n==='__pycache__'||n==='node_modules';});
  }
  /* what the runner needs now: list [{p, size, mod}] against seen {p:
     sig}, what it was last sent (null: nothing, so everything goes and
     the folder starts clean). {reset, put:[p], del:[p], seen} */
  function cbDataDiff(seen,list){
    var has=Object.prototype.hasOwnProperty;
    var reset=!seen,now={},put=[],del=[];
    list.forEach(function(f){
      var sig=(+f.size||0)+':'+(+f.mod||0);
      now[f.p]=sig;
      if(reset||!has.call(seen,f.p)||seen[f.p]!==sig) put.push(f.p);
    });
    if(!reset) Object.keys(seen).forEach(function(p){
      if(!has.call(now,p)) del.push(p);});
    return {reset:reset,put:put,del:del,seen:now};
  }
  /* the cap: the first files up to CB_DATA_MAX_FILES and _BYTES, in
     path order. {list, cut} -- cut, how many were left out */
  function cbDataCap(list){
    var out=[],bytes=0;
    list.slice().sort(function(a,b){return a.p<b.p?-1:a.p>b.p?1:0;})
      .forEach(function(f){
        if(out.length>=CB_DATA_MAX_FILES||bytes+(+f.size||0)>CB_DATA_MAX_BYTES)
          return;
        bytes+=+f.size||0;out.push(f);
      });
    return {list:out,cut:list.length-out.length};
  }
  /* In the worker (turned into text with the Python worker): d = {root,
     reset, put:[{p, b}], del:[p]}, or {off} when the folder is unlinked */
  function cbPyData(py,d){
    var FS=py.FS;
    function gone(p){
      var st;
      try{st=FS.stat(p);}catch(e){return;}
      if(FS.isDir(st.mode)){
        FS.readdir(p).forEach(function(n){
          if(n!=='.'&&n!=='..') gone(p+'/'+n);});
        FS.rmdir(p);
      } else FS.unlink(p);
    }
    var root=d.root||'/data';
    if(d.reset||d.off){FS.chdir(d.home||'/');gone(root);}
    if(d.off) return;
    FS.mkdirTree(root);
    (d.del||[]).forEach(function(p){try{FS.unlink(root+'/'+p);}catch(e){}});
    (d.put||[]).forEach(function(f){
      var at=root+'/'+f.p;
      FS.mkdirTree(at.slice(0,at.lastIndexOf('/')));
      FS.writeFile(at,new Uint8Array(f.b));
    });
    /* the working directory is the folder, as a notebook's is its own */
    if(d.reset) FS.chdir(root);
  }

  /* ---- Saving what the code writes into the folder ----
     Optional. Code > Data folder has the tick "Save what the code writes
     into this folder". It is kept on this computer for that link, never
     in the presentation, so a deck from someone else cannot turn it on,
     and clicking it asks the browser for permission to write. When it is
     on, after each Python run the files under the folder that the run
     made or changed come back from the runner and are written into the
     folder on disk under the same names, and the output says which.
     Nothing is ever deleted from disk, a hidden name is never written,
     and a run sends back at most CB_DATA_OUT_FILES files and
     CB_DATA_OUT_BYTES bytes. In the worker (turned into text with the
     Python worker) the result is [{p, b}]. */
  var CB_DATA_OUT_FILES=200,CB_DATA_OUT_BYTES=100*1024*1024;
  function cbPyDataOut(py,root,t0,maxFiles,maxBytes){
    var FS=py.FS,out=[],bytes=0;
    function walk(dir,pre){
      var names;
      try{names=FS.readdir(dir);}catch(e){return;}
      names.forEach(function(n){
        if(n==='.'||n==='..'||out.length>=maxFiles) return;
        if(/^\./.test(n)||n==='__pycache__') return;
        var p=dir+'/'+n,st;
        try{st=FS.stat(p);}catch(e){return;}
        if(FS.isDir(st.mode)){walk(p,pre+n+'/');return;}
        if(+st.mtime<t0||bytes+st.size>maxBytes) return;
        var data=FS.readFile(p);
        bytes+=data.length;
        out.push({p:pre+n,b:data.buffer.slice(data.byteOffset,
          data.byteOffset+data.length)});
      });
    }
    walk(root,'');
    return out;
  }

  /* ---- Python's files come through the page ----
     The web build's service worker keeps Pyodide for offline use, but the
     runner's frame is sandboxed with an opaque origin, so no service
     worker controls it: its fetches would go to the network every time
     and Python could not start offline. So the worker does not fetch
     Python's files itself. Its fetch and importScripts are wrapped
     (cbFileRelay, below, runs in the worker before Pyodide does): a file
     under the pinned Pyodide address is requested from the frame, the
     frame asks the page, and the page fetches it through its service
     worker and hands the bytes back. If the page cannot get the file,
     the frame's own fetch is used.
     Only the Pyodide address is relayed (cbFileOk), so code in a deck
     cannot use the page to fetch anything else. PyPI (micropip) is not
     relayed because it needs the network anyway. R is not relayed
     either: webR starts a worker of its own that reads its files with
     synchronous requests, so R needs the network once per session. */
  function cbFileRelay(BASES){
    var n=0,wait={},blobs={};
    var netFetch=self.fetch.bind(self);
    var netImport=self.importScripts.bind(self);
    function ours(u){
      u=String(u);
      for(var i=0;i!==BASES.length;i++) if(u.indexOf(BASES[i])===0) return true;
      return false;
    }
    self.addEventListener('message',function(e){
      var d=e.data;
      if(!d||d.type!=='file'||!wait[d.rid]) return;
      var w=wait[d.rid];delete wait[d.rid];
      if(d.ok) w.res(d); else w.rej(new Error(String(d.err||'not fetched')));
    });
    function ask(u){
      return new Promise(function(res,rej){
        var rid=++n;wait[rid]={res:res,rej:rej};
        self.postMessage({type:'file',rid:rid,url:String(u)});
      });
    }
    self.fetch=function(input,init){
      var u=typeof input==='string'?input:(input&&input.url)||String(input);
      var m=String((init&&init.method)||(input&&input.method)||'GET');
      if(!ours(u)||m.toUpperCase()!=='GET') return netFetch(input,init);
      return ask(u).then(function(d){
        return new Response(d.body,{status:200,
          headers:d.ct?{'Content-Type':d.ct}:{}});
      },function(){return netFetch(input,init);});
    };
    /* importScripts cannot wait for an answer, so a script it will be
       asked for is fetched first (prime) and handed to it as a blob */
    self.importScripts=function(){
      var a=Array.prototype.map.call(arguments,function(u){
        return blobs[u]||u;});
      return netImport.apply(self,a);
    };
    self.jvFiles={prime:function(list){
      return Promise.all(list.map(function(u){
        if(blobs[u]||!ours(u)) return null;
        return ask(u).then(function(d){
          blobs[u]=URL.createObjectURL(new Blob([d.body],
            {type:'text/javascript'}));
        },function(){});
      }));
    }};
  }
  /* On the page: allow only a file under the pinned Pyodide address, as
     the address resolves (no climbing out of it with ".."), with nothing
     after the file's name */
  function cbFileOk(u){
    var h;
    try{h=new URL(String(u)).href;}catch(e){return false;}
    if(h===CB_PLOTLY) return true;
    return h.indexOf(CB_PY_BASE)===0&&h.length>CB_PY_BASE.length
      &&!/[?#]/.test(h);
  }
  /* the Plotly build the web reader pins (app.js; sw.js precaches it) */
  var CB_PLOTLY='https://cdn.plot.ly/plotly-2.35.2.min.js';
  /* fetch it for the frame and hand the bytes back (handed over, not
     copied: pyodide.asm.wasm is 8 MB) */
  function cbFileFor(R,m){
    function reply(o,tr){
      var w=R.frame&&R.frame.contentWindow;
      if(!w) return;
      o.type='file';o.rid=m.rid;o.key=m.key;
      w.postMessage(o,'*',tr||[]);
    }
    if(!cbFileOk(m.url)){reply({ok:false,err:'not a Python file'});return;}
    fetch(String(m.url),{mode:'cors',credentials:'omit'}).then(function(res){
      if(!res.ok) throw new Error('HTTP '+res.status);
      /* its content type as `ct`: `type` is the message's own kind */
      var ct=res.headers.get('Content-Type')||'';
      return res.arrayBuffer().then(function(b){
        reply({ok:true,body:b,ct:ct},[b]);});
    }).catch(function(e){reply({ok:false,err:String(e&&e.message||e)});});
  }

  function cbWorkerSrc(lang){
    if(lang==='python')
      return '('+cbFileRelay+')('+JSON.stringify([CB_PY_BASE])+');\n'
        +cbPyData+'\n'+cbPyDataOut+'\n('+cbPyWorker+')('
        +JSON.stringify(CB_PY_BASE)+','
        +JSON.stringify(CB_PY_RUNNER)+');';
    if(lang==='r')
      return '('+cbRWorker+')('+JSON.stringify(CB_R_BASE)+','
        +JSON.stringify(CB_R_RUNNER)+','+CB_R_FIG_W+','+CB_R_FIG_H+');';
    return [cbJsShow,cbJsErr,cbJsCore,cbJsHoist].join('\n')
      +'\n('+cbJsWorker+')();';
  }

  /* The frame's side: start a worker, hand it the job, hand back what it
     says. Python has one worker, its namespaces inside it. JavaScript
     (PER_NS) has a worker a namespace, kept -- its globals are the
     shared variables -- and a fresh one, ended after it, for a run that
     shares nothing. A reset ends a namespace: JavaScript's worker goes,
     Python is told to forget it. */
  function cbRunFrame(SRC,PER_NS,PLOTLY){
    var url=URL.createObjectURL(new Blob([SRC],{type:'text/javascript'}));
    var ws={},now={};
    function tell(m){parent.postMessage(m,'*');}
    /* A Plotly figure is drawn here and kept as a picture. Its JSON came
       from the code, so it is drawn in this sandbox, never on the page.
       Plotly is requested from the page (through the same relay as
       Python's files, so it is cached for offline use), and each figure
       becomes a PNG at its own size, added to the run's plots. */
    var plq=null,frid=0,fwait={};
    function plotlyLoad(){
      if(plq) return plq;
      plq=new Promise(function(res,rej){
        function inject(src,next){
          var s=document.createElement('script');
          s.src=src;
          s.onload=function(){
            if(self.Plotly) res(self.Plotly);
            else rej(new Error('Plotly did not start'));
          };
          s.onerror=function(){
            if(next) inject(next,null);
            else rej(new Error('Plotly could not be loaded'));
          };
          (document.head||document.documentElement).appendChild(s);
        }
        var rid='pl'+(++frid);
        fwait[rid]=function(d){
          if(d.ok) inject(URL.createObjectURL(new Blob([d.body],
            {type:'text/javascript'})),PLOTLY);
          else inject(PLOTLY,null);
        };
        tell({type:'file',rid:rid,url:PLOTLY,key:'frame'});
      });
      plq.then(null,function(){plq=null;});
      return plq;
    }
    function plotsDrawn(m){
      var ps=Array.isArray(m.plots)?m.plots:[];
      delete m.plots;
      if(!ps.length) return Promise.resolve(m);
      m.figs=Array.isArray(m.figs)?m.figs:[];
      return plotlyLoad().then(function(P){
        return ps.reduce(function(chain,j){
          return chain.then(function(){
            var fig;
            try{fig=JSON.parse(j);}catch(e){return null;}
            var L=fig.layout||{},w=+L.width||720,h=+L.height||450,sc=1.5;
            return P.toImage({data:fig.data||[],layout:L},
              {format:'png',width:w,height:h,scale:sc}).then(function(u){
                var b=String(u).split(',')[1]||'';
                if(b) m.figs.push({png:b,w:Math.round(w*sc),h:Math.round(h*sc)});
              });
          });
        },Promise.resolve());
      }).then(function(){return m;},function(err){
        m.out=String(m.out||'')+'The Plotly figure could not be drawn: '
          +String(err&&err.message||err)+'\n';
        return m;
      });
    }
    function end(key){
      if(ws[key]&&key.indexOf('tmp:')===0){ws[key].terminate();delete ws[key];}
    }
    addEventListener('message',function(e){
      if(e.source!==parent) return;
      var job=e.data;
      /* the page's answer to a worker's file request */
      if(job.type==='file'){
        /* or to this frame's own request, for Plotly */
        if(job.key==='frame'){
          var fw=fwait[job.rid];delete fwait[job.rid];
          if(fw) fw(job);
          return;
        }
        if(ws[job.key]) ws[job.key].postMessage(job,job.body?[job.body]:[]);
        return;
      }
      if(job.type==='reset'){
        if(!PER_NS){if(ws.py) ws.py.postMessage(job);}
        else if(ws['ns:'+job.ns]){
          ws['ns:'+job.ns].terminate();delete ws['ns:'+job.ns];}
        return;
      }
      var key=!PER_NS?'py':(job.ns?'ns:'+job.ns:'tmp:'+job.id);
      if(!ws[key]){
        var w;
        try{w=new Worker(url);}
        catch(err){
          tell({id:job.id,type:'done',ok:false,
            out:'This browser could not start the code: '
              +String(err&&err.message||err)});
          return;
        }
        ws[key]=w;
        w.onmessage=function(ev){
          /* a file the worker asks the page for, identified by worker */
          if(ev.data&&ev.data.type==='file'){
            tell({type:'file',rid:ev.data.rid,url:ev.data.url,key:key});
            return;
          }
          if(ev.data.type==='start') now[key]=ev.data.id;
          /* a run that left Plotly figures has them drawn first */
          if(ev.data.type==='done'&&ev.data.plots&&ev.data.plots.length){
            plotsDrawn(ev.data).then(function(m){tell(m);end(key);});
            return;
          }
          tell(ev.data);
          if(ev.data.type==='done') end(key);
        };
        /* an error nothing caught, as a timer's callback throwing: the
           run it belongs to is the one started last */
        w.onerror=function(ev){
          ev.preventDefault();
          tell({id:now[key],type:'done',ok:false,
            out:String(ev.message||'The code stopped with an error')});
          end(key);
        };
      }
      /* a data folder's bytes are transferred, not copied */
      ws[key].postMessage(job,(job.data&&job.data.put||[]).map(function(f){
        return f.b;}));
    });
    tell({type:'frame'});
  }

  /* ---- The runners on this page ----
     One hidden frame per language, made on its first run and kept for
     the session (Python's start-up is the slow part). A run that passes
     the time limit has its frame removed, which ends its worker however
     busy it is, and the next run makes a new one. The limit counts from
     the worker starting the run, not from the Python download. */
  var cbRunners={},cbRunSerial=0;
  function cbRunnerFor(lang){
    if(cbRunners[lang]) return cbRunners[lang];
    var f=document.createElement('iframe');
    f.setAttribute('sandbox','allow-scripts');
    f.setAttribute('aria-hidden','true');f.tabIndex=-1;
    f.title=CB_RUNS[lang]+' runner';
    f.style.cssText='position:fixed;width:0;height:0;border:0;'
      +'visibility:hidden;pointer-events:none;';
    /* the frame's own page is one script: a closing script tag inside
       the worker's text it carries would end it early, so no "<" goes
       into that string bare (cbRunFrame itself has none) */
    var src='('+cbRunFrame+')('+JSON.stringify(cbWorkerSrc(lang))
      .replace(/</g,'\\u003c')+','+(lang==='javascript')+','
      +JSON.stringify(CB_PLOTLY)+');';
    f.srcdoc='<!doctype html><meta charset="utf-8"><script>'+src
      +'<\/script>';
    var R={lang:lang,frame:f,jobs:{},up:false,queue:[],line:{}};
    R.listen=function(e){
      if(e.source!==f.contentWindow) return;
      var m=e.data||{};
      if(m.type==='file'){cbFileFor(R,m);return;}
      if(m.type==='frame'){
        R.up=true;
        R.queue.splice(0).forEach(function(q){
          f.contentWindow.postMessage(q[0],'*',q[1]);});
        return;
      }
      var J=R.jobs[m.id]; if(!J) return;
      if(m.type==='start'){
        clearTimeout(J.timer);J.t0=Date.now();
        var lim=J.limit||cbLimit(R.lang);
        J.timer=setTimeout(function(){
          cbTimedOut[J.id]=1;
          cbRunnerStop(R,J.id,J.limit?'Stopped after five minutes: the code '
            +'was still running.':'Stopped after '+(lim/1000)+' seconds: the '
            +'code was still running. Run it again to give it five minutes.');
        },lim);
        if(J.onStart) J.onStart();
      } else if(m.type==='status'){
        /* a package is being fetched: say so in the box and restart the
           wait for the run to start, so a slow download is not mistaken
           for a hang */
        if(!J.t0){
          clearTimeout(J.timer);
          J.timer=setTimeout(function(){
            cbRunnerStop(R,J.id,'Fetching the packages took too long: '
              +'check the connection and run again.');
          },CB_LOAD_LIMIT);
        }
        if(J.onStatus) J.onStatus(String(m.text||''));
      } else if(m.type==='done'){
        clearTimeout(J.timer);delete R.jobs[m.id];
        J.resolve({ok:!!m.ok,
          out:cbPrinted((J.note?J.note+'\n':'')+String(m.out||'')),
          figs:Array.isArray(m.figs)?m.figs:[],
          tabs:Array.isArray(m.tabs)?m.tabs:[],
          files:Array.isArray(m.files)?m.files:[],
          ms:J.t0?Date.now()-J.t0:0});
        if(m.fatal) cbRunnerStop(R,m.id,'');
      }
    };
    window.addEventListener('message',R.listen);
    document.body.appendChild(f);
    cbRunners[lang]=R;
    return R;
  }
  /* Printed text as a terminal leaves it, as the notebook reader keeps it
     (_printed in outputs.py): colour codes go, what follows a carriage
     return is written over the start of its line, and a backspace takes out
     what is before it, so a progress bar is the one line it ended as.
     Pure. */
  function cbPrinted(t){
    function bare(s){
      return s.replace(
        /\x1b\[[0-9;?]*[ -\/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g,'');
    }
    t=String(t);
    if(t.indexOf('\r')<0&&t.indexOf('\b')<0) return bare(t);
    return t.replace(/\r\n/g,'\n').split('\n').map(function(line){
      var parts=line.split(/(\x1b\[2K\r|\r(?:\x1b\[[02]?K)?|\x08)/),
        shown=[],at=0;
      parts.forEach(function(p,i){
        if(i%2===0) Array.from(bare(p)).forEach(function(ch){shown[at++]=ch;});
        else if(p==='\b'){
          if(at&&at===shown.length) shown.pop();
          at=Math.max(0,at-1);
        } else {
          at=0;
          if(p.indexOf('K')>=0) shown=[];
        }
      });
      var whole=shown.join('');
      return parts.length>1?whole.replace(/\s+$/,''):whole;
    }).join('\n');
  }
  /* end a runner: its frame is removed and every run it had is answered.
     Shared variables go with it, and a stopped run says so. A run that is
     still waiting for its turn is answered alone, and the rest go on. */
  function cbRunnerStop(R,id,why){
    var W=R.jobs[id];
    if(W&&!W.sent){
      delete R.jobs[id];
      W.resolve({ok:false,stopped:true,ms:0,out:why});
      return;
    }
    window.removeEventListener('message',R.listen);
    R.frame.remove();
    if(cbRunners[R.lang]===R) delete cbRunners[R.lang];
    var shared=false;
    Object.keys(R.jobs).forEach(function(k){if(R.jobs[k].ns) shared=true;});
    var lost=shared?' '+CB_RUNS[R.lang]+'’s shared variables were '
      +'cleared with it.':'';
    Object.keys(R.jobs).forEach(function(k){
      var J=R.jobs[k];clearTimeout(J.timer);
      J.resolve({ok:false,stopped:true,ms:J.t0?Date.now()-J.t0:0,
        out:(+k===id?why:'Stopped with an earlier run.')+lost});
    });
    R.jobs={};
  }
  /* post a message to the runner's frame, now or once it is up; tr lists
     the buffers transferred with it */
  function cbPost(R,m,tr){
    if(R.up) R.frame.contentWindow.postMessage(m,'*',tr||[]);
    else R.queue.push([m,tr||[]]);
  }
  /* run src as lang in the namespace ns ('' is a fresh one): {id, done},
     done resolving {ok, out, figs, ms, stopped?} and never rejecting.
     onStatus hears what is being fetched. prep(R, J), when given, is
     waited for first and returns the job's data (or null).
     Runs take turns, in the order they were requested, one line for each
     worker (JavaScript has one a presentation, or one a run with sharing
     off): a run is sent when the one before it has been answered. So a
     waiting run can be stopped on its own, and its time to start counts
     from its turn. */
  function cbRunCode(lang,src,onStart,ns,onStatus,prep){
    var R=cbRunnerFor(lang),id=++cbRunSerial;
    var key=lang==='javascript'?ns||'run '+id:'';
    return {id:id,done:new Promise(function(resolve){
      var over,ended=new Promise(function(r){over=r;});
      var J={id:id,onStart:onStart,onStatus:onStatus,t0:0,ns:ns||'',
        line:key,sent:false,dir:pres&&pres.cbDir,
        resolve:function(r){over();resolve(r);}};
      var waits=Object.keys(R.jobs).some(function(k){
        return R.jobs[k].line===key;});
      R.jobs[id]=J;
      var job={id:id,src:String(src),ns:ns||''};
      if(lang==='python') job.mods=cbPyMods();
      /* and whether to send back what it writes in the data folder */
      if(lang==='python'&&pres&&pres.cbDir&&cbDataSaveOn(pres.cbDir))
        job.dataOut={root:CB_DATA_ROOT,files:CB_DATA_OUT_FILES,
          bytes:CB_DATA_OUT_BYTES};
      var line=(R.line[key]||Promise.resolve()).then(function(){
        if(!R.jobs[id]) return null;
        J.sent=true;
        if(waits&&onStatus) onStatus('');
        /* the frame or Python never coming up is a stop too */
        J.timer=setTimeout(function(){
          cbRunnerStop(R,id,CB_RUNS[lang]+' did not start: '
            +(lang==='python'?'it is downloaded the first time (about 7 MB); '
              +'check the connection and run again.'
              :lang==='r'?'it is downloaded the first time (about 30 MB); '
              +'check the connection and run again.':'run again.'));
        },cbBig(lang)?CB_LOAD_LIMIT:CB_RUN_LIMIT);
        return prep?prep(R,J):null;
      }).then(null,function(){return null;}).then(function(data){
        if(!R.jobs[id]) return null;   /* stopped while the folder was read */
        if(data) job.data=data;
        cbPost(R,job,data&&data.put?data.put.map(function(f){return f.b;}):[]);
        return ended;
      });
      if(key.indexOf('run ')!==0) R.line[key]=line;
      /* said once the caller has its box in hand; a runner still starting
         says that instead */
      if(waits&&R.warm&&onStatus) Promise.resolve().then(function(){
        if(!J.sent&&R.jobs[id]) onStatus('Waiting its turn\u2026');});
    })};
  }
  /* the presentation's Python scripts whose names can be imported
     (helpers.py, not "helpers (2).py"), as {n, t} for _jv_mods */
  function cbPyMods(){
    if(typeof scrList!=='function') return [];
    return scrList().filter(function(sc){
      return sc&&/^[A-Za-z_][A-Za-z0-9_]*\.py$/.test(String(sc.name||''));
    }).map(function(sc){return {n:String(sc.name),t:String(sc.text||'')};});
  }
  /* ---- Shared variables ----
     A presentation's code boxes share their variables, one set for Python
     and one for JavaScript, as a notebook's cells do: run the box that
     sets x and the next box can read x. They live only in the running
     worker, so they are never saved and are gone after a reload, a
     Restart or a stop. pres.cbIso=1 (Share variables off) puts every run
     in a fresh namespace. */
  function cbNs(){
    var nm=String((pres&&pres.name)||'');
    return (pres&&pres.cbIso)?'':'deck:'+(cbNsNames[nm]||nm);
  }
  /* a renamed presentation keeps its variables, and the runs still going
     are its own: they are held under the first name it had here */
  var cbNsNames={},cbNsN=0;
  function cbRenamed(old,nm){
    cbNsNames[nm]=cbNsNames[old]||old;
    cbNsNames[old]=old+'\u0001'+(++cbNsN);   /* a later file of that name */
    cbGoing.forEach(function(g){if(g.file===old) g.file=nm;});
  }
  /* Restart: this presentation's variables, both languages, forgotten */
  function cbRestart(){
    var ns=cbNs();
    Object.keys(cbRunners).forEach(function(lang){
      var R=cbRunners[lang];
      cbPost(R,{type:'reset',ns:ns});
      /* JavaScript's worker for this presentation ends with it, and the run
         it had is answered here */
      if(lang==='javascript') Object.keys(R.jobs).forEach(function(k){
        var J=R.jobs[k];
        if(!J.sent||J.ns!==ns) return;
        clearTimeout(J.timer);delete R.jobs[k];
        J.resolve({ok:false,stopped:true,ms:J.t0?Date.now()-J.t0:0,
          out:'Stopped by Restart.'});
      });
      /* and the scripts marked Run at start run again first */
      if(cbRunners[lang].scrInit) delete cbRunners[lang].scrInit[ns];
    });
  }

  /* ---- The data folder, on this page ----
     See "Data folder" above for why the folder is read here. cbDirH holds
     this session's links, read from IndexedDB on first use. cbDirFiles
     holds files picked in a browser that cannot keep a link to a folder
     (Firefox, Safari: an <input webkitdirectory>); they last until the
     page is reloaded. */
  var cbDirH={},cbDirFiles={};
  function cbDirHandle(id){
    if(cbDirH[id]) return Promise.resolve(cbDirH[id]);
    return idbGet('cbdir:'+id).then(function(h){
      if(h&&h.kind==='directory') cbDirH[id]=h;
      return cbDirH[id]||null;
    },function(){return null;});
  }
  /* read permission: asked for on the click that ran the code, which is
     what lets the browser ask */
  function cbDirAllowed(h){
    if(!h.queryPermission) return Promise.resolve(true);
    return h.queryPermission({mode:'read'}).then(function(s){
      if(s==='granted') return true;
      return h.requestPermission({mode:'read'}).then(function(s2){
        return s2==='granted';});
    }).catch(function(){return false;});
  }
  /* every file under h: [{p, file, size, mod}], hidden clutter left
     out, stopping once there are more than the cap could take */
  async function cbDirWalk(h){
    var out=[];
    async function walk(d,pre){
      for await (var e of d.values()){
        if(out.length>CB_DATA_MAX_FILES) return;
        var p=pre+e.name;
        if(cbDataSkip(p)) continue;
        if(e.kind==='directory') await walk(e,p+'/');
        else{
          var f=await e.getFile();
          out.push({p:p,file:f,size:f.size,mod:f.lastModified});
        }
      }
    }
    await walk(h,'');
    return out;
  }
  function cbDataQ(n){return '“'+n+'”';}
  /* the folder's files as they are now: {id, list, note} -- list null
     when it cannot be read here, and note what the output says first */
  function cbDirRead(d){
    var nm=cbDataQ(d.name||'data');
    if(cbDirFiles[d.id])
      return Promise.resolve({id:d.id,list:cbDirFiles[d.id],note:''});
    return cbDirHandle(d.id).then(function(h){
      if(!h) return {id:d.id,list:null,note:'The folder '+nm+' is not linked on '
        +'this computer. '
        +'Link it in Code > Data folder.'};
      return cbDirAllowed(h).then(function(ok){
        if(!ok) return {id:d.id,list:null,note:'No access to the folder '
          +''+nm+'. Run again and allow it, or '
          +'choose it in Code > Data folder.'};
        return cbDirWalk(h).then(function(list){
          return {id:d.id,list:list,note:''};});
      });
    }).catch(function(e){
      return {id:d.id,list:null,note:'The folder '+nm+' could not be read: '
        +String(e&&e.message||e)};
    });
  }
  /* prep for a Python run (cbRunCode): what this runner is sent -- the
     files that changed since it last had them, or that the folder was
     unlinked -- and, on J.note, anything the output should say first */
  function cbDataPrep(R,J){
    var d=J.dir;
    if(!d){
      if(!R.data) return Promise.resolve(null);
      R.data=null;
      return Promise.resolve({off:true,root:CB_DATA_ROOT,home:CB_DATA_HOME});
    }
    if(J.onStatus) J.onStatus('Reading the data folder '+cbDataQ(d.name)+'…');
    return cbDirRead(d).then(function(got){
      var notes=got.note?[got.note]:[];
      function done(msg){
        if(notes.length) J.note=notes.join('\n');
        return msg;
      }
      if(!got.list) return done(null);
      var cap=cbDataCap(got.list);
      if(cap.cut) notes.push('Only the first '+cap.list.length+' files of '
        +cbDataQ(d.name)+' were read: a data folder is read up to '
        +CB_DATA_MAX_FILES+' files and '+(CB_DATA_MAX_BYTES>>20)+' MB.');
      var was=(R.data&&R.data.id===got.id)?R.data.seen:null;
      var df=cbDataDiff(was,cap.list);
      if(!df.reset&&!df.put.length&&!df.del.length) return done(null);
      var by={};
      cap.list.forEach(function(f){by[f.p]=f;});
      return Promise.all(df.put.map(function(p){
        return by[p].file.arrayBuffer().then(function(b){return {p:p,b:b};},
          function(){
            /* changed while it was read: said, and tried again next run */
            delete df.seen[p];
            notes.push('Could not read '+p+' from '+cbDataQ(d.name)+'.');
            return null;
          });
      })).then(function(put){
        R.data={id:got.id,seen:df.seen};
        return done({root:CB_DATA_ROOT,home:CB_DATA_HOME,reset:df.reset,
          put:put.filter(Boolean),del:df.del});
      });
    });
  }
  /* ---- Saving into the folder, on this page ---- */
  var CB_DATA_SAVE_KEY='jv-cbdir-save:';
  function cbDataSaveOn(d){
    return !!d&&!cbDirFiles[d.id]&&lsGet(CB_DATA_SAVE_KEY+d.id)==='1';
  }
  /* PURE: a path the runner sent, as the names to walk on disk, or null
     -- nothing empty, no "." or "..", no hidden name, no clutter */
  function cbDataOutPath(p){
    var parts=String(p||'').split('/');
    if(!parts.length||cbDataSkip(p)) return null;
    for(var i=0;i<parts.length;i++)
      if(!parts[i]||parts[i]==='..'||/[\\:*?"<>|\u0000-\u001f]/.test(parts[i]))
        return null;
    return parts;
  }
  /* the tick's click: leave to write is asked for here, on the click */
  function cbDataSaveSet(d,on){
    if(!on){lsSet(CB_DATA_SAVE_KEY+d.id,'',true);return Promise.resolve(false);}
    return cbDirHandle(d.id).then(function(h){
      if(!h) return false;
      var ask=h.requestPermission?h.requestPermission({mode:'readwrite'})
        :Promise.resolve('granted');
      return ask.then(function(s){
        var ok=(s==='granted');
        lsSet(CB_DATA_SAVE_KEY+d.id,ok?'1':'',true);
        if(!ok) toast('Junoview may not save into '+cbDataQ(d.name)
          +'. The code can still read it',8000);
        return ok;
      });
    }).catch(function(){return false;});
  }
  /* write what the run sent back into the folder; resolves the line the
     output ends with ('' when there was nothing to save) */
  function cbDataSave(d,files){
    if(!d||!files||!files.length) return Promise.resolve('');
    var nm=cbDataQ(d.name);
    return cbDirHandle(d.id).then(function(h){
      if(!h) return 'The files this code wrote were not saved: '+nm
        +' is not linked on this computer.';
      var q=h.queryPermission?h.queryPermission({mode:'readwrite'})
        :Promise.resolve('granted');
      return q.then(function(s){
        if(s!=='granted') return 'The files this code wrote were not saved '
          +'into '+nm+': allow it again with Code > Data folder.';
        var saved=[],bad=[];
        return files.reduce(function(chain,f){
          return chain.then(function(){
            var parts=cbDataOutPath(f.p);
            if(!parts){bad.push(String(f.p));return null;}
            var dir=Promise.resolve(h);
            parts.slice(0,-1).forEach(function(seg){
              dir=dir.then(function(dh){
                return dh.getDirectoryHandle(seg,{create:true});});
            });
            return dir.then(function(dh){
              return dh.getFileHandle(parts[parts.length-1],{create:true});
            }).then(function(fh){return fh.createWritable();})
              .then(function(w){
                return Promise.resolve(w.write(f.b)).then(function(){
                  return w.close();});
              }).then(function(){saved.push(parts.join('/'));},
                function(){bad.push(parts.join('/'));});
          });
        },Promise.resolve()).then(function(){
          var lines=[];
          if(saved.length) lines.push('Saved into '+nm+': '
            +saved.slice(0,8).join(', ')
            +(saved.length>8?' and '+(saved.length-8)+' more':'')+'.');
          if(bad.length) lines.push('Could not save into '+nm+': '
            +bad.slice(0,8).join(', ')+'.');
          return lines.join('\n');
        });
      });
    }).catch(function(e){
      return 'The files this code wrote were not saved: '
        +String(e&&e.message||e);
    });
  }
  /* ---- The door: Code > Data folder ----------------------------------- */
  function cbDataSync(){
    var b=$('#cb-data'),d=pres&&pres.cbDir;
    if(!b) return;
    b.setAttribute('aria-pressed',String(!!d));
    b.title=d?'Your code reads the files in '+cbDataQ(d.name)
      :'Choose a folder for your code to read';
  }
  function cbDataSet(d,more){
    pres.cbDir=d;
    markDirty();cbDataSync();
    toast('Python code can now read the files in '+cbDataQ(d.name)
      +(more||''),6000);
  }
  function cbDataId(){
    return 'dir:'+Date.now().toString(36)+Math.random().toString(36).slice(2,8);
  }
  function cbDataPick(){
    if(window.showDirectoryPicker){
      window.showDirectoryPicker({id:'junoview-data',mode:'read'})
        .then(function(h){
          var id=cbDataId();
          cbDirH[id]=h;
          idbPut('cbdir:'+id,h).catch(function(){});
          cbDataSet({id:id,name:String(h.name||'data')});
        }).catch(function(e){
          if(!e||e.name!=='AbortError')
            toast('Could not open that folder: '+((e&&e.message)||e),8000);
        });
      return;
    }
    /* a browser that cannot keep a link to a folder: its files, read
       for this session */
    var inp=document.createElement('input');
    inp.type='file';inp.multiple=true;inp.setAttribute('webkitdirectory','');
    inp.addEventListener('change',function(){
      var fs=[].slice.call(inp.files||[]);
      if(!fs.length) return;
      var name=String(fs[0].webkitRelativePath||'').split('/')[0]||'data';
      var list=[];
      fs.forEach(function(f){
        var p=String(f.webkitRelativePath||f.name).split('/').slice(1).join('/')
          ||f.name;
        if(!cbDataSkip(p))
          list.push({p:p,file:f,size:f.size,mod:f.lastModified});
      });
      var id=cbDataId();
      cbDirFiles[id]=list;
      cbDataSet({id:id,name:name},'. Choose it again after a reload');
    });
    inp.click();
  }
  function cbDataUnlink(){
    var d=pres.cbDir;
    if(!d) return;
    /* the link stays in the browser, so an undo has it back */
    delete pres.cbDir;
    markDirty();cbDataSync();
    toast('Unlinked '+cbDataQ(d.name));
  }
  function cbDataDoor(){
    var d=pres&&pres.cbDir;
    if(!d){cbDataPick();return;}
    (cbDirFiles[d.id]?Promise.resolve(true):cbDirHandle(d.id))
      .then(function(here){
        /* a link that can be written through has the tick */
        var canSave=!!here&&!cbDirFiles[d.id];
        var o={title:'Data folder',
          what:here?'Python code in this presentation reads the files in the '
            +'folder '+cbDataQ(d.name)+', read before every run and never copied in.'
            +(cbDirFiles[d.id]?' This browser cannot save into a folder.':'')
            :'Python code in this presentation reads files from a folder '
            +'called '+cbDataQ(d.name)+', which is not linked on this '
            +'computer.',
          ok:here?'Choose another folder':'Link the folder',okIc:'open',
          alt:'Unlink',altIc:'unlink',cancel:'Close'};
        if(canSave) o.rows=[{k:'save',type:'check',
          label:'Save what the code writes into this folder',
          value:cbDataSaveOn(d),
          note:'Files a run makes or changes are written to the folder. Nothing is '
            +'deleted.'}];
        else o.yes=true;
        askText(o,function(v,why){
          if(why==='alt') cbDataUnlink();
          else if(v!==null) cbDataPick();
        });
        /* the tick acts at once -- its click is what lets the browser
           ask for leave to write */
        var ck=canSave?$('#ask-rows .ask-check'):null;
        if(ck) ck.addEventListener('change',function(){
          cbDataSaveSet(d,ck.checked).then(function(ok){
            if(ck.checked&&!ok) ck.checked=false;});
        });
      });
  }

  /* ---- The output, inside the box ----
     What the last run printed is kept on the box as a.out = {ok, t}, t
     being the text cut to CB_OUT_KEEP, so it appears in the show, prints,
     thumbnails and every export, and is saved in the presentation's file
     with the code. It is drawn inside the box under the source with a
     rule between, as a notebook draws a cell's output, and an error is
     drawn in the error colour. A run in progress is not kept: cbOuts
     holds it (keyed by the box's object) and it is drawn in the editor
     only. */
  var CB_OUT_KEEP=10000;
  var cbOuts=new WeakMap();
  /* The runs whose output is not on its box yet: {a, run, file, r, quiet}.
     An undo, or another file opened and come back from, makes every object
     anew, so a run finds its box again by its `oid`; one that ends while
     another file is open waits here (`r`) until its box is drawn. */
  var cbGoing=[];
  function cbPlaced(a){
    return !!pres&&(pres.slides||[]).some(function(s){
      return (s.annots||[]).indexOf(a)>=0;});
  }
  /* one box before and after its objects were made anew: by its `oid`, or,
     from a step kept before it had one, by its place and its code */
  function cbSame(a,b){
    return !!a&&!!b&&a.k==='code'&&b.k==='code'&&((!!a.oid&&a.oid===b.oid)
      ||(a.x===b.x&&a.y===b.y&&a.text===b.text&&a.lang===b.lang));
  }
  /* the run a box is having, or undefined */
  function cbRunOf(a){
    var g=cbGoing.filter(function(x){return x.a===a;})[0];
    if(!g&&cbGoing.length) g=cbGoing.filter(function(x){
      return cbSame(x.a,a)&&x.file===pres.name&&!cbPlaced(x.a)
        &&cbPlaced(a);})[0];
    if(!g) return cbOuts.get(a);
    if(g.a!==a){g.a=a;cbOuts.set(a,g.run);}
    if(g.r&&!g.due){g.due=1;setTimeout(function(){cbKeepRun(g);},0);}
    return g.run;
  }
  function cbOutText(a){
    var o=a&&a.out;
    if(!o||typeof o!=='object') return '';
    return String(o.t||'').replace(/\n$/,'');
  }
  /* The plots a run drew, kept as pictures. Their bytes are in the deck's
     media store (49-media.js), as a clip's are, never in `pres`, which is
     held in localStorage between saves; they travel into every
     self-contained save with the clips (mediaEmbed). a.out.img lists
     them: [{k, w, h}], k the store key, w and h the picture's pixels. */
  function cbFigs(a){
    var o=a&&a.out;
    return (o&&Array.isArray(o.img))?o.img.filter(function(f){
      return f&&typeof f.k==='string';}):[];
  }
  /* Tables from a run, kept on the box as text: a.out.tab = [{cols, idx,
     rows, R, C}]. At most what the runner sends (6 tables, 50 rows, 15
     columns, 60 characters a cell), checked again here because a deck can
     be written by hand. Pure. */
  var CB_TAB_MAX=6,CB_TAB_ROWS=50,CB_TAB_COLS=15,CB_TAB_CELL=60;
  function cbTabsKeep(list){
    function s(v){
      var t=String(v==null?'':v);
      return t.length>CB_TAB_CELL?t.slice(0,CB_TAB_CELL-1)+'\u2026':t;
    }
    return (Array.isArray(list)?list:[]).filter(function(tb){
      return tb&&Array.isArray(tb.cols)&&Array.isArray(tb.rows);
    }).slice(0,CB_TAB_MAX).map(function(tb){
      var cols=tb.cols.slice(0,CB_TAB_COLS).map(s);
      var rows=tb.rows.slice(0,CB_TAB_ROWS).map(function(r){
        return (Array.isArray(r)?r:[]).slice(0,cols.length).map(s);});
      var idx=(Array.isArray(tb.idx)?tb.idx:[]).slice(0,rows.length).map(s);
      return {cols:cols,idx:idx,rows:rows,
        R:Math.max(rows.length,Math.floor(+tb.R)||0),
        C:Math.max(cols.length,Math.floor(+tb.C)||0)};
    });
  }
  function cbTabs(a){
    var o=a&&a.out;
    return (o&&Array.isArray(o.tab))?cbTabsKeep(o.tab):[];
  }
  /* "50 of 1,000 rows · 15 of 30 columns", or '' when all of it shows */
  function cbTabMore(tb){
    function n(x){return String(x).replace(/\B(?=(\d{3})+(?!\d))/g,',');}
    var bits=[];
    if(tb.R>tb.rows.length) bits.push(n(tb.rows.length)+' of '+n(tb.R)+' rows');
    if(tb.C>tb.cols.length) bits.push(n(tb.cols.length)+' of '+n(tb.C)+' columns');
    return bits.join(', ');
  }
  /* the table as lines of text, its columns lined up, for the places a
     table cannot go: the .pptx's text box and the strip's thumbnail */
  function cbTabText(tb){
    var grid=[[''].concat(tb.cols)].concat(tb.rows.map(function(r,i){
      return [tb.idx[i]!=null?tb.idx[i]:''].concat(r);}));
    var w=[];
    grid.forEach(function(r){r.forEach(function(c,j){
      w[j]=Math.max(w[j]||0,String(c).length);});});
    var lines=grid.map(function(r){
      return r.map(function(c,j){
        c=String(c);
        return j?new Array(w[j]-c.length+1).join(' ')+c
          :c+new Array(w[j]-c.length+1).join(' ');
      }).join('  ').replace(/\s+$/,'');
    });
    var more=cbTabMore(tb);
    if(more) lines.push(more);
    return lines.join('\n');
  }
  function cbTabsText(a,lead){
    var t=cbTabs(a).map(cbTabText).join('\n\n');
    return t?(lead?'\n':'')+t:'';
  }
  function cbTabEl(tb){
    var wrap=document.createElement('div');wrap.className='an-code-table';
    var tbl=document.createElement('table');
    var hd=document.createElement('thead'),hr=document.createElement('tr');
    hr.appendChild(document.createElement('th'));
    tb.cols.forEach(function(c){
      var th=document.createElement('th');th.textContent=c;hr.appendChild(th);});
    hd.appendChild(hr);tbl.appendChild(hd);
    var bd=document.createElement('tbody');
    tb.rows.forEach(function(r,i){
      var tr=document.createElement('tr');
      var th=document.createElement('th');th.textContent=tb.idx[i]||'';
      tr.appendChild(th);
      r.forEach(function(c){
        var td=document.createElement('td');td.textContent=c;tr.appendChild(td);});
      bd.appendChild(tr);
    });
    tbl.appendChild(bd);wrap.appendChild(tbl);
    var more=cbTabMore(tb);
    if(more){
      var m=document.createElement('div');m.className='an-code-table-more';
      m.textContent=more;wrap.appendChild(m);
    }
    return wrap;
  }
  function cbFigSrc(f){
    if(f.src) return f.src;   /* a show's own, never kept (48t) */
    var rec=mediaStore()[f.k];
    return (rec&&rec.src)?rec.src:'';
  }
  /* a picture this session has not fetched yet is fetched, and the slide
     drawn again when it arrives */
  var cbFigWait={};
  function cbFigFetch(f){
    if(cbFigWait[f.k]) return;
    cbFigWait[f.k]=1;
    mediaGet(f.k).then(function(r){
      if(!r) return;
      var l=stage.querySelector('.annot-layer'),s=pres.slides[cur];
      if(l&&s) renderAnnots(l,s);
    });
  }
  function cbOutEl(a,editing,hold){
    /* Run goes in the top left corner of the output, so a box with
       nothing printed yet (or held back in the show) still has an output
       row holding Run alone */
    var onOut=cbOnOut(a,editing);
    function none(){return onOut?cbOutRun(cbOutBare(editing),a):null;}
    if(hold) return none();
    /* a run in progress shows in the editor and in the show (Run the code
       on a click, Edit in Present), never in a print */
    var run=(editing||(mode==='view'&&!printAll))?cbRunOf(a):null;
    var busy=!!run&&run.state!=='done'&&!run.calm;
    var o=a.out,t=cbOutText(a),figs=busy?[]:cbFigs(a);
    var tabs=busy?[]:cbTabs(a);
    if(!busy&&!(o&&typeof o==='object')) return none();
    /* a run that printed nothing shows nothing, in the editor as in the
       show */
    if(!busy&&!t&&!figs.length&&!tabs.length&&o.ok) return none();
    /* collapsed: a short ⋯ button that expands it where the box can be
       worked on, with what it holds in its tooltip. A run in progress
       still shows, so a Run is never silent. */
    if(!busy&&a.foldOut){
      var live=editing||(mode==='view'&&!printAll&&!!(pres&&pres.cbLive));
      var fb=cbOutMore(a,cbOutWords(t,figs.length,tabs.length),live);
      var w=document.createElement('div');
      w.className='an-code-out an-code-out-folded'+(o.ok?'':' bad');
      w.appendChild(fb);
      if(live) w.appendChild(cbChev(a,'foldOut'));
      return onOut?cbOutRun(w,a):w;
    }
    var p=document.createElement('div');
    p.className='an-code-out'+(busy?' busy':(o.ok?'':' bad'));
    if(busy||t||(!figs.length&&!tabs.length)){
      var pre=document.createElement('pre');pre.className='an-code-out-tx';
      pre.textContent=busy
        ?(run.status||(run.state==='loading'?'Starting '+CB_RUNS[run.lang]
          +'\u2026':'Running\u2026'))
        /* only a failed run reaches here with nothing printed */
        :(t||'Error');
      if(!busy&&!t) p.classList.add('empty');
      p.appendChild(pre);
    }
    tabs.forEach(function(tb){p.appendChild(cbTabEl(tb));});
    figs.forEach(function(f,n){
      var src=cbFigSrc(f);
      if(!src){cbFigFetch(f);}
      var im=document.createElement('img');
      im.className='an-code-fig';
      im.alt='Plot '+(n+1)+' drawn by this code';
      if(src) im.src=src;
      /* the picture's own shape holds its place while it loads */
      if(f.w&&f.h) im.style.aspectRatio=f.w+' / '+f.h;
      p.appendChild(im);
    });
    /* the arrow beside a kept output, where the box can be worked on; a
       run in progress has none */
    if(!busy&&(editing||(mode==='view'&&!printAll&&!!(pres&&pres.cbLive))))
      p.appendChild(cbChev(a,'foldOut'));
    if(editing){
      p.setAttribute('role','status');
      cbOutKeep(p);
    }
    return onOut?cbOutRun(p,a):p;
  }
  /* ---- Run in the output's top left corner ----
     Code > Run on output puts Run in a column of its own at the output's
     left, level with the first printed line, with the output beside it,
     as a notebook's prompt sits beside a cell's output. It is drawn in
     the code's own colours (ink, edge, accent), like the "N more lines"
     line. Where nothing has been printed yet the output row holds Run
     alone, so Run never moves when output arrives. Only where the box can
     be worked on: the editor, and the show with Type while presenting. */
  function cbOnOut(a,editing){
    var live=!editing&&cbShowRuns();
    return !!((editing||live)&&cbRunnable(a)&&pres&&pres.cbBtnOut
      &&!pres.cbBtnOff);
  }
  function cbOutBare(editing){
    var p=document.createElement('div');
    p.className='an-code-out an-code-out-none';
    if(editing) cbOutKeep(p);
    return p;
  }
  /* the output's words can be selected and copied: a press on it is never
     a move of the box. With a tool in hand it is the tool's, so that an
     arrow can start on what the code printed. */
  function cbOutKeep(p){
    ['mousedown','pointerdown','click','dblclick'].forEach(function(k){
      p.addEventListener(k,function(e){
        if(tool==='select') e.stopPropagation();});});
  }
  function cbOutRun(p,a){
    p.classList.add('an-code-out-hasrun');
    p.insertBefore(cbOutBtn(a),p.firstChild);
    return p;
  }
  /* the box's element on the stage, if its slide is the one shown */
  function cbBoxOf(a){
    var s=pres.slides[cur],i=s?(s.annots||[]).indexOf(a):-1;
    var l=stage.querySelector('.annot-layer');
    return (i<0||!l)?null:l.querySelector('.an-item.an-code[data-idx="'+i+'"]');
  }
  /* Output longer than the room left under the box stops at the slide's
     foot and scrolls inside the box, measured once the box is on the page.
     A board has no foot, so there it is a frame's height at most, wherever
     the box is. A rotated box is left as it is. */
  function cbOutFit(d,layer){
    requestAnimationFrame(function(){
      var o=d.querySelector('.an-code-out');
      if(!o||!layer||!d.isConnected||/rotate/.test(d.style.transform||''))
        return;
      o.style.maxHeight='';o.style.overflowY='';
      var L=layer.getBoundingClientRect(),r=o.getBoundingClientRect();
      var k=layer.offsetHeight?L.height/layer.offsetHeight:1;
      var room=isStarboard()?layer.offsetHeight:(L.bottom-r.top)/(k||1);
      if(r.height/(k||1)<=room+1) return;
      var line=parseFloat(getComputedStyle(o).fontSize)||12;
      o.style.maxHeight=Math.max(room,line*3)+'px';
      o.style.overflowY='auto';
      /* (an item takes no pointer in a show; the wheel scrolls this one,
         and a click on it still moves the talk on) */
      o.style.pointerEvents='auto';
    });
  }
  /* `now` as the output of a box on the page, or none */
  function cbOutPut(box,now){
    var old=box.querySelector('.an-code-out');
    if(old&&now) box.replaceChild(now,old);
    else if(old) old.remove();
    else if(now) box.insertBefore(now,box.querySelector('.an-code-tab'));
    if(now) cbOutFit(box,box.closest('.annot-layer'));
  }
  /* redraw the output and the Run buttons in place: a whole renderAnnots
     would close the textarea being typed in. calm: the buttons alone. */
  function cbOutPaint(a,calm){
    var box=cbBoxOf(a);
    if(box){
      if(!calm) cbOutPut(box,sldAs(a,function(){
        return cbOutEl(a,mode==='edit');}));
      var b=box.querySelector('.an-code-run');
      if(b) cbRunLook(b,a);
    }
    /* ...and the Code tab, which shows Clear only when there is output
       (the editor's: in the show there is no ribbon to follow) */
    if(mode==='edit'&&typeof showFmt==='function') showFmt();
    var tb=$('#cb-run');
    if(tb){
      var s=pres.slides[cur],sel=s&&annotByIdx(s,selAnnot);
      if(sel===a) cbRunLook(tb,a);
    }
  }

  /* ---- Run and Stop ----
     Down the box's side and on the Code tab: Run, or Stop while it
     runs. */
  function cbRunLook(b,a){
    var o=cbRunOf(a),busy=!!o&&o.state!=='done';
    b.innerHTML=bic(busy?'stop':'play')+'<span>'+(busy?'Stop':'Run')+'</span>';
    var tip=busy?'Stop the code that is running'
      :'Run this '+CB_RUNS[cbLangOr(a.lang).id]+' code (Shift+Enter)';
    /* no tip lies over the slide in front of an audience (a shown tip
       also outlives the run that changed it): in the show the words are
       the button's name for a screen reader only */
    if(mode==='view'){b.removeAttribute('title');b.setAttribute('aria-label',tip);}
    else b.title=tip;
    b.classList.toggle('busy',busy);
  }
  /* down the box's side, the word under the icon; on the right when the
     box is against the page's left edge, where a button outside it would
     fall off the page */
  function cbSideBtn(a){
    var b=document.createElement('button');
    b.type='button';
    b.className='an-code-run an-code-side'+((+a.x||0)<6?' an-code-side-r':'');
    cbRunLook(b,a);
    /* the layer's mousedown would start a move under it, its
       double-click open the editor, and the show's click go on */
    ['mousedown','pointerdown','dblclick'].forEach(function(t){
      b.addEventListener(t,function(e){e.stopPropagation();});});
    b.addEventListener('click',function(e){e.stopPropagation();cbRun(a);});
    return b;
  }
  /* Run in the output's top left corner (Code > Run on output): the icon
     beside the word, in the code's own colours */
  function cbOutBtn(a){
    var b=cbSideBtn(a);
    b.className='an-code-run an-code-onout';
    return b;
  }
  /* Run, or Stop when this box is running */
  function cbRun(a){
    if(!cbRunnable(a)) return;
    var o=cbRunOf(a);
    if(o&&o.state!=='done'){
      var R=cbRunners[o.lang];
      if(R&&R.jobs[o.id]) cbRunnerStop(R,o.id,'Stopped.');
      return;
    }
    /* the words being typed are the ones to run */
    var ta=(cbBoxOf(a)||document).querySelector('.an-code-ta');
    if(ta&&ta.__jvFlush) ta.__jvFlush();
    cbExec(a,false);
  }
  /* run one box and keep what it printed: a promise of the result,
     never rejected. quiet: the caller writes the undo step ('all' is
     Run all's, which makes one for every box it ran). calm: the output it
     has stays up, and the caller puts the new one in its place. */
  function cbExec(a,quiet,calm){
    /* moved in this show by its slider, it runs with that, and what it
       prints is the show's (48t) */
    if(sldMoved(a)) return sldAgain(a);
    var lang=cbLangOr(a.lang).id;
    cbKeep(CB_RUN_LANG_KEY,lang);
    /* the scripts marked Run at start go first */
    if(typeof scrInitFor==='function') scrInitFor(lang);
    var R2=cbRunners[lang];
    var run={state:(cbBig(lang)&&!(R2&&R2.warm))?'loading':'running',
      lang:lang,calm:!!calm};
    var g={a:a,run:run,file:pres.name,quiet:quiet,r:null},dir=pres.cbDir;
    var job=cbRunCode(lang,String(a.text||''),function(){
      var R3=cbRunners[lang]; if(R3) R3.warm=true;
      /* a word left from before the start (the data folder being read)
         goes too, so a long run says Running */
      if(cbOuts.get(g.a)===run&&(run.state!=='running'||run.status)){
        run.state='running';run.status='';cbOutPaint(g.a,calm);}
    },cbNs(),function(text){
      /* show "Loading numpy, matplotlib..." in the box while it waits */
      if(cbOuts.get(g.a)===run){run.status=text;cbOutPaint(g.a,calm);}
    },lang==='python'?cbDataPrep:null);
    run.id=job.id;
    var Rj=cbRunners[lang];
    if(cbLong.has(a)&&Rj&&Rj.jobs[job.id]) Rj.jobs[job.id].limit=CB_LONG_LIMIT;
    cbOuts.set(a,run);
    cbGoing=cbGoing.filter(function(x){return x.a!==a;}).slice(-40);
    cbGoing.push(g);
    cbOutPaint(a,calm);
    return job.done.then(function(r){
      if(cbTimedOut[job.id]){delete cbTimedOut[job.id];cbLong.add(g.a);}
      return r;
    }).then(function(r){
      /* save what it wrote into the folder first, and say so under its
         output */
      if(!r.files||!r.files.length||!dir) return r;
      return cbDataSave(dir,r.files).then(function(line){
        if(line) r.out=String(r.out||'')+(/\n$|^$/.test(String(r.out||''))
          ?'':'\n')+line+'\n';
        return r;
      });
    }).then(function(r){
      g.r=r;
      cbKeepRun(g);
      return r;
    });
  }
  /* what a run printed, as a box has it (`out`). `pic` is given each plot's
     data: URL and hands back what says where it is. */
  function cbResult(r,pic){
    var t=String(r.out||''),o,img,tab;
    if(t.length>CB_OUT_KEEP)
      t=t.slice(0,CB_OUT_KEEP)+'\n… '+(t.length-CB_OUT_KEEP)
        +' more characters not kept';
    o={ok:!!r.ok,t:t};
    img=(r.figs||[]).filter(function(f){
      return f&&typeof f.png==='string'&&f.png;}).map(function(f){
      var p=pic('data:image/png;base64,'+f.png);
      p.w=+f.w||0;p.h=+f.h||0;
      return p;
    });
    if(img.length) o.img=img;
    tab=cbTabsKeep(r.tabs);
    if(tab.length) o.tab=tab;
    return o;
  }
  /* what a run printed put on its box, as one undo step (quiet: the caller
     makes it), when the box is in the open file; until then it waits */
  function cbKeepRun(g){
    if(cbGoing.indexOf(g)<0) return;
    g.due=0;
    if(!cbPlaced(g.a)&&pres&&pres.name===g.file)
      (pres.slides||[]).some(function(s){
        return (s.annots||[]).some(function(x){
          if(!cbSame(g.a,x)) return false;
          g.a=x;cbOuts.set(x,g.run);
          return true;});});
    if(!cbPlaced(g.a)) return;
    var a=g.a,r=g.r,quiet=g.quiet==='all'?cbAllBusy:g.quiet;
    cbGoing.splice(cbGoing.indexOf(g),1);
    g.run.state='done';
    cbOuts.delete(a);
    /* its plots go into the media store; the box keeps the keys */
    a.out=cbResult(r,function(src){
      var k=mediaKeyNew();
      mediaPut(k,{src:src,mime:'image/png',name:'plot.png'});
      return {k:k};
    });
    a.run=1;
    if(!g.run.calm) sldKept(a);
    markDirty(quiet);
    var at=-1;
    pres.slides.forEach(function(x,n){
      if((x.annots||[]).indexOf(a)>=0) at=n;});
    if(at>=0&&at!==cur) refreshThumb(at);
    cbOutPaint(a,g.run.calm);
  }

  /* ---- Run all ----
     Runs every box that runs, in the order a reader meets them: slide by
     slide, and on a slide from the top, then from the left. That is a
     notebook's order, which shared variables need. It stops at the first
     error, as a notebook's Run all does, and the outputs it wrote are one
     undo step. Resolves {ran, total, failed}, failed being the slide
     number of the box that stopped it, or 0. */
  var cbAllBusy=false;
  function cbAllBoxes(){
    var list=[];
    (pres.slides||[]).forEach(function(s,si){
      (s.annots||[]).filter(cbRunnable).slice().sort(function(p,q){
        return ((+p.y||0)-(+q.y||0))||((+p.x||0)-(+q.x||0));
      }).forEach(function(a){list.push({a:a,si:si});});
    });
    return list;
  }
  function cbRunAll(opts){
    opts=opts||{};
    var list=cbAllBoxes(),ran=0;
    /* the Code tab exists with no code in the deck, so a Run all with
       nothing to run says why nothing happened */
    if(!list.length&&!opts.quiet)
      toast('No runnable code in this presentation yet. Add some from Insert › '
        +'Runnable code');
    if(!list.length||cbAllBusy)
      return Promise.resolve({ran:0,total:list.length,failed:0});
    cbAllBusy=true;
    if(typeof flushTextEdits==='function') flushTextEdits();
    if(!opts.quiet) toast('Running '+list.length+' code box'
      +(list.length===1?'':'es')+'…');
    var failed=0,file=pres.name,away=false;
    var chain=Promise.resolve();
    list.forEach(function(e){
      chain=chain.then(function(){
        if(pres.name!==file) away=true;
        if(failed||away) return;
        /* an undo since the start made the boxes anew */
        var a=cbPlaced(e.a)?e.a:cbAllBoxes().map(function(x){return x.a;})
          .filter(function(x){return cbSame(e.a,x);})[0];
        if(!a) return;
        return cbExec(a,'all').then(function(r){
          ran++;
          if(!r.ok) failed=slideNo(e.si);
        });
      });
    });
    return chain.then(function(){
      cbAllBusy=false;
      if(pres.name!==file){
        if(!opts.quiet) toast('Run all stopped: another file was opened');
        return {ran:ran,total:list.length,failed:failed};
      }
      if(ran) markDirty();   /* one undo step for every output written */
      /* ...and every slide it wrote on is redrawn in the strip, not only
         the one on screen (markDirty's) */
      var seen={};
      list.forEach(function(e){
        if(!seen[e.si]){seen[e.si]=1;refreshThumb(e.si);}});
      if(!opts.quiet)
        toast(failed?'Stopped at an error on slide '+failed
          :'Ran '+ran+' code box'+(ran===1?'':'es'));
      return {ran:ran,total:list.length,failed:failed};
    });
  }
  /* ---- Clear all output ----
     Run all's partner on the Code tab: removes what every code box in the
     presentation printed, on every slide, as one undo step. Code that ran
     stays code that runs (`run`, as Clear output keeps it). A run still
     going writes its output when it ends, as it would after Clear
     output. */
  function cbClearAll(){
    if(typeof flushTextEdits==='function') flushTextEdits();
    var hit=[],n=0;
    (pres.slides||[]).forEach(function(s,si){
      (s.annots||[]).forEach(function(a){
        if(!a||a.k!=='code'||!a.out||typeof a.out!=='object') return;
        if(hit.indexOf(si)<0) hit.push(si);
        n++;
      });
    });
    if(!n){toast('No code output to clear');return 0;}
    if(typeof histSettle==='function') histSettle();
    hit.forEach(function(si){
      (pres.slides[si].annots||[]).forEach(function(a){
        if(!a||a.k!=='code'||!a.out||typeof a.out!=='object') return;
        a.run=1;
        delete a.out;
      });
    });
    markDirty();
    refresh();
    hit.forEach(function(si){refreshThumb(si);});
    toast('Cleared the output of '+n+' code box'+(n===1?'':'es'));
    return n;
  }
  /* The .pptx export runs every box first, so the slides show what the
     code produces now. A box that cannot run (no connection for Python)
     keeps the output it has. With nothing to run there is no wait. */
  function cbRunAllForExport(){
    if(!cbAllBoxes().length) return Promise.resolve();
    toast('Running the code boxes before the .pptx is made…');
    return cbRunAll({quiet:true}).then(function(r){
      if(r.failed)
        toast('A code box on slide '+r.failed+' stopped at an error',6000);
    },function(){});
  }

  /* ---- In the show ----
     Run the code on a click: a focus effect (15-annotations.js, FOCUS_FX
     'run') that only a code box may have, {at, fx:'run'} in a.focus. It
     claims its click, moves in the timeline, the Animation pane and the
     Story, and clears, exactly as Blur the rest and Zoom in do. In the
     show the output stays off the slide until that click, and on it the
     code runs and its output arrives (live: what it prints now, kept as
     a Run would keep it). A print, a PDF and every export show the
     output the box already has. Entry points: the Animation panel's
     Focus section (Run the code) and the Code tab's Run on a click. */
  function cbRunAt(a){
    return animFocuses(a).filter(function(q){return q.f.fx==='run';})[0]
      ||null;}
  function cbRunClick(a){
    var q=cbRunAt(a);
    return q?q.f:null;
  }
  function cbRunOff(a){
    var q=cbRunAt(a);
    if(q) focusDrop(a,q.j);
  }
  /* has the show reached the click this box runs on? Outside the show
     (the editor, a print) the answer is yes: the output is shown */
  function cbRunReached(s,a){
    var f=cbRunClick(a);
    if(!f||mode!=='view'||printAll) return true;
    var st=slideBuildSteps(s).map[f.at];
    if(st==null) return true;
    var sp=flipPlan(s).stop[st];
    if(sp==null) sp=st;
    return revealCount>=sp+1;
  }
  /* ...or is it on it now? */
  function cbRunNow(s,a){
    return focusNow(s).some(function(q){return q.a===a&&q.f.fx==='run';});}
  /* the click itself (focusPaint, on the render that reaches it): run,
     once for this arrival -- a re-render on the same click is not
     another -- and again if the show comes back to it */
  var cbShowRan=new WeakMap();
  function cbShowRun(a){
    if(mode!=='view'||printAll||!cbRunnable(a)) return;
    var at=cur+':'+revealCount;
    if(cbShowRan.get(a)===at) return;
    cbShowRan.set(a,at);
    var o=cbOuts.get(a);
    if(o&&o.state!=='done') return;
    cbExec(a,true);
  }
  /* a step back before the click forgets the arrival, so coming forward
     to it again runs it again */
  function cbShowForget(s,a){
    if(!cbRunReached(s,a)) cbShowRan.delete(a);
  }
