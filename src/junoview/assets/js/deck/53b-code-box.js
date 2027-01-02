/* 53b-code-box.js: a box of code on a slide, coloured as its language.
   Part of the deck editor's single IIFE (see 00-page.js); it does not
   parse on its own. */
  /* ---- A code box ----
     An object of kind `code`. `text` is the source and the only copy
     stored. `lang` names its language (absent is Python), `cth` its colours
     (absent is the notebook's own navy) and `size` its type. The face is
     derived from the source on every draw, as a Markdown box's is, so the
     colours can never go stale against the words. (A pasted box with its
     colours baked into a.html would go wrong at the first keystroke.)

     Editing is a <textarea> laid exactly over the coloured <pre>. The
     caret, the selection and Ctrl+Z are the browser's own, and the colours
     under them are redrawn on every key. A contenteditable would have to
     rebuild its markup under the caret on every key, and the browser's undo
     dies with each rebuild.

     The first half of this file is pure: the languages, the themes, the
     tokenizer and what Enter, Tab, Backspace and a bracket do.
     tests/test_code_boxes.py runs it as it ships, in a JS engine. The box on
     the slide is the second half. */

  /* ---- The languages ----------------------------------------------------
     One table row each, read by one generic tokenizer: line comments
     (lc), block comments (bc), string quotes (st, a three-character one
     or a backtick spanning lines), the words (kw keywords, bn builtins,
     ty types), rules of their own before the comments (pre) or after the
     strings (x), a case-insensitive language (ci), PascalCase read as a
     type (caps), and the word that makes the next one a function (df) or
     a type (dc). HTML, CSS and Markdown are not shaped like that and
     have tokenizers of their own (tk).
     ind is one level of indent; op says a line opens a block, so Enter
     indents the next one; dd says a line ends one (Python's return), so
     Enter takes the next one back out. Alphabetical, as the menu lists
     them, and Plain text last. */
  var CB_LANGS=[
    {id:'bash',name:'Bash / Shell',al:'sh shell zsh console shell-session',
     ind:'  ',df:'function',dc:'',
     pre:[['va',/\$(?:\{[^}\n]*\}|[A-Za-z_]\w*|[0-9#?@*$!-])/.source]],
     lc:['#'],st:['"',"'"],
     x:[['at',/(?:^|[ \t])--?[A-Za-z][\w-]*/.source]],
     op:/(?:\b(?:then|do|else)|[{[(])$/,
     kw:'if then else elif fi for while until do done case esac in function '
       +'return local export select break continue declare readonly unset '
       +'shift trap source alias',
     bn:'echo cd ls pwd cat grep sed awk find xargs printf read exit test '
       +'mkdir rm cp mv chmod chown sudo git pip python conda curl wget tar '
       +'ssh head tail sort uniq wc tee touch which'},
    {id:'c',name:'C',al:'h',ind:'    ',df:'',dc:'struct enum union',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"',"'"],
     x:[['de',/#[ \t]*[A-Za-z]+(?:[ \t]*<[^>\n]*>)?/.source]],
     kw:'auto break case const continue default do else enum extern for goto '
       +'if inline register restrict return sizeof static struct switch '
       +'typedef union volatile while NULL true false',
     ty:'char double float int long short signed unsigned void bool size_t '
       +'ssize_t int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t '
       +'uint64_t FILE',
     bn:'printf scanf malloc calloc realloc free memcpy memset strlen strcpy '
       +'strcmp fopen fclose fprintf exit puts'},
    {id:'csharp',name:'C#',al:'cs c#',ind:'    ',df:'',
     dc:'class struct enum interface record new namespace',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"',"'"],sp:'[@$]{0,2}',
     x:[['de',/#[ \t]*[A-Za-z]+/.source]],
     kw:'abstract as base break case catch checked class const continue '
       +'default delegate do else enum event explicit extern false finally '
       +'fixed for foreach goto if implicit in interface internal is lock '
       +'namespace new null operator out override params private protected '
       +'public readonly ref return sealed sizeof stackalloc static struct '
       +'switch this throw true try typeof unchecked unsafe using virtual '
       +'volatile while async await var get set yield record init',
     ty:'bool byte char decimal double float int long object sbyte short '
       +'string uint ulong ushort void dynamic',
     bn:'Console Math List Dictionary Task String'},
    {id:'cpp',name:'C++',al:'c++ cxx cc hpp hxx',ind:'    ',df:'',
     dc:'class struct enum union namespace new',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"',"'"],
     x:[['de',/#[ \t]*[A-Za-z]+(?:[ \t]*<[^>\n]*>)?/.source]],
     kw:'auto break case catch class const constexpr const_cast continue '
       +'decltype default delete do dynamic_cast else enum explicit export '
       +'extern false final for friend goto if inline mutable namespace new '
       +'noexcept nullptr operator override private protected public '
       +'register reinterpret_cast return sizeof static static_cast struct '
       +'switch template this throw true try typedef typename union using '
       +'virtual volatile while co_await co_return co_yield',
     ty:'bool char char16_t char32_t double float int long short signed '
       +'unsigned void wchar_t size_t string vector map set unordered_map '
       +'array pair shared_ptr unique_ptr',
     bn:'std cout cin cerr endl printf make_shared make_unique move swap '
       +'sort begin end'},
    {id:'css',name:'CSS',al:'scss less sass',ind:'  ',bc:[['/*','*/']]},
    {id:'fortran',name:'Fortran',al:'f90 f95 f03 f08 for f',ind:'  ',ci:1,
     df:'subroutine function call',dc:'program module type',
     lc:['!'],st:['"',"'"],
     pre:[['kw',/\.(?:and|or|not|eqv|neqv|true|false|eq|ne|lt|le|gt|ge)\./
       .source]],
     op:/^\s*(?:program|module|subroutine|(?:\w+\s+)*function|do|select|interface|contains|where|type(?!\s*\())\b|\bthen$|^\s*else\b/i,
     kw:'program end module use implicit none integer real double precision '
       +'complex character logical subroutine function call do if then else '
       +'elseif endif enddo while contains allocate deallocate allocatable '
       +'dimension intent in out inout parameter print write read return '
       +'select case default type where forall pure elemental recursive '
       +'result interface public private save stop exit cycle go to format '
       +'open close data common include only',
     bn:'abs sqrt exp log log10 sin cos tan atan2 sum size shape reshape '
       +'matmul transpose maxval minval maxloc minloc mod int real dble nint '
       +'floor ceiling len trim adjustl allocated present huge tiny epsilon '
       +'kind'},
    {id:'go',name:'Go',al:'golang',ind:'\t',df:'func',
     dc:'type struct interface',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"','`',"'"],
     kw:'break case chan const continue default defer else fallthrough for '
       +'func go goto if import interface map package range return select '
       +'struct switch type var true false nil iota',
     ty:'bool byte complex64 complex128 error float32 float64 int int8 int16 '
       +'int32 int64 rune string uint uint8 uint16 uint32 uint64 uintptr any',
     bn:'append cap close copy delete len make new panic print println '
       +'recover fmt errors'},
    {id:'html',name:'HTML / XML',al:'xml svg htm xhtml vue',ind:'  ',
     /* never the four characters of an HTML comment's opening together: in
        a page that carries this file inline, they and a later script tag
        keep the page's own closing tag from ending it */
     bc:[['<!'+'--','-->']],
     op:/<(?!\/|!|(?:br|hr|img|input|meta|link|area|base|col|embed|source|track|wbr)\b)[A-Za-z](?:[^<>]*[^\/<>])?>$/i},
    {id:'java',name:'Java',ind:'    ',df:'',
     dc:'class interface enum record new extends implements',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"""','"',"'"],
     x:[['de',/@[A-Za-z_][\w.]*/.source]],
     kw:'abstract assert break case catch class const continue default do '
       +'else enum extends final finally for goto if implements import '
       +'instanceof interface native new package private protected public '
       +'return static strictfp super switch synchronized this throw throws '
       +'transient try volatile while true false null var record yield '
       +'sealed permits',
     ty:'boolean byte char double float int long short void String Integer '
       +'Double Boolean Object List Map',
     bn:'System Math'},
    {id:'javascript',name:'JavaScript',al:'js jsx mjs cjs node',ind:'  ',
     df:'function',dc:'class extends new',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['`','"',"'"],
     wd:/[A-Za-z_$][\w$]*/.source,
     kw:'break case catch class const continue debugger default delete do '
       +'else export extends finally for from function if import in '
       +'instanceof let new of return static super switch this throw try '
       +'typeof var void while with yield async await get set true false '
       +'null undefined NaN Infinity',
     bn:'console window document Math JSON Object Array String Number '
       +'Boolean Promise Map Set Date RegExp Error Symbol parseInt '
       +'parseFloat require module exports process setTimeout setInterval '
       +'fetch'},
    {id:'json',name:'JSON',al:'jsonc json5 geojson ipynb',ind:'  ',
     pre:[['at',/"(?:\\.|[^"\\\n])*"(?=\s*:)/.source]],st:['"'],
     kw:'true false null'},
    {id:'julia',name:'Julia',al:'jl',ind:'    ',df:'function macro',
     dc:'struct type module',caps:1,tq:1,
     bc:[['#=','=#']],lc:['#'],st:['"""','"',"'"],
     x:[['de',/@[A-Za-z_][\w.]*/.source]],wd:/[A-Za-z_]\w*!?/.source,
     op:/^\s*(?:function|if|elseif|else|for|while|module|struct|mutable\s+struct|begin|let|try|catch|finally|macro|quote)\b(?!.*\bend$)|\bdo(?:\s+[\w, ]+)?$|[{[(]$/,
     kw:'function end if elseif else for while return break continue module '
       +'using import export struct mutable begin let do try catch finally '
       +'true false nothing macro quote abstract type const global local in '
       +'where isa',
     bn:'println print length size zeros ones rand randn collect map filter '
       +'reduce sum push! pop! append! typeof convert string parse round '
       +'floor ceil abs sqrt exp log sin cos'},
    {id:'kotlin',name:'Kotlin',al:'kt kts',ind:'    ',df:'fun',
     dc:'class object interface',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"""','"',"'"],
     x:[['de',/@[A-Za-z_][\w.]*/.source]],
     kw:'as break class continue do else false for fun if in interface is '
       +'null object package return super this throw true try typealias '
       +'typeof val var when while by catch constructor data enum finally '
       +'get import init internal lateinit open out override private '
       +'protected public sealed set suspend companion inline',
     ty:'Int Long Double Float Boolean String Char Unit Any List Map Set Array',
     bn:'println print listOf mapOf setOf mutableListOf arrayOf'},
    {id:'latex',name:'LaTeX',al:'tex',ind:'  ',df:'',dc:'',
     pre:[['kw',/\\(?:begin|end)\{[^}\n]*\}/.source],
          ['kw',/\\(?:[A-Za-z@]+\*?|.)/.source],
          ['co',/%[^\n]*/.source],
          ['nu',/\$\$[\s\S]*?(?:\$\$|(?![\s\S]))|\$(?:\\.|[^$\\])*\$?/.source]],
     op:/\\begin\{[^}]*\}(?!.*\\end\{)|[{[]$/},
    {id:'markdown',name:'Markdown',al:'md',ind:'  '},
    {id:'matlab',name:'MATLAB',al:'m octave',ind:'    ',df:'',dc:'',tq:1,
     bc:[['%{','%}']],lc:['%'],st:['"',"'"],
     op:/^\s*(?:function|if|elseif|else|for|parfor|while|switch|case|otherwise|try|catch)\b(?!.*\bend;?$)|[{[(]$/,
     kw:'function end if elseif else for while switch case otherwise return '
       +'break continue try catch global persistent parfor classdef '
       +'properties methods events true false',
     bn:'zeros ones eye rand randn size length numel disp fprintf sprintf '
       +'plot figure hold xlabel ylabel title legend grid axis subplot sum '
       +'mean max min abs sqrt exp log sin cos linspace find isempty cellfun '
       +'arrayfun num2str str2num load save'},
    {id:'mermaid',name:'Mermaid',al:'mmd',ind:'  ',
     lc:['%%'],st:['"'],
     x:[['op',/<?(?:-{2,}|={2,}|-\.+-|->>?|-->>?)[>xo)]*/.source]],
     kw:'flowchart graph subgraph end direction sequenceDiagram participant '
       +'actor loop alt else opt par and rect note over left right of '
       +'activate deactivate autonumber classDiagram class stateDiagram '
       +'state erDiagram gantt title section dateFormat pie showData mindmap '
       +'root timeline gitGraph commit branch checkout merge quadrantChart '
       +'journey style classDef linkStyle click',
     ty:'TB TD BT LR RL'},
    {id:'php',name:'PHP',ind:'    ',df:'function',
     dc:'class new extends implements interface trait',caps:1,
     pre:[['de',/<\?(?:php)?|\?>/.source]],
     bc:[['/*','*/']],lc:['//','#'],st:['"',"'"],
     x:[['va',/\$[A-Za-z_]\w*/.source]],
     kw:'abstract and array as break callable case catch class clone const '
       +'continue declare default do echo else elseif empty enddeclare '
       +'endfor endforeach endif endswitch endwhile extends final finally fn '
       +'for foreach function global goto if implements include '
       +'include_once instanceof insteadof interface isset list match '
       +'namespace new or print private protected public readonly require '
       +'require_once return static switch throw trait try unset use var '
       +'while xor yield true false null',
     bn:'count strlen str_replace explode implode array_map array_filter '
       +'in_array json_encode json_decode var_dump print_r'},
    {id:'powershell',name:'PowerShell',al:'ps ps1 pwsh',ind:'    ',ci:1,
     df:'function filter',dc:'class',
     pre:[['va',/\$[\w:]+/.source]],
     bc:[['<#','#>']],lc:['#'],st:['"',"'"],
     x:[['op',/-(?:eq|ne|gt|ge|lt|le|like|notlike|match|notmatch|contains|notcontains|in|notin|and|or|not|xor|replace|split|join|is|isnot|as|f)\b/.source],
        ['fn',/[A-Za-z]+-[A-Za-z]+/.source]],
     kw:'begin break catch class continue data do dynamicparam else elseif '
       +'end exit filter finally for foreach from function if in param '
       +'process return switch throw trap try until using while'},
    {id:'python',name:'Python',al:'py py3 python3 ipython ipython3 pycon',
     ind:'    ',df:'def',dc:'class',caps:1,
     lc:['#'],st:['"""',"'''",'"',"'"],sp:'(?:[rRbBuUfF]{1,2})?',
     x:[['de',/@[A-Za-z_][\w.]*/.source]],
     op:/[:{[(]$/,dd:/^\s*(?:return|pass|break|continue|raise)\b/,
     kw:'False None True and as assert async await break class continue def '
       +'del elif else except finally for from global if import in is '
       +'lambda nonlocal not or pass raise return try while with yield',
     bn:'abs all any bin bool breakpoint bytearray bytes callable chr '
       +'classmethod compile complex delattr dict dir divmod enumerate eval '
       +'exec filter float format frozenset getattr globals hasattr hash '
       +'help hex id input int isinstance issubclass iter len list locals '
       +'map max memoryview min next object oct open ord pow print property '
       +'range repr reversed round set setattr slice sorted staticmethod str '
       +'sum super tuple type vars zip self cls __name__ __init__ Exception '
       +'ValueError TypeError KeyError IndexError RuntimeError'},
    {id:'r',name:'R',al:'rscript splus',ind:'  ',df:'',dc:'',
     lc:['#'],st:['"',"'",'`'],wd:/[A-Za-z_.][\w.]*/.source,
     x:[['op',/%[^%\n]*%/.source]],
     kw:'if else repeat while function for in next break return TRUE FALSE '
       +'NULL Inf NaN NA NA_integer_ NA_real_ NA_character_',
     bn:'c list vector matrix data.frame factor print paste paste0 cat '
       +'length sum mean median sd var min max range seq rep apply lapply '
       +'sapply vapply mapply names nrow ncol head tail summary str plot lm '
       +'glm table unique sort order which is.na round abs sqrt exp log '
       +'ifelse tryCatch stop warning message invisible setwd getwd read.csv '
       +'write.csv library require source'},
    {id:'ruby',name:'Ruby',al:'rb',ind:'  ',df:'def',dc:'class module',caps:1,
     bc:[['=begin','=end']],lc:['#'],st:['"',"'"],
     x:[['va',/@@?[A-Za-z_]\w*|\$[A-Za-z_]\w*/.source],
        ['de',/:[A-Za-z_]\w*[?!]?/.source]],wd:/[A-Za-z_]\w*[?!]?/.source,
     op:/^\s*(?:def|class|module|if|unless|while|until|for|case|begin|else|elsif|when|rescue|ensure)\b(?!.*\bend$)|\bdo(?:\s*\|[^|]*\|)?$|[{[(]$/,
     kw:'BEGIN END alias and begin break case class def defined? do else '
       +'elsif end ensure false for if in module next nil not or redo rescue '
       +'retry return self super then true undef unless until when while '
       +'yield require require_relative attr_accessor attr_reader '
       +'attr_writer private protected public lambda proc',
     bn:'puts print p gets each map select reject reduce inject times upto new'},
    {id:'rust',name:'Rust',al:'rs',ind:'    ',df:'fn',
     dc:'struct enum trait impl type mod',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"'],
     x:[['de',/#!?\[[^\]\n]*\]/.source],['st',/'(?:\\.|[^'\\\n])'/.source],
        ['de',/'[A-Za-z_]\w*/.source],['fn',/[A-Za-z_]\w*!/.source]],
     kw:'as async await break const continue crate dyn else enum extern false '
       +'fn for if impl in let loop match mod move mut pub ref return self '
       +'Self static struct super trait true type unsafe use where while',
     ty:'bool char f32 f64 i8 i16 i32 i64 i128 isize str u8 u16 u32 u64 u128 '
       +'usize String Vec Option Result Box HashMap Some None Ok Err'},
    {id:'sql',name:'SQL',al:'mysql postgres postgresql sqlite psql plsql tsql',
     ind:'  ',ci:1,df:'',dc:'table view index',
     bc:[['/*','*/']],lc:['--'],st:["'",'"','`'],
     kw:'select from where and or not in is null as join inner left right '
       +'full outer cross on group by order having limit offset insert into '
       +'values update set delete create table view index drop alter add '
       +'column primary key foreign references distinct union all case when '
       +'then else end exists between like ilike with recursive returning '
       +'asc desc default unique check constraint if begin commit rollback '
       +'transaction grant revoke truncate over partition window cast true '
       +'false',
     bn:'count sum avg min max coalesce nullif round upper lower length '
       +'substr substring trim now date_trunc extract row_number rank '
       +'dense_rank lag lead concat',
     ty:'int integer bigint smallint decimal numeric real float double '
       +'precision varchar char text date time timestamp boolean serial json '
       +'jsonb uuid'},
    {id:'swift',name:'Swift',ind:'    ',df:'func',
     dc:'class struct enum protocol extension',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['"""','"'],
     x:[['de',/@[A-Za-z_]\w*/.source]],
     kw:'associatedtype class deinit enum extension fileprivate func import '
       +'init inout internal let open operator private protocol public '
       +'rethrows static struct subscript typealias var break case continue '
       +'default defer do else fallthrough for guard if in repeat return '
       +'switch where while as catch false is nil super self Self throw '
       +'throws true try async await some any',
     ty:'Int Double Float String Bool Character Array Dictionary Set '
       +'Optional Void',
     bn:'print'},
    {id:'typescript',name:'TypeScript',al:'ts tsx mts',ind:'  ',df:'function',
     dc:'class extends new implements interface type enum',caps:1,
     bc:[['/*','*/']],lc:['//'],st:['`','"',"'"],
     wd:/[A-Za-z_$][\w$]*/.source,x:[['de',/@[A-Za-z_][\w.]*/.source]],
     kw:'break case catch class const continue debugger default delete do '
       +'else export extends finally for from function if import in '
       +'instanceof let new of return static super switch this throw try '
       +'typeof var void while with yield async await get set true false '
       +'null undefined type interface enum implements declare namespace '
       +'abstract private protected public readonly as is keyof infer',
     ty:'string number boolean void object bigint symbol never unknown any',
     bn:'console window document Math JSON Object Array String Number '
       +'Boolean Promise Map Set Date RegExp Error Symbol parseInt '
       +'parseFloat require module exports process setTimeout fetch'},
    {id:'yaml',name:'YAML',al:'yml',ind:'  ',ci:1,
     pre:[['op',/^(?:---|\.\.\.)(?=\s|$)/.source],
          ['at',/[^\s#:'"\-{}[\],&*][^:\n#]*?(?=:(?:[ \t]|$))/.source],
          ['de',/[&*][A-Za-z_][\w-]*/.source]],
     lc:['#'],st:['"',"'"],op:/:$/,
     kw:'true false yes no on off null'},
    {id:'plain',name:'Plain text',al:'text txt none output plaintext',
     ind:'    '}
  ];
  CB_LANGS.forEach(function(L){
    if(L.id==='html') L.tk=cbHtmlToks;
    else if(L.id==='css') L.tk=cbCssToks;
    else if(L.id==='markdown') L.tk=cbMdToks;
  });
  /* a number, in every language here: hex, binary, octal, a decimal with
     its exponent, and whatever suffix the language hangs on it (10L, 2f,
     1e-3j, 10px, 5u32) */
  var CB_NUM=/(?:0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d[\d_]*)?)[A-Za-z]*/.source;
  var CB_PAIR={'(':')','[':']','{':'}'};
  var CB_BY=null;
  function cbWords(s,ci){
    var o={};
    String(s||'').split(/\s+/).forEach(function(w){
      if(w) o[ci?w.toLowerCase():w]=1;});
    return o;
  }
  /* the index by id and alias (a fence says ```py as often as ```python),
     and each row's word lists as lookups. Built on first use, never at
     evaluation: nothing in this table is needed until a box is drawn. */
  function cbIndex(){
    if(CB_BY) return CB_BY;
    var by={};
    CB_LANGS.forEach(function(L){
      by[L.id]=L;
      String(L.al||'').split(' ').forEach(function(k){if(k) by[k]=L;});
      L.KW=cbWords(L.kw,L.ci);L.BN=cbWords(L.bn,L.ci);L.TY=cbWords(L.ty,L.ci);
      L.DF=cbWords(L.df==null?'def function fn func fun sub':L.df,L.ci);
      L.DC=cbWords(L.dc==null?'class struct enum interface trait':L.dc,L.ci);
    });
    CB_BY=by;
    return by;
  }
  /* what a stored or typed name means: an id, an alias or nothing ('') */
  function cbLangId(v){
    var k=String(v==null?'':v).trim().toLowerCase();
    var L=k?cbIndex()[k]:null;
    return L?L.id:'';
  }
  /* The row a box is drawn with. Absent is Python, the notebook's own
     language. A name this version does not know (a newer deck's) is plain
     text, since wrong colours are worse than none. */
  function cbLangOr(v){
    var by=cbIndex();
    if(v==null||v==='') return by.python;
    return by[cbLangId(v)]||by.plain;
  }

  /* ---- The themes -------------------------------------------------------
     Junoview first: it is core.css's pre.code palette, the one a card's
     code trail wears, so a code box beside a notebook card is one look.
     The rest are the editors people already know. A colour per token
     class: kw keyword, bn builtin, ty type, st string, nu number or
     literal, co comment, op operator, fn function, de decorator / macro
     / directive, va variable, tg tag, at attribute or key. An empty one
     is the words' own colour. b and i are the classes drawn bold or
     italic, as <b> and <i> so the .pptx keeps them as well. */
  var CB_THEMES=[
    {id:'jv',name:'Junoview',bg:'#0e1b25',fg:'#c9d6e0',edge:'#22394b',
     kw:'#6bb8d6',bn:'#86c5a8',ty:'#86c5a8',st:'#d8a36a',nu:'#c98fd0',
     co:'#5d7185',op:'#9fb1c0',fn:'',de:'#6bb8d6',va:'#d8a36a',
     tg:'#6bb8d6',at:'#86c5a8'},
    /* JupyterLab Light's input area (--jp-cell-editor-background,
       --jp-cell-editor-border-color), as the reader's Jupyter theme draws a
       code cell */
    {id:'jupyter',name:'Jupyter light',bg:'#f5f5f5',fg:'#212121',
     edge:'#e0e0e0',kw:'#008000',bn:'#008000',ty:'#0000ff',st:'#ba2121',
     nu:'#008800',co:'#3d7b7b',op:'#aa22ff',fn:'#0000ff',de:'#aa22ff',
     va:'#19177c',tg:'#008000',at:'#687822',b:'kw tg',i:'co'},
    {id:'ghlight',name:'GitHub light',bg:'#f6f8fa',fg:'#1f2328',
     edge:'#d0d7de',kw:'#cf222e',bn:'#8250df',ty:'#953800',st:'#0a3069',
     nu:'#0550ae',co:'#6e7781',op:'#cf222e',fn:'#8250df',de:'#8250df',
     va:'#953800',tg:'#116329',at:'#0550ae'},
    {id:'ghdark',name:'GitHub dark',bg:'#0d1117',fg:'#e6edf3',
     edge:'#30363d',kw:'#ff7b72',bn:'#d2a8ff',ty:'#ffa657',st:'#a5d6ff',
     nu:'#79c0ff',co:'#8b949e',op:'#ff7b72',fn:'#d2a8ff',de:'#d2a8ff',
     va:'#ffa657',tg:'#7ee787',at:'#79c0ff'},
    {id:'vsdark',name:'VS Code dark',bg:'#1e1e1e',fg:'#d4d4d4',
     edge:'#3c3c3c',kw:'#569cd6',bn:'#dcdcaa',ty:'#4ec9b0',st:'#ce9178',
     nu:'#b5cea8',co:'#6a9955',op:'#d4d4d4',fn:'#dcdcaa',de:'#c586c0',
     va:'#9cdcfe',tg:'#569cd6',at:'#9cdcfe'},
    {id:'vslight',name:'VS Code light',bg:'#ffffff',fg:'#000000',
     edge:'#d4d4d4',kw:'#0000ff',bn:'#795e26',ty:'#267f99',st:'#a31515',
     nu:'#098658',co:'#008000',op:'#000000',fn:'#795e26',de:'#af00db',
     va:'#001080',tg:'#800000',at:'#e50000'},
    {id:'onedark',name:'One Dark',bg:'#282c34',fg:'#abb2bf',edge:'#3b4048',
     kw:'#c678dd',bn:'#56b6c2',ty:'#e5c07b',st:'#98c379',nu:'#d19a66',
     co:'#7f848e',op:'#56b6c2',fn:'#61afef',de:'#e5c07b',va:'#e06c75',
     tg:'#e06c75',at:'#d19a66',i:'co'},
    {id:'monokai',name:'Monokai',bg:'#272822',fg:'#f8f8f2',edge:'#3e3d32',
     kw:'#f92672',bn:'#66d9ef',ty:'#66d9ef',st:'#e6db74',nu:'#ae81ff',
     co:'#75715e',op:'#f92672',fn:'#a6e22e',de:'#a6e22e',va:'#fd971f',
     tg:'#f92672',at:'#a6e22e'},
    {id:'dracula',name:'Dracula',bg:'#282a36',fg:'#f8f8f2',edge:'#44475a',
     kw:'#ff79c6',bn:'#8be9fd',ty:'#8be9fd',st:'#f1fa8c',nu:'#bd93f9',
     co:'#6272a4',op:'#ff79c6',fn:'#50fa7b',de:'#50fa7b',va:'#ffb86c',
     tg:'#ff79c6',at:'#50fa7b'},
    {id:'nord',name:'Nord',bg:'#2e3440',fg:'#d8dee9',edge:'#3b4252',
     kw:'#81a1c1',bn:'#88c0d0',ty:'#8fbcbb',st:'#a3be8c',nu:'#b48ead',
     co:'#7b88a1',op:'#81a1c1',fn:'#88c0d0',de:'#d08770',va:'#d8dee9',
     tg:'#81a1c1',at:'#8fbcbb',i:'co'},
    {id:'sollight',name:'Solarized light',bg:'#fdf6e3',fg:'#586e75',
     edge:'#e6dfc8',kw:'#859900',bn:'#268bd2',ty:'#b58900',st:'#2aa198',
     nu:'#d33682',co:'#93a1a1',op:'#859900',fn:'#268bd2',de:'#cb4b16',
     va:'#268bd2',tg:'#268bd2',at:'#93a1a1',i:'co'},
    {id:'soldark',name:'Solarized dark',bg:'#002b36',fg:'#93a1a1',
     edge:'#0b4251',kw:'#859900',bn:'#268bd2',ty:'#b58900',st:'#2aa198',
     nu:'#d33682',co:'#657b83',op:'#859900',fn:'#268bd2',de:'#cb4b16',
     va:'#268bd2',tg:'#268bd2',at:'#93a1a1',i:'co'},
    /* for a printed handout: one ink, the structure in weight and slant */
    {id:'print',name:'Black on white',bg:'#ffffff',fg:'#111111',
     edge:'#bbbbbb',kw:'#111111',bn:'#111111',ty:'#111111',st:'#555555',
     nu:'#111111',co:'#767676',op:'#111111',fn:'#111111',de:'#111111',
     va:'#111111',tg:'#111111',at:'#444444',b:'kw tg',i:'co'}
  ];
  function cbTheme(id){
    var hit=CB_THEMES[0];
    CB_THEMES.forEach(function(t){if(t.id===id) hit=t;});
    if(!hit.B){hit.B=cbWords(hit.b);hit.I=cbWords(hit.i);}
    return hit;
  }
  /* a dark page wants a light selection and the other way round */
  function cbDark(T){
    var m=/^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(T.bg||'');
    if(!m) return true;
    return (0.299*parseInt(m[1],16)+0.587*parseInt(m[2],16)
      +0.114*parseInt(m[3],16))<140;
  }

  /* ---- The tokenizer ----------------------------------------------------
     One alternation per language, built once: each rule a group, the
     group that matched names the class. Whatever no rule claims -- the
     spaces between, an unknown symbol -- is copied through as plain
     words, so nothing typed can ever go missing from the face. The
     tokens always add back up to the source, character for character. */
  function cbQuote(s){return s.replace(/[\\^$.*+?()[\]{}|\/]/g,'\\$&');}
  function cbRx(L){
    if(L._rx) return L._rx;
    var R=[],END=/(?![\s\S])/.source;
    (L.pre||[]).forEach(function(r){R.push(r);});
    (L.bc||[]).forEach(function(p){
      R.push(['co',cbQuote(p[0])+'[\\s\\S]*?(?:'+cbQuote(p[1])+'|'+END+')']);
    });
    (L.lc||[]).forEach(function(c){R.push(['co',cbQuote(c)+'[^\\n]*']);});
    /* an unclosed string runs on, as an editor shows it: a three-quote
       one and a backtick to the end of the code, a plain one to the end
       of its line */
    (L.st||[]).forEach(function(d){
      var o=(L.sp||'')+cbQuote(d);
      R.push(['st',(d.length>1||d==='`')
        ?o+'(?:\\\\[\\s\\S]|[\\s\\S])*?(?:'+cbQuote(d)+'|'+END+')'
        :o+'(?:\\\\.|[^'+cbQuote(d)+'\\\\\\n])*'+cbQuote(d)+'?']);
    });
    (L.x||[]).forEach(function(r){R.push(r);});
    R.push(['nu',CB_NUM]);
    R.push(['w',L.wd||/[A-Za-z_]\w*/.source]);
    R.push(['op',/[-+*\/%=<>!&|^~?:@]+/.source]);
    L._rx={re:new RegExp(R.map(function(r){return '('+r[1]+')';}).join('|'),
      'gm'+(L.ci?'i':'')),cls:R.map(function(r){return r[0];})};
    return L._rx;
  }
  /* what a word is: a keyword, then the name a def or a class introduces,
     a type, a builtin, then anything called -- a word followed by ( --
     and, where the language spells types that way, PascalCase */
  function cbWord(L,t,src,after,prev){
    var k=L.ci?t.toLowerCase():t,p=L.ci?prev.toLowerCase():prev;
    if(L.KW[k]) return 'kw';
    if(prev&&L.DF[p]) return 'fn';
    if(prev&&L.DC[p]) return 'ty';
    if(L.TY[k]) return 'ty';
    if(L.BN[k]) return 'bn';
    if(/^[ \t]*\(/.test(src.slice(after,after+64))) return 'fn';
    if(L.caps&&/^[A-Z][A-Za-z0-9_]*[a-z][A-Za-z0-9_]*$/.test(t)) return 'ty';
    return '';
  }
  function cbToks(src,lang){
    var L=cbLangOr(lang);
    src=String(src==null?'':src);
    if(L.tk) return L.tk(src);
    if(L.id==='plain'||!src) return src?[['',src]]:[];
    var X=cbRx(L),re=X.re,out=[],last=0,prev='',m,k,cls,t;
    re.lastIndex=0;
    while((m=re.exec(src))){
      t=m[0];
      if(!t){re.lastIndex++;continue;}
      for(k=1;m[k]===undefined;k++){}
      cls=X.cls[k-1];
      if(m.index>last) out.push(['',src.slice(last,m.index)]);
      /* MATLAB's and Julia's ' is also transpose: after a name, a
         bracket or a dot it is an operator, not a string to the end of
         the line */
      if(L.tq&&cls==='st'&&t.charAt(0)==="'"&&m.index
         &&/[\w)\].']/.test(src.charAt(m.index-1))){
        out.push(['op',"'"]);
        last=m.index+1;re.lastIndex=last;prev='';
        continue;
      }
      if(cls==='w'){cls=cbWord(L,t,src,m.index+t.length,prev);prev=t;}
      else prev='';
      out.push([cls,t]);
      last=m.index+t.length;
    }
    if(last<src.length) out.push(['',src.slice(last)]);
    return out;
  }
  /* HTML and XML: comments, <!doctype> and <?xml?>, entities and tags --
     a tag's name, each attribute and its quoted value. A <script> or
     <style> element's body is coloured as JavaScript or CSS. */
  function cbHtmlToks(src){
    var out=[],last=0,m,t,nm,re=new RegExp([
      /<!-[-][\s\S]*?(?:-->|(?![\s\S]))/.source,   /* a comment */
      /<![^>]*>?|<\?[\s\S]*?(?:\?>|(?![\s\S]))/.source,
      /<\/?[A-Za-z][^\s\/>]*(?:"[^"]*"?|'[^']*'?|[^'">])*>?/.source,
      /&#?\w+;/.source].join('|'),'g');
    while((m=re.exec(src))){
      t=m[0];
      if(m.index>last) out.push(['',src.slice(last,m.index)]);
      last=m.index+t.length;
      if(t.slice(0,4)==='<!'+'--') out.push(['co',t]);
      else if(t.charAt(0)==='&') out.push(['nu',t]);
      else if(t.charAt(1)==='!'||t.charAt(1)==='?') out.push(['de',t]);
      else {
        cbTagToks(t,out);
        nm=/^<([A-Za-z][^\s\/>]*)/.exec(t);
        if(nm&&/^(script|style)$/i.test(nm[1])&&!/\/>$/.test(t)){
          var close=src.toLowerCase().indexOf('</'+nm[1].toLowerCase(),last);
          if(close<0) close=src.length;
          cbToks(src.slice(last,close),/^style$/i.test(nm[1])
            ?'css':'javascript').forEach(function(x){out.push(x);});
          last=close;re.lastIndex=close;
        }
      }
    }
    if(last<src.length) out.push(['',src.slice(last)]);
    return out;
  }
  function cbTagToks(t,out){
    var m=/^(<\/?)([^\s\/>]*)/.exec(t),x;
    out.push(['op',m[1]]);
    if(m[2]) out.push(['tg',m[2]]);
    var re=/([^\s=\/>"']+)|(=)|("[^"]*"?|'[^']*'?)|(\/?>)|(\s+)|([\s\S])/g;
    re.lastIndex=m[0].length;
    while((x=re.exec(t)))
      out.push([x[1]?'at':(x[2]||x[4])?'op':x[3]?'st':'',x[0]]);
  }
  /* CSS: what a word is depends on which side of a brace it is on -- a
     selector outside, a property or a value inside */
  function cbCssToks(src){
    var out=[],last=0,depth=0,m,t,c,re=new RegExp([
      /\/\*[\s\S]*?(?:\*\/|(?![\s\S]))/.source,
      /"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?/.source,
      /@[\w-]+/.source,/!important\b/.source,
      /#[\w-]+/.source,
      /-?(?:\d+\.?\d*|\.\d+)(?:%|[A-Za-z]+)?/.source,
      /\.[A-Za-z_-][\w-]*/.source,
      /--[\w-]+/.source,
      /[A-Za-z_-][\w-]*(?=\()/.source,
      /[A-Za-z_-][\w-]*/.source,
      /::?[\w-]+/.source,
      /[{}]/.source].join('|'),'g');
    while((m=re.exec(src))){
      t=m[0];c=t.charAt(0);
      if(m.index>last) out.push(['',src.slice(last,m.index)]);
      last=m.index+t.length;
      var cls='';
      if(t.slice(0,2)==='/*') cls='co';
      else if(c==='"'||c==="'") cls='st';
      else if(c==='@'||c==='!') cls='kw';
      else if(t==='{'){depth++;cls='';}
      else if(t==='}'){depth=Math.max(0,depth-1);cls='';}
      else if(c===':'){
        /* inside a rule `color:red` is a property and its value, not a
           pseudo-class: the colon alone, and the value read again */
        if(depth){out.push(['op',':']);last=m.index+1;re.lastIndex=last;
          continue;}
        cls='de';
      }
      else if(c==='#') cls=depth?'nu':'fn';
      else if(t.slice(0,2)==='--') cls='va';
      else if(/^-?[\d.]/.test(t)&&!/^\.[A-Za-z_-]/.test(t)) cls='nu';
      else if(c==='.') cls=depth?'':'fn';
      else if(/\($/.test(src.slice(last,last+1))) cls='fn';
      else if(depth) cls=/^[ \t]*:/.test(src.slice(last,last+16))?'at':'bn';
      else cls='tg';
      out.push([cls,t]);
    }
    if(last<src.length) out.push(['',src.slice(last)]);
    return out;
  }
  /* Markdown, a line at a time: headings, quotes, rules, list markers,
     and inside a line code, bold, italic and links. A fenced block is
     coloured as the language its fence names. */
  function cbMdToks(src){
    var out=[],lines=src.split('\n'),fence=null,buf='';
    function inline(s){
      var re=/`[^`\n]+`|\*\*[^*\n]+\*\*|__[^_\n]+__|\*[^*\s][^*\n]*\*|_[^_\s][^_\n]*_|!?\[[^\]\n]*\]\([^)\n]*\)|<https?:[^>\n]+>|https?:\/\/[^\s)]+/g;
      var m,l=0;
      while((m=re.exec(s))){
        if(m.index>l) out.push(['',s.slice(l,m.index)]);
        var c=m[0].charAt(0);
        out.push([c==='`'?'st':(m[0].slice(0,2)==='**'||m[0].slice(0,2)==='__')
          ?'bn':(c==='*'||c==='_')?'ty':(c==='['||c==='!')?'fn':'st',m[0]]);
        l=m.index+m[0].length;
      }
      if(l<s.length) out.push(['',s.slice(l)]);
    }
    function shut(){
      if(!buf) return;
      if(fence.lang) cbToks(buf,fence.lang).forEach(function(x){out.push(x);});
      else out.push(['st',buf]);
      buf='';
    }
    lines.forEach(function(ln,i){
      var nl=(i<lines.length-1)?'\n':'',m;
      var fm=/^\s*(`{3,}|~{3,})(.*)$/.exec(ln);
      if(fence){
        if(fm&&fm[1].charAt(0)===fence.ch&&fm[1].length>=fence.n
           &&!fm[2].trim()){
          shut();out.push(['op',ln]);if(nl) out.push(['',nl]);fence=null;
          return;
        }
        buf+=ln+nl;return;
      }
      if(fm){
        fence={ch:fm[1].charAt(0),n:fm[1].length,lang:cbLangId(fm[2])};
        out.push(['op',ln]);if(nl) out.push(['',nl]);return;
      }
      if(/^#{1,6}(?:\s|$)/.test(ln)) out.push(['kw',ln]);
      else if(/^\s*>/.test(ln)) out.push(['co',ln]);
      else if(/^\s*([-*_])(?:\s*\1){2,}\s*$/.test(ln)) out.push(['op',ln]);
      else if((m=/^(\s*)([-*+]|\d+[.)])(\s+)(.*)$/.exec(ln))){
        if(m[1]) out.push(['',m[1]]);
        out.push(['op',m[2]]);out.push(['',m[3]]);inline(m[4]);
      } else inline(ln);
      if(nl) out.push(['',nl]);
    });
    if(fence) shut();
    return out;
  }
  function cbEsc(s){
    return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;').replace(/"/g,'&quot;');
  }
  /* Colour goes inline, so the face reaches the PDF, the printer, an
     exported page and a .pptx's runs without anything else needing to know
     a class name. */
  function cbSpan(T,c,p){
    var tx=cbEsc(p);
    if(!c) return tx;
    if(T.B[c]) tx='<b>'+tx+'</b>';
    if(T.I[c]) tx='<i>'+tx+'</i>';
    return T[c]?'<span style="color:'+T[c]+'">'+tx+'</span>':tx;
  }
  /* the face a line at a time: a block comment or a three-quote string
     over several lines is cut at each newline, so every line's markup
     stands on its own -- a .pptx paragraph is a line */
  function cbLines(src,lang,th){
    var T=cbTheme(th),lines=[''];
    cbToks(src,lang).forEach(function(t){
      t[1].split('\n').forEach(function(p,j){
        if(j) lines.push('');
        if(p) lines[lines.length-1]+=cbSpan(T,t[0],p);
      });
    });
    return lines;
  }
  function cbHtml(src,lang,th){return cbLines(src,lang,th).join('\n');}
  /* A guess, for code that arrives with no fence to say what it is (a
     paste). Strong signals first; Python, the notebook's own language,
     when nothing else is sure. */
  var CB_GUESS=[
    ['python',/^\s*(?:def \w+\s*\(|class \w+[(:]|import \w|from [\w.]+ import\b)/m],
    ['html',/^\s*<(?:!doctype|html|head|body|div|p|span|svg|table|ul|\?xml)\b/i],
    ['json',/^\s*[{[]\s*"[^"\n]*"\s*:/],
    ['sql',/^\s*(?:select|insert|update|delete|create|with)\b[\s\S]*\b(?:from|into|table|set|as)\b/i],
    ['cpp',/#include\s*<(?:iostream|vector|string|map)>|\bstd::/],
    ['c',/#include\s*[<"]/],
    ['rust',/\bfn\s+\w+\s*\(|\blet\s+mut\b|\bprintln!/],
    ['go',/^\s*package\s+\w+|\bfunc\s+(?:\(\w+ \*?\w+\)\s*)?\w+\s*\(/m],
    ['csharp',/\busing\s+System\b|\bConsole\.Write/],
    ['java',/\bpublic\s+(?:static\s+)?(?:class|void)\b|System\.out\./],
    ['typescript',/\binterface\s+\w+\s*\{|:\s*(?:string|number|boolean)\b\s*[=;,)]/],
    ['javascript',/\b(?:const|let)\s+\w+\s*=|=>|\bfunction\s*\w*\s*\(|console\.log/],
    ['r',/<-|\blibrary\(|\bdata\.frame\(/],
    ['latex',/\\(?:begin|documentclass|section|usepackage)\{/],
    ['julia',/^\s*(?:using|function|module)\s+\w+|\bprintln\(/m],
    ['matlab',/^\s*%|\bdisp\(|\bzeros\(\d|\bfprintf\(/m],
    ['bash',/^#!\/bin\/(?:ba)?sh|^\s*(?:echo|export|cd|sudo|apt|pip|conda|git)\s/m],
    ['css',/^[^{\n]+\{[^}]*:[^}]*;[^}]*\}/m],
    ['yaml',/^[\w-]+:(?:\s|$)[\s\S]*^[\w-]+:(?:\s|$)/m]
  ];
  function cbGuess(src){
    var s=String(src||'');
    for(var i=0;i<CB_GUESS.length;i++)
      if(CB_GUESS[i][1].test(s)) return CB_GUESS[i][0];
    return 'python';
  }
  /* a fence typed as the whole of a text box, ```python and Enter: the
     language it names (Python for a bare fence, plain text for one this
     table does not know), null for words that are not a fence */
  function cbFenceTyped(txt){
    var m=/^\s*```+[ \t]*([A-Za-z0-9_+#.-]*)[ \t]*$/.exec(String(txt||''));
    if(!m) return null;
    return cbLangId(m[1])||(m[1]?'plain':'python');
  }
  /* Folded code shows one line: the first with anything on it (where a
     cell's comment saying what it does usually is) and under it how many
     lines are folded. `at` is that line's index in cbLines(src) and `more`
     the lines not shown. It is null when there is nothing to fold (one
     line, or none). A last empty line (a source ending in a newline) is not
     a line of code. */
  function cbFoldOf(src){
    var ls=String(src||'').replace(/\r/g,'').replace(/\n$/,'').split('\n');
    if(ls.length<2) return null;
    var at=0;
    while(at<ls.length-1&&!/\S/.test(ls[at])) at++;
    return {at:at,more:ls.length-1};
  }
  /* the words that stand in for collapsed code and collapsed output: "6
     more lines"; "Output collapsed: 4 lines and 1 plot" */
  function cbFoldWords(more){
    return more+' more line'+(more===1?'':'s');
  }
  function cbOutWords(t,nFigs,nTabs){
    var s=String(t||'').replace(/\r/g,'').replace(/\n$/,'');
    var n=s?s.split('\n').length:0,bits=[];
    if(n) bits.push(n+' line'+(n===1?'':'s'));
    if(nTabs) bits.push(nTabs+' table'+(nTabs===1?'':'s'));
    if(nFigs) bits.push(nFigs+' plot'+(nFigs===1?'':'s'));
    return 'Output collapsed: '+(bits.length?bits.join(' and '):'no output');
  }
  /* ---- Folds in a column, as Jupyter's are ----
     The arrows sit in the box's own left margin, one in front of each line
     that opens a block (the next line with anything on it is indented
     further), and the block folds under it. `a.folds` lists those lines, 0
     the first. The first line with anything on it, when it opens no block,
     has the arrow that collapses the whole code to it (cbShut, Code >
     Collapse code). A folded line ends in a short ⋯, which shows the lines
     again when clicked. Typing shows every line, and a change to the words
     lets the folds go, since its lines are not the lines that were
     folded. */
  function cbSrcLines(src){
    return String(src||'').replace(/\r/g,'').replace(/\n$/,'').split('\n');
  }
  /* line -> the last line of the block it opens */
  function cbBlocks(src){
    var ls=cbSrcLines(src),out={};
    var ind=ls.map(function(l){
      return /\S/.test(l)?l.match(/^[ \t]*/)[0].replace(/\t/g,'    ').length:-1;
    });
    for(var i=0;i<ls.length;i++){
      if(ind[i]<0) continue;
      var j=i+1;
      while(j<ls.length&&ind[j]<0) j++;
      if(j>=ls.length||ind[j]<=ind[i]) continue;
      var end=j;
      for(var k=j;k<ls.length;k++){
        if(ind[k]<0) continue;
        if(ind[k]<=ind[i]) break;
        end=k;
      }
      out[i]=end;
    }
    return out;
  }
  /* The whole of it collapsed: `a.fold` 1, or `a.foldAll` 1 on a box that is
     in a folder of Layers, whose name is `fold` on every object (05
     layFolder). One of the two, never both. */
  function cbShut(a){
    return !!a&&a.k==='code'
      &&!!(a.foldAll||(a.fold&&typeof a.fold!=='string'));
  }
  function cbShutPut(a,on){
    var filed=!!layFolder(a);
    delete a.foldAll;
    if(!filed) delete a.fold;
    if(on) a[filed?'foldAll':'fold']=1;
  }
  /* what the face shows: `rows` the lines drawn, `shut` the folded ones
     and how many lines each hides, `cut` whether any are hidden */
  function cbVis(a){
    var ls=cbSrcLines(a.text),bl=cbBlocks(a.text);
    var fo=cbShut(a)?cbFoldOf(a.text):null;
    var v={ls:ls,bl:bl,rows:[],shut:{},whole:!!fo,cut:false};
    if(fo){v.rows=[fo.at];v.shut[fo.at]=fo.more;v.cut=true;return v;}
    var on=(Array.isArray(a.folds)?a.folds:[]).filter(function(n){
      return bl[n]!=null;});
    for(var i=0;i<ls.length;i++){
      v.rows.push(i);
      if(on.indexOf(i)>=0){v.shut[i]=bl[i]-i;v.cut=true;i=bl[i];}
    }
    return v;
  }
  /* the arrow in front of line n: 'block', 'whole' or none */
  function cbArrowAt(a,v,n){
    if(v.whole) return n===v.rows[0]?'whole':'';
    if(v.bl[n]!=null) return 'block';
    var fo=cbFoldOf(a.text);
    return (fo&&fo.at===n)?'whole':'';
  }
  function cbPl(n){return n+' line'+(n===1?'':'s');}
  function cbShowPl(n){return 'Show '+n+' more line'+(n===1?'':'s');}
  function cbChevHtml(v,n,k){
    var shut=v.shut[n]!=null;
    var more=shut?v.shut[n]:k==='block'?v.bl[n]-n:v.ls.length-1;
    var lab=shut?cbShowPl(more)
      :k==='block'?'Collapse the '+cbPl(more)+' under this one'
      :'Collapse the code to this line';
    return '<span class="an-code-chev'+(shut?' shut':'')+'" role="button"'
      +' data-ln="'+n+'" data-k="'+k+'" aria-expanded="'+(!shut)+'"'
      +' title="'+lab+'" aria-label="'+lab+'">'+bic('chev')+'</span>';
  }
  function cbMoreHtml(more,n,live){
    return '<span class="an-code-more" data-ln="'+n+'" title="'
      +(live?cbShowPl(more):cbPl(more)+' collapsed')+'"></span>';
  }
  /* one line's arrow or ⋯ clicked */
  function cbFoldLine(a,n,k){
    if(k==='whole'){cbFoldSet(a,!cbShut(a),'fold');return;}
    if(k!=='block') return;
    var was=Array.isArray(a.folds)?a.folds:[];
    var on=was.filter(function(x){return x!==n;});
    if(on.length===was.length) on.push(n);
    cbFoldSet(a,on.length?on.sort(function(x,y){return x-y;}):null,'folds');
  }
  function cbFoldWire(code,a){
    function hit(e){
      return e.target&&e.target.closest
        &&e.target.closest('.an-code-chev[data-ln],.an-code-more[data-ln]');}
    ['mousedown','pointerdown','dblclick'].forEach(function(t){
      code.addEventListener(t,function(e){if(hit(e)) e.stopPropagation();});});
    code.addEventListener('click',function(e){
      var h=hit(e); if(!h) return;
      e.stopPropagation();
      var n=+h.getAttribute('data-ln'),v=cbVis(a);
      if(h.classList.contains('an-code-more')&&v.shut[n]==null) return;
      cbFoldLine(a,n,cbArrowAt(a,v,n));
    });
  }
  /* a point on a folded face is an offset into what it shows */
  function cbVisToSrc(v,off){
    var r=0;
    while(r<v.rows.length-1&&off>v.ls[v.rows[r]].length){
      off-=v.ls[v.rows[r]].length+1;r++;}
    var n=v.rows[r],base=0;
    for(var k=0;k<n;k++) base+=v.ls[k].length+1;
    return base+Math.max(0,Math.min(off,v.ls[n].length));
  }

  /* ---- What a key does in code ----
     Each answers with one edit (replace [from,to) with text, then put the
     selection at [s,e]) or null for the browser's own. One edit is one step
     of the textarea's undo, which is why they are shaped this way. They are
     pure: they read the value and the selection only. */
  function cbLineAt(v,i){return v.lastIndexOf('\n',i-1)+1;}
  function cbUnit(L){return L.ind||'    ';}
  /* one level out from an indent: to the previous stop, or one tab off */
  function cbOut(ind,unit){
    if(!ind) return ind;
    if(ind.charAt(ind.length-1)==='\t') return ind.slice(0,-1);
    var n=unit==='\t'?4:unit.length;
    return ind.slice(0,Math.max(0,ind.length-((ind.length%n)||n)));
  }
  /* the line without a trailing comment -- a marker after an even number
     of quotes, roughly, so "#" inside a string is not one */
  function cbCodePart(L,line){
    var t=line;
    (L.lc||[]).forEach(function(c){
      var i=0;
      while((i=t.indexOf(c,i))>=0){
        var pre=t.slice(0,i);
        if((pre.match(/"/g)||[]).length%2===0
           &&(pre.match(/'/g)||[]).length%2===0){t=pre;break;}
        i+=c.length;
      }
    });
    return t.replace(/\s+$/,'');
  }
  /* Enter keeps the line's indent, adds a level after a line that opens
     a block (Python's colon, a brace) and takes one off after one that
     ends it (Python's return). Between a bracket and its partner the
     partner goes down a line of its own. A line of nothing but indent
     loses it as you leave, so no trailing spaces pile up. */
  function cbKeyEnter(v,s,e,lang){
    var L=cbLangOr(lang),unit=cbUnit(L),ls=cbLineAt(v,s);
    var line=v.slice(ls,s),base=/^[ \t]*/.exec(line)[0],ind=base;
    var code=cbCodePart(L,line);
    var opens=!!code&&(L.op||/[{[(]$/).test(code);
    if(opens) ind=base+unit;
    else if(L.dd&&L.dd.test(code)) ind=cbOut(base,unit);
    var rest=v.slice(e),sp=/^[ \t]*/.exec(rest)[0].length,nx=rest.charAt(sp);
    if(opens&&((CB_PAIR[code.charAt(code.length-1)]===nx&&nx)
       ||(L.id==='html'&&rest.slice(sp,sp+2)==='</'))){
      var c=s+1+ind.length;
      return {from:s,to:e+sp,text:'\n'+ind+'\n'+base,s:c,e:c};
    }
    var from=s;
    if(line&&!line.trim()&&(!nx||nx==='\n')){from=ls;ind=base;}
    var t='\n'+ind;
    return {from:from,to:e,text:t,s:from+t.length,e:from+t.length};
  }
  /* Tab: with a caret, indent to the next stop; with lines selected,
     every line in by a level. Shift+Tab: the lines out by a level. */
  function cbKeyTab(v,s,e,lang,back){
    var L=cbLangOr(lang),unit=cbUnit(L),n=unit==='\t'?4:unit.length;
    var ls=cbLineAt(v,s);
    if(!back&&v.slice(s,e).indexOf('\n')<0){
      var t=unit;
      if(unit!=='\t') t=new Array(n-((s-ls)%n)+1).join(' ');
      return {from:s,to:e,text:t,s:s+t.length,e:s+t.length};
    }
    var eEff=(e>s&&v.charAt(e-1)==='\n')?e-1:e;
    var le=v.indexOf('\n',eEff); if(le<0) le=v.length;
    var lines=v.slice(ls,le).split('\n'),d0=0,dt=0;
    var out=lines.map(function(ln,k){
      var d=0,m;
      if(back){
        if((m=/^(\t| +)/.exec(ln))){
          d=-(m[1]==='\t'?1:Math.min(m[1].length,n));ln=ln.slice(-d);}
      } else if(ln.length||lines.length===1){ln=unit+ln;d=unit.length;}
      if(!k) d0=d;
      dt+=d;
      return ln;
    });
    var ns=Math.max(ls,s+d0),ne=(s===e)?ns:Math.max(ns,e+dt);
    return {from:ls,to:le,text:out.join('\n'),s:ns,e:ne};
  }
  /* Backspace in the indent goes back a whole level (soft tabs), and
     between an empty bracket pair takes both */
  function cbKeyBack(v,s,e,lang){
    if(s!==e||!s) return null;
    var pc=v.charAt(s-1),nc=v.charAt(s);
    if(nc&&CB_PAIR[pc]===nc) return {from:s-1,to:s+1,text:'',s:s-1,e:s-1};
    var unit=cbUnit(cbLangOr(lang));
    if(unit==='\t') return null;
    var before=v.slice(cbLineAt(v,s),s);
    if(!before||/[^ ]/.test(before)) return null;
    var k=((before.length-1)%unit.length)+1;
    return {from:s-k,to:s,text:'',s:s-k,e:s-k};
  }
  /* An opening bracket brings its partner (or wraps what is selected);
     typing the partner over the one already there steps past it; and a
     closer typed on a line of nothing but indent goes back a level. */
  function cbKeyType(v,s,e,ch,lang){
    var L=cbLangOr(lang);
    if(L.id==='plain') return null;
    var close=CB_PAIR[ch];
    if(close){
      if(s!==e) return {from:s,to:e,text:ch+v.slice(s,e)+close,s:s+1,e:e+1};
      var nx=v.charAt(s);
      if(nx&&!/[\s)\]},;:]/.test(nx)) return null;
      return {from:s,to:e,text:ch+close,s:s+1,e:s+1};
    }
    if(s!==e||(ch!==')'&&ch!==']'&&ch!=='}')) return null;
    if(v.charAt(s)===ch) return {from:s,to:s,text:'',s:s+1,e:s+1};
    var ls=cbLineAt(v,s),before=v.slice(ls,s);
    if(before&&!/\S/.test(before)){
      var o=cbOut(before,cbUnit(L));
      if(o!==before)
        return {from:ls,to:s,text:o+ch,s:ls+o.length+1,e:ls+o.length+1};
    }
    return null;
  }
  /* Ctrl+/ comments the lines out, or back in when they all are */
  function cbKeyComment(v,s,e,lang){
    var L=cbLangOr(lang),c=(L.lc||[])[0],b=(L.bc||[])[0];
    var ls=cbLineAt(v,s),eEff=(e>s&&v.charAt(e-1)==='\n')?e-1:e;
    var le=v.indexOf('\n',eEff); if(le<0) le=v.length;
    var blk=v.slice(ls,le),t;
    if(!c){
      if(!b) return null;
      var m=new RegExp('^(\\s*)'+cbQuote(b[0])+' ?([\\s\\S]*?) ?'
        +cbQuote(b[1])+'(\\s*)$').exec(blk);
      var ind=/^\s*/.exec(blk)[0];
      t=m?m[1]+m[2]+m[3]:ind+b[0]+' '+blk.slice(ind.length)+' '+b[1];
      return {from:ls,to:le,text:t,s:ls,e:ls+t.length};
    }
    var lines=blk.split('\n'),live=lines.filter(function(l){return l.trim();});
    if(!live.length) return null;
    var all=live.every(function(l){return l.trim().indexOf(c)===0;});
    var at=Math.min.apply(null,live.map(function(l){
      return /^[ \t]*/.exec(l)[0].length;}));
    var out=lines.map(function(l){
      if(!l.trim()) return l;
      if(all){
        var k=l.indexOf(c);
        return l.slice(0,k)+l.slice(k+c.length).replace(/^ /,'');
      }
      return l.slice(0,at)+c+' '+l.slice(at);
    });
    t=out.join('\n');
    if(s===e){
      var p=Math.max(ls,s+out[0].length-lines[0].length);
      return {from:ls,to:le,text:t,s:p,e:p};
    }
    return {from:ls,to:le,text:t,s:ls,e:ls+t.length};
  }

  /* ---- The box on the slide ----
     Drawn by renderAnnots (20-notes-and-tables.js) like every other kind.
     The box grows with its lines, as a text box grows with its words: no
     stored height, width handles only (autoTall), and its edge is drawn
     from the theme so a light theme still has one on a white page. */
  var CB_SIZE=1.8,CB_W=50;
  var CB_LANG_KEY='jv-code-lang',CB_THEME_KEY='jv-code-theme';
  /* a box that grows with its lines, as a text box grows with its words:
     the resize handles move its width and never give it a height */
  function autoTall(a){return !!a&&(a.k==='text'||a.k==='code');}
  function cbSize(a){return (+a.size>0)?+a.size:CB_SIZE;}
  /* what this viewer chose last, for the next box they make */
  function cbRecent(k){try{return localStorage.getItem(k)||'';}catch(e){return '';}}
  function cbKeep(k,v){try{localStorage.setItem(k,v);}catch(e){}}
  function cbLangName(v){return cbLangOr(v).name;}
  /* Code that runs is an object of its own. A code box (Text > Code) is
     coloured code and nothing more. Runnable code (Insert > Runnable code)
     is a code box with `run: 1`: Run down its side, its output under it, and
     the Code tab's Run group. A box made before this distinction never said
     which it was: one that has run (it keeps an output) or runs on a click
     in the show was meant to run, and still does. */
  function cbExe(a){
    return !!a&&a.k==='code'&&!!(a.run
      ||(a.out&&typeof a.out==='object')
      ||[].concat(a.focus||[]).some(function(f){return f&&f.fx==='run';}));
  }
  /* new runnable code is in the language that last ran: Python unless
     JavaScript was chosen */
  var CB_RUN_LANG_KEY='jv-code-run-lang';
  function cbMakeRun(src){
    /* or the one Code > Style chose for the next box */
    var rl=cbRecent(CB_RUN_LANG_KEY);
    var a=cbMake(src,CB_RUNS[rl]?rl:'python');
    a.run=1;
    return a;
  }
  /* the face: the coloured source, or in the editor a word on what an
     empty box is for. A last empty line is kept a line tall, or the
     editor's caret would sit below the box. */
  function cbFace(a,editing,gut){
    var src=String(a.text||'');
    if(!src)
      return editing?'<span class="an-code-ph">'+cbEsc(cbLangName(a.lang)
        +' code. Double-click to type')+'</span>':' ';
    /* folded, the lines cbVis keeps, each coloured as it is in the whole
       source (a line inside a string stays a string); `gut` draws the
       arrows in front of them where the box can be worked on */
    var v=cbVis(a);
    var walk=cwOf(a).length>0;   /* each line in a span of its own */
    if(!v.cut&&!gut&&!walk)
      return cbHtml(src,a.lang,a.cth)+(/\n$/.test(src)?' ':'');
    var L=cbLines(src,a.lang,a.cth);
    return v.rows.map(function(n){
      var h=L[n]||'',k=gut?cbArrowAt(a,v,n):'';
      if(gut) h='<span class="an-code-gt">'+(k?cbChevHtml(v,n,k):'')
        +'</span>'+h;
      if(v.shut[n]!=null) h+=cbMoreHtml(v.shut[n],n,gut);
      return walk?cwLineHtml(h,n):h;
    }).join('\n')+((!v.cut&&/\n$/.test(src))?'\n ':'');
  }
  /* Collapsed code (cbShut) shows the box as its first line, which ends in
     a ⋯, in the editor, the show, a print, the thumbnail and the .pptx
     alike. Typing in it shows every line until you leave. The output
     collapses on its own: `a.foldOut` 1 draws a run's output, its plots
     included, as a ⋯. The buttons say collapse and expand, as Jupyter's
     do, never "fold". Entry points: Code > Collapse code / Collapse output
     (every selected code box, one undo step), the arrow beside each in the
     box's gutter (cbChev), and the ⋯, which expands it when clicked. */
  function cbFoldSet(a,on,key){
    var s=pres.slides[cur];
    if(!s||(s.annots||[]).indexOf(a)<0) return;
    key=key||'fold';
    if(typeof histSettle==='function') histSettle();
    if(key==='fold') cbShutPut(a,!!on);
    else if(on) a[key]=(on===true?1:on);
    else delete a[key];
    markDirty();
    if(mode==='edit'){refresh();return;}
    /* in the show (Type while presenting): this slide, at its build */
    var l=stage.querySelector('.annot-layer');
    if(l) renderAnnots(l,s);
  }
  /* Collapsed output is a short ⋯: a button that expands it where the box
     can be worked on, the ⋯ alone elsewhere. What it holds is its
     tooltip. */
  function cbOutMore(a,words,live){
    var b=document.createElement(live?'button':'span');
    b.className='an-code-more an-code-more-out';
    b.title=words+(live?'. Click to expand':'');
    b.setAttribute('aria-label',b.title);
    if(!live) return b;
    b.type='button';
    ['mousedown','pointerdown','dblclick'].forEach(function(t){
      b.addEventListener(t,function(e){e.stopPropagation();});});
    b.addEventListener('click',function(e){
      e.stopPropagation();cbFoldSet(a,false,'foldOut');});
    return b;
  }
  /* The output's arrow, in the column the code's arrows are in (cbFace),
     level with the output's first line. It points down while the output is
     open and to the right while collapsed, as a notebook's do. It is drawn
     where the box can be worked on (the editor, and the show while code can
     be typed in there), never in a print, a thumbnail or an export. An
     arrow alone is an exception to words on every button, as the ? buttons
     are. */
  function cbChev(a,key){
    var on=!!a[key];
    var b=document.createElement('button');
    b.type='button';
    b.className='an-code-chev an-code-chev-out'+(on?' shut':'');
    b.setAttribute('data-fold',key);
    b.setAttribute('aria-expanded',String(!on));
    b.innerHTML=bic('chev');
    var lab=on?'Expand output':'Collapse output to a ⋯';
    b.title=lab;b.setAttribute('aria-label',lab);
    ['mousedown','pointerdown','dblclick'].forEach(function(t){
      b.addEventListener(t,function(e){e.stopPropagation();});});
    b.addEventListener('click',function(e){
      e.stopPropagation();cbFoldSet(a,!a[key],key);});
    return b;
  }
  /* Wide enough for the longest line, because code that wraps cannot be
     read. A mono glyph is about 0.62em. Type is a percent of page height
     and width a percent of page width, so the page's shape comes back in.
     Clamped to the page. */
  function cbWidth(src,size){
    var longest=0;
    String(src||'').replace(/\t/g,'    ').split('\n').forEach(function(l){
      if(l.length>longest) longest=l.length;});
    var pg=pageOf(),asp=pg.mm[1]/pg.mm[0];
    return Math.max(30,Math.min(88,
      Math.round((longest*0.62+1.8)*size*asp)+1));
  }
  /* The box's own look, from the Code tab. The background and the edge are
     the deck's colours (a.bgc and a.bdc, tokens such as '@surface' or
     'none'), and the edge's weight a.bw is in pixels on a page 720 tall (as
     a line's a.sw is, so it scales with the page). When absent, each is the
     code colours' own. */
  function cbBoxBg(a,T){return (a.bg!==0&&a.bgc)?tokVal(a.bgc):T.bg;}
  function cbBoxEdge(a,T){
    if(a.bdc==='none'||a.bw===0) return 'transparent';
    return a.bdc?tokVal(a.bdc):T.edge;
  }
  /* Code is run in the show by Run during presentation (`cbShowRun`), or by
     Edit during presentation (`cbLive`), which includes it. Typing in the
     show is cbLive alone. */
  function cbShowRuns(){
    return mode==='view'&&!printAll&&!!(pres&&(pres.cbShowRun||pres.cbLive));
  }
  /* An empty code box is a dark bar to an audience, so outside the editor
     it is not drawn: not in the show, a print or a picture. It stays where
     the show lets it be typed in (Edit during presentation) or once it has
     an answer to show. */
  function cbBlankOut(a,editing){
    if(editing||String(a.text||'').trim()) return false;
    if(mode==='view'&&!printAll&&pres&&pres.cbLive) return false;
    return !(typeof cbOuts!=='undefined'&&cbRunOf(a));
  }
  /* the arrows' column, where the box can be worked on */
  function cbGut(editing){
    return !!(editing||(mode==='view'&&!printAll&&pres&&pres.cbLive));}
  function codeBoxEl(layer,s,a,i,editing){
    var T=cbTheme(a.cth),L=cbLangOr(a.lang);
    var d=document.createElement('div');
    d.className='an-item an-code'+(selAnnot===i?' sel':'');
    var ap=anchorPos(a,a.w,a.h);
    d.style.left=ap.x+'%';d.style.top=ap.y+'%';
    d.style.width=(a.w||CB_W)+'%';
    d.style.fontSize='calc('+fontPx(layer,cbSize(a))
      +' * var(--talk-text,1))';
    d.style.background=cbBoxBg(a,T);d.style.color=T.fg;
    d.style.borderColor=cbBoxEdge(a,T);
    if(a.bw>0) d.style.borderWidth=Math.max(0.5,a.bw*pageScale(layer))+'px';
    if(a.bdc) d.style.borderStyle=olkBorder(a.bds);
    d.style.setProperty('--cb-sel',cbDark(T)?'#ffffff38':'#1f6feb2e');
    d.style.setProperty('--cb-ink',T.fg);
    d.style.setProperty('--cb-edge',T.edge);
    d.style.setProperty('--cb-acc',T.fn||T.kw);   /* Run on output */
    d.style.setProperty('--cb-err',cbDark(T)?'#ff9b93':'#c62828');
    applyCommon(d,a);
    d.setAttribute('data-idx',i);
    d.setAttribute('data-lang',L.id);
    /* the source, in a frame of its own: the editor's textarea lies over
       this and not over the output under it */
    var src=document.createElement('div');
    src.className='an-code-src';
    var pre=document.createElement('pre');
    pre.className='an-code-pre';
    var code=document.createElement('code');
    var gut=cbGut(editing);
    code.innerHTML=cbFace(a,editing,gut);
    if(gut) cbFoldWire(code,a);
    pre.appendChild(code);
    src.appendChild(pre);
    d.appendChild(src);
    var say=cwSayEl(a);   /* a walkthrough's words */
    if(say) d.appendChild(say);
    /* what it printed last (kept with the deck, so it is in the show, a
       print and every export as well as here), but in the show a box that
       runs on a click keeps it off the slide until that click, and on the
       click until the run has begun, where it runs: on the stage */
    var hold=false;
    if(!editing&&mode==='view'&&!printAll&&cbRunClick(a)){
      if(!cbRunReached(s,a)){hold=true;cbShowForget(s,a);}
      else if(cbRunnable(a)&&!fxStill()&&!!stage&&stage.contains(layer)
        &&cbRunNow(s,a)&&cbShowRan.get(a)!==cur+':'+revealCount) hold=true;
    }
    /* its sliders (48t), here from the start: what is under the box or tied
       to it goes by how tall it is */
    if(sldOnStage(layer)) sldInto(d,a,s,layer);
    var out=cbOutEl(a,editing,hold);
    if(out){
      d.appendChild(out);
      if(typeof cbOutFit==='function') cbOutFit(d,layer);
    }
    /* Run, down its side. Code that runs wears the button in the editor
       whether or not it is selected, and in the show when it can be typed
       in there (Edit during presentation) or run there (Run during
       presentation). Code > Run button turns it off for the presentation
       (`cbBtnOff`). Never in a print or a thumbnail. */
    var live=!editing&&cbShowRuns();
    /* ...or in the output's top left corner, where the first line printed
       starts (Code > Run on output, `pres.cbBtnOut`): the output draws it,
       through cbOutEl and cbOnOut */
    if((editing||live)&&cbRunnable(a)&&!(pres&&pres.cbBtnOff)
       &&!(pres&&pres.cbBtnOut))
      d.appendChild(cbSideBtn(a));
    /* collapsed, the lines folded end in a ⋯ (cbFace) */
    if(cbVis(a).cut) d.classList.add('an-code-folded');
    /* Edit in present is the deck's switch (Code > Edit in Present): in the
       show a code box can be clicked into, typed in and run, with Run down
       its side */
    if(!editing&&mode==='view'&&!printAll&&pres&&pres.cbLive){
      d.classList.add('an-code-live');
      /* Escape leaves a full-screen show however it is caught (the
         browser's own), so the way out of the box is named */
      /* (as a name, not a tip over the audience's slide) */
      d.setAttribute('aria-label',lockedAll(a)
        /* a locked box refuses the click that types (codeEditOpen) */
        ?'This code box is locked'+(cbRunnable(a)?'; Run still runs it':'')
        :'Click to type; Shift+Enter runs, Ctrl+Enter leaves');
      /* no language label in the show */
      ['mousedown','pointerdown','click','dblclick'].forEach(function(t){
        d.addEventListener(t,function(e){e.stopPropagation();});});
      d.addEventListener('click',function(e){
        if(e.target.closest&&e.target.closest('.an-code-tab,.an-code-ta,.an-code-out'))
          return;
        codeEditOpen(layer,i,cbOffsetAt(code,e.clientX,e.clientY));
      });
    }
    if(editing){
      if(mode==='edit') d.appendChild(cbChrome(a));   /* never in the show */
      d.appendChild(mkResize('Drag to change the width',1));
      d.appendChild(mkRotate());
      /* the double-click that opens it puts the caret where you pointed */
      d.addEventListener('dblclick',function(e){
        if(tool!=='select') return;
        if(e.target.closest&&e.target.closest('.an-code-tab,.an-code-ta,.an-code-out'))
          return;
        e.stopPropagation();   /* grouped or not */
        codeEditOpen(layer,i,cbOffsetAt(code,e.clientX,e.clientY));
      });
    }
    return d;
  }
  /* ---- The label on its edge ----
     A slim label on the top edge naming the language, shown while the box
     is selected or being typed in and drawn in the editor only, never in
     the show, a print, a thumbnail or an export. There the box looks like a
     normal text box. Run is down the box's side. The language, colours,
     size and box settings are on the Code tab. */
  function cbChrome(a){
    var bar=document.createElement('div');
    bar.className='an-code-tab';
    var ic=document.createElement('span');
    ic.className='an-code-ic';ic.innerHTML=bic('code');
    bar.appendChild(ic);
    var nm=document.createElement('span');
    nm.className='an-code-lang';nm.textContent=cbLangName(a.lang);
    bar.appendChild(nm);
    /* Collapse code and Collapse output are the arrows beside the code and
       its output (cbChev), not buttons here. Run is down the box's side
       (cbSideBtn), not here. */
    /* the layer's mousedown would start a move under the label, and its
       double-click open the editor */
    ['mousedown','pointerdown','click','dblclick'].forEach(function(t){
      bar.addEventListener(t,function(e){e.stopPropagation();});});
    bar.addEventListener('keydown',keysHeld);
    return bar;
  }
  /* ---- The Code tab ----
     Run and Clear output for the selected code, and its Style: the theme,
     the language, the text size in points (the same sizePt/ptSize a text
     box's size field uses), the background and the border through the
     colour menu text boxes have. Every control on the selection goes
     through fmtApply, so it reaches every selected code box and is one undo
     step. showFmt calls cbDeckSync and cbTabSync for the values. */
  function cbCodeOnly(fn){return function(x){if(x&&x.k==='code') fn(x);};}
  function cbTabSync(a){
    /* Run, or Stop for the box this one is */
    var rb=$('#cb-run'),o=cbRunOf(a),busy=!!o&&o.state!=='done';
    if(rb&&cbRunnable(a)&&rb.classList.contains('busy')!==busy)
      cbRunLook(rb,a);
    var rc=$('#cb-runclick'),sl=$('#cb-sliders');
    if(rc) rc.setAttribute('aria-pressed',String(!!cbRunClick(a)));
    if(sl) sl.setAttribute('aria-pressed',String(!!sldOf(a).length));
    /* Ordinary Text > Code text never exposes this switch. For a runnable
       object it remains a pressed state, and for code that runs only
       runnable languages remain in the menu. */
    var ex=$('#cb-exe'),exe=cbExe(a);
    if(ex) ex.setAttribute('aria-pressed',String(exe));
    var fd=$('#cb-fold');
    if(fd) fd.setAttribute('aria-pressed',String(cbShut(a)));
    var fdo=$('#cb-foldout');
    if(fdo) fdo.setAttribute('aria-pressed',String(!!a.foldOut));
    $$('#cb-lang option').forEach(function(o){
      var hide=exe&&!CB_RUNS[o.value]&&o.value!==cbLangOr(a.lang).id;
      if(o.hidden!==hide) o.hidden=hide;
    });
  }
  /* The presentation's code switches, on the Code tab whether or not
     anything is selected: Share variables, the Data folder, the Run button
     down the side and Type while presenting. Also the Style group, which
     shows the selected code box's style or, with none selected, the next
     one's. showFmt calls it on every pass, for the selection and the
     deselection. */
  function cbDeckSync(){
    if(!pres) return;
    var sh=$('#cb-share');
    if(sh) sh.setAttribute('aria-pressed',String(!pres.cbIso));
    cbDataSync();
    var lv=$('#cb-live');
    if(lv) lv.setAttribute('aria-pressed',String(!!pres.cbLive));
    var sr=$('#cb-showrun');   /* editing includes running */
    if(sr) sr.setAttribute('aria-pressed',
      String(!!(pres.cbShowRun||pres.cbLive)));
    var bb=$('#cb-btn');
    if(bb) bb.setAttribute('aria-pressed',String(!pres.cbBtnOff));
    var bo=$('#cb-btnout');
    if(bo) bo.setAttribute('aria-pressed',
      String(!!pres.cbBtnOut&&!pres.cbBtnOff));
    var st=cbStyleNow(),T=cbTheme(st.cth);
    var dt=$('#cb-deftheme');
    if(dt&&document.activeElement!==dt) dt.value=T.id;
    var ls=$('#cb-lang');
    if(ls&&document.activeElement!==ls) ls.value=cbLangOr(st.lang).id;
    var sz=$('#cb-size');
    if(sz&&document.activeElement!==sz) sz.value=ptShow(sizePt(cbSize(st)));
    /* the chips in the two colour doors wear what the box wears */
    var bgc=$('#cb-bgbtn .cb-chip'),bdc=$('#cb-bdbtn .cb-chip');
    if(bgc) bgc.style.background=cbBoxBg(st,T);
    if(bdc){
      var e=cbBoxEdge(st,T);
      /* a ring of the colour inside the square's own edge */
      bdc.style.setProperty('--cb-ring',e==='transparent'?'':e);
      bdc.classList.toggle('none',e==='transparent');
    }
  }
  /* ---- The Code tab's Style, before adding and after ----
     Code > Style is always there: the theme, the language, the text size,
     the background, the border and the Run button. With a code box selected
     each is that box's, through fmtApply (every selected code box, one undo
     step). With none selected each is what the next code box you add is
     made with (kept by this browser, as the theme and the language always
     were: cbMake reads them). Apply to gives the theme, size, background
     and border to every code box on this slide, in a section, on every
     slide or on the slides you tick, using the scopes a transition has
     (openTransScope), in one undo step. */
  var CB_NEXT_KEY='jv-code-next';
  var CB_STYLE_KEYS=['cth','size','bgc','bdc','bw'];
  function cbSelCode(){
    var s=pres&&pres.slides[cur];
    var a=(s&&typeof selAnnot==='number')?annotByIdx(s,selAnnot):null;
    return (a&&a.k==='code')?a:null;
  }
  function cbThemeNew(){
    var th=cbRecent(CB_THEME_KEY);
    return (th&&cbTheme(th).id===th)?th:CB_THEMES[0].id;
  }
  function cbThemeSet(x,v){
    if(v===CB_THEMES[0].id) delete x.cth; else x.cth=v;
  }
  /* the next code box's style: {cth, lang, size, bgc, bdc, bw} */
  function cbNext(){
    var o={};
    try{o=JSON.parse(cbRecent(CB_NEXT_KEY)||'{}')||{};}catch(e){o={};}
    var n={};
    if(+o.size>0) n.size=+o.size;
    if(typeof o.bgc==='string'&&o.bgc) n.bgc=o.bgc;
    if(typeof o.bdc==='string'&&o.bdc) n.bdc=o.bdc;
    if(+o.bw>0) n.bw=+o.bw;
    var th=cbThemeNew(); if(th!==CB_THEMES[0].id) n.cth=th;
    var lg=cbLangId(cbRecent(CB_LANG_KEY)); if(lg) n.lang=lg;
    return n;
  }
  function cbNextKeep(n){
    var o={};
    ['size','bgc','bdc','bw'].forEach(function(k){if(n[k]!=null) o[k]=n[k];});
    cbKeep(CB_NEXT_KEY,JSON.stringify(o));
    cbKeep(CB_THEME_KEY,n.cth||CB_THEMES[0].id);
  }
  /* what the Style group shows and changes */
  function cbStyleNow(){
    var sel=cbSelCode(); if(sel) return sel;
    var n=cbNext();n.k='code';return n;
  }
  /* a change from the Style group: to the selected code, or the next */
  function cbStyleDo(fn){
    if(cbSelCode()){fmtApply(cbCodeOnly(fn));return true;}
    var n=cbNext();fn(n);cbNextKeep(n);
    cbDeckSync();
    return false;
  }
  /* the style Apply to gives: the selected box's, or the next one's */
  function cbStyleOf(){
    var a=cbStyleNow(),out={};
    CB_STYLE_KEYS.forEach(function(k){if(a[k]!=null) out[k]=a[k];});
    return out;
  }
  function cbStyleGive(idxs,st,what){
    var n=0,keep=cbSelCode();
    (idxs||[]).forEach(function(i){
      var sl=(pres.slides||[])[i]; if(!sl) return;
      if(typeof slideReadOnly==='function'&&slideReadOnly(sl)) return;
      (sl.annots||[]).forEach(function(a){
        if(!a||a.k!=='code'||a===keep) return;
        var was=JSON.stringify(CB_STYLE_KEYS.map(function(k){return a[k];}));
        CB_STYLE_KEYS.forEach(function(k){
          if(st[k]!=null) a[k]=st[k]; else delete a[k];});
        delete a.bg;
        if(JSON.stringify(CB_STYLE_KEYS.map(function(k){return a[k];}))!==was)
          n++;
      });
    });
    if(!n){toast('Every code box '+what+' has this style already');return;}
    markDirty();refresh();
    toast(n+' code box'+(n===1?'':'es')+' '+what+' now '
      +(n===1?'has':'have')+' this style'+(n>1?'. Ctrl+Z undoes it':''));
  }
  function cbThemeScope(btn){
    var old=$('#cb-theme-menu'); if(old){overlayDrop(old);return;}
    var st=cbStyleOf(),name=cbTheme(st.cth).name;
    var m=document.createElement('div');
    m.className='sh-menu match-menu';m.id='cb-theme-menu';
    function row(icon,label,tip,fn){
      var b=document.createElement('button');
      b.className='dbtn vw-opt';
      b.innerHTML=bic(icon)+' ';
      /* a section name is user data and stays a text node */
      b.appendChild(document.createTextNode(label));
      if(tip) b.title=tip;
      b.addEventListener('click',function(e){
        e.stopPropagation();overlayDrop(m);fn();});
      m.appendChild(b);
      return b;
    }
    if(typeof menuHead==='function')
      menuHead(m,'give this style ('+name+', '
        +ptShow(sizePt(cbSize(st)))+' pt) to');
    row('frame','Code on this slide','Every code box on this slide',
      function(){cbStyleGive([cur],st,'on this slide');});
    var runs=(typeof sectionRuns==='function')
      ?sectionRuns().filter(function(r){return r.id;}):[];
    runs.forEach(function(r){
      var idxs=[],i;
      for(i=r.at;i<r.at+r.n;i++) idxs.push(i);
      row('film',r.name,'Every code box in this section',function(){
        cbStyleGive(idxs,st,'in “'+r.name+'”');});
    });
    row('together','Code on every slide','Every code box in the presentation',
      function(){cbStyleGive((pres.slides||[]).map(function(s,i){return i;}),
        st,'in this presentation');});
    row('scope','Choose slides','',
      function(){
        transScopeDlg(null,{
          what:'Gives the code on the slides you tick this style: '+name
            +', '+ptShow(sizePt(cbSize(st)))+' pt.',
          give:function(list){cbStyleGive(list,st,list.length===1
            ?'on that slide':('on '+list.length+' slides'));}});
      });
    overlayMount(btn,m);
  }
  /* the Background and Border doors: the colour menu text boxes have
     (Home > Box style), on the selected code box or the next one */
  function cbColourDoor(btn,mode){
    if(typeof cpCodeDoor!=='function') return;
    var sel=cbSelCode();
    cpCodeDoor(btn,mode,sel?null:cbNext(),sel?null:function(k,v){
      cbStyleDo(function(x){
        if(k==='fill'){delete x.bg;if(v) x.bgc=v; else delete x.bgc;}
        else if(k==='border'){
          if(v) x.bdc=v; else delete x.bdc;
          if(v==='none') delete x.bw;
        } else if(k==='bw'){
          if(!x.bdc||x.bdc==='none') x.bdc='@line';
          if(v>1) x.bw=v; else delete x.bw;
        }
      });
    });
  }
  /* the language of the code selected, or of the next one */
  function cbLangSet(v){
    cbKeep(CB_LANG_KEY,v);
    /* the old language's answer does not belong under the new code */
    if(cbSelCode()) fmtApply(cbCodeOnly(function(x){
      if(cbLangOr(x.lang).id!==v&&x.out) delete x.out;
      x.lang=v;}));
    else{
      if(CB_RUNS[v]) cbKeep(CB_RUN_LANG_KEY,v);
      toast('The next code box you add is '+cbLangName(v));
    }
  }
  function codeBoot(){
    var ls=$('#cb-lang');
    if(ls){
      CB_LANGS.forEach(function(L){
        var o=document.createElement('option');o.value=L.id;o.textContent=L.name;
        ls.appendChild(o);});
      ls.addEventListener('change',function(){cbLangSet(ls.value);});
    }
    /* the theme, selection or none */
    var dt=$('#cb-deftheme');
    if(dt){
      CB_THEMES.forEach(function(t){
        var o=document.createElement('option');o.value=t.id;o.textContent=t.name;
        dt.appendChild(o);});
      dt.addEventListener('change',function(){
        var v=dt.value;
        if(!cbStyleDo(function(x){cbThemeSet(x,v);}))
          toast('New code boxes will be '+cbTheme(v).name);
        else cbKeep(CB_THEME_KEY,v);
      });
    }
    var tt=$('#cb-themeto');
    if(tt) tt.addEventListener('click',function(e){
      e.stopPropagation();cbThemeScope(tt);});
    var bgb=$('#cb-bgbtn'),bdb=$('#cb-bdbtn');
    if(bgb) bgb.addEventListener('click',function(e){
      e.stopPropagation();cbColourDoor(bgb,'fill');});
    if(bdb) bdb.addEventListener('click',function(e){
      e.stopPropagation();cbColourDoor(bdb,'border');});
    var sz=$('#cb-size');
    if(sz) sz.addEventListener('change',function(){
      var pt=+sz.value; if(!(pt>0)) return;
      cbStyleDo(function(x){x.size=sizeClamp(ptSize(pt));});
    });
    /* code steps as text does */
    function step(dir){return function(){
      cbStyleDo(function(x){
        x.size=sizeClamp(ptSize(ptStep(sizePt(cbSize(x)),dir)));});};}
    var sm=$('#cb-smaller'),bg=$('#cb-bigger');
    if(sm) sm.addEventListener('click',step(-1));
    if(bg) bg.addEventListener('click',step(1));
    var run=$('#cb-run');
    if(run) run.addEventListener('click',function(){
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
      if(a&&a.k==='code') cbRun(a);
    });
    var clr=$('#cb-clear');
    if(clr) clr.addEventListener('click',function(){
      /* cleared, it is still code that runs */
      fmtApply(cbCodeOnly(function(x){
        if(cbExe(x)) x.run=1;
        if(x.out&&typeof x.out==='object') delete x.out;}));
    });
    /* every code box's output, on every slide, as one undo step */
    var ca=$('#cb-clearall');
    if(ca) ca.addEventListener('click',function(){cbClearAll();});
    /* collapse every selected code box's code, or expand it, as the
       selected one says (as Run as animation does), and its output the same
       way */
    var fd=$('#cb-fold');
    if(fd) fd.addEventListener('click',function(){
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
      var on=!cbShut(a);
      fmtApply(cbCodeOnly(function(x){
        cbShutPut(x,on&&!!cbFoldOf(x.text));}));
      if(on&&a&&!cbFoldOf(a.text))
        toast('Code of one line has nothing to collapse');
    });
    var fdo=$('#cb-foldout');
    if(fdo) fdo.addEventListener('click',function(){
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
      var on=!(a&&a.foldOut);
      fmtApply(cbCodeOnly(function(x){
        if(on&&cbExe(x)) x.foldOut=1; else delete x.foldOut;}));
      if(on&&a&&!(a.out&&typeof a.out==='object'))
        toast('New output will show as one line');
    });
    /* every box, the variables, and whether they are shared */
    var all=$('#cb-runall');
    if(all) all.addEventListener('click',function(){cbRunAll();});
    var rs=$('#cb-restart');
    if(rs) rs.addEventListener('click',function(){
      cbRestart();
      toast('Variables cleared'+(scrList().some(function(sc){
        return sc&&sc.init;})
        ?'. Scripts marked Run at start will run again':''));
    });
    /* Escape in a code box being typed in while presenting leaves the box,
       not the show, and on a slider on the slide (48t) it leaves the slider.
       The editor's Escape ladder reads keys at capture and would take it as
       "stop presenting", so, as the talk tools do (51-talk-tools.js), this
       answers first, at capture, and only when one of them has the keys in
       the show. */
    document.addEventListener('keydown',function(e){
      if(e.key!=='Escape'||mode!=='view') return;
      var t=document.activeElement;
      if(!t||!t.closest||!t.closest('.an-code-ta,.an-kn')) return;
      e.preventDefault();e.stopPropagation();
      t.blur();
    },true);
    /* In the show, Run as animation (Run on a click) gives the box (every
       selected box of code that runs) the Run the code focus, a step of the
       slide's animation on a click of its own at the end, or takes it away.
       Typing while presenting is the deck's switch. */
    var rc=$('#cb-runclick');
    if(rc) rc.addEventListener('click',function(){
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
      var on=!(a&&cbRunClick(a));
      fmtApply(cbCodeOnly(function(x){
        if(!on){cbRunOff(x);return;}
        if(cbExe(x)&&!cbRunClick(x))
          focusAdd(x,{at:nextAnimOrder(s),fx:'run'});
      }));
      if(typeof animPaneSync==='function') animPaneSync();
      toast(on?'This code runs on a click of its own when presenting'
        :'This code no longer has a click of its own');
    });
    /* which of its values have a slider on the slide (48t2) */
    var sl=$('#cb-sliders');
    if(sl) sl.addEventListener('click',function(){
      var s=pres.slides[cur];
      sldAsk(s&&annotByIdx(s,selAnnot));});
    /* Runnable code may be made display-only, but ordinary code text cannot
       be made executable here. Execution starts only from Insert >
       Runnable code. Turning it off is one undo step. */
    var ex=$('#cb-exe');
    if(ex) ex.addEventListener('click',function(){
      var s=pres.slides[cur],a=s&&annotByIdx(s,selAnnot);
      if(!cbExe(a)) return;
      fmtApply(cbCodeOnly(function(x){
        delete x.run;
        if(x.out&&typeof x.out==='object') delete x.out;
        cbRunOff(x);
      }));
      if(typeof animPaneSync==='function') animPaneSync();
      toast('This code no longer runs');
    });
    /* the Run button down the side, for the whole presentation */
    var bb=$('#cb-btn');
    if(bb) bb.addEventListener('click',function(){
      if(pres.cbBtnOff) delete pres.cbBtnOff; else pres.cbBtnOff=1;
      markDirty();refresh();
      bb.setAttribute('aria-pressed',String(!pres.cbBtnOff));
      toast(pres.cbBtnOff
        ?'Run buttons hidden. Use the Code tab or Shift+Enter'
        :'Run buttons shown');
      cbDeckSync();
    });
    /* Run on the output's top left, or down the side again. Turning it on
       turns the button back on if it was off, since the press is for seeing
       it. */
    var bo=$('#cb-btnout');
    if(bo) bo.addEventListener('click',function(){
      var on=!(pres.cbBtnOut&&!pres.cbBtnOff);
      if(on){pres.cbBtnOut=1;delete pres.cbBtnOff;}
      else delete pres.cbBtnOut;
      markDirty();refresh();
      cbDeckSync();
      toast(on?'Run is now above the output, on the left'
        :'Run is now down the side');
    });
    /* Edit during presentation (`cbLive`) and Run during presentation
       (`cbShowRun`). Editing includes running, so turning Edit on turns Run
       on too, and turning Run off turns Edit off. Turning Edit off leaves
       Run as it is. Turning Run on brings the Run button back if it was
       off, since the press is for seeing it. */
    var lv=$('#cb-live');
    if(lv) lv.addEventListener('click',function(){
      if(pres.cbLive) delete pres.cbLive;
      else{pres.cbLive=1;pres.cbShowRun=1;}
      markDirty();
      refresh();   /* the side Run button follows it in the show */
      cbDeckSync();
      toast(pres.cbLive
        ?'Code can be changed while presenting'
        :'Code cannot be changed while presenting');
    });
    var sr=$('#cb-showrun');
    if(sr) sr.addEventListener('click',function(){
      var on=!(pres.cbShowRun||pres.cbLive);
      if(on){pres.cbShowRun=1;delete pres.cbBtnOff;}
      else{delete pres.cbShowRun;delete pres.cbLive;}
      markDirty();
      refresh();
      cbDeckSync();
      toast(on
        ?'Code can be run while presenting'
        :'Code cannot be run while presenting');
    });
    /* the folder Python reads its files from */
    var dd=$('#cb-data');
    if(dd) dd.addEventListener('click',cbDataDoor);
    var sh=$('#cb-share');
    if(sh) sh.addEventListener('click',function(){
      if(pres.cbIso) delete pres.cbIso; else pres.cbIso=1;
      markDirty();
      sh.setAttribute('aria-pressed',String(!pres.cbIso));
      toast(pres.cbIso
        ?'Each code box now has its own variables'
        :'Code boxes now share their variables');
    });
  }
  /* the character a point on the face is over, for the caret */
  function cbOffsetAt(root,x,y){
    var node=null,off=0,n,at=0;
    try{
      if(document.caretRangeFromPoint){
        var r=document.caretRangeFromPoint(x,y);
        if(r){node=r.startContainer;off=r.startOffset;}
      } else if(document.caretPositionFromPoint){
        var p=document.caretPositionFromPoint(x,y);
        if(p){node=p.offsetNode;off=p.offset;}
      }
    }catch(e){}
    if(!node||node.nodeType!==3||!root.contains(node)) return null;
    var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
    while((n=w.nextNode())){
      if(n===node) return at+off;
      at+=n.nodeValue.length;
    }
    return null;
  }
  /* ---- Typing in it ----
     The textarea sits over the face with the face's own font, size, padding
     and wrapping, its words transparent and its caret in the theme's ink.
     What you see is the coloured copy underneath, redrawn on each key. The
     model is written quietly as you type (a crash costs a phrase) and
     loudly as you leave (one undo step for the visit), as a text box does.
     liveEdOn puts it with the open editors, so a render, a save or a
     closing tab settles it first. */
  function codeEditOpen(layer,i,at){
    var s=pres.slides[cur],a=s&&(s.annots||[])[i];
    /* the editor's, and the show's when the deck says so */
    var may=mode==='edit'||(mode==='view'&&!printAll&&!!(pres&&pres.cbLive));
    if(!a||a.k!=='code'||!layer||!may) return false;
    /* a fully locked box is not typed into, as a locked text box is not.
       This applies in the editor, and in the show with Edit in Present on,
       where there is no Object tab. */
    if(lockedAll(a)){
      toast(mode==='edit'
        ?'This code box is locked. Unlock it on the Object tab'
        :'This code box is locked');
      return true;
    }
    var box=layer.querySelector('.an-item.an-code[data-idx="'+i+'"]');
    if(!box) return false;
    var ta=box.querySelector('.an-code-ta');
    if(ta){ta.focus();return true;}
    /* a folded box's face is some of its lines, so a point on it is an
       offset into those; typing shows every line */
    var v0=(at!=null)?sldAs(a,function(){return cbVis(a);}):null;
    if(v0&&v0.cut) at=cbVisToSrc(v0,at);
    var code=box.querySelector('.an-code-pre code');
    /* (as it is on the slide, with the values its sliders are at: 48t) */
    var L=cbLangOr(a.lang),opened=sldText(a),last=opened,typeT=null;
    ta=document.createElement('textarea');
    ta.className='an-code-ta';
    ta.spellcheck=false;
    ['autocomplete','autocorrect','autocapitalize'].forEach(function(k){
      ta.setAttribute(k,'off');});
    ta.setAttribute('aria-label',L.name+' code');
    ta.placeholder='Type or paste '+L.name+' code';
    ta.value=opened;
    ta.style.caretColor=cbTheme(a.cth).fg;
    cbHistory(ta);
    (box.querySelector('.an-code-src')||box).appendChild(ta);
    box.classList.add('an-editing');
    function paint(){
      if(code) code.innerHTML=ta.value
        ?cbHtml(ta.value,a.lang,a.cth)+(/\n$/.test(ta.value)?' ':''):' ';
    }
    function commit(quiet){
      var v=ta.value.replace(/\r/g,'');
      if(v===last) return;
      /* the deck moved on under the editor (an undo, another slide):
         these words are not this deck's any more */
      var s2=pres.slides[cur];
      if(!s2||(s2.annots||[]).indexOf(a)<0) return;
      cwFollow(a,last,v);   /* a step's lines go with the code */
      last=v;a.text=v;
      delete a.folds;   /* not the lines that were folded */
      sldTyped(a,v);
      markDirty(quiet);
      /* the Walkthrough pane shows these lines. Not at once: a press on one
         of its buttons may be what ended the typing, and drawing the pane
         again would take the button from under it. */
      setTimeout(cwPaneSync,250);
    }
    paint();
    ta.__jvFlush=function(){clearTimeout(typeT);commit(true);};
    liveEdOn(ta);
    ta.addEventListener('input',function(){
      paint();
      /* a line longer than the box widens it, as far as the page edge,
         for cbWidth's reason. Never narrower: you sized it, and the lines
         it opened with fit the size you gave it, so only a longer one
         counts. An anchored box stays as it is -- its x is measured from
         the edge that would move. */
      if(!a.anch){
        var want=cbWidth(ta.value,cbSize(a)),now=a.w||CB_W;
        if(want>now&&want>cbWidth(opened,cbSize(a))){
          a.w=Math.max(now,Math.min(want,98-(+a.x||0)));
          box.style.width=a.w+'%';
        }
      }
      /* a new line makes it taller: the linked-to label keeps under it */
      if(typeof cmpChipPaint==='function')
        cmpChipPaint(box.closest('.annot-layer'));
      clearTimeout(typeT);
      typeT=setTimeout(function(){commit(true);},900);
    });
    ta.addEventListener('keydown',function(e){cbKey(e,ta,a);});
    /* the caret's own clicks: never a move, a marquee or a second open */
    ['mousedown','pointerdown','click','dblclick'].forEach(function(t){
      ta.addEventListener(t,function(e){e.stopPropagation();});});
    ta.addEventListener('blur',function(){
      clearTimeout(typeT);
      liveEdOff(ta);
      delete ta.__jvFlush;
      commit(true);
      cwNote(a,ta);   /* the lines highlighted, for Add step */
      ta.remove();
      box.classList.remove('an-editing');
      sldAs(a,function(){
        if(code) code.innerHTML=cbFace(a,true,true);
        if(cwOf(a).length) cwPaintEl(box,s,a);});
      if(last!==opened) markDirty();
    });
    ta.focus();
    var p=(at==null)?ta.value.length:Math.max(0,Math.min(at,ta.value.length));
    try{ta.setSelectionRange(p,p);}catch(e){}
    return true;
  }
  /* ---- One undo step a run of typing ----
     Chromium ends a textarea's own run of typing whenever the page's DOM
     changes between two keys, and the coloured copy under these textareas
     is rewritten on every key, so undo would go letter by letter. The
     editor therefore keeps its own steps: a run of typing is one step,
     ended by a pause, by the caret put somewhere else or by any other kind
     of edit (a paste, a cut, a delete, Enter, Tab, a bracket pair), each of
     which is a step of its own. Ctrl+Z steps back and Ctrl+Y or
     Ctrl+Shift+Z forward, and the browser's own Undo and Redo (its menu)
     arrive as historyUndo and historyRedo and are taken here too. The steps
     are the textarea's while it is open; the deck's undo is one step for
     the whole visit. */
  var CB_UNDO_PAUSE=1000,CB_UNDO_MAX=300;
  function cbHistory(ta){
    var past=[],future=[],run='',at=0,end=-1;
    function now(){return {v:ta.value,s:ta.selectionStart,e:ta.selectionEnd};}
    function mark(kind){
      var t=Date.now(),s=ta.selectionStart;
      /* a run: the same kind of key -- letters, or Backspace, or Delete
         -- going on from where the last one left the caret */
      if(!(kind===run&&/^(type|deleteContent(Back|For)ward)$/.test(kind)
           &&t-at<CB_UNDO_PAUSE&&s===ta.selectionEnd&&s===end)){
        past.push(now());
        if(past.length>CB_UNDO_MAX) past.shift();
      }
      future.length=0;run=kind;at=t;
    }
    function put(st){
      ta.value=st.v;
      try{ta.setSelectionRange(st.s,st.e);}catch(e){}
      run='';end=-1;
      ta.dispatchEvent(new Event('input',{bubbles:true}));
    }
    function undo(){if(past.length){future.push(now());put(past.pop());}}
    function redo(){if(future.length){past.push(now());put(future.pop());}}
    ta.addEventListener('beforeinput',function(e){
      var it=e.inputType||'';
      if(it==='historyUndo'){e.preventDefault();undo();return;}
      if(it==='historyRedo'){e.preventDefault();redo();return;}
      if(ta.__jvApplying) return;
      mark(it==='insertText'?'type':it||'edit');
    });
    ta.addEventListener('input',function(){end=ta.selectionEnd;});
    ta.__jvHist={mark:mark,undo:undo,redo:redo};
  }
  /* one edit from the helpers above, as one step of the editor's undo
     (cbHistory) -- and of the textarea's own, where it still has one:
     execCommand is the only way in that the browser's undo records */
  function cbApply(ta,ed){
    var v=ta.value;
    if(ed.text!==v.slice(ed.from,ed.to)){
      if(ta.__jvHist) ta.__jvHist.mark('edit');
      ta.setSelectionRange(ed.from,ed.to);
      var ok=false;
      ta.__jvApplying=1;
      try{
        ok=document.execCommand(ed.text?'insertText':'delete',false,ed.text);
      }catch(err){}
      ta.__jvApplying=0;
      if(!ok||ta.value===v){
        ta.setRangeText(ed.text,ed.from,ed.to,'end');
        ta.dispatchEvent(new Event('input',{bubbles:true}));
      }
    }
    try{ta.setSelectionRange(ed.s,ed.e);}catch(err){}
  }
  function cbKey(e,ta,a){
    /* the file's own keys (F5, Save, Print) go on to the deck's handler,
       with the code kept first */
    if(fileKey(e)){if(ta.__jvFlush) ta.__jvFlush();return;}
    /* every other key typed here is the code's: none may reach the canvas's
       single-letter shortcuts, Delete or the arrows */
    e.stopPropagation();
    var mod=e.ctrlKey||e.metaKey;
    if(e.key==='Escape'){e.preventDefault();ta.blur();return;}
    if(mod&&e.key==='Enter'){e.preventDefault();ta.blur();return;}
    /* Shift+Enter runs it, as it runs a notebook's cell */
    if(e.key==='Enter'&&e.shiftKey&&!e.altKey&&cbRunnable(a)){
      e.preventDefault();cbRun(a);return;}
    /* the editor's own steps (cbHistory), not the browser's letter by
       letter */
    if(mod&&!e.altKey&&ta.__jvHist&&/^[zy]$/i.test(e.key)){
      e.preventDefault();
      if(e.key==='y'||e.key==='Y'||e.shiftKey) ta.__jvHist.redo();
      else ta.__jvHist.undo();
      return;
    }
    if(e.isComposing||e.altKey) return;
    var v=ta.value,s=ta.selectionStart,en=ta.selectionEnd,ed=null;
    if(e.key==='Tab'&&!mod){
      e.preventDefault();ed=cbKeyTab(v,s,en,a.lang,e.shiftKey);}
    else if(e.key==='Enter'&&!e.shiftKey) ed=cbKeyEnter(v,s,en,a.lang);
    else if(e.key==='Backspace'&&!mod&&!e.shiftKey)
      ed=cbKeyBack(v,s,en,a.lang);
    else if(mod&&(e.key==='/'||e.code==='Slash'))
      ed=cbKeyComment(v,s,en,a.lang);
    else if(!mod&&e.key.length===1) ed=cbKeyType(v,s,en,e.key,a.lang);
    if(ed){e.preventDefault();cbApply(ta,ed);}
  }
  /* ---- Making one ----
     Text > Write > Code (a tool: startDraw in 25-selecting.js places it
     where you click), a paste of code onto the canvas or into an empty text
     box, and ``` typed into a text box all end here. */
  function cbMake(src,lang){
    src=String(src||'');
    var a={k:'code',x:0,y:18,text:src,
      lang:cbLangId(lang)||(src?cbGuess(src):'')||'python'};
    /* in the style Code > Style set for the next one */
    var nx=cbNext();
    CB_STYLE_KEYS.forEach(function(k){if(nx[k]!=null) a[k]=nx[k];});
    if(a.size==null&&bornSize('small',CB_SIZE)!==CB_SIZE)
      a.size=bornSize('small',CB_SIZE);
    a.w=cbWidth(src,cbSize(a));
    a.x=Math.max(4,Math.round(50-a.w/2));
    return a;
  }
  /* A text box becomes one in place, keeping what makes it this object on
     this slide (where it is, its name, its animation, its group, its link,
     its identity) and nothing of what made it words: a stale fill, list or
     style would fight the look just asked for. */
  var CB_KEEP=['x','y','anch','rot','op','oid','grp','name','hide','priv','hoh',
    'anim','out','outfx','focus','tie','link','motion','mo','shadow','lock',
    'lkLock','paths'];
  function cbBecome(a,src,lang){
    var b=cbMake(src,lang);
    Object.keys(a).forEach(function(k){
      if(CB_KEEP.indexOf(k)<0) delete a[k];});
    a.k='code';a.text=b.text;a.lang=b.lang;
    if(b.cth) a.cth=b.cth;
    a.w=b.w;
    if(typeof a.out==='number') animOutPut(a,a.out);
    return a;
  }
  /* notesHtml escapes a note before it parses one (esc(), the DOM's
     own: & < > and the no-break space); a fence's code is coloured from
     the words as typed */
  function cbUnesc(s){
    return String(s).replace(/&lt;/g,'<').replace(/&gt;/g,'>')
      .replace(/&nbsp;/g,'\u00a0').replace(/&amp;/g,'&');
  }
  /* A Markdown box's ```python fence, coloured as the box's language
     (notesHtml, 15-annotations.js). Only a fence that names a language
     this table knows: an unnamed one keeps the plain look it had. */
  function cbFenceHtml(raw,lang){
    if(!CB_LANGS||!cbLangId(lang)) return '';
    var T=cbTheme('');
    return '<pre class="cb-fence" style="background:'+T.bg+';color:'+T.fg
      +'"><code>'+cbHtml(raw,lang,'')+'</code></pre>';
  }
  /* The .pptx: a real text box -- mono, the theme's fill, a paragraph a
     line with a run a token, coloured -- so the code stays code a
     reader can copy, and PowerPoint grows the box to its lines. */
  function cbPptxItem(a,box,o){
    var T=cbTheme(a.cth),sz=cbSize(a);
    o=o||{};   /* a walkthrough's step (cwPptx) */
    var src=String(a.text||'').replace(/\r/g,'').replace(/\t/g,'    ');
    var lines=cbLines(src,a.lang,a.cth);
    /* collapsed, as the slide shows it: the lines kept, each folded one
       ending in a ⋯ in the code's own ink */
    var v=cbVis(a);
    if(v.cut||o.rows||o.dim){
      var sl=src.split('\n'),vr=v.cut?v.rows.slice():sl.map(function(x,n){
        return n;});
      /* ...the lines shown at once, as they are at this step */
      if(o.rows&&vr.length>o.rows){
        var lit=vr.filter(function(n){return o.spans&&cwLit(o.spans,n+1);});
        var r0=lit.length?Math.round((vr.indexOf(lit[0])
          +vr.indexOf(lit[lit.length-1])+1)/2-o.rows/2):0;
        r0=Math.max(0,Math.min(r0,vr.length-o.rows));
        vr=vr.slice(r0,r0+o.rows);
      }
      lines=vr.map(function(n){
        return (lines[n]||'')+(v.shut[n]!=null
          ?' <span style="color:'+T.fg+'">\u22ef</span>':'');});
      src=vr.map(function(n){
        return (sl[n]||'')+(v.shut[n]!=null?' \u22ef':'');}).join('\n');
      var dimAt=vr.map(function(n){return !!o.dim&&!cwLit(o.spans||[],n+1);});
    }
    /* the output it keeps, under a blank line, in the theme's ink (an error
       in the error colour), as the slide shows it */
    /* its tables, as lined-up text under what it printed */
    var outT=cbOutText(a)+cbTabsText(a,!!cbOutText(a));
    /* collapsed output is the one line the slide shows */
    if(a.foldOut&&a.out&&typeof a.out==='object')
      outT='\u22ef';
    if(o.noOut) outT='';
    var nCode=lines.length;
    if(o.say) lines=lines.concat(['']).concat(o.say.split('\n')
      .map(function(l){return cbEsc(l);}));
    var nSay=lines.length;
    if(outT){
      var oc=a.out.ok?T.fg:(cbDark(T)?'#ff9b93':'#c62828');
      lines=lines.concat(['']).concat(outT.replace(/\t/g,'    ').split('\n')
        .map(function(l){
          return l?'<span style="color:'+oc+'">'+cbEsc(l)+'</span>':'';}));
    }
    var edge=cbBoxEdge(a,T);
    return {jvd:o.step?null:cbJvOf(a),jvStep:o.step?1:0,
      t:'text',x:box.x,y:box.y,w:box.w||a.w||CB_W,
      h:box.h||(lines.length*sz*1.45+sz*1.3),rot:a.rot,op:a.op,
      name:a.name||(cbLangName(a.lang)+' code'),text:src,sizePct:sz,
      color:T.fg,align:'left',bgc:cbBoxBg(a,T),
      bdc:edge==='transparent'?'':edge,bwPt:a.bw>0?a.bw*pagePt()/720:0,
      bds:a.bdc?LINE_PPT[olkDash(a.bds)]:'',
      font:fontPpt('mono'),
      bullets:false,fit:'',
      paras:lines.map(function(h,n){
        var runs=pptxRunsOf(h);
        /* the lines that are not lit, and the words in the deck's own
           face */
        if(o.mix&&(n<nCode?(dimAt&&dimAt[n]):(n>=nSay&&o.dim&&!o.out)))
          runs.forEach(function(r){r.color=o.mix(r.color||T.fg);});
        if(n>=nCode&&n<nSay)
          runs.forEach(function(r){r.font=fontPpt(deckFace('body'))||'Segoe UI';});
        return {runs:runs,bullet:false,num:false,lvl:0,head:0};})};
  }
  /* What a .pptx keeps of a code box for this editor to have it back
     (pptx.js objExt; 62-pptx-import.js pptCodeOf). Its plots go as pictures
     of their own, so the output kept is its words. */
  function cbJvOf(a){
    var d={k:'code',text:String(a.text||'')};
    ['lang','cth','bgc','bdc','bds','name'].forEach(function(k){
      if(typeof a[k]==='string'&&a[k]) d[k]=a[k];});
    ['size','bw','h','rad'].forEach(function(k){if(+a[k]>0) d[k]=+a[k];});
    ['run','foldOut'].forEach(function(k){if(a[k]) d[k]=1;});
    if(cbShut(a)) d.fold=1;
    if(Array.isArray(a.folds)&&a.folds.length) d.folds=a.folds.slice();
    if(a.out&&typeof a.out==='object'&&typeof a.out.t==='string')
      d.out={ok:a.out.ok!==false,t:a.out.t};
    if(a.walk&&typeof a.walk==='object') d.walk=deep(a.walk);
    if(Array.isArray(a.sliders)&&a.sliders.length) d.sliders=deep(a.sliders);
    return d;
  }
  /* Its plots, as real pictures under the text box: the box's width, their
     own shape (a percent of the page's height is a percent of its width
     times the page's shape), one under another */
  function cbPptxFigs(a,item,note){
    var pg=pageOf(),asp=pg.mm[0]/pg.mm[1],y=item.y+item.h,out=[];
    if(a.foldOut) return out;   /* collapsed, as the slide shows it */
    cbFigs(a).forEach(function(f,n){
      var src=cbFigSrc(f);
      if(!src||!f.w||!f.h) return;
      var h=item.w*(f.h/f.w)*asp;
      out.push({t:'image',x:item.x,y:y,w:item.w,h:h,op:a.op,
        src:pptxSrc(note,src),name:'Plot '+(n+1),
        alt:'Plot '+(n+1)+' drawn by this code'});
      y+=h;
    });
    return out;
  }
  /* The strip's thumbnail (miniDiagram, 50-review-and-overview.js): the
     same coloured face at the thumbnail's scale, in the theme's fill */
  function miniCode(d,a){
    var T=cbTheme(a.cth),sz=cbSize(a);
    var t=document.createElement('span');
    t.className='mini-tx mini-code';
    t.style.left=(a.x||0)+'%';t.style.top=(a.y||0)+'%';
    t.style.width=(a.w||CB_W)+'%';
    t.style.fontSize=Math.max(1.5,miniHNow*sz/100).toFixed(2)+'px';
    t.style.background=cbBoxBg(a,T);t.style.color=T.fg;
    if(a.rot) t.style.transform='rotate('+a.rot+'deg)';
    if(a.op!=null&&a.op<1) t.style.opacity=a.op;
    t.innerHTML=cbHtml(cwRows(a)?cbSrcLines(a.text).slice(0,cwRows(a)).join('\n')
      :String(a.text||' '),a.lang,a.cth);   /* the lines shown at once */
    /* folded, as the slide shows it */
    if(cbVis(a).cut) t.innerHTML=cbFace(a,false);
    /* ...and its kept output, under a rule, or, collapsed, the line that
       stands in for it */
    var outT=cbOutText(a)+cbTabsText(a,!!cbOutText(a)),
      outF=!!a.foldOut&&!!a.out&&typeof a.out==='object';
    if(outF) t.innerHTML+='<span class="mini-code-out mini-code-fold">'
      +'&#8943;</span>';
    else if(outT) t.innerHTML+='<span class="mini-code-out'+(a.out.ok?'':' bad')
      +'">'+cbEsc(outT)+'</span>';
    /* ...and its plots, those this session already holds */
    if(!outF) cbFigs(a).forEach(function(f){
      var src=cbFigSrc(f); if(!src) return;
      var im=document.createElement('img');
      im.className='mini-code-fig';im.src=src;im.alt='';
      t.appendChild(im);
    });
    d.appendChild(t);
    olkMini(t,a,paintSlide);
  }
