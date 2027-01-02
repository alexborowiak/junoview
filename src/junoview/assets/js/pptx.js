/* PowerPoint (.pptx) writer — dependency-free, runs in the browser.
 *
 * A .pptx is a ZIP of XML parts (OOXML). Both halves are built here from
 * scratch: a STORE-method ZIP writer (no compression, which a .pptx is
 * perfectly allowed to be) and just enough PresentationML to carry text
 * boxes, pictures, shapes and lines.
 *
 * This file knows nothing about Junoview's deck model. It takes a plain
 * spec — slide size in millimetres, a background, and a list of items in
 * percent coordinates — and returns a Blob. deck.js does the translating.
 * That seam is why this can be tested on its own.
 *
 *   JunoPptx.build({
 *     title: 'My poster', widthMm: 841, heightMm: 1189,
 *     slides: [{bg: '#ffffff', items: [
 *       {t:'text', x:5, y:4, w:90, text:'Hello', sizePct:4, b:1},
 *       {t:'image', x:10, y:20, w:40, h:30, src:'data:image/png;base64,…'},
 *     ]}],
 *   })  ->  {blob, skipped, slides}
 *
 * Units: OOXML measures length in EMU (914400 per inch, so 36000 per mm)
 * and font size in hundredths of a point. Item coordinates arrive as
 * percentages of the slide, which is also how Junoview stores them, so a
 * poster and a 16:9 slide use the same numbers at different scales.
 */
window.JunoPptx = (function () {
  'use strict';

  var EMU_PER_MM = 36000;
  var PT_PER_MM = 72 / 25.4;

  /* ---------------------------------------------------------------- zip */

  var CRC_TABLE = (function () {
    var table = new Int32Array(256);
    for (var n = 0; n < 256; n++) {
      var c = n;
      for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      table[n] = c;
    }
    return table;
  })();

  function crc32(bytes) {
    var c = -1;
    for (var i = 0; i < bytes.length; i++)
      c = (c >>> 8) ^ CRC_TABLE[(c ^ bytes[i]) & 0xFF];
    return (c ^ -1) >>> 0;
  }

  function utf8(str) { return new TextEncoder().encode(str); }

  /* A ZIP with stored (uncompressed) entries. Timestamps are fixed rather
     than "now" so the same deck exports byte-identically every time —
     the same reason the Python side writes junoview.zip deterministically. */
  function Zip() {
    this.files = [];
  }

  Zip.prototype.add = function (name, bytes) {
    this.files.push({ name: name, bytes: bytes, crc: crc32(bytes) });
  };

  Zip.prototype.addText = function (name, text) {
    this.add(name, utf8(text));
  };

  /* Bytes, not a Blob. An embedded chart workbook is a zip that has to
     become a member of this zip, and Blob has no synchronous way back to
     its bytes. blob() is the same archive wrapped for download. */
  Zip.prototype.blob = function (mime) {
    return new Blob([this.bytes()], { type: mime
      || 'application/vnd.openxmlformats-officedocument.presentationml'
        + '.presentation' });
  };

  Zip.prototype.bytes = function () {
    var chunks = [], central = [], offset = 0, self = this;

    function num(value, bytes) {
      var out = new Uint8Array(bytes);
      for (var i = 0; i < bytes; i++) out[i] = (value >>> (i * 8)) & 0xFF;
      return out;
    }

    function push(target, parts) {
      parts.forEach(function (p) { target.push(p); });
    }

    this.files.forEach(function (f) {
      var name = utf8(f.name);
      var size = f.bytes.length;
      /* a name that is not plain ASCII says it is UTF-8, or it is read in
         the reader's own code page */
      var flag = name.length === f.name.length ? 0 : 0x0800;
      var local = [
        num(0x04034B50, 4), num(20, 2), num(flag, 2), num(0, 2),
        num(0, 2), num(0x21, 2),             /* fixed 1980-01-01 time/date */
        num(f.crc, 4), num(size, 4), num(size, 4),
        num(name.length, 2), num(0, 2), name,
      ];
      push(chunks, local);
      chunks.push(f.bytes);

      push(central, [
        num(0x02014B50, 4), num(20, 2), num(20, 2), num(flag, 2), num(0, 2),
        num(0, 2), num(0x21, 2),
        num(f.crc, 4), num(size, 4), num(size, 4),
        num(name.length, 2), num(0, 2), num(0, 2), num(0, 2), num(0, 2),
        num(0, 4), num(offset, 4), name,
      ]);

      local.forEach(function (p) { offset += p.length; });
      offset += size;
    });

    var centralSize = 0;
    central.forEach(function (p) { centralSize += p.length; });
    var end = [
      num(0x06054B50, 4), num(0, 2), num(0, 2),
      num(self.files.length, 2), num(self.files.length, 2),
      num(centralSize, 4), num(offset, 4), num(0, 2),
    ];

    var parts = chunks.concat(central).concat(end);
    var total = 0, i;
    for (i = 0; i < parts.length; i++) total += parts[i].length;
    var out = new Uint8Array(total), at = 0;
    for (i = 0; i < parts.length; i++) { out.set(parts[i], at);
      at += parts[i].length; }
    return out;
  };

  /* ------------------------------------------------------------- helpers */

  /* XML cannot hold a control character (a vertical tab pasted from
     PowerPoint) or half of a surrogate pair, not even escaped */
  var XML_BAD = new RegExp('[\\u0000-\\u0008\\u000b\\u000c\\u000e-\\u001f'
    + '\\ufffe\\uffff]|[\\ud800-\\udbff](?![\\udc00-\\udfff])'
    + '|(^|[^\\ud800-\\udbff])[\\udc00-\\udfff]', 'g');
  function esc(str) {
    return String(str == null ? '' : str)
      .replace(XML_BAD, '$1')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  /* "#4d90c0" / "#abc" / "rgb(1,2,3)" -> "4D90C0". OOXML wants bare hex. */
  function hex(color, fallback) {
    var c = String(color || '').trim();
    var m = c.match(/^#?([0-9a-f]{3})$/i);
    if (m) return m[1].split('').map(function (ch) { return ch + ch; })
      .join('').toUpperCase();
    m = c.match(/^#?([0-9a-f]{6})/i);
    if (m) return m[1].toUpperCase();
    m = c.match(/rgba?\(\s*(\d+)\D+(\d+)\D+(\d+)/i);
    if (m) return [m[1], m[2], m[3]].map(function (n) {
      var s = (+n).toString(16).toUpperCase();
      return s.length < 2 ? '0' + s : s;
    }).join('');
    return fallback || '000000';
  }

  /* PowerPoint rotates in 60000ths of a degree, positive clockwise. */
  function rotAttr(deg) {
    if (!deg) return '';
    return ' rot="' + Math.round(((deg % 360) + 360) % 360 * 60000) + '"';
  }

  function alpha(op) {
    if (op == null || op >= 1) return '';
    return '<a:alpha val="' + Math.round(Math.max(0, op) * 100000) + '"/>';
  }

  /* A colour carries its own transparency, and OOXML has no fourth
     channel, so it has to become a separate <a:alpha>. This reads rgba()
     as well as 8-digit #rrggbbaa (hex() would truncate that to its first
     six digits and export it opaque). 'transparent' is handled because
     gradStops' legacy fallback emits it, and hex() would otherwise fall
     through to opaque white. */
  function alphaOf(color) {
    var c = String(color || '').trim();
    if (/^transparent$/i.test(c)) return 0;
    var m = c.match(/^#?[0-9a-f]{6}([0-9a-f]{2})$/i);
    if (m) return parseInt(m[1], 16) / 255;
    m = c.match(/rgba\(\s*\d+\D+\d+\D+\d+\D+([\d.]+)/i);
    return m ? parseFloat(m[1]) : 1;
  }
  /* the colour's own alpha times the item's opacity slider */
  function combinedAlpha(color, op) {
    return alphaOf(color) * (op == null ? 1 : op);
  }

  /* an object's opacity times that of one part of it (its ground, its
     words) */
  function opTimes(op, part) {
    return part != null && part < 1 ? (op == null ? 1 : op) * part : op;
  }

  function solidFill(color, op, fallback) {
    return '<a:solidFill><a:srgbClr val="' + hex(color, fallback) + '">'
      + alpha(combinedAlpha(color, op)) + '</a:srgbClr></a:solidFill>';
  }
  /* Every stop is written, in order, each with its own opacity, not just
     the first and last colours at 0 and 100%. `a`/`b` are the fallback
     for a gradient that has no stops. */
  function gradFill(g, op) {
    if (!g) return '';
    var st = (Array.isArray(g.stops) && g.stops.length >= 2)
      ? g.stops.slice() : [{ o: 0, c: g.a }, { o: 1, c: g.b }];
    var at = function (s) { return Math.max(0, Math.min(1, +s.o || 0)); };
    st = st.map(function (s, i) { return { s: s, i: i }; })
      .sort(function (p, q) { return at(p.s) - at(q.s) || p.i - q.i; })
      .map(function (e) { return e.s; });
    var stops = '<a:gsLst>' + st.map(function (s, i) {
      return '<a:gs pos="' + Math.round(at(s) * 100000) + '"><a:srgbClr val="'
        + hex(s.c, i === 0 ? '39A9C0' : 'FFFFFF') + '">'
        + alpha(combinedAlpha(s.c, op)) + '</a:srgbClr></a:gs>';
    }).join('') + '</a:gsLst>';
    if (g.type === 'radial') {
      /* path="circle" is PowerPoint's "radiate from a point": the point
         is where the fill-to rectangle closes up, the centre in percent
         of the box (absent is the middle, which writes 50000 all round) */
      var pc = function (v) {
        v = (v == null || !isFinite(+v)) ? 50 : Math.max(0, Math.min(100, +v));
        return v;
      };
      var cx = pc(g.cx), cy = pc(g.cy);
      return '<a:gradFill rotWithShape="1">' + stops
        + '<a:path path="circle"><a:fillToRect l="' + Math.round(cx * 1000)
        + '" t="' + Math.round(cy * 1000) + '" r="'
        + Math.round((100 - cx) * 1000) + '" b="'
        + Math.round((100 - cy) * 1000) + '"/></a:path></a:gradFill>';
    }
    return '<a:gradFill rotWithShape="1">' + stops + '<a:lin ang="'
      + Math.round((((+g.ang || 0) % 360) + 360) % 360 * 60000)
      + '" scaled="0"/></a:gradFill>';
  }
  /* the paint for a shape: gradient wins, then a solid colour, else none */
  function shapeFillXml(item) {
    /* the fill can be more see-through than the whole shape */
    var op = opTimes(item.op, item.bgop);
    if (item.grad) return gradFill(item.grad, op);
    if (item.fp) return paintFill(item.fp, op) || solidFill(item.fill, op);
    if (item.fill) return solidFill(item.fill, op);
    return '<a:noFill/>';
  }
  /* A picture or a pattern as a fill. fp: {k:'pat', prst, f, b}, or
     {k:'pic', _rid (its relationship, made with the slide's), crop
     [l,t,r,b] in shares of the picture, or tile {s percent of its own
     size, tx, ty in tiles, w and h its size in pixels}}. Returns '' when
     its picture did not go in. */
  function paintFill(fp, op) {
    if (fp.k === 'pat')
      return '<a:pattFill prst="' + esc(fp.prst) + '"><a:fgClr><a:srgbClr val="'
        + hex(fp.f, '000000') + '">' + alpha(combinedAlpha(fp.f, op))
        + '</a:srgbClr></a:fgClr><a:bgClr><a:srgbClr val="'
        + hex(fp.b, 'FFFFFF') + '">' + alpha(combinedAlpha(fp.b, op))
        + '</a:srgbClr></a:bgClr></a:pattFill>';
    if (!fp._rid) return '';
    var head = '<a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="' + fp._rid
      + '">' + (op != null && op < 1 ? '<a:alphaModFix amt="'
        + Math.round(op * 100000) + '"/>' : '') + '</a:blip>';
    if (fp.tile) {
      var t = fp.tile, emu = 9525 * t.s / 100;
      return head + '<a:srcRect/><a:tile tx="' + Math.round(t.tx * t.w * emu) + '" ty="'
        + Math.round(t.ty * t.h * emu) + '" sx="' + Math.round(t.s * 1000) + '" sy="'
        + Math.round(t.s * 1000) + '" flip="none" algn="tl"/></a:blipFill>';
    }
    var c = fp.crop || [0, 0, 0, 0];
    return head + '<a:srcRect' + ['l', 't', 'r', 'b'].map(function (k, i) {
      return c[i] > 0.00001 ? ' ' + k + '="' + Math.round(c[i] * 100000) + '"' : '';
    }).join('') + '/><a:stretch><a:fillRect/></a:stretch></a:blipFill>';
  }
  /* a preset by PowerPoint's own name, with the values its handles have
     been dragged to */
  function presetGeom(prst, adj) {
    var gd = '';
    Object.keys(adj || {}).forEach(function (k) {
      if (/^[a-z]+\d?$/.test(k) && isFinite(+adj[k]))
        gd += '<a:gd name="' + k + '" fmla="val ' + Math.round(+adj[k]) + '"/>';
    });
    return '<a:prstGeom prst="' + prst + '">'
      + (gd ? '<a:avLst>' + gd + '</a:avLst>' : '<a:avLst/>')
      + '</a:prstGeom>';
  }
  /* ...and how its corners are joined, as the slide joins them */
  function joinXml(item) {
    return item.join === 'round' ? '<a:round/>' : '<a:miter lim="800000"/>';
  }
  var DASHES = { solid: '', dash: 'dash', sysDot: 'sysDot',
    dashDot: 'dashDot', lgDash: 'lgDash' };
  function dashXml(d) {
    var v = DASHES[d];
    return v ? '<a:prstDash val="' + v + '"/>' : '';
  }
  var HEAD_OK = { triangle: 1, stealth: 1, arrow: 1, diamond: 1, oval: 1 };
  function endXml(tag, type, size) {
    if (!type || type === 'none' || !HEAD_OK[type]) return '';
    var s = (size === 'sm' || size === 'lg') ? size : 'med';
    return '<a:' + tag + ' type="' + type + '" w="' + s + '" len="'
      + s + '"/>';
  }

  function dataUri(src) {
    var m = String(src || '').match(/^data:([^;,]+)(;base64)?,(.*)$/);
    if (!m) return null;
    var mime = m[1].toLowerCase(), body = m[3];
    var bytes;
    if (m[2]) {
      var bin = atob(body);
      bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    } else {
      bytes = utf8(decodeURIComponent(body));
    }
    var ext = { 'image/png': 'png', 'image/jpeg': 'jpg', 'image/jpg': 'jpg',
      'image/gif': 'gif', 'image/svg+xml': 'svg', 'image/webp': 'webp',
      /* clips: the suffix PowerPoint expects for each container */
      'video/mp4': 'mp4', 'video/webm': 'webm', 'video/quicktime': 'mov',
      'video/ogg': 'ogv', 'audio/mpeg': 'mp3', 'audio/mp4': 'm4a',
      'audio/wav': 'wav', 'audio/x-wav': 'wav', 'audio/ogg': 'ogg',
      'audio/webm': 'weba', 'audio/aac': 'aac', 'audio/flac': 'flac',
    }[mime] || 'png';
    return { ext: ext, mime: mime, bytes: bytes };
  }

  /* -------------------------------------------------------------- shapes */

  function xfrm(geo, page) {
    var x = Math.round((geo.x || 0) / 100 * page.wEmu + (page.ox || 0));
    var y = Math.round((geo.y || 0) / 100 * page.hEmu + (page.oy || 0));
    var cx = Math.max(1, Math.round((geo.w || 10) / 100 * page.wEmu));
    var cy = Math.max(1, Math.round((geo.h || 10) / 100 * page.hEmu));
    /* a mirrored shape or picture */
    return '<a:xfrm' + rotAttr(geo.rot)
      + (geo.flipH ? ' flipH="1"' : '') + (geo.flipV ? ' flipV="1"' : '')
      + '><a:off x="' + x + '" y="' + y
      + '"/><a:ext cx="' + cx + '" cy="' + cy + '"/></a:xfrm>';
  }

  /* the border of what is not a shape: item.line {color, swPct, dash} */
  function edgeXml(item, page) {
    var l = item.line;
    return l ? '<a:ln w="' + lineWidthEmu(l, page, 0.41667) + '">'
      + solidFill(l.color, item.op, 'FF6B57') + dashXml(l.dash)
      + joinXml(item) + '</a:ln>' : '';
  }
  /* A box, its corners `rad` of the page's height round. PowerPoint keeps
     that as a share of the box's shorter side, up to half of it. */
  function boxGeom(geo, rad, page) {
    var side = Math.min(geo.w / 100 * page.wEmu, geo.h / 100 * page.hEmu);
    return rad > 0 && side > 0 ? presetGeom('roundRect', { adj:
      Math.min(50000, rad * page.hPt * 12700 / side * 100000) })
      : presetGeom('rect');
  }
  /* An object's effects: a glow, a shadow, a reflection and soft edges, in
     the schema's order, last in spPr after the outline. Their lengths
     arrive as fractions of the page's height, so they are the same share
     of a 16:9 slide and an A0 poster. */
  function effectsXml(item, page) {
    var pt = page.hPt * 12700, s = item.shadow, r = item.refl;
    var out = (item.glow ? glowXml(item.glow, page) : '')
      + (s && s.alpha > 0 ? outerShdw(s, page) : '')
      + (r ? '<a:reflection blurRad="' + Math.round(r.blur * pt) + '" stA="'
        + Math.round(r.alpha * 100000) + '" endPos="'
        + Math.round(r.size * 100000) + '" dist="' + Math.round(r.dist * pt)
        + '" dir="5400000" sy="-100000" algn="bl" rotWithShape="'
        + (r.turn ? 1 : 0) + '"/>' : '')
      + (item.soft > 0 ? '<a:softEdge rad="' + Math.round(item.soft * pt)
        + '"/>' : '');
    return out ? '<a:effectLst>' + out + '</a:effectLst>' : '';
  }
  function glowXml(g, page) {
    return '<a:glow rad="' + Math.round(g.rad * page.hPt * 12700)
      + '"><a:srgbClr val="' + hex(g.color, 'FFFFFF') + '"><a:alpha val="'
      + Math.round(g.alpha * alphaOf(g.color) * 100000)
      + '"/></a:srgbClr></a:glow>';
  }
  /* A shadow is PowerPoint's own outer shadow. dx/dy are the direction the
     page draws it in, in the slide's frame (already turned with the
     object), so rotWithShape stays "0", as PowerPoint's own presets write
     it. Its colour's own alpha multiplies the shadow's (absent is
     black). */
  function outerShdw(s, page) {
    var pt = page.hPt * 12700;
    var dist = Math.round(Math.sqrt(s.dx * s.dx + s.dy * s.dy) * pt);
    var dir = Math.round(((Math.atan2(s.dy, s.dx) * 180 / Math.PI) + 360)
      % 360 * 60000) % 21600000;      /* a hair under 360 deg is 0, not 360 */
    return '<a:outerShdw blurRad="' + Math.round(s.blur * pt)
      + '" dist="' + dist + '" dir="' + dir + '" algn="tl"'
      + ' rotWithShape="0"><a:srgbClr val="' + hex(s.color, '000000')
      + '"><a:alpha val="'
      + Math.round(s.alpha * alphaOf(s.color) * 100000)
      + '"/></a:srgbClr></a:outerShdw>';
  }

  function nvSp(id, name, extra, link, descr) {
    return '<p:nvSpPr><p:cNvPr id="' + id + '" name="' + esc(name) + '"'
      + (descr ? ' descr="' + esc(descr) + '"' : '')
      + (link ? '>' + link + '</p:cNvPr>' : '/>')
      + '<p:cNvSpPr' + (extra || '') + '/><p:nvPr/></p:nvSpPr>';
  }

  /* A run of text. `item` carries the character formatting; PowerPoint keeps
     it editable, which is the whole point of exporting shapes not pictures. */
  /* Character formatting, emitted into whichever element needs it: a real
     run (<a:rPr>) or the empty-paragraph placeholder (<a:endParaRPr>), which
     is what keeps a blank line's height right in PowerPoint. */
  function runProps(item, page, tag) {
    var pt = Math.max(1, (item.sizePct || 2.6) / 100 * page.hPt);
    var out = ' lang="en-US" sz="' + Math.round(pt * 100) + '"';
    if (item.b) out += ' b="1"';
    if (item.i) out += ' i="1"';
    /* a highlight that is a line under the words, else an underline of a
       kind and a colour of its own, else the plain one */
    var fx = item.fx || {}, ul = item.ul
      || (fx.ul != null ? fx.ul : item.u ? { k: 'sng' } : null);
    if (ul) out += ' u="' + ul.k + '"';
    if (item.strike) out += ' strike="sngStrike"';
    /* PowerPoint's own offsets for superscript and subscript */
    if (item.baseline) out += ' baseline="' + item.baseline + '"';
    /* the words' effects: capitals, their spacing in hundredths of a
       point, an outline before the fill (a gradient, or their colour) and
       a glow and a shadow after, where the schema puts each */
    if (fx.cap) out += ' cap="' + fx.cap + '"';
    if (fx.chs) out += ' spc="' + Math.round(fx.chs * pt * 100) + '"';
    var body = fx.ln ? '<a:ln w="' + Math.max(1, Math.round(fx.ln.w
      * page.hPt * 12700)) + '">' + solidFill(fx.ln.color, null, '000000')
      + '</a:ln>' : '';
    var ink = opTimes(item.op, item.txop);
    body += fx.gr ? gradFill(fx.gr, ink) : solidFill(item.color, ink, 'FFFFFF');
    if (fx.gl || fx.sh) body += '<a:effectLst>'
      + (fx.gl ? glowXml(fx.gl, page) : '')
      + (fx.sh ? outerShdw(fx.sh, page) : '') + '</a:effectLst>';
    /* a highlighter mark, after the fill and before the typeface, where
       the schema puts it */
    if (item.hl) body += '<a:highlight><a:srgbClr val="'
      + hex(item.hl, 'FFFF00') + '"/></a:highlight>';
    /* the line under the words, where its colour is not theirs */
    if (ul && ul.c) body += '<a:uFill>' + solidFill(ul.c, null, '000000')
      + '</a:uFill>';
    if (item.font) body += '<a:latin typeface="' + esc(item.font) + '"/>';
    /* a link on these words, after the typeface as the schema orders it;
       its relationship was made with the slide's (below) */
    if (item._hlink) body += item._hlink;
    if (item._hh || item.hs || item._soft != null) body += wordsExt(item);
    return '<a:' + tag + out + '>' + body + '</a:' + tag + '>';
  }
  /* What a handout leaves blank, on an object or on words: an extension
     of this file's own, which PowerPoint reads past and keeps (checked
     over COM) and pptx_read.py reads back. */
  var JV_EXT = '{7B1C2E54-9D2A-4E0B-8C57-4A6F0C1142A1}';
  function handoutExt(how) {
    return '<a:extLst><a:ext uri="' + JV_EXT + '"><jv:handout'
      + ' xmlns:jv="https://junoview.com/ns/2026" hide="' + how + '"/>'
      + '</a:ext></a:extLst>';
  }
  /* ...and on words: blank in a handout, and the style of their highlight
     (20d-highlights.js), which PowerPoint shows the nearest thing to. `as`
     is the colour it was given here: changed there since, it is a highlight
     of PowerPoint's and no longer this one. */
  function wordsExt(item) {
    var ns = ' xmlns:jv="https://junoview.com/ns/2026"';
    return '<a:extLst><a:ext uri="' + JV_EXT + '">'
      + (item._hh ? '<jv:handout' + ns + ' hide="words"/>' : '')
      + (item._soft != null ? '<jv:soft' + ns + ' n="' + item._soft + '"/>'
        : '')
      + (item.hs ? '<jv:mark' + ns + ' as="' + (item.ul || item.hl
        ? hex(item.ul ? item.ul.c : item.hl, 'FFFF00') : '') + '" d="'
        + esc(item.hs) + '"/>' : '') + '</a:ext></a:extLst>';
  }
  /* Words bent into a shape, which PowerPoint has as a preset of its own
     (deck/60i-office-text-shapes.js). Their settings in the deck are kept
     with the object (objExt), with the preset and the frame they were
     written as: changed in PowerPoint since, the shape is PowerPoint's. */
  function warpXml(item, geo, page) {
    var w = item.warp, k = w ? Object.keys(w.adj) : [];
    if (!w) return '';
    item._warp = [w.prst, k.map(function (n) { return w.adj[n]; }).join()]
      .concat([['w', page.wEmu], ['h', page.hEmu]].map(function (d) {
        return Math.max(1, Math.round((geo[d[0]] || 10) / 100 * d[1]));
      })).join('|');
    return '<a:prstTxWarp prst="' + w.prst + '"><a:avLst>' + k.map(
      function (n) {
        return '<a:gd name="' + n + '" fmla="val ' + w.adj[n] + '"/>';
      }).join('') + '</a:avLst></a:prstTxWarp>';
  }
  /* A code box of ours, kept beside the text box PowerPoint shows (its
     source, language, colours, output and walkthrough, `item.jvd`), and a
     walkthrough's step box marked as one (`item.jvStep`), so the file
     opened here again has the code box back, not boxes one over another.
     It is in the same extension as handoutExt's, which PowerPoint reads
     past and keeps. */
  function objExt(item) {
    var ns = ' xmlns:jv="https://junoview.com/ns/2026"', kids = '';
    if (item.hoh) kids += '<jv:handout' + ns + ' hide="' + item.hoh + '"/>';
    if (item.jvd) kids += '<jv:code' + ns + ' d="'
      + esc(JSON.stringify(item.jvd)) + '"/>';
    else if (item.jvStep) kids += '<jv:code' + ns + ' step="1"/>';
    if (item._warp) kids += '<jv:warp' + ns + ' as="' + item._warp + '" d="'
      + esc(JSON.stringify(item.warp.look)) + '"/>';
    return kids ? '<a:extLst><a:ext uri="' + JV_EXT + '">' + kids
      + '</a:ext></a:extLst>' : '';
  }
  function handoutOn(xml, how) {
    return objOn(xml, handoutExt(how));
  }
  function objOn(xml, ext) {
    return xml.replace(
      /<p:cNvPr ([^>]*?)\/>|(<p:cNvPr [^>]*>[\s\S]*?)<\/p:cNvPr>/g,
      function (all, at, open) {
        return at != null && open == null
          ? '<p:cNvPr ' + at + '>' + ext + '</p:cNvPr>'
          : open + ext + '</p:cNvPr>';
      });
  }

  /* A run model. `item.paras` is [{runs:[{t,b,i,u,strike,color}], bullet,
     num, lvl, head}] (the shape pptx_read.py produces), and each run
     leaves as its own <a:r> with its own rPr, so bold, colour and bullets
     inside a box arrive as themselves rather than as '**bold**',
     '# Heading' and '- bullet' in plain text. item.text is the fallback,
     one run per line. */
  /* A formula is PowerPoint's own maths. `run.om` is an m:oMath's
     contents (60d-office-maths.js), each run's properties a mark that
     this file's own go in: Cambria Math at the words' size (`omk` times
     it, what the slide draws its maths at), in the words' colour unless
     the formula names one. A display formula is an m:oMathPara alone in
     its paragraph; its number is the equation's own, at the right
     margin, as PowerPoint and Word set one typed after a #. */
  var M_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math';
  function mathRun(item, page, run) {
    var r = {};
    for (var k in item) r[k] = item[k];
    if (run.color) r.color = run.color;
    var em = (run.em > 0 ? run.em : 1) * (+item.omk || 1);
    var pt = Math.max(1, (item.sizePct || 2.6) * em / 100 * page.hPt);
    function rp(s) {
      return '<a:rPr lang="en-US" sz="' + Math.round(pt * 100) + '"'
        + (s.b ? ' b="1"' : ' b="0"') + ' i="' + (s.i ? 1 : 0) + '">'
        + solidFill(s.col ? '#' + s.col : r.color,
          opTimes(item.op, item.txop), 'FFFFFF')
        + '<a:latin typeface="Cambria Math" panose="02040503050406030204"'
        + ' pitchFamily="18" charset="0"/></a:rPr>';
    }
    function fill(x) {
      return String(x).replace(
        /\u0001([01])([01])([01])(?:#([0-9A-F]{6}))?\u0002/g,
        function (all, b, i, n, c) {
          return rp({ b: b === '1', i: i === '1', col: c || '' });
        });
    }
    var x = fill(run.om);
    if (run.no)
      x = '<m:eqArr><m:eqArrPr><m:maxDist m:val="1"/><m:ctrlPr>'
        + rp({ i: 1 }) + '</m:ctrlPr></m:eqArrPr><m:e>' + x + '<m:r>'
        + rp({ i: 1 }) + '<m:t>#</m:t></m:r><m:r><m:rPr><m:nor/></m:rPr>'
        + rp({}) + '<m:t>' + esc(run.no) + '</m:t></m:r></m:e></m:eqArr>';
    x = '<m:oMath xmlns:m="' + M_NS + '">' + x + '</m:oMath>';
    if (run.d) x = '<m:oMathPara xmlns:m="' + M_NS + '"><m:oMathParaPr>'
      + '<m:jc m:val="center"/></m:oMathParaPr>' + x + '</m:oMathPara>';
    return '<a14:m xmlns:a14="' + A14_NS + '">' + x + '</a14:m>';
  }
  var A14_NS = 'http://schemas.microsoft.com/office/drawing/2010/main';
  var MC_NS = 'http://schemas.openxmlformats.org/markup-compatibility/2006';
  function hasMath(item) {
    return (item.paras || []).some(function (p) {
      return (p.runs || []).some(function (r) { return r.om; });
    });
  }
  function runXml(item, page, run, head) {
    if (run.om && !item._plain) return mathRun(item, page, run);
    var r = {};
    for (var k in item) r[k] = item[k];
    if (run.b) r.b = 1; if (run.i) r.i = 1; if (run.u) r.u = 1;
    if (run.strike) r.strike = 1;
    if (run.sup) r.baseline = 30000;
    else if (run.sub) r.baseline = -25000;
    if (run.color) r.color = run.color;
    if (run.font) r.font = run.font;   /* a face of its own */
    r.fx = {};                         /* the box's, and its own over them */
    [item.fx, run.fx].forEach(function (f) {
      for (var q in f) r.fx[q] = f[q];
    });
    r.hl = run.hl || '';
    r.ul = run.ul || null;
    r.hs = run.hs || '';
    /* a gradient is not on highlighted words, nor the box's on words with a
       colour of their own (20b tfxInk) */
    if (r.hl || r.hs || (run.color && !(run.fx && run.fx.gr))) r.fx.gr = 0;
    r._hlink = run._hlink || '';
    r._hh = run.hh ? 1 : 0;
    /* words with a size of their own (em of the box's) */
    if (run.em > 0 && run.em !== 1) r.sizePct = (item.sizePct || 2.6) * run.em;
    if (head) { r.b = 1; r.sizePct = (item.sizePct || 2.6) * (head <= 3 ? 1.35 : 1.15); }
    return '<a:r>' + runProps(r, page, 'rPr') + '<a:t>' + esc(run.t) + '</a:t></a:r>';
  }
  /* a list's marker as PowerPoint's: the kind (one of the deck's six
     bullets or six numberings), its own colour and size, and the number a
     numbered list starts at. In pPr order: colour, size, then the
     marker. */
  var BU_CHAR = { bullet: '&#8226;', circle: '&#9702;', square: '&#9642;',
    dash: '&#8211;', arrow: '&#9656;', check: '&#10003;' };
  var BU_NUM = { number: 'arabicPeriod', paren: 'arabicParenR',
    alpha: 'alphaLcPeriod', 'alpha-upper': 'alphaUcPeriod',
    roman: 'romanLcPeriod', 'roman-upper': 'romanUcPeriod' };
  /* ...and what is round the number, where a list says */
  function buNum(item) {
    var t = BU_NUM[item.lkind] || 'arabicPeriod';
    return item.lnum ? t.replace(/(Period|ParenR)$/, item.lnum) : t;
  }
  function buXml(item, num) {
    var out = '';
    if (item.lcol) out += '<a:buClr><a:srgbClr val="' + hex(item.lcol,
      'FFFFFF') + '"/></a:buClr>';
    if (item.lsz && +item.lsz !== 1)
      out += '<a:buSzPct val="' + Math.round(+item.lsz * 100000) + '"/>';
    if (num)
      return out + '<a:buAutoNum type="' + buNum(item) + '"'
        + (+item.lstart > 1 ? ' startAt="' + Math.round(+item.lstart) + '"'
          : '') + '/>';
    return out + '<a:buChar char="' + (item.lchar ? esc(item.lchar)
      : BU_CHAR[item.lkind] || '&#8226;') + '"/>';
  }
  /* A point's own look as the deck has it, in our own extension of its
     properties. `as` is where its words and marker are and what its marker
     is, as written beside it: changed in PowerPoint since, the look is
     PowerPoint's. */
  function paraExt(pa, mar, ind) {
    return pa.look ? '<a:extLst><a:ext uri="' + JV_EXT
      + '"><jv:para xmlns:jv="https://junoview.com/ns/2026" as="' + mar + '|'
      + ind + '|' + (pa.num ? buNum(pa) : pa.lchar ? esc(pa.lchar)
        : BU_CHAR[pa.lkind] || '&#8226;') + '" d="'
      + esc(JSON.stringify(pa.look)) + '"/></a:ext></a:extLst>' : '';
  }
  /* A paragraph's marker is its own: the kind it draws at its level, its
     colour and size, its run's start. Writing the box's marker on every
     paragraph would make a sub-point come out 1. under a. A paragraph
     that says nothing falls back to the box's (a title, an older
     item). */
  function buOf(item, pa) {
    var o = {};
    ['lkind', 'lcol', 'lsz', 'lstart'].forEach(function (k) {
      o[k] = (pa[k] != null && pa[k] !== '') ? pa[k] : item[k];
    });
    o.lchar = pa.lchar; o.lnum = pa.lnum;
    return o;
  }
  function paragraphs(item, page) {
    var ALGN = { left: 'l', center: 'ctr', right: 'r', justify: 'just' };
    var align = ALGN[item.align] || 'l';
    /* em of the box's words to EMU, at the size the runs are written at */
    var pt = Math.max(1, (item.sizePct || 2.6) / 100 * page.hPt);
    function emu(em) { return Math.round(em * pt * 12700); }
    var boxInd = +item.indEm || 0;
    /* its tab stops, in percent of the page height */
    var tab = +item.tabPct > 0 ? ' defTabSz="'
      + Math.round(+item.tabPct * page.hPt * 127) + '"' : '';
    /* the box's line spacing and the space after each paragraph, in the
       order a:pPr wants them (lnSpc, spcBef, spcAft). `lh` is a multiple
       of the type size, as CSS states it; PowerPoint's 100% is its own
       single spacing, about 1.2 times the size. */
    var lnXml = (+item.lh > 0) ? '<a:lnSpc><a:spcPct val="'
      + Math.round(+item.lh / 1.2 * 100000) + '"/></a:lnSpc>' : '';
    var aftXml = (+item.aftEm > 0) ? '<a:spcAft><a:spcPts val="'
      + Math.round(+item.aftEm * pt * 100) + '"/></a:spcAft>' : '';
    function spcPts(tag, p) {
      return '<a:' + tag + '><a:spcPts val="' + Math.round(p * 100)
        + '"/></a:' + tag + '>';
    }
    if (item.paras && item.paras.length) {
      return item.paras.map(function (pa) {
        var lvl = pa.lvl || 0, listed = pa.bullet || pa.num;
        /* where the slide puts the words: its margin for the level, plus
           the box indent, and the marker hanging in front. A paragraph
           that does not say gets the old fixed step. */
        var mar = pa.marPct != null
          ? Math.round(pa.marPct * page.hPt * 127) + emu(boxInd)
          : pa.marEm != null ? emu(pa.marEm + boxInd) : 228600 * (lvl + 1);
        var ind = pa.indPct != null ? Math.round(pa.indPct * page.hPt * 127)
          : -(pa.hangEm != null ? emu(pa.hangEm) : 228600);
        var props = '<a:pPr algn="' + (ALGN[pa.align] || align) + '"' + tab
          + (listed ? ' indent="' + ind + '" marL="' + mar + '"'
            : (pa.marEm != null && mar > 0 ? ' marL="' + mar + '"' : ''))
          + (lvl ? ' lvl="' + lvl + '"' : '') + '>'
          /* (its own line spacing is in single lines) */
          + (pa.lnSp > 0 ? '<a:lnSpc><a:spcPct val="'
            + Math.round(pa.lnSp * 100000) + '"/></a:lnSpc>' : lnXml)
          /* a display formula stands clear of the words, as the slide
             sets one */
          + (pa.aftPct != null ? spcPts('spcBef', 0)
            + spcPts('spcAft', pa.aftPct / 100 * page.hPt)
          : pa.eq && item.paras.length > 1 ? spcPts('spcBef', 0.8 * pt)
            + spcPts('spcAft', 0.8 * pt)
          : (pa.spcEm > 0 ? '<a:spcBef><a:spcPts val="'
            + Math.round(pa.spcEm * pt * 100) + '"/></a:spcBef>' : '')
          + aftXml)
          + (pa.bullet ? buXml(buOf(item, pa), false)
            : pa.num ? buXml(buOf(item, pa), true) : '<a:buNone/>')
          + (listed ? paraExt(pa, mar, ind) : '')
          + '</a:pPr>';
        var runs = (pa.runs || []).filter(function (r) { return r.t || r.br; });
        if (!runs.some(function (r) { return r.t; }))
          return '<a:p>' + props + runProps(item, page, 'endParaRPr') + '</a:p>';
        /* a line break inside the paragraph (Shift+Enter) is <a:br/>, and
           so is where the slide broke the line (`soft`), marked as one */
        return '<a:p>' + props + runs.map(function (r) {
          return r.br ? '<a:br>' + runProps(r.soft == null ? item
            : Object.assign({}, item, { _soft: r.soft }), page, 'rPr')
            + '</a:br>'
            : runXml(item, page, r, pa.head)
              + (r.no && item._plain ? runXml(item, page, { t: '   ' + r.no })
                : ''); }).join('') + '</a:p>';
      }).join('');
    }
    var lines = String(item.text == null ? '' : item.text).split('\n');
    return lines.map(function (line) {
      var props = '<a:pPr algn="' + align + '"' + tab
        + (item.bullets ? ' indent="-228600" marL="228600"' : '') + '>'
        + lnXml + aftXml
        + (item.bullets ? buXml(item, !!BU_NUM[item.lkind]) : '<a:buNone/>')
        + '</a:pPr>';
      if (!line)
        return '<a:p>' + props + runProps(item, page, 'endParaRPr') + '</a:p>';
      /* a slide's number is PowerPoint's field, which counts for itself */
      var run = item.num ? 'fld' : 'r';
      return '<a:p>' + props + '<a:' + run + (item.num
        ? ' id="{5D1C0A7E-3B52-4C1B-9A0E-2F6D8E4B7C31}" type="slidenum"' : '')
        + '>' + runProps(item, page, 'rPr')
        + '<a:t>' + esc(line) + '</a:t></a:' + run + '></a:p>';
    }).join('');
  }

  /* A box with a formula in it, for a reader that knows a14 and for one
     that does not: there a picture of the box, as the slide draws it, or
     the words alone. */
  function textShape(item, id, page) {
    if (!hasMath(item)) return textShape1(item, id, page);
    var own = textShape1(item, id, page), other = '';
    if (item._mrid && item.mbox)
      other = '<p:pic><p:nvPicPr><p:cNvPr id="' + id + '" name="'
        + esc(item.name || ('Text ' + id)) + '" descr="'
        + esc(item.descr || '') + '"'
        + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
        + '<p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="'
        + item._mrid + '"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        + '<p:spPr>' + xfrm({ x: item.mbox.x, y: item.mbox.y, w: item.mbox.w,
          h: item.mbox.h, rot: item.rot }, page)
        + '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>';
    else {
      item._plain = 1;
      other = textShape1(item, id, page);
      item._plain = 0;
    }
    return '<mc:AlternateContent xmlns:mc="' + MC_NS + '"><mc:Choice xmlns:a14="'
      + A14_NS + '" Requires="a14">' + own + '</mc:Choice><mc:Fallback>'
      + other + '</mc:Fallback></mc:AlternateContent>';
  }
  function textShape1(item, id, page) {
    /* A title is positioned by its centre in Junoview (it is translated
       -50%,-50%); PowerPoint positions by the top-left corner, so recentre
       it here rather than shipping every title half a box off. */
    var geo = { x: item.x, y: item.y, w: item.w || 40, h: item.h || 10,
      rot: item.rot };
    if (item.centred) {
      geo.x = (item.x || 0) - geo.w / 2;
      geo.y = (item.y || 0) - geo.h / 2;
    }
    if (item.geom) return wordsShape(item, id, page, geo);
    var fop = opTimes(item.op, item.bgop);
    var fill = item.grad ? gradFill(item.grad, fop)
      : item.bgc ? solidFill(item.bgc, fop) : '<a:noFill/>';
    if (item.fp) fill = paintFill(item.fp, fop) || fill;
    /* the box's own edge colour (a text style's, or a diagram step's
       accent edge): a hairline, as the canvas draws it. A box with none
       says nothing and PowerPoint draws none. */
    var edge = item.bdc ? '<a:ln w="'
      + (item.bwPt > 0 ? Math.round(item.bwPt * 12700) : 9525) + '">'
      + solidFill(item.bdc, item.op) + dashXml(item.bds)
      + '</a:ln>' : edgeXml(item, page);
    /* Words in a shape are a real PowerPoint effect, so they arrive bent
       and still editable rather than as a picture. prstTxWarp must come
       first inside bodyPr, and it cannot share the box with autofit: the
       words are sized by the shape, not the shape by them. */
    var warp = warpXml(item, geo, page);
    /* middle or bottom of a box that keeps its height: anchored there,
       and not auto-fitted, or PowerPoint would shrink the shape round the
       words and there would be nowhere left to sit */
    var anchor = item.va === 'm' ? 'ctr' : item.va === 'b' ? 'b'
      : (item.centred ? 'ctr' : 't');
    /* text in columns: PowerPoint's own column count, and the gap
       (spcCol, EMU) from the gap in em of the words, at the size the runs
       are written at */
    var cols = '';
    if (+item.ncol > 1) {
      var colPt = Math.max(1, (item.sizePct || 2.6) / 100 * page.hPt);
      cols = ' numCol="' + Math.min(3, Math.round(+item.ncol)) + '"'
        + ' spcCol="' + Math.round((+item.colGapEm || 0) * colPt * 12700)
        + '"';
    }
    /* AutoFit. Shrink is normAutofit, with the scale the slide drew the
       words at. A box that keeps its height any other way (Fixed, words
       in its middle or foot) is noAutofit. A box that grows with its words
       is spAutoFit. */
    var fs = +item.fontScale;
    var autofit = warp ? '<a:noAutofit/>'
      : item.fit === 'shrink'
        ? '<a:normAutofit' + (fs > 0 && fs < 1
          ? ' fontScale="' + Math.round(fs * 100000) + '"' : '') + '/>'
      : (item.va || item.fit === 'fixed') ? '<a:noAutofit/>'
      : '<a:spAutoFit/>';
    var bodyPr = '<a:bodyPr' + (warp ? rotAttr(item.warp.rot) : '')
      + ' wrap="' + (item.nowrap ? 'none' : 'square') + '"'
      + (item.ins ? insXml(item.ins, page) : '') + cols + ' anchor="' + anchor
      + '">' + warp + autofit + '</a:bodyPr>';
    return '<p:sp>'
      + nvSp(id, item.name || ('Text ' + id), ' txBox="1"', item._link,
        hasMath(item) ? item.descr : '')
      + '<p:spPr>' + xfrm(geo, page)
      + boxGeom(geo, item.rad, page) + fill + edge
      + effectsXml(item, page) + '</p:spPr>'
      + '<p:txBody>' + bodyPr
      + '<a:lstStyle/>' + paragraphs(item, page) + '</p:txBody></p:sp>';
  }

  /* the room between a box and its words, [left, top, right, bottom] in
     percent of the page height */
  function insXml(ins, page) {
    var emu = page.hPt * 12700 / 100;
    return ['lIns', 'tIns', 'rIns', 'bIns'].map(function (k, i) {
      return ' ' + k + '="' + Math.round((+(ins || [])[i] || 0) * emu) + '"';
    }).join('');
  }

  /* A shape with words in it is one shape of PowerPoint's: the preset,
     its fill and outline, and the words in its own rectangle with their
     insets. One mirrored top to bottom keeps its words upright, as the
     slide does: PowerPoint turns them over with the shape, so they are
     turned back. */
  function wordsShape(item, id, page, geo) {
    geo.flipH = item.flipH; geo.flipV = item.flipV;
    var ln = edgeXml(item, page) || '<a:ln><a:noFill/></a:ln>';
    var ins = insXml(item.ins, page), warp = warpXml(item, geo, page);
    var fs = +item.fontScale;
    var fit = item.fit === 'grow' ? '<a:spAutoFit/>'
      : item.fit === 'shrink'
        ? '<a:normAutofit' + (fs > 0 && fs < 1
          ? ' fontScale="' + Math.round(fs * 100000) + '"' : '') + '/>'
        : '<a:noAutofit/>';
    var cols = '';
    if (+item.ncol > 1) {
      var colPt = Math.max(1, (item.sizePct || 2.6) / 100 * page.hPt);
      cols = ' numCol="' + Math.min(3, Math.round(+item.ncol)) + '" spcCol="'
        + Math.round((+item.colGapEm || 0) * colPt * 12700) + '"';
    }
    return '<p:sp>' + nvSp(id, item.name || ('Shape ' + id), '', item._link)
      + '<p:spPr>' + xfrm(geo, page)
      + (item.rings ? ringsGeom(item.rings)
        : item.rad > 0 ? boxGeom(geo, item.rad, page)
          : presetGeom(item.geom, item.adj))
      + shapeFillXml({ grad: item.grad, fill: item.fill, op: item.op,
        bgop: item.bgop, fp: item.fp })
      + ln + effectsXml(item, page) + '</p:spPr><p:txBody><a:bodyPr'
      + rotAttr((item.flipV ? 180 : 0) + (warp ? item.warp.rot : 0))
      + ' wrap="'
      + (item.nowrap ? 'none' : 'square') + '"' + ins + cols + ' anchor="'
      + (item.va === 'm' ? 'ctr' : item.va === 'b' ? 'b' : 't') + '">'
      + warp + fit + '</a:bodyPr><a:lstStyle/>' + paragraphs(item, page)
      + '</p:txBody></p:sp>';
  }

  /* A real PowerPoint table, not a grid of rectangles with words on top.
     OOXML's graphicFrame is the only shape that carries one, and its
     column widths and row heights are absolute EMU rather than
     percentages, so they are resolved here against the table's own box.
     Flattening to rectangles would produce a deck nobody could edit
     afterwards, which is why this exporter emits shapes instead of
     pictures. */
  var TBL_ALIGN = { left: 'l', right: 'r', center: 'ctr', justify: 'just' };
  function tableShape(item, id, page) {
    var rows = item.rows || [];
    if (!rows.length) return '';
    var nCols = (rows[0] || []).length || 1;
    var cols = (item.cols && item.cols.length === nCols)
      ? item.cols
      : (function () { var o = [], i;
          for (i = 0; i < nCols; i++) o.push(100 / nCols); return o; })();
    var wEmu = Math.max(1, Math.round((item.w || 40) / 100 * page.wEmu));
    var hEmu = Math.max(1, Math.round((item.h || 20) / 100 * page.hEmu));
    var rowH = Math.max(1, Math.round(hEmu / rows.length));
    var grid = cols.map(function (w) {
      return '<a:gridCol w="' + Math.max(1, Math.round(w / 100 * wEmu))
        + '"/>';
    }).join('');
    /* the cell rules use the same weight the canvas drew, converted from
       "percent of page height" the way every other stroke here is */
    var lnW = Math.max(1, Math.round(
      (item.swPct != null ? item.swPct : 0.14) / 100 * page.hPt * 12700));
    /* a table with no rules says so, or PowerPoint draws its own table
       style's hairlines round every cell */
    function edges(own) {
      return ['L', 'R', 'T', 'B'].map(function (side, i) {
        /* `own` is a cell's lines, [top, right, bottom, left], as shares of
           the weight; without it every side has the one */
        var k = own ? own[[3, 1, 0, 2][i]] : item.grid ? 1 : 0;
        return k
          ? '<a:ln' + side + ' w="' + Math.round(lnW * k) + '">'
            + solidFill(item.line || item.color, null, 'FFFFFF')
            + '</a:ln' + side + '>'
          : '<a:ln' + side + '><a:noFill/></a:ln' + side + '>';
      }).join('');
    }
    var border = edges(null);
    /* the room round a cell's words, which the slide keeps in percent of
       the page's height (left, top, right, bottom), and where they sit */
    var mar = item.ins
      ? ['L', 'T', 'R', 'B'].map(function (side, i) {
          return ' mar' + side + '="' + Math.max(0, Math.round(
            (+item.ins[i] || 0) / 100 * page.hEmu)) + '"';
        }).join('')
      : ' marL="45720" marR="45720" marT="27432" marB="27432"';
    var sit = item.va === 'm' ? ' anchor="ctr"'
      : item.va === 'b' ? ' anchor="b"' : '';
    /* A merged header is a real merge. `spans` describes the group row a
       structured table puts above its header ("2020" over three months).
       OOXML spells a span as gridSpan on the first cell plus hMerge="1"
       on the ones it swallows, which have to be written and left empty
       rather than omitted. */
    var spans = (item.spans && item.spans.length) ? item.spans : null;
    /* Every merge, not only the group row's. `merge` is a list of
       [row, col, rows, cols] regions in the rows written here. OOXML
       marks the top-left cell with gridSpan and rowSpan, the rest of its
       first row hMerge, and every cell of the rows below vMerge (their
       first column carrying the gridSpan again, and the others hMerge as
       well), written and left empty, never omitted. */
    var cover = rows.map(function () { return []; });
    if (spans) {
      var at0 = 0;
      spans.forEach(function (n) {
        n = Math.max(1, n | 0);
        cover[0][at0] = { r: 0, c: at0, rs: 1, cs: n };
        for (var k = 1; k < n; k++) cover[0][at0 + k] = { r: 0, c: at0, rs: 1, cs: n };
        at0 += n;
      });
    }
    (item.merge || []).forEach(function (m) {
      var r0 = m[0] | 0, c0 = m[1] | 0;
      var rs = Math.max(1, m[2] | 0), cs = Math.max(1, m[3] | 0);
      if (r0 >= rows.length || c0 >= nCols) return;
      rs = Math.min(rs, rows.length - r0); cs = Math.min(cs, nCols - c0);
      for (var i = r0; i < r0 + rs; i++)
        for (var j = c0; j < c0 + cs; j++)
          if (!cover[i][j]) cover[i][j] = { r: r0, c: c0, rs: rs, cs: cs };
    });
    var looks = item.looks || null;
    var body = rows.map(function (row, ri) {
      /* under the group row, the header is the second row */
      var head = item.thead && ri === (spans ? 1 : 0);
      var groupRow = !!spans && ri === 0;
      var cells = [];
      var ci;
      for (ci = 0; ci < nCols; ci++) {
        var cv = cover[ri][ci];
        var corner = !!cv && cv.r === ri && cv.c === ci;
        var merged = !!cv && !corner;
        var val = merged ? '' : (row[ci] == null ? '' : String(row[ci]));
        var lk = (looks && looks[ri] && looks[ri][ci]) || {};
        var run = { sizePct: item.sizePct, color: lk.ink || item.color,
          font: item.font, b: lk.b != null ? !!lk.b : head || groupRow };
        /* each column's alignment, as the slide draws it (a column of
           numbers to the right), the header's the table's own */
        var al = TBL_ALIGN[(head || groupRow) ? item.align
          : ((item.aligns && item.aligns[ci]) || item.align)] || 'l';
        var para = val
          ? '<a:p><a:pPr algn="' + al + '"/><a:r>' + runProps(run, page, 'rPr')
            + '<a:t>' + esc(val) + '</a:t></a:r></a:p>'
          : '<a:p><a:pPr algn="' + al + '"/>' + runProps(run, page, 'endParaRPr')
            + '</a:p>';
        var attr = '';
        if (corner) {
          if (cv.cs > 1) attr += ' gridSpan="' + cv.cs + '"';
          if (cv.rs > 1) attr += ' rowSpan="' + cv.rs + '"';
        } else if (merged) {
          if (ci === cv.c && cv.cs > 1) attr += ' gridSpan="' + cv.cs + '"';
          if (ci > cv.c) attr += ' hMerge="1"';
          if (ri > cv.r) attr += ' vMerge="1"';
        }
        /* a cell's fill comes after its rules, as CT_TableCellProperties
           orders them */
        var fill = lk.bg ? solidFill(lk.bg, null, '') : '';
        var cfp = item.fps && item.fps[ri + '|' + ci];
        if (cfp) fill = paintFill(cfp) || fill;
        cells.push('<a:tc' + attr + '><a:txBody><a:bodyPr/><a:lstStyle/>'
          + para
          + '</a:txBody><a:tcPr' + mar + sit + '>'
          + (item.sides && item.sides[ri] ? edges(item.sides[ri][ci]) : border)
          + fill + '</a:tcPr></a:tc>');
      }
      return '<a:tr h="' + rowH + '">' + cells.join('') + '</a:tr>';
    }).join('');
    /* firstRow="1" is what makes PowerPoint's own table styles bold the
       header; the run is bolded above as well so it looks right even with
       the style stripped */
    var tblPr = '<a:tblPr firstRow="' + ((item.thead || spans) ? 1 : 0)
      + '"' + (item.first ? ' firstCol="1"' : '')
      + ' bandRow="' + (item.looks ? (item.band ? 1 : 0) : 1) + '">'
      + effectsXml(item, page) + '</a:tblPr>';
    /* a table's click action rides in its cNvPr as a chart's does: the
       slide's relationship was made for it, and a self-closed cNvPr would
       leave that relationship pointing from nothing */
    return '<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="' + id
      + '" name="' + esc(item.name || ('Table ' + id)) + '"'
      + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
      + '<p:cNvGraphicFramePr/>'
      + '<p:nvPr/></p:nvGraphicFramePr><p:xfrm><a:off x="'
      + Math.round((item.x || 0) / 100 * page.wEmu + (page.ox || 0)) + '" y="'
      + Math.round((item.y || 0) / 100 * page.hEmu + (page.oy || 0))
      + '"/><a:ext cx="'
      + wEmu + '" cy="' + hEmu + '"/></p:xfrm>'
      + '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org'
      + '/drawingml/2006/table"><a:tbl>' + tblPr
      + '<a:tblGrid>' + grid + '</a:tblGrid>' + body
      + '</a:tbl></a:graphicData></a:graphic></p:graphicFrame>';
  }

  /* A crop, in the two currencies that differ.
     Junoview's `crop` trims each edge by a percentage of the item's own
     box and does not rescale what is left -- it is a CSS `inset()` mask,
     so the visible part stays exactly where it was on the page.
     DrawingML's <a:srcRect> also trims by percentage (in 1000ths), but
     <a:stretch><a:fillRect/> then stretches the remainder over the whole
     shape. Passing the insets through alone would therefore blow the
     picture back up to its uncropped size.
     So the shape's own box is shrunk to the visible fraction and moved
     to where that fraction was, and srcRect trims the source to match.
     The two together reproduce the mask. srcRect must come before
     <a:stretch> inside <a:blipFill> or PowerPoint rejects the part. */
  function cropRect(item) {
    var c = item.crop;
    if (!c) return null;
    var l = Math.max(0, +c.l || 0), r = Math.max(0, +c.r || 0);
    var t = Math.max(0, +c.t || 0), b = Math.max(0, +c.b || 0);
    if (l + r >= 100 || t + b >= 100) return null;   /* nothing left */
    if (!(l || r || t || b)) return null;
    return { l: l, r: r, t: t, b: b };
  }

  /* Slide transitions, as PowerPoint's own for each of Junoview's. A cut
     is the absence of a transition and writes nothing.
     <p:transition> belongs after <p:clrMapOvr> in the slide part. */
  /* PowerPoint's own transition for each kind. A push from the right is
     dir="l" (the slide travels left); a wipe that uncovers from the left
     is dir="r". Move is PowerPoint's Morph. */
  /* With the side the new slide comes from ('push:t'). PowerPoint says
     which way things move, so from the right is "l". A wipe from a
     corner is its Strips, an uncover its Pull, and a fade through black
     a fade that says so. The bare word is the kind's own direction. */
  var TRANS_WAY = { l: 'r', r: 'l', t: 'd', b: 'u',
    lt: 'rd', rt: 'ld', lb: 'ru', rb: 'lu' };
  function transitionBody(kind) {
    var p = String(kind || '').split(':'), k = p[0], d = p[1] || '';
    var way = TRANS_WAY[d];
    if (k === 'fade') return '<p:fade/>';
    if (k === 'black') return '<p:fade thruBlk="1"/>';
    if (k === 'zoom') return '<p:zoom/>';
    if (k === 'push') return '<p:push dir="' + (way && way.length === 1
      ? way : 'l') + '"/>';
    if (k === 'wipe') return way && way.length === 2
      ? '<p:strips dir="' + way + '"/>'
      : '<p:wipe dir="' + (way || 'r') + '"/>';
    if (k === 'cover') return '<p:cover dir="' + (way || 'l') + '"/>';
    if (k === 'uncover') return '<p:pull dir="' + (way || 'l') + '"/>';
    if (k === 'split') {
      if (!/^[vh][io]$/.test(d)) d = 'vo';
      return '<p:split orient="' + (d.charAt(0) === 'v' ? 'vert' : 'horz')
        + '" dir="' + (d.charAt(1) === 'i' ? 'in' : 'out') + '"/>';
    }
    return '';
  }
  var MC_NS = 'http://schemas.openxmlformats.org/markup-compatibility/2006';
  var P14_TR_NS = 'http://schemas.microsoft.com/office/powerpoint/2010/main';
  var P159_NS = 'http://schemas.microsoft.com/office/powerpoint/2015/09/main';

  /* `adv`: milliseconds after which the slide moves on by itself
     (PowerPoint's After, advTm); a click still moves it on sooner. A cut
     has no transition of its own, so it writes the bare element. */
  /* `still`: a press of the mouse does not move it on (On Mouse Click,
     unticked). */
  function transition(kind, ms, adv, still) {
    ms = Math.round(+ms || 0);
    adv = Math.round(+adv || 0);
    var at = (still ? ' advClick="0"' : '')
      + (adv > 0 ? ' advTm="' + adv + '"' : '');
    /* the 2007 speed, for a reader that knows no exact length */
    var spd = !ms ? 'med' : ms <= 500 ? 'fast' : ms <= 750 ? 'med' : 'slow';
    if (kind === 'move')
      return '<mc:AlternateContent xmlns:mc="' + MC_NS + '">'
        + '<mc:Choice xmlns:p159="' + P159_NS + '" xmlns:p14="'
        + P14_TR_NS + '" Requires="p159">'
        + '<p:transition spd="' + spd + '"' + (ms ? ' p14:dur="' + ms + '"' : '')
        + at + '><p159:morph option="byObject"/></p:transition></mc:Choice>'
        + '<mc:Fallback><p:transition spd="' + spd + '"' + at + '><p:fade/>'
        + '</p:transition></mc:Fallback></mc:AlternateContent>';
    var body = transitionBody(kind);
    if (!body) return at ? '<p:transition' + at + '/>' : '';
    if (!ms) return '<p:transition spd="' + spd + '"' + at + '>' + body
      + '</p:transition>';
    /* the exact length is PowerPoint 2010's p14:dur, in a Choice it
       understands, with the 2007 form as the Fallback */
    return '<mc:AlternateContent xmlns:mc="' + MC_NS + '">'
      + '<mc:Choice xmlns:p14="' + P14_TR_NS + '" Requires="p14">'
      + '<p:transition spd="' + spd + '" p14:dur="' + ms + '"' + at + '>'
      + body
      + '</p:transition></mc:Choice><mc:Fallback><p:transition spd="'
      + spd + '"' + at + '>' + body + '</p:transition></mc:Fallback>'
      + '</mc:AlternateContent>';
  }

  /* A shape's non-visual description is what PowerPoint's accessibility
     checker reads and what a screen reader announces. It is one
     attribute, taken from the deck's alt field. */
  function descrAttr(item) {
    if (item.dec) return '';
    /* a line break in an attribute is a space unless it is written so */
    return item.alt ? ' descr="' + esc(item.alt).replace(/\n/g, '&#10;')
      + '"' : '';
  }

  /* a picture's corrections, as the blip's own effects: greyscale and
     brightness/contrast (lum), which PowerPoint reads back as its own
     Brightness, Contrast and Grayscale (checked over COM). There is no
     saturation: PowerPoint draws the blip's hsl effect as an absolute
     colour, not an adjustment, so only "none" goes, as the greyscale it
     is. The deck counts the rest as not carried. */
  function pfxXml(p) {
    if (!p) return '';
    var out = '';
    if (p.g || (p.s != null && +p.s === 0)) out += '<a:grayscl/>';
    if (p.b || p.c)
      out += '<a:lum' + (p.b ? ' bright="' + Math.round(+p.b * 1000) + '"' : '')
        + (p.c ? ' contrast="' + Math.round(+p.c * 1000) + '"' : '') + '/>';
    /* the colour that is see-through, black and white either side of a
       lightness, and the two a recoloured picture is drawn in, before the
       rest as the slide does */
    if (p.duo && p.duo.length === 2)
      out = '<a:duotone>' + p.duo.map(function (c) {
        return '<a:srgbClr val="' + hex(c, '000000') + '"/>'; }).join('')
        + '</a:duotone>' + out;
    if (+p.th > 0) out = '<a:biLevel thresh="'
      + Math.round(Math.min(100, +p.th) * 1000) + '"/>' + out;
    if (p.tc) out = '<a:clrChange><a:clrFrom><a:srgbClr val="'
      + hex(p.tc, 'FFFFFF') + '"/></a:clrFrom><a:clrTo><a:srgbClr val="'
      + hex(p.tc, 'FFFFFF') + '"><a:alpha val="0"/></a:srgbClr></a:clrTo>'
      + '</a:clrChange>' + out;
    return out;
  }

  /* `crop` hides the edges of the box, so the box shrinks to what is left.
     `win` is the part of the picture the box shows, and the box is already
     that part's size. srcRect is what both leave out. A circle is as wide
     as the box's shorter side, where PowerPoint's ellipse would fill the
     box. Returns the box that is left (geo) and what goes inside the
     picture's blipFill and spPr, which Word writes as well. */
  function picParts(item, rid, page) {
    var c = cropRect(item) || { l: 0, r: 0, t: 0, b: 0 }, geo = item,
      src = '', v = item.win || { x: 0, y: 0, w: 100, h: 100 };
    if (item.cropShape === 'circle') {
      var bw = (item.w || 0) * (100 - c.l - c.r) * page.wEmu,
        bh = (item.h || 0) * (100 - c.t - c.b) * page.hEmu;
      if (bw > bh && bh > 0) {
        var dx = (100 - c.l - c.r) * (1 - bh / bw) / 2;
        c.l += dx; c.r += dx;
      } else if (bh > bw && bw > 0) {
        var dy = (100 - c.t - c.b) * (1 - bw / bh) / 2;
        c.t += dy; c.b += dy;
      }
    }
    if (c.l || c.r || c.t || c.b) {
      var bx = item.x || 0, by = item.y || 0, fw = item.w || 0,
        fh = item.h || 0, ar = page.wEmu / page.hEmu,
        t = (+item.rot || 0) * Math.PI / 180,
        /* the middle of what is left, from the middle of the box: mirrored
           with the picture, and turned with the box */
        mx = fw * (c.l - c.r) / 200 * (item.flipH ? -1 : 1) * ar,
        my = fh * (c.t - c.b) / 200 * (item.flipV ? -1 : 1),
        w = fw * (100 - c.l - c.r) / 100, h = fh * (100 - c.t - c.b) / 100;
      geo = { w: w, h: h, rot: item.rot, flipH: item.flipH, flipV: item.flipV,
        x: bx + (fw - w) / 2 + (mx * Math.cos(t) - my * Math.sin(t)) / ar,
        y: by + (fh - h) / 2 + mx * Math.sin(t) + my * Math.cos(t) };
    }
    var out = { l: v.x + v.w * c.l / 100, t: v.y + v.h * c.t / 100,
      r: 100 - v.x - v.w + v.w * c.r / 100,
      b: 100 - v.y - v.h + v.h * c.b / 100 };
    Object.keys(out).forEach(function (k) {
      out[k] = Math.max(0, Math.round(out[k] * 1000)); });
    if (out.l || out.t || out.r || out.b)
      src = '<a:srcRect l="' + out.l + '" t="' + out.t + '" r="' + out.r
        + '" b="' + out.b + '"/>';
    var geom = SHAPE_GEOM[item.cropShape] || 'rect';
    return { geo: geo, fill: '<a:blip r:embed="' + rid + '">'
      + (item.op != null && item.op < 1
        ? '<a:alphaModFix amt="' + Math.round(item.op * 100000) + '"/>' : '')
      + pfxXml(item.pfx)
      /* a drawing's own SVG beside the PNG every reader shows */
      + (item._svg ? '<a:extLst><a:ext uri="{96DAC541-7B7A-43D3-8B79-'
        + '37D633B846F1}"><asvg:svgBlip xmlns:asvg="http://schemas.microsoft'
        + '.com/office/drawing/2016/SVG/main" r:embed="' + item._svg
        + '"/></a:ext></a:extLst>' : '')
      + '</a:blip>' + src + '<a:stretch><a:fillRect/></a:stretch>',
      sp: xfrm(geo, page)
      + (geom === 'rect' ? boxGeom(geo, item.rad, page) : presetGeom(geom))
      + edgeXml(item, page) + effectsXml(item, page) };
  }
  function picShape(item, id, rid, page) {
    var p = picParts(item, rid, page);
    return '<p:pic><p:nvPicPr><p:cNvPr id="' + id + '" name="'
      + esc(item.name || ('Picture ' + id)) + '"' + descrAttr(item)
      + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
      + '<p:cNvPicPr/><p:nvPr/></p:nvPicPr><p:blipFill>' + p.fill
      + '</p:blipFill><p:spPr>' + p.sp + '</p:spPr></p:pic>';
  }

  /* A video or audio clip: PowerPoint's own media picture. The poster
     frame is the blip everyone sees. The clip rides in ppt/media and is
     named twice: once as the 2006 videoFile/audioFile link every reader
     understands, once as the 2010 p14:media embed PowerPoint itself
     writes, which makes it play in PowerPoint 2010 and later. The
     ppaction://media click is what PowerPoint puts on its own media
     shapes, so a click in the show plays it. */
  var P14_NS = 'http://schemas.microsoft.com/office/powerpoint/2010/main';
  function mediaShape(item, id, rids, page) {
    var tag = item.audio ? 'audioFile' : 'videoFile';
    return '<p:pic><p:nvPicPr><p:cNvPr id="' + id + '" name="'
      + esc(item.name || ((item.audio ? 'Audio ' : 'Video ') + id)) + '"'
      + descrAttr(item) + '>'
      + '<a:hlinkClick r:id="" action="ppaction://media"/></p:cNvPr>'
      + '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>'
      + '<p:nvPr><a:' + tag + ' r:link="' + rids.link + '"/>'
      + '<p:extLst><p:ext uri="{DAA4B4D4-6D71-4841-9C94-3DE7FCFB9230}">'
      + '<p14:media xmlns:p14="' + P14_NS + '" r:embed="' + rids.media
      + '"/></p:ext></p:extLst></p:nvPr></p:nvPicPr>'
      + '<p:blipFill><a:blip r:embed="' + rids.poster + '"/>'
      + '<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
      + '<p:spPr>' + xfrm(item, page) + boxGeom(item, item.rad, page)
      + edgeXml(item, page) + effectsXml(item, page) + '</p:spPr></p:pic>';
  }

  /* declared below picShape, which reads it: `var` hoists and
     picShape only runs from build(), long after this line. */
  var SHAPE_GEOM = { rect: 'rect', ellipse: 'ellipse', oval: 'ellipse',
    circle: 'ellipse', round: 'roundRect', roundRect: 'roundRect',
    diamond: 'diamond', triangle: 'triangle', star: 'star5',
    /* PowerPoint has the braces and the square brackets as line presets
       of its own */
    lbrace: 'leftBrace', rbrace: 'rightBrace',
    lbracket: 'leftBracket', rbracket: 'rightBracket' };
  /* ...and no angle bracket, so those go as a freeform of two legs, the
     way a drawn stroke does. A shape in this table, or an open preset
     above, is a LINE: it gets no fill. */
  var SHAPE_OPEN_PTS = { langle: [[1, 0], [0, 0.5], [1, 1]],
    rangle: [[0, 0], [1, 0.5], [0, 1]] };
  var SHAPE_OPEN_PRESET = { lbrace: 1, rbrace: 1, lbracket: 1, rbracket: 1 };

  /* Line weight arrives as a percentage of page height, the same
     currency runProps uses for text size. Multiplying canvas pixels by
     12700 EMU would be wrong, since that is one point, not one pixel. */
  function lineWidthEmu(item, page, fallbackPct) {
    var pct = item.swPct != null ? item.swPct : fallbackPct;
    return Math.max(1, Math.round(pct / 100 * page.hPt * 12700));
  }

  /* an icon's parts (12-icons.js) as a freeform: polylines as
     moveTo/lnTo, circles and ellipse arcs as arcTo, on its 24-unit grid
     scaled to 24000. Stroked; filled only when the shape is. */
  function iconGeom(parts, filled) {
    var U = 1000, path = '';
    function pt(x, y) {
      return '<a:pt x="' + Math.round(x * U) + '" y="' + Math.round(y * U)
        + '"/>';
    }
    function arc(cx, cy, rx, ry, a0, a1) {
      var t = a0 * Math.PI / 180;
      path += '<a:moveTo>' + pt(cx + rx * Math.cos(t), cy + ry * Math.sin(t))
        + '</a:moveTo>';
      var sw = a1 - a0, st = a0;
      /* in halves, so a whole circle is never one 360-degree arc */
      while (Math.abs(sw) > 0.01) {
        var step = Math.max(-180, Math.min(180, sw));
        path += '<a:arcTo wR="' + Math.round(rx * U) + '" hR="'
          + Math.round(ry * U) + '" stAng="' + Math.round(st * 60000)
          + '" swAng="' + Math.round(step * 60000) + '"/>';
        st += step; sw -= step;
      }
    }
    (parts || []).forEach(function (p) {
      if (p[0] === 'l') {
        var q = p[1];
        for (var k = 0; k < q.length; k += 2)
          path += (k ? '<a:lnTo>' : '<a:moveTo>') + pt(q[k], q[k + 1])
            + (k ? '</a:lnTo>' : '</a:moveTo>');
        if (p[2]) path += '<a:close/>';
      } else if (p[0] === 'c') {
        arc(p[1], p[2], p[3], p[3], 0, 360);
        path += '<a:close/>';
      } else if (p[0] === 'e') {
        if (p[5] == null) { arc(p[1], p[2], p[3], p[4], 0, 360);
          path += '<a:close/>'; }
        else arc(p[1], p[2], p[3], p[4], p[5], p[6]);
      }
    });
    return '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
      + '<a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="'
      + (24 * U) + '" h="' + (24 * U) + '"' + (filled ? '' : ' fill="none"')
      + '>' + path + '</a:path></a:pathLst></a:custGeom>';
  }

  function rectShape(item, id, page) {
    var open = SHAPE_OPEN_PTS[item.shape];
    /* the join comes after the paint and the dash: PowerPoint reads a:ln
       in the schema's order and draws no line at all when the paint
       follows the join */
    var stroke = '<a:ln w="' + lineWidthEmu(item, page, 0.41667) + '"'
      + (open ? ' cap="rnd">' : '>')
      + (item.noline ? '<a:noFill/>'
        : solidFill(item.color, item.op, 'FF6B57') + dashXml(item.dash))
      + (item.prst ? joinXml(item) : open ? '<a:round/>' : '') + '</a:ln>';
    var geom = item.icon ? iconGeom(item.icon, !!(item.fill || item.grad))
      : item.rings ? ringsGeom(item.rings)
      : item.prst ? presetGeom(item.prst, item.adj)
      : open ? freeformGeom(open)
      : '<a:prstGeom prst="' + (SHAPE_GEOM[item.shape] || 'rect')
        + '"><a:avLst/></a:prstGeom>';
    var fill = (open || SHAPE_OPEN_PRESET[item.shape]
      || (item.icon && !item.fill && !item.grad))
      ? '<a:noFill/>' : shapeFillXml(item);
    if (item.icon) stroke = stroke.replace('<a:ln w=', '<a:ln cap="rnd" w=')
      .replace('</a:ln>', '<a:round/></a:ln>');
    return '<p:sp>'
      + nvSp(id, item.name || ('Shape ' + id), '', item._link)
      + '<p:spPr>' + xfrm(item, page) + geom + fill
      + stroke + effectsXml(item, page)
      + '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p/>'
      + '</p:txBody></p:sp>';
  }

  /* A freehand stroke is a real PowerPoint freeform, not a picture: it
     stays vector, keeps its colour, weight and dash, and can be reshaped
     in PowerPoint afterwards. custGeom wants its own coordinate space, so
     the points (already 0..1 inside the item's box) are scaled into a
     fixed 100000-unit grid rather than into EMU, which keeps the numbers
     integral and independent of the page size. */
  var FREE_N = 100000;
  /* the custGeom for a list of 0..1 points: one open polyline (shared
     with drawShape so an angle bracket can use it too), or, `smooth`, the
     curve the slide draws through a pen stroke's points (drawSegC) */
  function freeformGeom(pts, smooth) {
    var path = '<a:path w="' + FREE_N + '" h="' + FREE_N + '">';
    var P = pts;
    function pt(x, y) {
      return '<a:pt x="' + Math.round(x * FREE_N) + '" y="'
        + Math.round(y * FREE_N) + '"/>';
    }
    P.forEach(function (q, i) {
      var to = pt(q[0], q[1]);
      if (!i) path += '<a:moveTo>' + to + '</a:moveTo>';
      else if (!smooth || P.length < 3) path += '<a:lnTo>' + to + '</a:lnTo>';
      else {
        var o = P[i - 1], b = P[i - 2] || o, n = P[i + 1] || q;
        path += '<a:cubicBezTo>'
          + pt(o[0] + (q[0] - b[0]) / 6, o[1] + (q[1] - b[1]) / 6)
          + pt(q[0] - (n[0] - o[0]) / 6, q[1] - (n[1] - o[1]) / 6)
          + to + '</a:cubicBezTo>';
      }
    });
    path += '</a:path>';
    return '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
      + '<a:rect l="0" t="0" r="r" b="b"/><a:pathLst>' + path
      + '</a:pathLst></a:custGeom>';
  }
  /* A merged shape's outline (Merge shapes): every ring closed, all in one
     path, so a hole inside an outline stays a hole. Rings are 0..1 in the
     shape's box, as freehand points are. */
  function ringsGeom(rings) {
    var path = '<a:path w="' + FREE_N + '" h="' + FREE_N + '">';
    rings.forEach(function (r) {
      if (!r || r.length < 3) return;
      r.forEach(function (q, i) {
        var x = Math.round(q[0] * FREE_N), y = Math.round(q[1] * FREE_N);
        var pt = '<a:pt x="' + x + '" y="' + y + '"/>';
        path += i === 0 ? '<a:moveTo>' + pt + '</a:moveTo>'
          : '<a:lnTo>' + pt + '</a:lnTo>';
      });
      path += '<a:close/>';
    });
    path += '</a:path>';
    return '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
      + '<a:rect l="0" t="0" r="r" b="b"/><a:pathLst>' + path
      + '</a:pathLst></a:custGeom>';
  }
  /* a drawing joined from several strokes: one path per stroke, in the
     same box */
  function freeformGeomAll(list, smooth) {
    var paths = list.filter(function (pts) { return pts && pts.length >= 2; })
      .map(function (pts) {
        return freeformGeom(pts, smooth).split('<a:pathLst>')[1]
          .split('</a:pathLst>')[0];
      });
    return '<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
      + '<a:rect l="0" t="0" r="r" b="b"/><a:pathLst>' + paths.join('')
      + '</a:pathLst></a:custGeom>';
  }
  function drawShape(item, id, page) {
    var pts = item.pts || [];
    var many = (item.strokes || []).filter(function (p) {
      return p && p.length >= 2; });
    if (many.length < 2 && pts.length < 2) return '';
    var stroke = '<a:ln w="' + lineWidthEmu(item, page, 0.41667)
      + '" cap="rnd">'
      + solidFill(item.color, item.op, '8AA0B0')
      + dashXml(item.dash) + '<a:round/></a:ln>';
    return '<p:sp>' + nvSp(id, item.name || ('Drawing ' + id), '',
      item._link) + '<p:spPr>' + xfrm(item, page)
      + (many.length > 1 ? freeformGeomAll(many, item.smooth)
        : freeformGeom(pts, item.smooth)) + '<a:noFill/>'
      + stroke + effectsXml(item, page)
      + '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p/>'
      + '</p:txBody></p:sp>';
  }

  /* A line/arrow is a connector: its endpoints can run in any direction, so
     the bounding box is normalised and the shape flipped to match. */
  function lineShape(item, id, page) {
    var ox = page.ox || 0, oy = page.oy || 0;
    var x1 = (item.x1 || 0) / 100 * page.wEmu + ox;
    var y1 = (item.y1 || 0) / 100 * page.hEmu + oy;
    var x2 = (item.x2 || 0) / 100 * page.wEmu + ox;
    var y2 = (item.y2 || 0) / 100 * page.hEmu + oy;
    var flipH = x2 < x1, flipV = y2 < y1, turn = '';
    var cw = Math.abs(x2 - x1), ch = Math.abs(y2 - y1);
    /* PowerPoint's elbow goes out sideways first. One that goes up or down
       first is the same elbow on its side, turned a quarter about its
       middle, as PowerPoint writes an organisation chart's */
    if (item.bend === 'v') {
      turn = ' rot="' + (flipV ? 16200000 : 5400000) + '"';
      flipV = flipV ? flipH : !flipH;
      flipH = false;
      cw = Math.abs(y2 - y1); ch = Math.abs(x2 - x1);
    }
    var off = '<a:off x="' + Math.round((x1 + x2 - cw) / 2) + '" y="'
      + Math.round((y1 + y2 - ch) / 2) + '"/><a:ext cx="'
      + Math.max(1, Math.round(cw)) + '" cy="'
      + Math.max(1, Math.round(ch)) + '"/>';
    var ln = '<a:ln w="' + lineWidthEmu(item, page, 0.41667) + '">'
      + solidFill(item.color, item.op, 'FF6B57')
      + dashXml(item.dash)
      /* headEnd is the START of the line in OOXML, tailEnd the finish */
      + endXml('headEnd', item.tail, item.hsz)
      + endXml('tailEnd', item.head, item.hsz) + '</a:ln>'
      + effectsXml(item, page);
    /* PowerPoint has real curved and elbowed connectors, so a curve or a
       bend stays editable there rather than being flattened to a
       straight line */
    var geom = item.bend ? 'bentConnector3'
      : (item.curve ? 'curvedConnector3' : 'line');
    var nm = item.name || ('Line ' + id);
    /* corners of its own win over every route, as on the slide: a freeform
       through them, with the line's ends */
    if ((item.mid || []).length) {
      var P = [[item.x1, item.y1]].concat(item.mid, [[item.x2, item.y2]]);
      var X = P.map(function (q) { return +q[0] || 0; });
      var Y = P.map(function (q) { return +q[1] || 0; });
      var bx = Math.min.apply(null, X), by = Math.min.apply(null, Y);
      var bw = Math.max(0.01, Math.max.apply(null, X) - bx);
      var bh = Math.max(0.01, Math.max.apply(null, Y) - by);
      return '<p:sp>' + nvSp(id, nm, '', item._link) + '<p:spPr>'
        + xfrm({ x: bx, y: by, w: bw, h: bh }, page)
        + freeformGeom(X.map(function (x, i) {
          return [(x - bx) / bw, (Y[i] - by) / bh]; }), !item.sharp)
        + '<a:noFill/>' + ln + '</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>'
        + '<a:p/></p:txBody></p:sp>';
    }
    return '<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="' + id + '" name="' + esc(nm)
      + '"' + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
      + '<p:cNvCxnSpPr/><p:nvPr/></p:nvCxnSpPr><p:spPr><a:xfrm' + turn
      + (flipH ? ' flipH="1"' : '') + (flipV ? ' flipV="1"' : '') + '>'
      + off + '</a:xfrm><a:prstGeom prst="' + geom
      + '"><a:avLst/></a:prstGeom>'
      + ln + '</p:spPr></p:cxnSp>';
  }

  /* How a shape, a line, a drawing or a box of words looks, for Word, whose
     own shapes have the same properties: its box (EMU), and spPr's inside
     with the corner of that box at 0,0 (`xfrm`) and the outline, fill,
     line and shadow (`look`). null for what is none of them. */
  function shapeParts(item, page) {
    var make = { rect: rectShape, line: lineShape, draw: drawShape,
        text: textShape1 }[item.t],
      xml = make ? make(item, 1, page) : '',
      m = /<p:spPr>(<a:xfrm[\s\S]*?<\/a:xfrm>)([\s\S]*?)<\/p:spPr>/
        .exec(xml),
      at = m && /<a:off x="(-?\d+)" y="(-?\d+)"\/><a:ext cx="(\d+)" cy="(\d+)"/
        .exec(m[1]);
    return at && { x: +at[1], y: +at[2], w: +at[3], h: +at[4],
      xfrm: m[1].replace(/<a:off [^>]*>/, '<a:off x="0" y="0"/>'),
      look: m[2],
      /* words bent to a shape: the rest of their bodyPr, and our note */
      body: item._warp && /<a:bodyPr([\s\S]*?)<\/a:bodyPr>/.exec(xml)[1],
      ext: item._warp && objExt({ _warp: item._warp, warp: item.warp }) };
  }

  /* --------------------------------------------------------------- parts */

  var RELS_NS = 'http://schemas.openxmlformats.org/package/2006/relationships';
  var DOC_NS = 'http://schemas.openxmlformats.org/officeDocument/2006';
  var PML_NS = 'http://schemas.openxmlformats.org/presentationml/2006/main';
  var DML_NS = 'http://schemas.openxmlformats.org/drawingml/2006/main';
  var XML_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';

  /* ---- Native charts ----
     A <p:graphicFrame> on the slide points at a chart part; the part
     carries the numbers in its caches (c:strCache / c:numCache), so
     PowerPoint renders, restyles, retypes and recolours it natively. The
     embedded workbook (below) is what "Edit Data" opens. The Sheet1!
     formulas name where the workbook puts the values, which is what
     PowerPoint expects to see. */
  var CHART_NS = 'http://schemas.openxmlformats.org/drawingml/2006/chart';
  function chartFrame(item, id, rid, page) {
    var geo = xfrm(item, page);
    return '<p:graphicFrame><p:nvGraphicFramePr>'
      + '<p:cNvPr id="' + id + '" name="' + esc(item.name || ('Chart ' + id))
      + '"' + descrAttr(item)
      + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
      + '<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
      + geo.replace('<a:xfrm', '<p:xfrm').replace('</a:xfrm>', '</p:xfrm>')
      + '<a:graphic><a:graphicData uri="' + CHART_NS + '">'
      + '<c:chart xmlns:c="' + CHART_NS + '" xmlns:r="'
      + 'http://schemas.openxmlformats.org/officeDocument/2006/'
      + 'relationships" r:id="' + rid + '"/>'
      + '</a:graphicData></a:graphic></p:graphicFrame>';
  }
  function chartStrCache(col, vals) {
    return '<c:f>Sheet1!$' + col + '$2:$' + col + '$'
      + (vals.length + 1) + '</c:f><c:strCache><c:ptCount val="'
      + vals.length + '"/>' + vals.map(function (v, i) {
        return '<c:pt idx="' + i + '"><c:v>' + esc(String(v))
          + '</c:v></c:pt>';
      }).join('') + '</c:strCache>';
  }
  function chartNumCache(col, vals) {
    return '<c:f>Sheet1!$' + col + '$2:$' + col + '$'
      + (vals.length + 1) + '</c:f><c:numCache>'
      + '<c:formatCode>General</c:formatCode><c:ptCount val="'
      + vals.length + '"/>' + vals.map(function (v, i) {
        if (v == null) return '';        /* a blank is no point */
        var n = Number(v);
        return '<c:pt idx="' + i + '"><c:v>' + (isFinite(n) ? n : 0)
          + '</c:v></c:pt>';
      }).join('') + '</c:numCache>';
  }
  /* 0 -> B, 1 -> C ... the data starts beside the categories in column A.
     This is arithmetic rather than 66+i because the error columns sit at
     series.length + i, so a chart of thirteen series with error bars
     would run off the end of the alphabet and write "[" into a c:f
     formula. */
  function chartCol(i) {
    var n = i + 1, s = '';
    do {
      s = String.fromCharCode(65 + (n % 26)) + s;
      n = Math.floor(n / 26) - 1;
    } while (n >= 0);
    return s;
  }
  function chartSerHead(item, si) {
    var se = item.series[si];
    return '<c:idx val="' + si + '"/><c:order val="' + si + '"/>'
      + '<c:tx><c:strRef><c:f>Sheet1!$' + chartCol(si) + '$1</c:f>'
      + '<c:strCache><c:ptCount val="1"/><c:pt idx="0"><c:v>'
      + esc(se.name) + '</c:v></c:pt></c:strCache></c:strRef></c:tx>';
  }
  /* ---- Axes ----
     The primary pair, and a second pair on the right when any series asks
     for it; a log scale and a title per axis. The order inside an axis is
     the schema's: axId, scaling, delete, axPos, title, crossAx, crosses.
     The right-hand pair keeps a hidden category axis of its own, which is
     how PowerPoint itself writes a secondary axis. */
  function chartAxTitle(item, t) {
    return t ? '<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r>'
      + chartRun(item, 10)
      + '<a:t>' + esc(t) + '</a:t></a:r></a:p></c:rich></c:tx>'
      + '<c:overlay val="0"/></c:title>' : '';
  }
  /* A chart's text is the size and the colour it is on the slide. Its
     words are so many units of its drawing (chartSvg's H, from 160 to 300
     tall by the chart's own height), so they are that share of the frame
     in points. Without a size PowerPoint
     writes every one at 10 pt, a third of what the slide shows on a chart
     that fills it. A title's words take nothing from the chart's own text
     properties, so without a colour of their own they would be black on a
     dark slide. */
  function chartPt(item, px) {
    var pt = item._pt || 300;
    return px * pt / Math.max(160, Math.min(300, Math.round(pt * 0.75)));
  }
  function chartSz(item, px) {
    return item._pt ? ' sz="' + Math.max(500, Math.min(9600,
      Math.round(chartPt(item, px)) * 100)) + '"' : '';
  }
  function chartRun(item, px) {
    if (!item.ink && !item._pt) return '';
    return '<a:rPr lang="en-US"' + chartSz(item, px) + ' b="0">'
      + solidFill(item.ink, null, 'DBE7EF')
      + (item.font ? '<a:latin typeface="' + esc(item.font) + '"/>' : '')
      + '</a:rPr>';
  }
  function chartTxPr(item, px, ink) {
    return '<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr'
      + chartSz(item, px) + '>' + solidFill(ink || item.ink, null, 'DBE7EF')
      + (item.font ? '<a:latin typeface="' + esc(item.font) + '"/>' : '')
      + '</a:defRPr></a:pPr><a:endParaRPr lang="en-US"/></a:p></c:txPr>';
  }
  /* the ticks the slide does not draw: a mark left unsaid is a cross, big
     and small, along the whole axis */
  var NO_TICKS = '<c:majorTickMark val="none"/><c:minorTickMark val="none"/>';
  /* ...and the categories' words at the edge of the plot, as it draws
     them, not along a zero line that bars cross */
  var LOW_WORDS = '<c:tickLblPos val="low"/>';
  /* ...and its limits, in the schema's order (logBase, orientation, max,
     min); `down` is a category axis read from the top */
  function chartScaling(log, min, max, down) {
    var lim = function (tag, v) {
      return (v == null || !isFinite(+v)) ? ''
        : '<c:' + tag + ' val="' + (+v) + '"/>';
    };
    return '<c:scaling>' + (log ? '<c:logBase val="10"/>' : '')
      + '<c:orientation val="' + (down ? 'maxMin' : 'minMax') + '"/>'
      + lim('max', max) + lim('min', min) + '</c:scaling>';
  }
  function chartAxes(item, hasY2) {
    if (item.ct === 'hbar') return chartAxesAcross(item);
    var cat = item.ct === 'scatter' && item.numeric;
    var xTag = cat ? 'valAx' : 'catAx';
    /* the axis lines in the slide's rule colour (the deck's Lines and
       edges once it has one), as the canvas draws them. spPr sits after
       the title and before crossAx in CT_CatAx / CT_ValAx. */
    var ax = item.grid ? '<c:spPr><a:ln>' + solidFill(item.grid, null,
      '8AA0B0') + '</a:ln></c:spPr>' : '';
    var x = '<c:' + xTag + '><c:axId val="111111111"/>'
      + (cat ? chartScaling(!!item.xlog, item.xmin, item.xmax)
        : chartScaling(false))
      + '<c:delete val="0"/><c:axPos val="b"/>' + chartAxTitle(item, item.xlab)
      + NO_TICKS + LOW_WORDS + ax
      + '<c:crossAx val="222222222"/></c:' + xTag + '>';
    var y = '<c:valAx><c:axId val="222222222"/>'
      + chartScaling(!!item.ylog && !item.stack, item.ymin, item.ymax)
      + '<c:delete val="0"/><c:axPos val="l"/>' + chartGridlines(item)
      + chartAxTitle(item, item.ylab)
      + NO_TICKS + ax + '<c:crossAx val="111111111"/>'
      /* an area begins at the axis rather than half a category in */
      + (item.ct === 'area' ? '<c:crosses val="autoZero"/>'
        + '<c:crossBetween val="midCat"/>' : '') + '</c:valAx>';
    if (!hasY2) return x + y;
    var x2 = '<c:' + xTag + '><c:axId val="333333333"/>' + chartScaling(false)
      + '<c:delete val="1"/><c:axPos val="b"/><c:crossAx val="444444444"/>'
      + '</c:' + xTag + '>';
    var y2 = '<c:valAx><c:axId val="444444444"/>'
      + chartScaling(false, item.y2min, item.y2max)
      + '<c:delete val="0"/><c:axPos val="r"/>' + chartAxTitle(item, item.y2lab)
      + NO_TICKS + ax + '<c:crossAx val="333333333"/><c:crosses val="max"/></c:valAx>';
    return x + y + x2 + y2;
  }
  /* the rules the slide draws behind the marks, when the spec says what
     colour they are */
  function chartGridlines(item) {
    return item.rule ? '<c:majorGridlines><c:spPr><a:ln w="9525">'
      + solidFill(item.rule, null, '8AA0B0')
      + '</a:ln></c:spPr></c:majorGridlines>' : '';
  }
  /* Bars across the page. The category axis stands at the left and is
     read from the top, as the slide draws it (PowerPoint's own runs
     upwards unless told), which would carry the value axis to the top
     with it, so it crosses at the far end instead, along the bottom. */
  function chartAxesAcross(item) {
    var ax = item.grid ? '<c:spPr><a:ln>' + solidFill(item.grid, null,
      '8AA0B0') + '</a:ln></c:spPr>' : '';
    return '<c:catAx><c:axId val="111111111"/>'
      + chartScaling(false, null, null, !item.rev)
      + '<c:delete val="0"/><c:axPos val="l"/>' + chartAxTitle(item, item.xlab)
      + NO_TICKS + LOW_WORDS + ax
      + '<c:crossAx val="222222222"/><c:crosses val="autoZero"/>'
      + '</c:catAx><c:valAx><c:axId val="222222222"/>'
      + chartScaling(!!item.ylog && !item.stack, item.ymin, item.ymax)
      + '<c:delete val="0"/><c:axPos val="b"/>' + chartGridlines(item)
      + chartAxTitle(item, item.ylab) + NO_TICKS + ax
      + '<c:crossAx val="111111111"/><c:crosses val="'
      + (item.rev ? 'autoZero' : 'max') + '"/></c:valAx>';
  }
  /* what a series may carry besides its numbers: data labels, a linear
     trend line, custom error bars, in the schema's order, which puts all
     three between the series' look and its values */
  /* A line in the colour of its series, as thick as it is drawn (`px` of
     the drawing). A line with no colour of its own (a fill is for
     shapes) takes the theme's: the first colours of the deck in a .pptx,
     Office's in a Word file, and a colour somebody chose in neither. */
  function chartLine(item, color, px, dash) {
    return '<a:ln w="' + Math.max(6350, Math.round(
      chartPt(item, px) * 12700)) + '" cap="rnd">'
      + solidFill(color, null, '4FB3D9')
      + (dash ? '<a:prstDash val="' + dash + '"/>' : '') + '<a:round/></a:ln>';
  }
  function chartSerExtras(item, se, col) {
    var out = '';
    if (item.labels) out += '<c:dLbls>' + (se.lblInk
      ? chartTxPr(item, 9, se.lblInk) : '') + '<c:showLegendKey val="0"/>'
      + '<c:showVal val="1"/><c:showCatName val="0"/>'
      + '<c:showSerName val="0"/><c:showPercent val="0"/>'
      + '<c:showBubbleSize val="0"/></c:dLbls>';
    /* dashed, in its series' colour, as it is drawn */
    if (se.trend) out += '<c:trendline><c:spPr>'
      + chartLine(item, se.color, 1.5, 'dash') + '</c:spPr>'
      + '<c:trendlineType val="linear"/>'
      + '<c:dispRSqr val="0"/><c:dispEq val="0"/></c:trendline>';
    if (se.err && se.err.length) {
      var errs = se.err.map(function (e) { return e == null ? 0 : e; });
      /* along the bar, whichever way it runs: only the upright ones have
         a direction to say (a bar across the page given one draws its
         errors up the page, and a category for each) */
      out += '<c:errBars>' + (item.ct === 'hbar' ? ''
        : '<c:errDir val="y"/>') + '<c:errBarType val="both"/>'
        + '<c:errValType val="cust"/><c:noEndCap val="0"/>'
        + '<c:plus><c:numRef>' + chartNumCache(col, errs)
        + '</c:numRef></c:plus>'
        + '<c:minus><c:numRef>' + chartNumCache(col, errs)
        + '</c:numRef></c:minus>' + (item.rule ? '<c:spPr><a:ln w="9525">'
          + solidFill(item.ink, null, 'DBE7EF') + '</a:ln></c:spPr>' : '')
        + '</c:errBars>';
    }
    return out;
  }
  /* ---- The embedded workbook ----
     PowerPoint renders and restyles a chart from the caches alone, but
     "Edit Data" opens the chart's own sheet, and a chart with no sheet
     opens an empty one: the numbers typed in Junoview would not be there
     to edit, and the first edit on the other side would overwrite them.
     So every chart carries a real .xlsx, whose grid is exactly the grid
     the c:f formulas claim: A1 blank, the series names along row 1, the
     categories down column A, the values under their names, and each
     error series in the column chartSerExtras points at.

     It is written with the same Zip as the .pptx itself (a zip inside a
     zip, which is why Zip has bytes()), and deterministically, so the
     same deck exports byte-identically. Strings go out inline rather than
     through a sharedStrings part: one fewer part to keep in step, and the
     sheet is small by construction. */
  var XL_NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main';
  function xlCell(ref, v, isNum) {
    if (v === '' || v == null) return '<c r="' + ref + '"/>';
    if (isNum) {
      var n = Number(v);
      return '<c r="' + ref + '"><v>' + (isFinite(n) ? n : 0) + '</v></c>';
    }
    return '<c r="' + ref + '" t="inlineStr"><is><t xml:space="preserve">'
      + esc(String(v)) + '</t></is></c>';
  }
  function chartWorkbook(item) {
    var series = item.series || [];
    var cats = item.cats || [];
    /* the categories are numbers on a numeric scatter and words
       everywhere else -- the same split chartXml's caches make */
    var catNum = item.ct === 'scatter' && item.numeric;
    var cols = [];      /* {col, head, ys} in sheet order, after A */
    series.forEach(function (se, i) {
      cols.push({ col: chartCol(i), head: se.name, ys: se.ys || [] });
    });
    series.forEach(function (se, i) {
      if (!se.err || !se.err.length) return;
      cols.push({ col: chartCol(series.length + i),
        head: se.name + ' ±',
        ys: se.err.map(function (e) { return e == null ? 0 : e; }) });
    });
    var n = cats.length;
    cols.forEach(function (c) { n = Math.max(n, c.ys.length); });
    var rows = ['<row r="1">' + xlCell('A1', '')
      + cols.map(function (c) {
        return xlCell(c.col + '1', c.head, false);
      }).join('') + '</row>'];
    for (var r = 0; r < n; r++) {
      rows.push('<row r="' + (r + 2) + '">'
        + xlCell('A' + (r + 2), cats[r] == null ? '' : cats[r], catNum)
        + cols.map(function (c) {
          return xlCell(c.col + (r + 2),
            c.ys[r] == null ? '' : c.ys[r], true);
        }).join('') + '</row>');
    }
    var z = new Zip();
    z.addText('[Content_Types].xml', XML_HEAD
      + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
      + 'content-types"><Default Extension="rels" ContentType="application/'
      + 'vnd.openxmlformats-package.relationships+xml"/>'
      + '<Default Extension="xml" ContentType="application/xml"/>'
      + '<Override PartName="/xl/workbook.xml" ContentType="application/'
      + 'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
      + '<Override PartName="/xl/worksheets/sheet1.xml" ContentType='
      + '"application/vnd.openxmlformats-officedocument.spreadsheetml.'
      + 'worksheet+xml"/></Types>');
    z.addText('_rels/.rels', relsDoc([
      { id: 'rId1', type: DOC_NS + '/relationships/officeDocument',
        target: 'xl/workbook.xml' }]));
    z.addText('xl/workbook.xml', XML_HEAD
      + '<workbook xmlns="' + XL_NS + '" xmlns:r="' + DOC_NS
      + '/relationships"><sheets><sheet name="Sheet1" sheetId="1" '
      + 'r:id="rId1"/></sheets></workbook>');
    z.addText('xl/_rels/workbook.xml.rels', relsDoc([
      { id: 'rId1', type: DOC_NS + '/relationships/worksheet',
        target: 'worksheets/sheet1.xml' }]));
    z.addText('xl/worksheets/sheet1.xml', XML_HEAD
      + '<worksheet xmlns="' + XL_NS + '"><sheetData>' + rows.join('')
      + '</sheetData></worksheet>');
    return z.bytes();
  }
  /* Where the legend stands. Inside the plot is PowerPoint's top right
     with "show the legend without overlapping the chart" off; the bottom
     is where a spec that does not say has it. A series nobody is meant to
     see (a floating bar's base) is not listed. */
  function chartLegend(item) {
    if (!item.leg) return '';
    var pos = { top: 't', right: 'r', left: 'l', inside: 'tr' }[item.legpos]
      || 'b';
    return '<c:legend><c:legendPos val="' + pos + '"/>'
      + (item.series || []).map(function (se, i) {
        return se && (se.nofill || se.nokey) && !se.hide
          ? '<c:legendEntry><c:idx val="'
          + i + '"/><c:delete val="1"/></c:legendEntry>' : '';
      }).join('')
      /* a trend line is not named: its entries come after the series'
         own */
      + (item.series || []).filter(function (se) {
        return se && se.trend && !se.hide; }).map(function (_, k) {
        return '<c:legendEntry><c:idx val="' + ((item.series || []).filter(
          function (se) { return se && !se.hide; }).length + k)
          + '"/><c:delete val="1"/></c:legendEntry>';
      }).join('')
      + '<c:overlay val="' + (item.legpos === 'inside' ? 1 : 0) + '"/>'
      + chartTxPr(item, 10) + '</c:legend>';
  }
  /* each slice in the colour the slide draws it. Without one (`pal`) a
     pie takes the exported theme's accents. */
  function chartSlices(item, se) {
    var pal = item.pal || [];
    if (!pal.length) return '';
    return (se.ys || []).map(function (_, i) {
      return '<c:dPt><c:idx val="' + i + '"/><c:bubble3D val="0"/><c:spPr>'
        + solidFill((se.pts && se.pts[i]) || pal[i % pal.length], null,
          '4FB3D9') + '</c:spPr></c:dPt>';
    }).join('');
  }
  /* the bars, or the points (`size` of one's mark), that have a colour of
     their own */
  function chartPoints(se, size) {
    return (se.pts || []).map(function (c, i) {
      if (!c || i >= (se.ys || []).length) return '';
      var sp = '<c:spPr>' + solidFill(c, null, '4FB3D9') + '</c:spPr>';
      return '<c:dPt><c:idx val="' + i + '"/>' + (size
        ? '<c:marker><c:symbol val="circle"/><c:size val="' + size + '"/>'
          + sp + '</c:marker><c:bubble3D val="0"/>'
        : '<c:invertIfNegative val="0"/><c:bubble3D val="0"/>' + sp)
        + '</c:dPt>';
    }).join('');
  }
  /* A chart's parts, for a slide or for a logbook's Word file
     (57j3-logbook-charts.js), `pt` the points it is drawn tall: the
     chart, its workbook, and `ex`, the newer chart of the two kinds
     (chartIsEx). Returns null when it draws nothing. It counts visible
     series, not any series: an all-hidden chart would write a plotArea
     with no chart group in it. */
  function chartParts(item, pt, page) {
    if (!(item.series || []).some(function (se) { return se && !se.hide; })) {
      return null;
    }
    /* what a type worked out on the slide (chartPptx) */
    if (item.more) {
      Object.keys(item.more).forEach(function (k) { item[k] = item.more[k]; });
    }
    item._pt = pt;
    item._page = page;
    var newer = chartIsEx(item);
    var plain = newer || item.ct === 'hist' ? chartPlain(item) : item;
    var out = { xml: chartXml(plain), book: chartWorkbook(plain), ex: null };
    if (newer) {
      out.ex = { xml: chartExXml(item), book: chartWorkbook({
        cats: item.cats, series: (item.series || []).map(function (se) {
          return { name: se.name, ys: chartExYs(item, se) }; }) }),
        colors: chartExColors(item), style: chartExStyle(item) };
    }
    return out;
  }
  /* a chart's own border and effects, on a slide */
  function chartLook(item) {
    return item._page
      ? edgeXml(item, item._page) + effectsXml(item, item._page) : '';
  }
  /* ---- The charts PowerPoint 2016 added ----
     A histogram, a box plot and a waterfall have no <c:chart> of their
     own: PowerPoint's are a second chart format (chartex, the part it
     writes itself for Insert > Chart > Histogram), over the raw values
     and the steps. So these leave as that: the raw values in the chart's
     own sheet, the bins, the quartiles and the totals PowerPoint's,
     inside an mc:AlternateContent whose Fallback is an ordinary <c:chart>
     drawn the same (chartPlain), for every reader that does not know the
     newer part (Keynote, Google Slides, LibreOffice, PowerPoint 2013).

     Its text takes its colour from the end-of-paragraph run properties
     (a:defRPr, which a <c:chart> reads, is ignored there), and the three
     colours of a waterfall's legend from the chart's colour-style part,
     never from its points. */
  var CX_NS = 'http://schemas.microsoft.com/office/drawing/2014/chartex';
  var CX_REQ = 'http://schemas.microsoft.com/office/drawing/2015/9/8/chartex';
  function chartIsEx(item) {
    var n = (item.series || []).filter(function (se) {
      return se && !se.hide; }).length;
    /* PowerPoint bins a second series from its own least value and draws
       it at the first one's places, so two histograms in one chart leave
       as columns that touch (chartPlain), which are right */
    return (item.ct === 'hist' && n === 1) || item.ct === 'box'
      || item.ct === 'waterfall';
  }
  function cxRun(item, px) {
    return (chartSz(item, px) || ' sz="1000"').slice(1) + '>'
      + solidFill(item.ink, null, 'DBE7EF')
      + (item.font ? '<a:latin typeface="' + esc(item.font) + '"/>' : '');
  }
  function cxTxPr(item, sz) {
    return '<cx:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr '
      + cxRun(item, sz) + '</a:defRPr></a:pPr><a:endParaRPr lang="en-US" '
      + cxRun(item, sz) + '</a:endParaRPr></a:p></cx:txPr>';
  }
  function cxTitle(item, text, sz, at) {
    return text ? '<cx:title' + (at || '') + '><cx:tx><cx:rich><a:bodyPr/>'
      + '<a:lstStyle/><a:p><a:r><a:rPr lang="en-US" ' + cxRun(item, sz)
      + '</a:rPr><a:t>' + esc(text) + '</a:t></a:r></a:p></cx:rich></cx:tx>'
      + '</cx:title>' : '';
  }
  /* the values of a dimension; a blank cell is a point left out */
  function cxPts(vals, num) {
    return vals.map(function (v, i) {
      if (v == null || v === '') return '';
      return '<cx:pt idx="' + i + '">' + (num ? +v : esc(String(v)))
        + '</cx:pt>';
    }).join('');
  }
  function cxRange(col, n) {
    return 'Sheet1!$' + col + '$2:$' + col + '$' + (n + 1);
  }
  function cxData(id, col, ys, cats) {
    return '<cx:data id="' + id + '">'
      + (cats ? '<cx:strDim type="cat"><cx:f>' + cxRange('A', cats.length)
        + '</cx:f><cx:lvl ptCount="' + cats.length + '">' + cxPts(cats, false)
        + '</cx:lvl></cx:strDim>' : '')
      + '<cx:numDim type="val"><cx:f>' + cxRange(col, ys.length) + '</cx:f>'
      + '<cx:lvl ptCount="' + ys.length + '" formatCode="General">'
      + cxPts(ys, true) + '</cx:lvl></cx:numDim></cx:data>';
  }
  /* the values the sheet holds: a waterfall's totals worked out */
  function chartExYs(item, se) {
    if (item.ct !== 'waterfall') return se.ys || [];
    return chartFall(se).map(function (s) { return s.v; });
  }
  /* the steps of a waterfall, as the slide works them out (47b,
     chartWaterfall): a total with no number is the running total */
  function chartFall(se) {
    var run = 0;
    return (se.ys || []).map(function (v, i) {
      if (se.tot && se.tot[i]) {
        run = v == null ? +run.toPrecision(12) : +v;
        return { a: 0, b: run, v: run, kind: 'tot' };
      }
      var a = run, n = v == null ? 0 : +v;
      run = +(run + n).toPrecision(12);
      return { a: a, b: run, v: n, kind: n < 0 ? 'down' : 'up' };
    });
  }
  function cxPlaces(item) {
    var w = Math.abs(item.edges[1] - item.edges[0]), dp = 0;
    while (dp < 6 && Math.abs(Math.round(w * Math.pow(10, dp)) / Math.pow(10,
      dp) - w) > w * 0.02) dp++;
    return dp ? '0.' + '000000'.slice(0, dp) : '0';
  }
  var WF_PART = { up: 0, down: 1, tot: 2 };
  function chartExXml(item) {
    var series = item.series || [];
    var all = series.filter(function (se) { return se && !se.hide; });
    var ct = item.ct, wf = ct === 'waterfall';
    if (wf) all = all.slice(0, 1);
    var line = function (c, w) {
      return '<a:ln w="' + w + '">' + (c ? solidFill(c, null, '8AA0B0')
        : '<a:noFill/>') + '</a:ln>';
    };
    var wfc = item.wfc || ['#4fb3d9', '#f0a848', '#8fd18a'];
    var datas = all.map(function (se, k) {
      return cxData(k, chartCol(series.indexOf(se)), chartExYs(item, se),
        wf ? (item.cats || []).slice(0, (se.ys || []).length) : null);
    }).join('');
    var sers = all.map(function (se, k) {
      var si = series.indexOf(se), st = wf ? chartFall(se) : null;
      var look = wf ? '' : '<cx:spPr>' + solidFill(se.color,
        ct === 'box' ? 0.45 : null, '4FB3D9')
        + (ct === 'box' ? line(se.color, 15875) : line('', 9525))
        + '</cx:spPr>';
      var pts = st ? st.map(function (s, i) {
        return '<cx:dataPt idx="' + i + '"><cx:spPr>'
          + solidFill(wfc[WF_PART[s.kind]], null, '4FB3D9') + line('', 9525)
          + '</cx:spPr></cx:dataPt>';
      }).join('') : '';
      /* a box plot's labels there are all five of its numbers and the
         mean, over one another: the slide's is the median alone */
      var labels = item.labels && ct !== 'box'
        ? '<cx:dataLabels pos="outEnd">' + cxTxPr(item, 9)
        + '<cx:visibility seriesName="0" categoryName="0" value="1"/>'
        + '</cx:dataLabels>' : '';
      var lay;
      if (ct === 'hist') {
        lay = '<cx:binning intervalClosed="l"'
          /* a width starts at a multiple of itself on the slide and at
             the least value in PowerPoint: an underflow bin, whose edge
             is the slide's first one, makes the two the same bars */
          + (item.binw && item.binunder != null ? ' underflow="'
            + item.binunder + '"' : '') + '>'
          + (item.binw ? '<cx:binSize val="' + item.binw + '"/>'
            : item.bins ? '<cx:binCount val="' + item.bins + '"/>' : '')
          + '</cx:binning>';
      } else if (ct === 'box') {
        lay = '<cx:visibility meanLine="0" meanMarker="' + (item.mean ? 1 : 0)
          + '" nonoutliers="0" outliers="1"/>'
          + '<cx:statistics quartileMethod="inclusive"/>';
      } else {
        lay = '<cx:visibility connectorLines="1"/><cx:subtotals>'
          + st.map(function (s, i) {
            return s.kind === 'tot' ? '<cx:idx val="' + i + '"/>' : '';
          }).join('') + '</cx:subtotals>';
      }
      var guid = ('00000000000' + (si + 1)).slice(-12);
      return '<cx:series layoutId="' + (ct === 'hist' ? 'clusteredColumn'
        : ct === 'box' ? 'boxWhisker' : 'waterfall')
        + '" uniqueId="{4A554E4F-0000-4000-8000-' + guid + '}">'
        + '<cx:tx><cx:txData><cx:f>Sheet1!$' + chartCol(si) + '$1</cx:f>'
        + '<cx:v>' + esc(se.name) + '</cx:v></cx:txData></cx:tx>'
        + look + pts + labels + '<cx:dataId val="' + k + '"/><cx:layoutPr>'
        + lay + '</cx:layoutPr></cx:series>';
    }).join('');
    var axLine = item.grid ? '<cx:spPr>' + line(item.grid, 9525) + '</cx:spPr>'
      : '';
    var lim = (item.ymin != null ? ' min="' + (+item.ymin) + '"' : '')
      + (item.ymax != null ? ' max="' + (+item.ymax) + '"' : '');
    /* a box plot's groups are its series, side by side at one category:
       the legend names them, in their colours, and the category axis --
       which has only the one to name -- is not drawn */
    var axes = '<cx:axis id="0"' + (ct === 'box' && !item.xlab ? ' hidden="1"'
      : '') + '><cx:catScaling gapWidth="' + (ct === 'hist' ? '0'
        : ct === 'box' ? '0.3' : '0.5') + '"/>' + cxTitle(item, item.xlab, 10)
      + (ct === 'box' ? '' : '<cx:tickLabels/>')
      /* a bin's ends to the places its width needs, not to ten */
      + (ct === 'hist' && item.edges ? '<cx:numFmt formatCode="'
        + cxPlaces(item) + '" sourceLinked="0"/>' : '')
      + axLine + cxTxPr(item, 9)
      + '</cx:axis><cx:axis id="1"><cx:valScaling' + lim + '/>'
      + cxTitle(item, item.ylab, 10)
      + '<cx:majorGridlines>' + (item.rule ? '<cx:spPr>' + line(item.rule, 9525)
        + '</cx:spPr>' : '') + '</cx:majorGridlines><cx:tickLabels/>'
      + axLine + cxTxPr(item, 9) + '</cx:axis>';
    var legOn = item.leg || (ct === 'box' && all.length > 1);
    var pos = { top: 't', right: 'r', left: 'l', inside: 'r' }[item.legpos]
      || 'b';
    return XML_HEAD + '<cx:chartSpace xmlns:a="' + DML_NS + '" xmlns:r="'
      + DOC_NS + '/relationships" xmlns:cx="' + CX_NS + '"><cx:chartData>'
      + '<cx:externalData r:id="rId1" cx:autoUpdate="0"/>' + datas
      + '</cx:chartData><cx:chart>'
      + cxTitle(item, item.title, 15, ' pos="t" align="ctr" overlay="0"')
      + '<cx:plotArea><cx:plotAreaRegion>' + sers + '</cx:plotAreaRegion>'
      + axes + '</cx:plotArea>'
      + (legOn ? '<cx:legend pos="' + pos + '" align="'
        + (item.legpos === 'inside' ? 'min' : 'ctr') + '" overlay="'
        + (item.legpos === 'inside' ? 1 : 0) + '">' + cxTxPr(item, 10)
        + '</cx:legend>' : '')
      + '</cx:chart><cx:spPr><a:noFill/>'
      + (chartLook(item) || line('', 9525)) + '</cx:spPr>'
      + '</cx:chartSpace>';
  }
  /* the colours PowerPoint gives the parts of the chart, and its legend,
     in order: a waterfall's increase, decrease and total */
  function chartExColors(item) {
    var cols = item.ct === 'waterfall'
      ? (item.wfc || []).concat((item.pal || []).slice(3))
      : (item.series || []).map(function (se) { return se.color; });
    if (!cols.length) cols = ['#4fb3d9'];
    return XML_HEAD + '<cs:colorStyle xmlns:cs="http://schemas.microsoft.com/'
      + 'office/drawing/2012/chartStyle" xmlns:a="' + DML_NS
      + '" meth="cycle" id="10">' + cols.map(function (c) {
        return '<a:srgbClr val="' + hex(c, '4FB3D9') + '"/>';
      }).join('') + '<cs:variation/></cs:colorStyle>';
  }
  /* the chart's style part. The chart says its own colours and text, so
     this says only that a point is filled with its part's colour.
     PowerPoint will not open a file whose chartex has no such part ("the
     file or directory is corrupted"). It lists every name the schema has,
     in its order. */
  var CX_STYLE = ['axisTitle', 'categoryAxis', 'chartArea', 'dataLabel',
    'dataLabelCallout', 'dataPoint', 'dataPoint3D', 'dataPointLine',
    'dataPointMarker', 'dataPointMarkerLayout', 'dataPointWireframe',
    'dataTable', 'downBar', 'dropLine', 'errorBar', 'floor', 'gridlineMajor',
    'gridlineMinor', 'hiLoLine', 'leaderLine', 'legend', 'plotArea',
    'plotArea3D', 'seriesAxis', 'seriesLine', 'title', 'trendline',
    'trendlineLabel', 'upBar', 'valueAxis', 'wall'];
  function chartExStyle(item) {
    return XML_HEAD + '<cs:chartStyle xmlns:cs="http://schemas.microsoft.com/'
      + 'office/drawing/2012/chartStyle" xmlns:a="' + DML_NS + '" id="'
      + (item.ct === 'hist' ? 366 : item.ct === 'box' ? 406 : 395) + '">'
      + CX_STYLE.map(function (n) {
        if (n === 'dataPointMarkerLayout')
          return '<cs:' + n + ' symbol="circle" size="5"/>';
        var pt = n === 'dataPoint' || n === 'dataPointMarker';
        var auto = '><cs:styleClr val="auto"/></cs:';
        return '<cs:' + n + '><cs:lnRef idx="0"'
          + (pt && item.ct === 'box' ? auto + 'lnRef>' : '/>')
          + '<cs:fillRef idx="0"' + (pt ? auto + 'fillRef>' : '/>')
          + '<cs:effectRef idx="0"/><cs:fontRef idx="minor">'
          + '<a:schemeClr val="tx1"/></cs:fontRef>'
          + (pt ? '<cs:spPr><a:solidFill><a:schemeClr val="phClr"/>'
            + '</a:solidFill></cs:spPr>' : '')
          /* a waterfall's lines from one bar to the next */
          + (n === 'seriesLine' ? '<cs:spPr><a:ln w="9525">'
            + solidFill(item.grid, null, '8AA0B0') + '</a:ln></cs:spPr>' : '')
          + '</cs:' + n + '>';
      }).join('') + '</cs:chartStyle>';
  }
  /* the newer chart's frame, and the ordinary one for who cannot draw it */
  function chartExFrame(item, id, rid, plain, page) {
    var geo = xfrm(item, page);
    return '<mc:AlternateContent xmlns:mc="' + MC_NS + '"><mc:Choice '
      + 'xmlns:cx1="' + CX_REQ + '" Requires="cx1"><p:graphicFrame>'
      + '<p:nvGraphicFramePr><p:cNvPr id="' + id + '" name="'
      + esc(item.name || ('Chart ' + id)) + '"'
      + descrAttr(item) + (item._link ? '>' + item._link + '</p:cNvPr>' : '/>')
      + '<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>'
      + geo.replace('<a:xfrm', '<p:xfrm').replace('</a:xfrm>', '</p:xfrm>')
      + '<a:graphic><a:graphicData uri="' + CX_NS + '"><cx:chart xmlns:cx="'
      + CX_NS + '" xmlns:r="' + DOC_NS + '/relationships" r:id="' + rid
      + '"/></a:graphicData></a:graphic></p:graphicFrame></mc:Choice>'
      + '<mc:Fallback>' + plain + '</mc:Fallback></mc:AlternateContent>';
  }
  /* ---- The same picture without the newer part ----
     The Fallback's <c:chart>: a histogram as columns that touch, a
     waterfall as stacked columns on an invisible base, a box plot as the
     stock-chart construction (up-down bars between the quartiles, a
     median dash whose error bars are the whiskers, outliers as
     points). */
  function chartPlain(item) {
    var all = (item.series || []).filter(function (se) {
      return se && !se.hide; });
    var out = {};
    Object.keys(item).forEach(function (k) { out[k] = item[k]; });
    out.ylog = false; out.stack = '';
    if (item.ct === 'hist') {
      var e = item.edges || [];
      out.ct = 'bar'; out.gap = 0;
      out.cats = e.slice(0, -1).map(function (v, i) {
        return String(v) + ' to ' + String(e[i + 1]); });
      out.series = all.map(function (se, i) {
        return { name: se.name, color: se.color,
          ys: (item.counts || [])[i] || [] };
      });
      return out;
    }
    if (item.ct === 'waterfall') {
      var st = chartFall(all[0] || { ys: [] });
      var wfc = item.wfc || ['#4fb3d9', '#f0a848', '#8fd18a'];
      out.ct = 'bar'; out.stack = 'std'; out.gap = 50;
      out.cats = (item.cats || []).slice(0, st.length);
      var base = st.map(function (s) {
        var lo = Math.min(s.a, s.b), hi = Math.max(s.a, s.b);
        return lo >= 0 ? lo : hi <= 0 ? hi : 0;
      });
      out.series = [{ name: 'Base', ys: base, nofill: 1, color: '#ffffff' }];
      ['Increase', 'Decrease', 'Total'].forEach(function (nm, i) {
        var kind = ['up', 'down', 'tot'][i];
        var part = function (sign) {
          return st.map(function (s) {
            if (s.kind !== kind) return 0;
            var lo = Math.min(s.a, s.b), hi = Math.max(s.a, s.b);
            return sign > 0 ? Math.max(0, hi) - Math.max(0, lo)
              : Math.min(0, lo) - Math.min(0, hi);
          });
        };
        if (!st.some(function (s) { return s.kind === kind; })) return;
        var up = part(1), dn = part(-1);
        /* one that crosses zero is drawn in two parts, either side of it */
        var both = up.some(function (v, j) { return v && dn[j]; });
        out.series.push({ name: nm, color: wfc[i], ys: both ? up
          : up.map(function (v, j) { return v + dn[j]; }) });
        if (both) out.series.push({ name: nm + ' (below zero)', color: wfc[i],
          ys: dn, nokey: 1 });
      });
      /* down the side, a stack's legend is listed the other way up and
         the base would be back in it */
      out.labels = false; out.legpos = 'bottom';
      return out;
    }
    var bx = item.boxes || [];
    out.ct = 'boxlines';
    out.cats = all.map(function (se) { return se.name; });
    var pick = function (k) {
      return all.map(function (_, i) { return bx[i] ? bx[i][k] : 0; });
    };
    var most = 0;
    bx.forEach(function (b) { if (b) most = Math.max(most, b.out.length); });
    out.series = [{ name: 'Lower quartile', ys: pick('q1'), part: 'q' },
      { name: 'Median', ys: pick('med'), part: 'med',
        plus: all.map(function (_, i) {
          return bx[i] ? Math.max(0, bx[i].hi - bx[i].med) : 0; }),
        minus: all.map(function (_, i) {
          return bx[i] ? Math.max(0, bx[i].med - bx[i].lo) : 0; }) }];
    for (var j = 0; j < most; j++) {
      out.series.push({ name: 'Outlier ' + (j + 1), part: 'out',
        ys: all.map(function (_, i) {
          return bx[i] && bx[i].out.length > j ? bx[i].out[j] : null; }) });
    }
    out.series.push({ name: 'Upper quartile', ys: pick('q3'), part: 'q' });
    out.series.forEach(function (se) {
      se.color = (all[0] || {}).color || '#4fb3d9'; });
    out.leg = false; out.labels = false;
    return out;
  }
  function chartBoxLines(item, idx, cats, val, axIds) {
    var ink = function (w) {
      return '<a:ln w="' + w + '">' + solidFill(item.ink, null, 'DBE7EF')
        + '</a:ln>';
    };
    var none = '<c:spPr><a:ln w="28575"><a:noFill/></a:ln></c:spPr>';
    return '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>'
      + item.series.map(function (se) {
        var mark = se.part === 'q' ? '<c:marker><c:symbol val="none"/>'
          + '</c:marker>' : '<c:marker><c:symbol val="'
          + (se.part === 'med' ? 'dash' : 'circle') + '"/><c:size val="'
          + (se.part === 'med' ? 24 : 5) + '"/><c:spPr>'
          + (se.part === 'med' ? solidFill(item.ink, null, 'DBE7EF') + ink(9525)
            : solidFill(se.color, null, '4FB3D9')) + '</c:spPr></c:marker>';
        var bars = se.part === 'med' ? '<c:errBars><c:errDir val="y"/>'
          + '<c:errBarType val="both"/><c:errValType val="cust"/>'
          + '<c:noEndCap val="0"/><c:plus><c:numLit><c:formatCode>General'
          + '</c:formatCode>' + litPts(se.plus) + '</c:numLit></c:plus>'
          + '<c:minus><c:numLit><c:formatCode>General</c:formatCode>'
          + litPts(se.minus) + '</c:numLit></c:minus><c:spPr>' + ink(12700)
          + '</c:spPr></c:errBars>' : '';
        return '<c:ser>' + chartSerHead(item, idx(se)) + none + mark + bars
          + cats + val(se) + '<c:smooth val="0"/></c:ser>';
      }).join('')
      + '<c:upDownBars><c:gapWidth val="100"/><c:upBars><c:spPr>'
      + solidFill((item.series[0] || {}).color, null, '4FB3D9')
      + '</c:spPr></c:upBars><c:downBars><c:spPr>'
      + solidFill((item.series[0] || {}).color, null, '4FB3D9')
      + '</c:spPr></c:downBars></c:upDownBars><c:marker val="1"/>'
      + axIds(false) + '</c:lineChart>';
  }
  function litPts(vals) {
    return '<c:ptCount val="' + vals.length + '"/>'
      + vals.map(function (v, i) {
        return '<c:pt idx="' + i + '"><c:v>' + (+v || 0) + '</c:v></c:pt>';
      }).join('');
  }
  function chartXml(item) {
    var fill = function (c) {
      return '<c:spPr>' + solidFill(c, null, '4FB3D9') + '</c:spPr>';
    };
    var series = item.series || [];
    var all = series.filter(function (se) { return !se.hide; });
    var pieish = item.ct === 'pie' || item.ct === 'doughnut';
    var hasY2 = !pieish && item.ct !== 'hbar'
      && !(item.ct === 'area' && item.stack)
      && all.some(function (se) { return se.axis === 'y2'; });
    var axIds = function (y2) {
      return y2 ? '<c:axId val="333333333"/><c:axId val="444444444"/>'
        : '<c:axId val="111111111"/><c:axId val="222222222"/>';
    };
    var idx = function (se) { return series.indexOf(se); };
    /* error columns sit beyond the data columns of the imagined sheet */
    var errCol = function (se) { return chartCol(series.length + idx(se)); };
    var cats = '<c:cat><c:strRef>' + chartStrCache('A', item.cats)
      + '</c:strRef></c:cat>';
    /* a negative share is no slice on the slide; PowerPoint would draw it
       as large as its positive */
    var slices = function (se) {
      return !pieish ? se.ys : se.ys.map(function (v) {
        return v == null ? v : Math.max(0, Number(v) || 0);
      });
    };
    var val = function (se) {
      return '<c:val><c:numRef>' + chartNumCache(chartCol(idx(se)),
        slices(se)) + '</c:numRef></c:val>';
    };
    var body = '';
    if (item.ct === 'pie') {
      /* the pie plots the first visible series, so its name has to come
         from that one too: chartSerHead(item, 0) would name the hidden one
         over the visible one's values */
      var pieAt = series.indexOf(all[0]);
      if (pieAt < 0) pieAt = 0;
      var se0 = all[0] || series[0] || { ys: [] };
      body = '<c:pieChart><c:varyColors val="1"/><c:ser>'
        + chartSerHead(item, pieAt) + chartSlices(item, se0)
        + (item.labels ? '<c:dLbls>' + chartTxPr(item, 10, item.lblInk)
          + '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/>'
          + '<c:showSerName val="0"/><c:showPercent val="1"/>'
          + '<c:showBubbleSize val="0"/></c:dLbls>' : '')
        + cats + '<c:val><c:numRef>' + chartNumCache(chartCol(pieAt),
          slices(se0))
        + '</c:numRef></c:val></c:ser></c:pieChart>';
    } else if (item.ct === 'doughnut') {
      /* a ring for each series, the first innermost, in the slide's own
         slice colours; the hole and where the first slice starts come
         after the series */
      body = '<c:doughnutChart><c:varyColors val="1"/>'
        + all.map(function (se) {
          return '<c:ser>' + chartSerHead(item, idx(se))
            + chartSlices(item, se)
            + (item.labels ? '<c:dLbls>' + chartTxPr(item, 10, item.lblInk)
              + '<c:showLegendKey val="0"/><c:showVal val="0"/><c:showCatName val="0"/>'
              + '<c:showSerName val="0"/><c:showPercent val="1"/>'
              + '<c:showBubbleSize val="0"/></c:dLbls>' : '')
            + cats + val(se) + '</c:ser>';
        }).join('')
        + '<c:firstSliceAng val="0"/><c:holeSize val="'
        + Math.max(10, Math.min(90, Math.round(item.hole || 60)))
        + '"/></c:doughnutChart>';
    } else {
      /* one group per (kind, axis) pair: bars on the left axis, lines
         drawn over them, and the right-axis members of each -- every
         group non-empty, every one pointing at its own axes */
      var stacked = item.stack === 'pct' ? 'percentStacked'
        : item.stack ? 'stacked' : 'clustered';
      function barGroup(list, y2) {
        if (!list.length) return '';
        return '<c:barChart><c:barDir val="'
          + (item.ct === 'hbar' ? 'bar' : 'col') + '"/><c:grouping val="'
          + stacked + '"/><c:varyColors val="0"/>'
          + list.map(function (se) {
            return '<c:ser>' + chartSerHead(item, idx(se))
              /* the invisible part a floating bar stands on */
              + (se.nofill ? '<c:spPr><a:noFill/><a:ln><a:noFill/></a:ln>'
                + '</c:spPr>' : fill(se.color))
              /* a bar below zero is its own colour too: unsaid, it is
                 inverted to white */
              + '<c:invertIfNegative val="0"/>'
              + (se.nofill ? '' : chartPoints(se)
                + chartSerExtras(item, se, errCol(se)))
              + cats + val(se)
              + '</c:ser>';
          }).join('')
          /* PowerPoint draws the right axis's bars over the left's: thinner,
             they leave the ones behind them in sight */
          + '<c:gapWidth val="' + (y2 ? Math.min(500, list.length * 250)
            : item.gap == null ? 60 : item.gap) + '"/>'
          + (item.stack ? '<c:overlap val="100"/>' : '')
          + axIds(y2) + '</c:barChart>';
      }
      function lineGroup(list, y2, markerOnly) {
        if (!list.length) return '';
        /* a scatter over word categories has no x numbers to plot, so it
           leaves as a marker-only line chart -- same picture */
        var mk = '<c:spPr><a:ln w="28575"><a:noFill/></a:ln></c:spPr>';
        return '<c:lineChart><c:grouping val="standard"/>'
          + '<c:varyColors val="0"/>'
          + list.map(function (se) {
            return '<c:ser>' + chartSerHead(item, idx(se))
              + (markerOnly ? mk : '<c:spPr>' + chartLine(item, se.color, 2)
                + '</c:spPr>')
              + '<c:marker><c:symbol val="circle"/><c:size val="5"/>'
              + fill(se.color) + '</c:marker>' + chartPoints(se, 5)
              + chartSerExtras(item, se, errCol(se)) + cats + val(se)
              + '<c:smooth val="0"/></c:ser>';
          }).join('')
          + '<c:marker val="1"/>' + axIds(y2) + '</c:lineChart>';
      }
      /* a filled area, see-through where it is not stacked so the ones
         behind it show, with its own line along the top */
      function areaGroup(list, y2) {
        if (!list.length) return '';
        return '<c:areaChart><c:grouping val="' + (item.stack
          ? stacked : 'standard') + '"/><c:varyColors val="0"/>'
          + list.map(function (se) {
            return '<c:ser>' + chartSerHead(item, idx(se)) + '<c:spPr>'
              + solidFill(se.color, item.stack ? 0.85 : 0.4, '4FB3D9')
              + '<a:ln w="' + (item.stack ? 12700 : 25400) + '">'
              + solidFill(se.color, null, '4FB3D9') + '</a:ln></c:spPr>'
              + chartSerExtras(item, se, errCol(se)) + cats + val(se)
              + '</c:ser>';
          }).join('') + axIds(y2) + '</c:areaChart>';
      }
      function scatterGroup(list, y2) {
        if (!list.length) return '';
        return '<c:scatterChart><c:scatterStyle val="marker"/>'
          + '<c:varyColors val="0"/>'
          + list.map(function (se) {
            /* points, as the slide draws them: a series with no line of
               its own to leave out would be joined up by PowerPoint */
            return '<c:ser>' + chartSerHead(item, idx(se))
              + '<c:spPr><a:ln w="19050"><a:noFill/></a:ln></c:spPr>'
              + '<c:marker><c:symbol val="circle"/><c:size val="7"/>'
              + fill(se.color) + '</c:marker>' + chartPoints(se, 7)
              + chartSerExtras(item, se, errCol(se))
              + '<c:xVal><c:numRef>' + chartNumCache('A', item.cats)
              + '</c:numRef></c:xVal><c:yVal><c:numRef>'
              + chartNumCache(chartCol(idx(se)), se.ys)
              + '</c:numRef></c:yVal></c:ser>';
          }).join('')
          + axIds(y2) + '</c:scatterChart>';
      }
      /* where a type has one value axis, every series is on it */
      var two = hasY2 || item.ct === 'bar' || item.ct === 'line'
        || item.ct === 'scatter' || !item.ct;
      var prim = all.filter(function (se) {
        return !two || se.axis !== 'y2'; });
      var sec = all.filter(function (se) {
        return two && se.axis === 'y2'; });
      /* A chart whose every series sits on the right still has only one
         axis to draw against: writing the primary pair with no series on
         it gives an axis PowerPoint has nothing to put there. So when
         nothing is on the left, the right becomes the left and the second
         pair is never written. */
      if (!prim.length && sec.length) { prim = sec; sec = []; hasY2 = false; }
      var groups = [];
      if (item.ct === 'scatter' && item.numeric) {
        groups.push(scatterGroup(prim, false), scatterGroup(sec, true));
      } else if (item.ct === 'line' || item.ct === 'scatter') {
        var mo = item.ct === 'scatter';
        groups.push(lineGroup(prim, false, mo), lineGroup(sec, true, mo));
      } else if (item.ct === 'area') {
        groups.push(areaGroup(prim, false), areaGroup(sec, true));
      } else if (item.ct === 'hbar') {
        groups.push(barGroup(prim, false));
      } else if (item.ct === 'boxlines') {
        groups.push(chartBoxLines(item, idx, cats, val, axIds));
      } else {
        var isLine = function (se) { return se.ct === 'line'; };
        var notLine = function (se) { return se.ct !== 'line'; };
        groups.push(barGroup(prim.filter(notLine), false),
          lineGroup(prim.filter(isLine), false, false),
          barGroup(sec.filter(notLine), true),
          lineGroup(sec.filter(isLine), true, false));
      }
      body = groups.join('');
    }
    var title = item.title
      ? '<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:r>'
        + chartRun(item, 15)
        + '<a:t>' + esc(item.title) + '</a:t></a:r></a:p></c:rich>'
        + '</c:tx><c:overlay val="0"/></c:title><c:autoTitleDeleted '
        + 'val="0"/>'
      : '<c:autoTitleDeleted val="1"/>';
    /* its border, and its effects. PowerPoint rounds a chart's corners by
       as much as it likes. */
    var look = chartLook(item);
    return XML_HEAD
      + '<c:chartSpace xmlns:c="' + CHART_NS + '" xmlns:a="'
      + 'http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="'
      + 'http://schemas.openxmlformats.org/officeDocument/2006/'
      + 'relationships">' + (look ? '<c:roundedCorners val="'
        + (item.rad > 0 ? 1 : 0) + '"/>' : '') + '<c:chart>' + title
      + '<c:plotArea><c:layout/>' + body
      + (pieish ? '' : chartAxes(item, hasY2))
      + '</c:plotArea>'
      + chartLegend(item)
      + '<c:plotVisOnly val="1"/>'
      /* a box with fewer outliers than another has none, not some at 0;
         a blank in a line is a gap in it */
      + (/^(boxlines|line|scatter)$/.test(item.ct) ? '<c:dispBlanksAs val="gap"/>' : '')
      + '</c:chart>' + (look ? '<c:spPr><a:noFill/>' + look + '</c:spPr>' : '')
      /* the deck's ink, or chart text vanishes on a dark slide */
      /* ...and its face, when the deck names one */
      + chartTxPr(item, 9)
      /* Where the numbers live. CT_ChartSpace puts externalData after
         txPr and before printSettings. autoUpdate is 0 because the sheet
         is a copy of the deck's numbers, not a link to a file on
         somebody's disk. rId1 is safe: every part has its own
         relationship namespace, and a chart part has no other rel. */
      + '<c:externalData r:id="rId1"><c:autoUpdate val="0"/>'
      + '</c:externalData>'
      + '</c:chartSpace>';
  }

  /* how many words (or letters) of a box, or of paragraph `pi`, flow in,
     for how long its effect runs */
  function flowUnits(item, pi, casc) {
    casc = casc || item.casc;
    if (casc !== 'word' && casc !== 'letter') return 0;
    var paras = Array.isArray(item.paras) ? item.paras : null;
    var t;
    if (paras) {
      t = paras.filter(function (p, k) { return pi < 0 || k === pi; })
        .map(function (p) {
          return (p.runs || []).map(function (r) { return r.t || ''; }).join('');
        }).join(' ');
    } else {
      var lines = String(item.text || '').split('\n');
      t = pi < 0 ? lines.join(' ') : (lines[pi] || '');
    }
    var w = t.match(/\S+/g) || [];
    if (casc === 'word') return w.length;
    var n = 0;
    w.forEach(function (x) { n += Array.from(x).length; });
    return n;
  }
  /* words typed in `secs` seconds, whatever their number: how far apart
     the letters come. A box of no letters is there at once. */
  function spell(an, secs) {
    if (!(+secs > 0)) return;
    if (an.units > 0) an.gap = Math.max(0.01, secs / an.units);
    else an.casc = '';
  }
  /* ---- Ways in and out ----
     An effect as PowerPoint plays it. `p` and `u` are its preset and the
     preset's subtype, which are what PowerPoint calls it and the direction
     its Effect Options show; preset 0 is Custom, for a movement it has no
     name for. What moves is in the rest:

       f     a filter (wipe, circle, dissolve), PowerPoint's own names
       m     tracks: {a: attribute, k: [[share of the time, value], ...]},
             a third thing in a key being a formula; `at` and `n` where a
             track is not the whole length, `num` 0 for words that jump
       acc   it speeds up all the way (dec: it slows down)

     #ppt_x and #ppt_y are where the shape's middle stands and #ppt_w and
     #ppt_h its size, in shares of the slide; on its way out they are where
     it is (ppt_x), which a motion path may have changed. `asp` is the
     slide's width over its height: a turn about an edge moves the middle,
     and the two shares are not the same length. */
  var FX_SIDE = { t: 1, r: 2, b: 4, l: 8, tl: 9, tr: 3, bl: 12, br: 6 };
  var FX_WIPE = { l: 'left', r: 'right', t: 'up', b: 'down' };
  var FX_OPPOSITE = { l: 'r', r: 'l', t: 'b', b: 't' };
  /* PowerPoint's Grow/Shrink, Spin, Transparency, Pulse, Teeter and Blink,
     by the move that is the like of each */
  var FX_MOVES = { grow: 6, spin: 8, dim: 9, pulse: 26, wobble: 32, blink: 35 };
  /* a number as a formula has it, with no more digits than say anything */
  function fxNum(v) { return String(+(+v).toFixed(5)); }
  /* a movement with its own pace, as points close enough for straight
     lines: [share, number, how it goes on from there] */
  function fxTrack(attr, pts, say) {
    var k = [], pace = {
      'in': function (s) { return s * s; },
      out: function (s) { return 1 - (1 - s) * (1 - s); },
      both: function (s) { return s * s * (3 - 2 * s); } };
    pts.forEach(function (p, i) {
      var q = pts[i + 1];
      k.push([p[0], say(p[1])]);
      if (q && p[2]) [0.25, 0.5, 0.75].forEach(function (s) {
        k.push([p[0] + (q[0] - p[0]) * s,
          say(p[1] + (q[1] - p[1]) * pace[p[2]](s))]);
      });
    });
    return { a: attr, k: k };
  }
  /* `v` times a length, put after a place: '#ppt_x-#ppt_h*0.12' */
  function fxPlus(v, len) {
    var n = Math.round(v * 10000) / 10000;
    return n ? (n < 0 ? '-' : '+') + len + '*' + Math.abs(n) : '';
  }
  function fxPlan(t, d, out, asp) {
    var X = out ? 'ppt_x' : '#ppt_x', Y = out ? 'ppt_y' : '#ppt_y';
    var W = out ? 'ppt_w' : '#ppt_w', H = out ? 'ppt_h' : '#ppt_h';
    var dx = /l/.test(d) ? -1 : /r/.test(d) ? 1 : 0;
    var dy = /^t/.test(d) ? -1 : /^b/.test(d) ? 1 : 0;
    var turn = 'style.rotation';
    /* from somewhere to where it stands, or the other way */
    function go(a, from, rest) {
      return { a: a, k: out ? [[0, rest], [1, from]] : [[0, from], [1, rest]] };
    }
    function past(v, len) {
      return v < 0 ? '0-' + len + '/2' : '1+' + len + '/2'; }
    /* turned by an angle about a point of its own, `hx` and `hy` half
       widths and half heights from the middle: where the middle goes */
    function hinge(pts, hx, hy) {
      function at(deg, i) {
        var r = deg * Math.PI / 180, c = 1 - Math.cos(r), s = Math.sin(r);
        return i ? Y + fxPlus(hy * c / 2, H) + fxPlus(-hx * s / 2 * asp, W)
          : X + fxPlus(hx * c / 2, W) + fxPlus(hy * s / 2 / asp, H);
      }
      return [fxTrack(turn, pts, function (v) {
        return Math.round(v * 100) / 100; }),
      fxTrack('ppt_x', pts, function (v) { return at(v, 0); }),
      fxTrack('ppt_y', pts, function (v) { return at(v, 1); })];
    }
    var side = out ? FX_OPPOSITE[d] : d;
    if (t === 'appear') return { p: 1, u: 0, m: [] };
    if (t === 'rise') return { p: d === 't' ? 47 : 42, u: 0, f: 'fade',
      m: [go('ppt_x', X + (dx ? (dx < 0 ? '-.1' : '+.1') : ''), X),
        go('ppt_y', Y + (dy ? (dy < 0 ? '-.1' : '+.1') : ''), Y)] };
    if (t === 'zoom') return { p: 53, u: out ? 32 : 16, f: 'fade',
      m: [go('ppt_w', 0, W), go('ppt_h', 0, H)] };
    if (t === 'slide') return { p: 2, u: FX_SIDE[d] || 8, add: 1,
      dec: !out, acc: out,
      m: [go('ppt_x', dx ? past(dx, W) : X, X),
        go('ppt_y', dy ? past(dy, H) : Y, Y)] };
    if (t === 'wipe' || t === 'draw') return { p: 22, u: FX_SIDE[side] || 8,
      f: 'wipe(' + (FX_WIPE[side] || 'left') + ')', m: [] };
    if (t === 'split') return { p: 16, m: [],
      u: d === 'y' ? (out ? 26 : 42) : (out ? 21 : 37),
      f: 'barn(' + (out ? 'in' : 'out')
        + (d === 'y' ? 'Horizontal' : 'Vertical') + ')' };
    if (t === 'iris') return { p: 6, u: out ? 16 : 32, m: [],
      f: 'circle(' + (out ? 'in' : 'out') + ')' };
    if (t === 'clock') return { p: 21, u: 1, f: 'wheel(1)', m: [] };
    if (t === 'pop') {
      var pop = out ? [[0, 1, 'both'], [0.3, 1.1, 'in'], [1, 0]]
        : [[0, 0, 'out'], [0.52, 1.12, 'both'], [0.76, 0.955, 'both'],
          [0.92, 1.015], [1, 1]];
      return { p: 53, u: out ? 32 : 16,
        m: [['ppt_w', W], ['ppt_h', H]].map(function (q) {
          return fxTrack(q[0], pop, function (v) {
            return !v ? 0 : v === 1 ? q[1]
              : q[1] + '*' + Math.round(v * 1000) / 1000; });
        }) };
    }
    if (t === 'drop') return out
      ? { p: 2, u: 4, m: [{ a: 'ppt_y', at: 0, n: 0.14,
        k: [[0, Y], [1, Y + '-.03']] },
      { a: 'ppt_y', at: 0.14, n: 0.86, acc: 1,
        k: [[0, Y + '-.03'], [1, '1+' + H + '/2']] },
      { a: turn, k: [[0, 0], [1, 12]] }] }
      /* the fall, and two bounces as PowerPoint's own Bounce has them */
      : { p: 26, u: 0, m: [{ a: 'ppt_y', at: 0, n: 0.38, acc: 1,
        k: [[0, '0-' + H + '/2'], [1, Y]] },
      { a: 'ppt_y', at: 0.4, n: 0.36,
        k: [[0, 0, Y + '-sin(pi*$)/10'], [1, 1]] },
      { a: 'ppt_y', at: 0.78, n: 0.22,
        k: [[0, 0, Y + '-sin(pi*$)/40'], [1, 1]] }] };
    if (t === 'swing') return out
      ? { p: 0, u: 0, m: hinge([[0, 0, 'both'], [0.24, 74, 'both'],
        [0.4, 50, 'both'], [0.54, 66]], -1, -1).map(function (q) {
        /* hung by its corner, and then it falls */
        q.k.forEach(function (p) { p[0] /= 0.54; });
        q.at = 0; q.n = 0.54; q.hold = 1;
        return q;
      }).concat({ a: 'ppt_y', at: 0.54, n: 0.46, acc: 1,
        k: [[0, Y + fxPlus((1 - Math.cos(1.152)) / -2, H)
          + fxPlus(Math.sin(1.152) / 2 * asp, W)],
        [1, '1+' + W + '+' + H]] }) }
      : { p: 0, u: 0, f: 'fade', fn: 0.14,
        m: hinge([[0, 34, 'out'], [0.3, -20, 'both'], [0.5, 12, 'both'],
          [0.68, -6.5, 'both'], [0.85, 2.5, 'both'], [1, 0]], 0, -1) };
    if (t === 'spin') return { p: 31, u: 0, f: 'fade', dec: !out, acc: out,
      m: [go('ppt_w', 0, W), go('ppt_h', 0, H),
        go(turn, (d === 'a') !== !!out ? 200 : -200, 0)] };
    if (t === 'roll') return { p: 0, u: 0, dec: !out, acc: out,
      m: [go('ppt_x', past(dx || -1, W), X), go('ppt_y', Y, Y),
        go(turn, (dx || -1) * 360, 0)] };
    if (t === 'flip') {
      var flat = d === 'y' ? ['ppt_h', H] : ['ppt_w', W];
      return { p: 19, u: d === 'y' ? 5 : 10, m: [{ a: flat[0], k: out
        ? [[0, 1, flat[1] + '*sin(.5*pi*$)'], [1, 0]]
        : [[0, 0, flat[1] + '*sin(.5*pi*$)'], [1, 1]] }] };
    }
    if (t === 'turn') {
      var up = d === 't' || d === 'b';
      return { p: 17, u: FX_SIDE[d] || 8, dec: !out, acc: out,
        m: [up ? go('ppt_h', 0, H) : go('ppt_w', 0, W),
          up ? go('ppt_y', Y + (dy < 0 ? '-' : '+') + H + '/2', Y)
            : go('ppt_x', X + (dx > 0 ? '+' : '-') + W + '/2', X)] };
    }
    if (t === 'neon') {
      /* a tube that catches: on and off, and then on */
      var lit = [[0, 0], [0.09, 1], [0.13, 0], [0.24, 1], [0.28, 0],
        [0.31, 1], [0.35, 0], [0.5, 1]];
      return { p: 0, u: 0, m: [{ a: 'style.visibility', num: 0,
        k: (out ? lit.map(function (q, i) {
          return [i ? 1 - lit[lit.length - i][0] : 0,
            lit[lit.length - 1 - i][1]]; }) : lit).map(function (q) {
          return [q[0], q[1] ? 'visible' : 'hidden']; }) }] };
    }
    if (t === 'dust') return { p: 9, u: 0, f: 'dissolve', m: [] };
    if (t === 'bits') return { p: 5, u: 10, f: 'checkerboard(across)', m: [] };
    return { p: 10, u: 0, f: 'fade', m: [] };
  }
  /* ---- Build timing ----
     Junoview's builds leave as a real <p:timing> main sequence: one click
     per build step, every shape on the step revealed together, the same
     grouping the editor's badges and playback use. The set/animEffect pair
     per shape is what PowerPoint itself writes for a fade. */
  /* `narr` is the slide's narration, {spid, dur, clk, n0}. Its sound
     plays by itself when the slide comes up: PowerPoint's own Play (a
     mediacall effect) in a first group that starts with the slide
     (onBegin of the main sequence, which is how PowerPoint writes a first
     effect set to With Previous). A take recorded with its clicks (clk)
     puts every build in that group too, With Previous, at the time it
     came (an.narrT, seconds), so the slide runs itself as the show runs
     it. The slide's advTm (transition()) moves it on. */
  /* A path that springs at its end is PowerPoint's Bounce end, an
     attribute of 2010's. It is written as PowerPoint writes it: the whole
     timing twice, with it and without. */
  function timingXml(anims, narr, asp) {
    var plain = timingPlain(anims, narr, false, asp);
    if (!anims.some(function (an) { return an.path && springy(an.path); }))
      return plain;
    return '<mc:AlternateContent xmlns:mc="' + MC_NS + '"><mc:Choice '
      + 'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" '
      + 'Requires="p14">' + timingPlain(anims, narr, true, asp)
      + '</mc:Choice><mc:Fallback>' + plain
      + '</mc:Fallback></mc:AlternateContent>';
  }
  function springy(m) { return /^cubic-bezier/.test(m.ease || ''); }
  function timingPlain(anims, narr, p14, asp) {
    if (!anims.length && !narr) return '';
    var timed = !!(narr && Array.isArray(narr.clk));
    var steps = {}, autos = [];
    function put(st, an) {
      if (timed && typeof an.narrT === 'number') autos.push(an);
      else (steps[st] = steps[st] || []).push(an);
    }
    anims.forEach(function (an) {
      /* a path, or a shape going on a click of its own */
      if (an.path || an.gone) { put(an.step, an); return; }
      /* A paragraph build occupies several clicks, one per paragraph:
         the steps Junoview gave them (`steps`, null for an empty one,
         which has none), or one after another from the shape's own. The
         numbers in the Timeline pane and the clicks in PowerPoint match. */
      if (an.by === 'para' && an.paras > 1) {
        var led = false;
        for (var p = 0; p < an.paras; p++) {
          var pst = an.steps ? an.steps[p] : an.step + p;
          if (pst == null) continue;
          put(pst, { spid: an.spid, type: an.type, dir: an.dir, para: p,
                    /* the wait rides along with the first paragraph, or
                       the group loop below reads nothing and the delay is
                       silently dropped. The others are clicks, as in the
                       show. */
                    after: led ? 0 : +an.after || 0, dur: an.dur || 0,
                    casc: an.casc || '', gap: an.gap || 0,
                    units: (an.paraUnits || [])[p] || 0,
                    narrT: Array.isArray(an.narrT) ? an.narrT[p] : an.narrT });
          led = true;
        }
      } else {
        put(an.step, { spid: an.spid, type: an.type, dir: an.dir, para: -1,
            after: +an.after || 0, dur: an.dur || 0, narrT: an.narrT,
            casc: an.casc || '', gap: an.gap || 0, units: an.units || 0 });
      }
    });
    var order = Object.keys(steps).map(Number).sort(function (a, b) {
      return a - b; });
    var tid = 2;
    function nid() { tid++; return tid; }
    /* one shape's (or paragraph's) entrance: `kind` its nodeType, `at`
       its delay in milliseconds from the start of its group */
    /* what an effect moves (fxPlan's tracks) on `tgt`, in `ms` of it */
    function tracks(m, ms, tgt, add) {
      return m.map(function (q) {
        var from = Math.round(ms * (q.at || 0));
        return '<p:anim calcmode="' + (q.num === 0 ? 'discrete' : 'lin')
          + '" valueType="' + (q.num === 0 ? 'str' : 'num') + '"><p:cBhvr'
          + (add ? ' additive="base"' : '') + '><p:cTn id="' + nid()
          + '" dur="' + Math.max(1, Math.round(ms * (q.n || 1))) + '"'
          + (q.acc ? ' accel="100000"' : '')
          + (q.at == null || q.hold ? ' fill="hold"' : '')
          + (q.at != null ? '><p:stCondLst><p:cond delay="' + from
            + '"/></p:stCondLst></p:cTn>' : '/>')
          + tgt + '<p:attrNameLst><p:attrName>' + q.a
          + '</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>'
          + q.k.map(function (k) {
            return '<p:tav tm="' + Math.round(k[0] * 100000) + '"'
              + (k[2] ? ' fmla="' + k[2] + '"' : '') + '><p:val>'
              + (typeof k[1] === 'number' ? '<p:fltVal val="' + k[1] + '"/>'
                : '<p:strVal val="' + k[1] + '"/>') + '</p:val></p:tav>';
          }).join('') + '</p:tavLst></p:anim>';
      }).join('');
    }
    /* the head of an effect that goes along a path or moves as a move does:
       how often, there and back or not, and when. `more` is PowerPoint's
       own attributes for a path. */
    function goes(an, kind, at, preset, cls, more) {
      var m = an.path;
      return '<p:par><p:cTn id="' + nid() + '" presetID="' + preset
        + '" presetClass="' + cls + '" presetSubtype="0"'
        + (m.rep === 0 ? ' repeatCount="indefinite"'
          : m.rep > 1 ? ' repeatCount="' + m.rep * 1000 + '"' : '')
        + more + (m.back ? ' autoRev="1"' : '') + ' fill="hold" nodeType="'
        + kind + '"';
    }
    function goesAt(m, at) {
      return '<p:stCondLst><p:cond delay="'
        + (+at + Math.round((+m.dl || 0) * 1000)) + '"/></p:stCondLst>'
        + '<p:childTnLst>';
    }
    /* a move (kind `code`) as it plays, moment by moment: tracks of its
       place, turn and size, and a fade out as far as it is faint at each
       (tmFilter, which is how PowerPoint's Pulse has it). One of the gallery
       goes by the name PowerPoint has for the like of it; the rest are
       Custom. */
    function move(an, kind, at) {
      var m = an.path, k = m.keys, ms = Math.round(m.dur * 1000), list = [];
      var tgt = '<p:tgtEl><p:spTgt spid="' + an.spid + '"/></p:tgtEl>';
      function put(name, from, say) {
        if (k[from]) list.push({ a: name, k: k[from].map(function (q) {
          return [q[0], say(q[1])]; }) });
      }
      function place(len) {
        return function (v) {
          return len + (v ? (v < 0 ? '-' : '+') + fxNum(Math.abs(v)) : ''); };
      }
      function size(len) {
        return function (v) {
          return !v ? 0 : v === 1 ? len : (v < 0 ? '0-' : '') + len + '*'
            + fxNum(Math.abs(v)); };
      }
      put('ppt_x', 'x', place('#ppt_x'));
      put('ppt_y', 'y', place('#ppt_y'));
      put('style.rotation', 'turn', function (v) { return v; });
      put('ppt_w', 'w', size('#ppt_w'));
      put('ppt_h', 'h', size('#ppt_h'));
      return goes(an, kind, at, FX_MOVES[m.eg] || 0, 'emph', '') + '>'
        + goesAt(m, at) + tracks(list, ms, tgt)
        + (!k.op ? '' : '<p:animEffect transition="out" filter="fade">'
          + '<p:cBhvr><p:cTn id="' + nid() + '" dur="' + ms + '"'
          + (k.op[k.op.length - 1][1] < 1 && !m.back ? ' fill="hold"' : '')
          + ' tmFilter="' + k.op.map(function (q) {
            return fxNum(q[0]) + ',' + fxNum(1 - q[1]); }).join('; ')
          + '"/>' + tgt + '</p:cBhvr></p:animEffect>')
        + '</p:childTnLst></p:cTn></p:par>';
    }
    /* a motion path: PowerPoint's own custom path (or its Circle), in
       shares of the slide from where the shape is on it. A reversed one
       comes back (autoRev), and it is the shape's, so it needs no line in
       the build list. */
    function motion(an, kind, at) {
      if (an.path.keys) return move(an, kind, at);
      var m = an.path, b = p14 && springy(m);
      var acc = { '': [50, 50], 'ease-in-out': [50, 50], 'ease-in': [100, 0],
        'ease-out': [0, 100], linear: [0, 0] }[m.ease || ''] || [0, 100];
      if (b) acc = [0, 0];
      return goes(an, kind, at, m.k === 'circle' ? 1 : 0, 'path',
        (acc[0] ? ' accel="' + acc[0] * 1000 + '"' : '')
        + (acc[1] ? ' decel="' + acc[1] * 1000 + '"' : ''))
        + (b ? ' p14:presetBounceEnd="50000"' : '') + '>' + goesAt(m, at)
        + '<p:animMotion origin="layout" path="' + m.d
        + '" pathEditMode="relative"'
        + (b ? ' p14:bounceEnd="50000"' : '') + '><p:cBhvr><p:cTn id="'
        + nid() + '" dur="' + Math.round(m.dur * 1000) + '" fill="hold"/>'
        + '<p:tgtEl><p:spTgt spid="' + an.spid + '"/></p:tgtEl>'
        + '<p:attrNameLst><p:attrName>ppt_x</p:attrName>'
        + '<p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr>'
        + '</p:animMotion></p:childTnLst></p:cTn></p:par>';
    }
    function entrance(an, kind, at) {
      if (an.path) return motion(an, kind, at);
      var out = !!an.gone, now = an.type === 'appear';
      var fx = fxPlan(an.type, an.dir || '', out, asp || 16 / 9);
      var ms = Math.max(2, Math.round((an.dur > 0 ? an.dur : 0.5) * 1000));
      /* one paragraph of a shape, or the whole shape. <p:txEl> with a
         single-paragraph <p:pRg> is the only sub-shape target
         PowerPoint has, which is also why a sentence build cannot go
         this way and is reported instead. */
      var tgt = '<p:tgtEl><p:spTgt spid="' + an.spid + '"'
        + (an.para >= 0
          ? '><p:txEl><p:pRg st="' + an.para + '" end="' + an.para
            + '"/></p:txEl></p:spTgt>'
          : '/>')
        + '</p:tgtEl>';
      /* it is there, or it is not: first of all coming in, last going out */
      function set() { return '<p:set><p:cBhvr><p:cTn id="' + nid()
        + '" dur="1" fill="hold"><p:stCondLst>'
        + '<p:cond delay="' + (out && !now ? ms - 1 : 0)
        + '"/></p:stCondLst></p:cTn>'
        + tgt
        + '<p:attrNameLst><p:attrName>style.visibility</p:attrName>'
        + '</p:attrNameLst></p:cBhvr>'
        + '<p:to><p:strVal val="' + (out ? 'hidden' : 'visible')
        + '"/></p:to></p:set>';
      }
      var head = '<p:par><p:cTn id="' + nid() + '" presetID="';
      var first = out ? '' : set();
      var eff = !fx.f ? ''
        : '<p:animEffect transition="' + (out ? 'out' : 'in')
          + '" filter="' + fx.f + '"><p:cBhvr><p:cTn id="' + nid()
          + '" dur="' + Math.round(ms * (fx.fn || 1)) + '"/>'
          + tgt + '</p:cBhvr></p:animEffect>';
      eff += tracks(fx.m, ms, tgt, fx.add);
      /* Animate text by word or by letter: PowerPoint's <p:iterate>,
         after the start condition and before the children
         (CT_TLCommonTimeNodeData). A fade's gap is a share of its own
         length (tmPct, thousandths of a percent), as PowerPoint writes
         it. Appear has no length, and a gap longer than the effect is
         past 100%, so those are milliseconds (tmAbs). */
      var iter = '';
      if (an.casc === 'word' || an.casc === 'letter') {
        var gapMs = Math.round((+an.gap > 0 ? +an.gap : 0.1) * 1000);
        var pct = Math.round(gapMs / ms * 100000);
        iter = '<p:iterate type="' + (an.casc === 'word' ? 'wd' : 'lt') + '"'
          + (an.last ? ' backwards="1"' : '') + '>'
          + (now || pct > 100000
            ? '<p:tmAbs val="' + gapMs + '"/>'
            : '<p:tmPct val="' + pct + '"/>')
          + '</p:iterate>';
      }
      /* going, it is the shape's second group of effects (grpId), its
         first being what brought it on */
      return head + fx.p
        + '" presetClass="' + (out ? 'exit' : 'entr') + '" presetSubtype="'
        + fx.u + '"' + (fx.acc ? ' accel="100000"' : '')
        + (fx.dec ? ' decel="100000"' : '') + ' fill="hold" '
        + 'grpId="' + (out ? 1 : 0) + '" nodeType="' + kind + '">'
        + '<p:stCondLst><p:cond delay="' + at + '"/></p:stCondLst>'
        + iter
        + '<p:childTnLst>' + first + eff + (out ? set() : '')
        + '</p:childTnLst></p:cTn></p:par>';
    }
    /* the group that starts with the slide: the narration's Play, then
       each recorded build at its time */
    var first = '';
    if (narr) {
      var ms = Math.max(1, Math.round((+narr.dur || 0) * 1000));
      /* a slide whose clicks have times and which says nothing has the
         group and no sound in it */
      var play = !narr.spid ? ''
        : '<p:par><p:cTn id="' + nid() + '" presetID="1" '
        + 'presetClass="mediacall" presetSubtype="0" fill="hold" '
        + 'nodeType="withEffect"><p:stCondLst><p:cond delay="0"/>'
        + '</p:stCondLst><p:childTnLst>'
        + '<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr>'
        + '<p:cTn id="' + nid() + '" dur="' + ms + '" fill="hold"/>'
        + '<p:tgtEl><p:spTgt spid="' + narr.spid + '"/></p:tgtEl>'
        + '</p:cBhvr></p:cmd></p:childTnLst></p:cTn></p:par>';
      autos.sort(function (a, b) { return a.narrT - b.narrT; });
      var timedXml = autos.map(function (an) {
        return entrance(an, 'withEffect',
          String(Math.max(0, Math.round(an.narrT * 1000))));
      }).join('');
      first = '<p:par><p:cTn id="' + nid() + '" fill="hold">'
        + '<p:stCondLst><p:cond delay="indefinite"/>'
        + '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
        + '</p:stCondLst>'
        + '<p:childTnLst><p:par><p:cTn id="' + nid() + '" fill="hold">'
        + '<p:stCondLst><p:cond delay="0"/></p:stCondLst>'
        + '<p:childTnLst>' + play + timedXml
        + '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>';
    }
    /* After previous, as PowerPoint writes it. A click is a group that
       waits `indefinite`; inside it, each run of effects that start
       together is a par of its own, starting where the one before it
       ends. A step that runs by itself is not a group: it is the next par
       inside the click before it, its first effect an afterEffect whose
       own delay is the wait, and whatever arrives with it a withEffect at
       the same delay. Writing it as a group of its own (nodeType
       afterGroup, a numeric delay) is read by PowerPoint as one more
       click, so every After previous would leave as an On click. This
       structure is the one PowerPoint's own SaveAs writes. The first
       build on a slide is never automatic: something has to start the
       sequence. */
    /* how long an effect runs, for where the next par starts: its own
       length, and a flow's last word */
    function effLen(an) {
      if (an.path) return Math.round(((+an.path.dl || 0) + an.path.dur
        * (an.path.back ? 2 : 1) * (an.path.rep || 1)) * 1000);
      var ms = an.type === 'appear' ? 1
        : (an.dur > 0 ? Math.round(an.dur * 1000) : 500);
      if (an.casc === 'word' || an.casc === 'letter')
        ms += Math.max(0, (an.units || 1) - 1)
          * Math.round((+an.gap > 0 ? +an.gap : 0.1) * 1000);
      return ms;
    }
    var groups = '', grp = null;
    function flushGroup() {
      if (!grp) return;
      groups += '<p:par><p:cTn id="' + grp.id + '" fill="hold">'
        + '<p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
        + '<p:childTnLst>' + grp.pars.join('')
        + '</p:childTnLst></p:cTn></p:par>';
      grp = null;
    }
    order.forEach(function (st) {
      var afterS = 0;
      steps[st].forEach(function (an) {
        /* tenths of a second, written as PowerPoint's ms */
        var v = +(an && an.after) || 0; if (v > afterS) afterS = v; });
      var waitMs = grp ? Math.round(afterS * 1000) : 0;
      if (!waitMs) { flushGroup(); grp = { id: nid(), pars: [], clock: 0 }; }
      var pid = nid(), len = 0;
      var shapes = steps[st].map(function (an, i) {
        len = Math.max(len, effLen(an));
        return entrance(an, i === 0 ? (waitMs ? 'afterEffect' : 'clickEffect')
          : 'withEffect', String(waitMs));
      }).join('');
      grp.pars.push('<p:par><p:cTn id="' + pid + '" fill="hold">'
        + '<p:stCondLst><p:cond delay="' + grp.clock + '"/></p:stCondLst>'
        + '<p:childTnLst>' + shapes + '</p:childTnLst></p:cTn></p:par>');
      grp.clock += waitMs + len;
    });
    flushGroup();
    var blds = anims.filter(function (an) { return !an.path; })
      .map(function (an) {
      /* build="p" is what makes the pRg targets above mean anything:
         without it PowerPoint treats the shape as one object and the
         paragraph timing is ignored. One bldP per SHAPE, which is why
         this maps the original list and not the expanded steps. */
      if (an.gone)
        return '<p:bldP spid="' + an.spid + '" grpId="1" animBg="1"/>';
      return '<p:bldP spid="' + an.spid + '" grpId="0"'
        + (an.goes ? ' animBg="1"' : '')
        + (an.by === 'para' && an.paras > 1 ? ' build="p"' : '') + '/>';
    }).join('');
    /* the narration's media node, PowerPoint's own, hidden in the show
       while it is not playing */
    var media = !narr || !narr.spid ? ''
      : '<p:audio><p:cMediaNode vol="80000" showWhenStopped="0">'
        + '<p:cTn id="' + nid() + '" fill="hold" display="0">'
        + '<p:stCondLst><p:cond delay="indefinite"/></p:stCondLst>'
        + '<p:endCondLst><p:cond evt="onStopAudio" delay="0"><p:tgtEl>'
        + '<p:sldTgt/></p:tgtEl></p:cond></p:endCondLst></p:cTn>'
        + '<p:tgtEl><p:spTgt spid="' + narr.spid + '"/></p:tgtEl>'
        + '</p:cMediaNode></p:audio>';
    return '<p:timing><p:tnLst><p:par>'
      + '<p:cTn id="1" dur="indefinite" restart="never" '
      + 'nodeType="tmRoot"><p:childTnLst>'
      + '<p:seq concurrent="1" nextAc="seek">'
      + '<p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
      + '<p:childTnLst>' + first + groups + '</p:childTnLst></p:cTn>'
      + '<p:prevCondLst><p:cond evt="onPrev" delay="0">'
      + '<p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
      + '<p:nextCondLst><p:cond evt="onNext" delay="0">'
      + '<p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
      + '</p:seq>' + media + '</p:childTnLst></p:cTn></p:par></p:tnLst>'
      + (blds ? '<p:bldLst>' + blds + '</p:bldLst>' : '') + '</p:timing>';
  }

  /* an address as a package may hold one: what no address contains, as %xx */
  function uri(a) {
    return String(a).trim().replace(/[\s"<>\\^`{|}]/g, function (c) {
      return encodeURIComponent(c); });
  }

  function relsDoc(entries) {
    return XML_HEAD + '<Relationships xmlns="' + RELS_NS + '">'
      + entries.map(function (r) {
        return '<Relationship Id="' + r.id + '" Type="' + r.type
          + '" Target="' + esc(r.mode ? uri(r.target) : r.target) + '"'
          + (r.mode ? ' TargetMode="' + r.mode + '"' : '') + '/>';
      }).join('') + '</Relationships>';
  }

  /* On a dark page the theme's light colour writes the words, or a box
     somebody adds in PowerPoint has black words on it. */
  function darkHex(c) {
    var m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(String(c));
    return !!m && parseInt(m[1], 16) * 0.299 + parseInt(m[2], 16) * 0.587
      + parseInt(m[3], 16) * 0.114 < 128;
  }

  function themeXml() {
    var scheme = ['dk1', 'lt1', 'dk2', 'lt2', 'accent1', 'accent2', 'accent3',
      'accent4', 'accent5', 'accent6', 'hlink', 'folHlink'];
    var colors = ['000000', 'FFFFFF', '1F2A36', 'EEF4F8', '39A9C0', 'CF9A4E',
      '46A892', '9A7CC0', '4D90C0', 'FF6B57', '39A9C0', '9A7CC0'];
    return XML_HEAD + '<a:theme xmlns:a="' + DML_NS + '" name="Junoview">'
      + '<a:themeElements><a:clrScheme name="Junoview">'
      + scheme.map(function (n, i) {
        return '<a:' + n + '><a:srgbClr val="' + colors[i] + '"/></a:' + n + '>';
      }).join('')
      + '</a:clrScheme><a:fontScheme name="Junoview">'
      + '<a:majorFont><a:latin typeface="Calibri"/><a:ea typeface=""/>'
      + '<a:cs typeface=""/></a:majorFont>'
      + '<a:minorFont><a:latin typeface="Calibri"/><a:ea typeface=""/>'
      + '<a:cs typeface=""/></a:minorFont></a:fontScheme>'
      + '<a:fmtScheme name="Junoview">'
      + '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
      + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
      + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
      + '<a:lnStyleLst><a:ln><a:solidFill><a:schemeClr val="phClr"/>'
      + '</a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/>'
      + '</a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/>'
      + '</a:solidFill></a:ln></a:lnStyleLst>'
      + '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle>'
      + '<a:effectStyle><a:effectLst/></a:effectStyle>'
      + '<a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
      + '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
      + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
      + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
      + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>';
  }

  /* Speaker notes. A notes page is its own part, and it needs three
     things around it or PowerPoint will not show it: a notes MASTER
     (one, shared), a notesSlide part per slide that has notes, and a
     relationship in both directions -- the slide points at its notes
     page and the notes page points back at the slide. The writer emitted
     <p:notesSz> and then none of it, so a talk exported without the half
     that is the talk.

     Only slides that actually have notes get a part, and the notes
     master appears only when at least one does, so a deck with no notes
     produces exactly the bytes it produced before. */
  function notesBody(text) {
    var lines = String(text).replace(/\r\n/g, '\n').split('\n');
    return lines.map(function (ln) {
      return '<a:p><a:r><a:rPr lang="en-US" dirty="0"/><a:t>'
        + esc(ln) + '</a:t></a:r></a:p>';
    }).join('');
  }

  function notesSlideXml(text) {
    /* type="body" idx="1" is what makes it the notes placeholder rather
       than a stray text box on the notes page. */
    var sp = '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Slide Image '
      + 'Placeholder 2"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1"'
      + ' noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"/>'
      + '</p:nvPr></p:nvSpPr><p:spPr/></p:sp>'
      + '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Notes Placeholder 1"/>'
      + '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>'
      + '<p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr><p:spPr/>'
      + '<p:txBody><a:bodyPr/><a:lstStyle/>' + notesBody(text)
      + '</p:txBody></p:sp>';
    var tree = emptyTree('Notes').replace('</p:spTree>',
      function () { return sp + '</p:spTree>'; });
    return XML_HEAD + '<p:notes' + nsAttrs() + '><p:cSld>' + tree
      + '</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
      + '</p:notes>';
  }

  /* the notes page, in PowerPoint's own size whatever the slide's is */
  var NOTES_W = 6858000, NOTES_H = 9144000;
  /* where a printed notes page puts the slide, and the words under it */
  function notesPlaces(w, h) {
    var iw = Math.round(w * .8), ih = Math.round(h * .36);
    return { img: '<a:xfrm><a:off x="' + Math.round(w * .1) + '" y="'
        + Math.round(h * .08) + '"/><a:ext cx="' + iw + '" cy="' + ih
        + '"/></a:xfrm>',
      body: '<a:xfrm><a:off x="' + Math.round(w * .1) + '" y="'
        + Math.round(h * .48) + '"/><a:ext cx="' + iw + '" cy="'
        + Math.round(h * .44) + '"/></a:xfrm>' };
  }
  function notesMasterXml(w, h) {
    var at = notesPlaces(w, h);
    var sps = '<p:sp><p:nvSpPr><p:cNvPr id="2" name="Slide Image '
      + 'Placeholder 1"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1"'
      + ' noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"'
      + ' idx="2"/></p:nvPr></p:nvSpPr><p:spPr>' + at.img
      + '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>'
      + '<a:ln w="12700"><a:solidFill><a:prstClr val="black"/></a:solidFill>'
      + '</a:ln></p:spPr></p:sp>'
      + '<p:sp><p:nvSpPr><p:cNvPr id="3" name="Notes Placeholder 2"/>'
      + '<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>'
      + '<p:ph type="body" sz="quarter" idx="1"/></p:nvPr></p:nvSpPr><p:spPr>'
      + at.body + '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
      + '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/>'
      + '</a:p></p:txBody></p:sp>';
    return XML_HEAD + '<p:notesMaster' + nsAttrs() + '><p:cSld>'
      + emptyTree('Notes Master').replace('</p:spTree>', function () {
        return sps + '</p:spTree>'; }) + '</p:cSld>'
      + '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"'
      + ' accent1="accent1" accent2="accent2" accent3="accent3"'
      + ' accent4="accent4" accent5="accent5" accent6="accent6"'
      + ' hlink="hlink" folHlink="folHlink"/></p:notesMaster>';
  }

  function emptyTree(name) {
    return '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name="' + name + '"/>'
      + '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
      + '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/>'
      + '<a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
      + '</p:spTree>';
  }

  /* a stable, well-formed GUID per section run */
  function secGuid(k) {
    var h = ('00000000' + (k + 1).toString(16)).slice(-8).toUpperCase();
    return '4A6E6F56-4A56-4A56-4A56-0000' + h;
  }
  function nsAttrs() {
    return ' xmlns:a="' + DML_NS + '" xmlns:r="' + DOC_NS
      + '/relationships" xmlns:p="' + PML_NS + '"';
  }

  /* ---------------------------------------------------------------- build */

  /* PowerPoint's own two sizes, byte-exact. The editor's 16:9 and 4:3
     pages are 339x191 and 254x190 mm, a millimetre off PowerPoint's
     Widescreen (12192000x6858000 EMU) and Standard (9144000x6858000), so
     a deck that started in PowerPoint would come back a size it does not
     know. Within a millimetre of either, the canonical EMU is written. */
  var PPT_SIZES = [[338.667, 190.5, 12192000, 6858000],
    [254, 190.5, 9144000, 6858000]];
  function pageEmu(widthMm, heightMm) {
    for (var i = 0; i < PPT_SIZES.length; i++) {
      var s = PPT_SIZES[i];
      if (Math.abs(widthMm - s[0]) <= 1 && Math.abs(heightMm - s[1]) <= 1)
        return { wEmu: s[2], hEmu: s[3] };
    }
    return { wEmu: Math.round(widthMm * EMU_PER_MM),
      hEmu: Math.round(heightMm * EMU_PER_MM) };
  }
  /* A .pptx has one page size. A slide of another (`slide.pageMm`) keeps
     its proportions, centred on the file's page: every shape is in
     percent of a page, so it is enough that its page is the fitted box. */
  function fitPage(file, mm) {
    if (!mm) return file;
    var w = mm[0] * EMU_PER_MM, h = mm[1] * EMU_PER_MM;
    var k = Math.min(file.wEmu / w, file.hEmu / h);
    var wEmu = Math.round(w * k), hEmu = Math.round(h * k);
    return { wEmu: wEmu, hEmu: hEmu, hPt: hEmu / 12700,
      ox: Math.round((file.wEmu - wEmu) / 2),
      oy: Math.round((file.hEmu - hEmu) / 2) };
  }
  /* ---- Groups ----
     The slide's objects, each group of them as PowerPoint's own (p:grpSp).
     Its box is the one round them, and inside it they are measured as on
     the slide, so each stays where it is. `landed` is {grp, id, at, to,
     loose} for each object in `body`, in order. A group is left as loose
     objects when one of them cannot be in a group (a table, a clip) or
     is animated on its own, or when something else lies between them. */
  function inGroups(body, landed, names, id) {
    var out = '', i = 0;
    while (i < landed.length) {
      var g = landed[i].grp, j = i + 1;
      while (g != null && j < landed.length && landed[j].grp === g) j++;
      var run = landed.slice(i, j);
      var xml = body.slice(run[0].at, run[run.length - 1].to);
      var box = g != null && run.length > 1
        && !run.some(function (o) { return o.loose; })
        && landed.filter(function (o) { return o.grp === g; }).length
          === run.length && roundThem(body, run);
      if (box) {
        id++;
        out += '<p:grpSp><p:nvGrpSpPr><p:cNvPr id="' + id + '" name="'
          + esc((names || {})[g] || 'Group ' + id) + '"/><p:cNvGrpSpPr/>'
          + '<p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>' + box
          + '</a:xfrm></p:grpSpPr>' + xml + '</p:grpSp>';
      } else out += xml;
      i = j;
    }
    return out;
  }
  /* the box round some objects, each as it is turned: the group's place on
     the slide and the same again for what is in it. '' when one of them
     does not say where it is. */
  function roundThem(body, run) {
    var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    var all = run.every(function (o) {
      var m = /<[ap]:xfrm([^>]*)><a:off x="(-?\d+)" y="(-?\d+)"\/><a:ext cx="(\d+)" cy="(\d+)"\/>/
        .exec(body.slice(o.at, o.to));
      if (!m) return false;
      var r = +(/ rot="(-?\d+)"/.exec(m[1]) || [0, 0])[1] / 60000 * Math.PI / 180;
      var w = +m[4], h = +m[5], cx = +m[2] + w / 2, cy = +m[3] + h / 2;
      var hw = (Math.abs(w * Math.cos(r)) + Math.abs(h * Math.sin(r))) / 2;
      var hh = (Math.abs(w * Math.sin(r)) + Math.abs(h * Math.cos(r))) / 2;
      x0 = Math.min(x0, cx - hw); x1 = Math.max(x1, cx + hw);
      y0 = Math.min(y0, cy - hh); y1 = Math.max(y1, cy + hh);
      return true;
    });
    if (!all) return '';
    var at = 'x="' + Math.round(x0) + '" y="' + Math.round(y0) + '"/>';
    var ext = 'cx="' + Math.max(1, Math.round(x1 - x0)) + '" cy="'
      + Math.max(1, Math.round(y1 - y0)) + '"/>';
    return '<a:off ' + at + '<a:ext ' + ext + '<a:chOff ' + at
      + '<a:chExt ' + ext;
  }

  function build(spec) {
    var widthMm = spec.widthMm || 339, heightMm = spec.heightMm || 191;
    var emu = pageEmu(widthMm, heightMm);
    var page = {
      wEmu: emu.wEmu,
      hEmu: emu.hEmu,
      hPt: heightMm * PT_PER_MM,
    };
    var zip = new Zip();
    var slides = spec.slides || [];
    var media = [];          /* {name, mime, bytes} */
    var painted = {};        /* a fill's picture is in the file once */
    var charts = [];         /* chartSpace XML, one part each */
    var chartsEx = [];       /* PowerPoint 2016's, the same way */
    var extensions = {};
    var skipped = 0;

    var filePage = page;
    var slideXml = slides.map(function (slide) {
      var page = fitPage(filePage, slide.pageMm);
      var rels = [], id = 1, body = '', anims = [], landed = [];
      var narrSpid = 0;   /* the slide's narration, once it lands */
      function paintRel(fp) {
        if (!fp || fp.k !== 'pic') return;
        var pic = dataUri(fp.src);
        if (!pic) return;
        var pn = painted[fp.src] || 'image' + (media.length + 1) + '.' + pic.ext;
        if (!painted[fp.src]) media.push({ name: pn, mime: pic.mime, bytes: pic.bytes });
        painted[fp.src] = pn;
        extensions[pic.ext] = pic.mime;
        fp._rid = 'rIdP' + (rels.length + 1);
        rels.push({ id: fp._rid, type: DOC_NS + '/relationships/image',
          target: '../media/' + pn });
      }
      (slide.items || []).forEach(function (item) {
        if (!item) return;
        id++;
        /* a click action becomes a real relationship: a URL is an
           External hyperlink rel, a slide jump a rel to the target slide
           part plus the hlinksldjump action. The XML rides in the shape's
           own cNvPr via item._link. */
        item._link = '';
        if (item.link && item.link.to === 'url' && item.link.href) {
          var hrid = 'rIdH' + (rels.length + 1);
          rels.push({ id: hrid, type: DOC_NS + '/relationships/hyperlink',
            target: item.link.href, mode: 'External' });
          item._link = '<a:hlinkClick r:id="' + hrid + '"/>';
        } else if (item.link && item.link.to === 'slide'
            && item.link.slide) {
          var srid = 'rIdH' + (rels.length + 1);
          rels.push({ id: srid, type: DOC_NS + '/relationships/slide',
            target: 'slide' + item.link.slide + '.xml' });
          item._link = '<a:hlinkClick r:id="' + srid
            + '" action="ppaction://hlinksldjump"/>';
        }
        /* links on words, one relationship each, the same two kinds as a
           whole shape's */
        (item.paras || []).forEach(function (pa) {
          (pa.runs || []).forEach(function (run) {
            run._hlink = '';
            var l = run.link;
            if (l && l.to === 'url' && l.href) {
              var wrid = 'rIdH' + (rels.length + 1);
              rels.push({ id: wrid, type: DOC_NS + '/relationships/hyperlink',
                target: l.href, mode: 'External' });
              run._hlink = '<a:hlinkClick r:id="' + wrid + '"/>';
            } else if (l && l.to === 'slide' && l.slide) {
              var wsrid = 'rIdH' + (rels.length + 1);
              rels.push({ id: wsrid, type: DOC_NS + '/relationships/slide',
                target: 'slide' + l.slide + '.xml' });
              run._hlink = '<a:hlinkClick r:id="' + wsrid
                + '" action="ppaction://hlinksldjump"/>';
            }
          });
        });
        /* a picture that fills the object, or one of its cells */
        [item.fp].concat(Object.keys(item.fps || {}).map(function (k) {
          return item.fps[k]; })).forEach(paintRel);
        var emitted = body.length;
        item._mrid = '';
        if (item.t === 'text' && item.mpic && hasMath(item)) {
          var mp = dataUri(item.mpic);
          if (mp) {
            var mpn = 'image' + (media.length + 1) + '.' + mp.ext;
            media.push({ name: mpn, mime: mp.mime, bytes: mp.bytes });
            extensions[mp.ext] = mp.mime;
            item._mrid = 'rIdM' + (rels.length + 1);
            rels.push({ id: item._mrid, type: DOC_NS + '/relationships/image',
              target: '../media/' + mpn });
          }
        }
        if (item.t === 'text') {
          body += textShape(item, id, page);
        } else if (item.t === 'image') {
          var img = dataUri(item.src);
          if (!img) { skipped++; return; }
          var name = 'image' + (media.length + 1) + '.' + img.ext;
          media.push({ name: name, mime: img.mime, bytes: img.bytes });
          extensions[img.ext] = img.mime;
          var rid = 'rId' + (rels.length + 1);
          rels.push({ id: rid, type: DOC_NS + '/relationships/image',
            target: '../media/' + name });
          var vec = item.svg ? dataUri(item.svg) : null;
          if (vec && vec.ext === 'svg') {
            var vname = 'image' + (media.length + 1) + '.svg';
            media.push({ name: vname, mime: vec.mime, bytes: vec.bytes });
            extensions.svg = vec.mime;
            item._svg = 'rId' + (rels.length + 1);
            rels.push({ id: item._svg, type: DOC_NS + '/relationships/image',
              target: '../media/' + vname });
          }
          body += picShape(item, id, rid, page);
        } else if (item.t === 'video') {
          /* the clip and its poster are both media parts; three rels name
             them. With no poster PowerPoint has no shape to draw, so the
             item is counted as skipped rather than half-written. */
          var clip = dataUri(item.src), post = dataUri(item.poster);
          if (!clip || !post) { skipped++; return; }
          var mname = 'media' + (media.length + 1) + '.' + clip.ext;
          media.push({ name: mname, mime: clip.mime, bytes: clip.bytes });
          extensions[clip.ext] = clip.mime;
          var pname = 'image' + (media.length + 1) + '.' + post.ext;
          media.push({ name: pname, mime: post.mime, bytes: post.bytes });
          extensions[post.ext] = post.mime;
          var base = rels.length;
          var rids = { link: 'rId' + (base + 1), media: 'rId' + (base + 2),
            poster: 'rId' + (base + 3) };
          rels.push({ id: rids.link, type: DOC_NS + '/relationships/'
            + (item.audio ? 'audio' : 'video'), target: '../media/' + mname });
          rels.push({ id: rids.media,
            type: 'http://schemas.microsoft.com/office/2007/relationships/media',
            target: '../media/' + mname });
          rels.push({ id: rids.poster, type: DOC_NS + '/relationships/image',
            target: '../media/' + pname });
          body += mediaShape(item, id, rids, page);
          if (item.narr) narrSpid = id;
        } else if (item.t === 'table') {
          var tbl = tableShape(item, id, page);
          if (tbl) body += tbl; else skipped++;
        } else if (item.t === 'chart') {
          var parts = chartParts(item,
            (item.h || 10) / 100 * page.hEmu / 12700, page);
          if (!parts) { skipped++; return; }
          charts.push(parts);
          var crid = 'rIdC' + charts.length;
          rels.push({ id: crid, type: DOC_NS + '/relationships/chart',
            target: '../charts/chart' + charts.length + '.xml' });
          if (!parts.ex) body += chartFrame(item, id, crid, page);
          else {
            chartsEx.push(parts.ex);
            var xrid = 'rIdX' + chartsEx.length;
            rels.push({ id: xrid,
              type: 'http://schemas.microsoft.com/office/2014/relationships/'
                + 'chartEx',
              target: '../charts/chartEx' + chartsEx.length + '.xml' });
            body += chartExFrame(item, id, xrid,
              chartFrame(item, id, crid, page), page);
          }
        } else if (item.t === 'rect') {
          body += rectShape(item, id, page);
        } else if (item.t === 'line') {
          body += lineShape(item, id, page);
        } else if (item.t === 'draw') {
          var free = drawShape(item, id, page);
          if (free) body += free; else skipped++;
        } else {
          skipped++;
        }
        /* hidden in handouts, a code box's own, or a text shape's */
        if ((item.hoh || item.jvd || item.jvStep || item._warp)
            && body.length > emitted)
          body = body.slice(0, emitted)
            + objOn(body.slice(emitted), objExt(item));
        if (body.length > emitted) landed.push({ grp: item.grp, id: id,
          at: emitted, to: body.length,
          loose: item.t === 'table' || item.t === 'video'
            || item.animStep != null || item.exitStep != null
            || !!(item.mops || []).length });
        /* only a shape that actually landed can be animated */
        if (body.length > emitted && item.animStep != null) {
          anims.push({ spid: id, step: item.animStep,
            type: item.animType || 'fade', dir: item.animDir || '',
            /* a bullet-by-bullet build, one click per paragraph */
            by: item.animBy || '',
            paras: (item.paras || []).length,
            steps: item.paraSteps || null,
            /* the wait travels with the build, or the writer below has
               nothing to read and the delay is silently dropped */
            after: +item.after || 0,
            /* its words flow in, by word or by letter, and how many, so
               the next par knows when the last one has */
            casc: item.casc || '', gap: +item.cascGap || 0,
            units: flowUnits(item, -1), paraUnits: (item.paras || [])
              .map(function (p, pi) { return flowUnits(item, pi); }) });
          /* and how long the entrance takes, when it says */
          if (+item.animDur > 0) anims[anims.length - 1].dur = +item.animDur;
          spell(anims[anims.length - 1], item.cascFor);
          /* when it came in the slide's recorded narration */
          if (item.narrT != null) anims[anims.length - 1].narrT = item.narrT;
          if (item.exitStep != null) anims[anims.length - 1].goes = 1;
        }
        /* and the click it goes away on */
        if (body.length > emitted && item.exitStep != null) {
          anims.push({ spid: id, step: item.exitStep, gone: 1,
            type: item.exitType || 'fade', dir: item.exitDir || '',
            dur: item.exitType === 'appear' ? 0 : +item.exitDur || 0.4,
            after: +item.exitAfter || 0, casc: item.exitCasc || '',
            /* the last letter first */
            last: item.exitCasc ? 1 : 0,
            units: item.exitCasc ? flowUnits(item, -1, item.exitCasc) : 0 });
          spell(anims[anims.length - 1], item.exitFor);
          if (item.exitT != null) anims[anims.length - 1].narrT = item.exitT;
        }
        /* and the paths it moves along, each an effect of its own */
        if (body.length > emitted) (item.mops || []).forEach(function (m) {
          anims.push({ spid: id, step: m.step, path: m, type: 'path',
            after: +m.after || 0 });
          if (m.narrT != null) anims[anims.length - 1].narrT = m.narrT;
        });
      });
      body = inGroups(body, landed, slide.groups, id);
      /* or a picture repeated over it (a starboard's grid): its size and
         its first corner in shares of the page's width */
      var tile = slide.tile && dataUri(slide.tile.src), tf = '';
      if (tile) {
        var tn = 'image' + (media.length + 1) + '.' + tile.ext;
        media.push({ name: tn, mime: tile.mime, bytes: tile.bytes });
        extensions[tile.ext] = tile.mime;
        var trid = 'rId' + (rels.length + 1);
        rels.push({ id: trid, type: DOC_NS + '/relationships/image',
          target: '../media/' + tn });
        var ts = slide.tile.size * page.wEmu;
        var tAt = function (v) {
          var o = Math.round(v * page.wEmu) % Math.round(ts);
          return o < 0 ? o + Math.round(ts) : o;
        };
        var tk = Math.round(ts / (slide.tile.px * 9525) * 100000);
        tf = '<a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="' + trid
          + '"/><a:srcRect/><a:tile tx="' + tAt(slide.tile.x) + '" ty="'
          + tAt(slide.tile.y) + '" sx="' + tk + '" sy="' + tk
          + '" flip="none" algn="tl"/></a:blipFill>';
      }
      paintRel(slide.fp);   /* the page's picture or pattern */
      var bg = '<p:bg><p:bgPr>' + (tf || (slide.fp && paintFill(slide.fp))
          || solidFill(slide.bg, null, '0B141D'))
        + '<a:effectLst/></p:bgPr></p:bg>';
      /* function replacement, not a string: a "$&" or "$'" inside exported
         text would otherwise be read as a replacement pattern and corrupt
         the slide */
      var tree = emptyTree('Slide').replace('</p:spTree>',
        function () { return body + '</p:spTree>'; });
      return { rels: rels,
        /* a hidden slide is PowerPoint's own Hide Slide */
        xml: XML_HEAD + '<p:sld' + nsAttrs() + (slide.hide ? ' show="0"' : '')
          + '><p:cSld>' + bg + tree
          + '</p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
          /* a narration recorded with its clicks moves the slide on when
             it ends, as the show does */
          /* and so does a slide with a time of its own */
          + transition(slide.trans, slide.tdur,
            narrSpid && slide.narr && Array.isArray(slide.narr.clk)
              ? Math.round((+slide.narr.dur || 0) * 1000)
              : Math.round((+slide.adv || 0) * 1000), slide.noClick)
          + timingXml(anims, narrSpid && slide.narr
            ? { spid: narrSpid, dur: +slide.narr.dur || 0,
                clk: slide.narr.clk || (slide.timed && slide.timed.clk),
                n0: slide.narr.n0 | 0 }
            : slide.timed && anims.length
              ? { spid: 0, dur: 0, clk: slide.timed.clk, n0: 0 } : null,
          page.wEmu / page.hEmu)
          + '</p:sld>' };
    });

    /* which slides have notes, decided once: the parts, the rels,
       the content types and presentation.xml all have to agree, and
       three of the four are written far apart. */
    var noted = slides.map(function (s) {
      return (s && typeof s.notes === 'string' && s.notes.trim())
        ? s.notes : '';
    });
    var anyNotes = noted.some(Boolean);

    slideXml.forEach(function (s, i) {
      zip.addText('ppt/slides/slide' + (i + 1) + '.xml', s.xml);
      var rels = s.rels.concat([{ id: 'rIdL' + (i + 1),
        type: DOC_NS + '/relationships/slideLayout',
        target: '../slideLayouts/slideLayout1.xml' }]);
      if (noted[i]) {
        rels.push({ id: 'rIdN' + (i + 1),
          type: DOC_NS + '/relationships/notesSlide',
          target: '../notesSlides/notesSlide' + (i + 1) + '.xml' });
        zip.addText('ppt/notesSlides/notesSlide' + (i + 1) + '.xml',
          notesSlideXml(noted[i]));
        zip.addText('ppt/notesSlides/_rels/notesSlide' + (i + 1)
          + '.xml.rels', relsDoc([
            { id: 'rId1', type: DOC_NS + '/relationships/notesMaster',
              target: '../notesMasters/notesMaster1.xml' },
            { id: 'rId2', type: DOC_NS + '/relationships/slide',
              target: '../slides/slide' + (i + 1) + '.xml' }]));
      }
      zip.addText('ppt/slides/_rels/slide' + (i + 1) + '.xml.rels',
        relsDoc(rels));
    });
    if (anyNotes) {
      zip.addText('ppt/notesMasters/notesMaster1.xml', notesMasterXml(NOTES_W, NOTES_H));
      zip.addText('ppt/notesMasters/_rels/notesMaster1.xml.rels', relsDoc([
        { id: 'rId1', type: DOC_NS + '/relationships/theme',
          target: '../theme/theme2.xml' }]));
      /* a theme of its own: PowerPoint calls a file whose two masters
         share one damaged, and will not open it */
      zip.addText('ppt/theme/theme2.xml', themeXml());
    }
    media.forEach(function (m) { zip.add('ppt/media/' + m.name, m.bytes); });
    charts.forEach(function (x, i) {
      zip.addText('ppt/charts/chart' + (i + 1) + '.xml', x.xml);
      /* the chart's own workbook, and the first rels part a chart part
         has had. Readers follow that relationship, so its name can
         identify Junoview without affecting Edit Data. */
      var wbName = 'Junoview_Chart_Data' + (i + 1) + '.xlsx';
      zip.add('ppt/embeddings/' + wbName, x.book);
      zip.addText('ppt/charts/_rels/chart' + (i + 1) + '.xml.rels',
        relsDoc([{ id: 'rId1', type: DOC_NS + '/relationships/package',
          target: '../embeddings/' + wbName }]));
    });
    chartsEx.forEach(function (x, i) {
      var n = i + 1, book = 'Junoview_ChartEx_Data' + n + '.xlsx';
      zip.addText('ppt/charts/chartEx' + n + '.xml', x.xml);
      zip.addText('ppt/charts/chartExColors' + n + '.xml', x.colors);
      zip.addText('ppt/charts/chartExStyle' + n + '.xml', x.style);
      zip.add('ppt/embeddings/' + book, x.book);
      zip.addText('ppt/charts/_rels/chartEx' + n + '.xml.rels', relsDoc([
        { id: 'rId1', type: DOC_NS + '/relationships/package',
          target: '../embeddings/' + book },
        { id: 'rId2', type: 'http://schemas.microsoft.com/office/2011/'
          + 'relationships/chartColorStyle',
          target: 'chartExColors' + n + '.xml' },
        { id: 'rId3', type: 'http://schemas.microsoft.com/office/2011/'
          + 'relationships/chartStyle',
          target: 'chartExStyle' + n + '.xml' }]));
    });

    zip.addText('ppt/slideLayouts/slideLayout1.xml',
      XML_HEAD + '<p:sldLayout' + nsAttrs() + ' type="blank" preserve="1">'
      + '<p:cSld name="Blank">' + emptyTree('Layout') + '</p:cSld>'
      + '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>');
    zip.addText('ppt/slideLayouts/_rels/slideLayout1.xml.rels', relsDoc([
      { id: 'rId1', type: DOC_NS + '/relationships/slideMaster',
        target: '../slideMasters/slideMaster1.xml' }]));

    zip.addText('ppt/slideMasters/slideMaster1.xml',
      XML_HEAD + '<p:sldMaster' + nsAttrs() + '><p:cSld>'
      + '<p:bg><p:bgPr>' + solidFill(spec.bg, null, '0B141D')
      + '<a:effectLst/></p:bgPr></p:bg>' + emptyTree('Master') + '</p:cSld>'
      + '<p:clrMap ' + (darkHex(spec.bg || '#0b141d')
        ? 'bg1="dk1" tx1="lt1" bg2="dk2" tx2="lt2"'
        : 'bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2"') + ' accent1="accent1"'
      + ' accent2="accent2" accent3="accent3" accent4="accent4"'
      + ' accent5="accent5" accent6="accent6" hlink="hlink"'
      + ' folHlink="folHlink"/><p:sldLayoutIdLst>'
      + '<p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
      + '</p:sldMaster>');
    zip.addText('ppt/slideMasters/_rels/slideMaster1.xml.rels', relsDoc([
      { id: 'rId1', type: DOC_NS + '/relationships/slideLayout',
        target: '../slideLayouts/slideLayout1.xml' },
      { id: 'rId2', type: DOC_NS + '/relationships/theme',
        target: '../theme/theme1.xml' }]));

    zip.addText('ppt/theme/theme1.xml', themeXml());

    var sldIds = slides.map(function (_, i) {
      return '<p:sldId id="' + (256 + i) + '" r:id="rId' + (i + 2) + '"/>';
    }).join('');
    /* Sections travel. The reader reads PowerPoint's 2010 section list,
       so the writer writes one too, or a deck's sections would be lost on
       the way out. One p14:section per run of slides sharing a name;
       slides with none go in an unnamed section only when some slide is
       named. */
    var secXml = '';
    if (slides.some(function (s) { return s && s.section; })) {
      var runs = [];
      slides.forEach(function (s, i) {
        var nm = (s && s.section) || '';
        if (!runs.length || runs[runs.length - 1].name !== nm)
          runs.push({ name: nm, ids: [] });
        runs[runs.length - 1].ids.push(256 + i);
      });
      secXml = '<p:extLst><p:ext uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}">'
        + '<p14:sectionLst xmlns:p14="http://schemas.microsoft.com/office/'
        + 'powerpoint/2010/main">'
        + runs.map(function (r, k) {
          return '<p14:section name="' + esc(r.name || 'Untitled Section')
            + '" id="{' + secGuid(k) + '}"><p14:sldIdLst>'
            + r.ids.map(function (id) {
              return '<p14:sldId id="' + id + '"/>'; }).join('')
            + '</p14:sldIdLst></p14:section>';
        }).join('')
        + '</p14:sectionLst></p:ext></p:extLst>';
    }
    zip.addText('ppt/presentation.xml',
      XML_HEAD + '<p:presentation' + nsAttrs() + ' saveSubsetFonts="1">'
      + '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/>'
      + '</p:sldMasterIdLst>'
      /* the schema fixes this order: sldMasterIdLst, notesMasterIdLst,
         then sldIdLst */
      + (anyNotes
        ? '<p:notesMasterIdLst><p:notesMasterId r:id="rIdNotesM"/>'
          + '</p:notesMasterIdLst>' : '')
      + '<p:sldIdLst>' + sldIds + '</p:sldIdLst>'
      + '<p:sldSz cx="' + page.wEmu + '" cy="' + page.hEmu + '"/>'
      + '<p:notesSz cx="' + NOTES_W + '" cy="' + NOTES_H + '"/>'
      + secXml
      + '</p:presentation>');

    var presRels = [{ id: 'rId1', type: DOC_NS + '/relationships/slideMaster',
      target: 'slideMasters/slideMaster1.xml' }];
    slides.forEach(function (_, i) {
      presRels.push({ id: 'rId' + (i + 2),
        type: DOC_NS + '/relationships/slide',
        target: 'slides/slide' + (i + 1) + '.xml' });
    });
    if (anyNotes) {
      presRels.push({ id: 'rIdNotesM',
        type: DOC_NS + '/relationships/notesMaster',
        target: 'notesMasters/notesMaster1.xml' });
    }
    presRels.push({ id: 'rIdTheme', type: DOC_NS + '/relationships/theme',
      target: 'theme/theme1.xml' });
    /* a show that runs by itself: Set Up Slide Show's Loop continuously
       until Esc, with the slides' own times */
    if (spec.loop) {
      presRels.push({ id: 'rIdPrProps',
        type: DOC_NS + '/relationships/presProps',
        target: 'presProps.xml' });
      zip.addText('ppt/presProps.xml', XML_HEAD + '<p:presentationPr'
        + nsAttrs() + '><p:showPr loop="1" showNarration="1"><p:present/>'
        + '<p:sldAll/></p:showPr></p:presentationPr>');
    }
    zip.addText('ppt/_rels/presentation.xml.rels', relsDoc(presRels));

    zip.addText('_rels/.rels', relsDoc([
      { id: 'rId1', type: DOC_NS + '/relationships/officeDocument',
        target: 'ppt/presentation.xml' },
      { id: 'rId2',
        type: 'http://schemas.openxmlformats.org/package/2006/relationships/'
          + 'metadata/core-properties', target: 'docProps/core.xml' }]));

    zip.addText('docProps/core.xml',
      XML_HEAD + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.'
      + 'org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/'
      + 'dc/elements/1.1/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-'
      + 'instance"><dc:title>' + esc(spec.title || 'Presentation')
      + '</dc:title><dc:creator>Junoview</dc:creator>'
      + '<cp:lastModifiedBy>Junoview</cp:lastModifiedBy></cp:coreProperties>');

    var defaults = '<Default Extension="rels" ContentType="application/'
      + 'vnd.openxmlformats-package.relationships+xml"/>'
      + '<Default Extension="xml" ContentType="application/xml"/>'
      + (charts.length ? '<Default Extension="xlsx" ContentType="'
        + 'application/vnd.openxmlformats-officedocument.spreadsheetml'
        + '.sheet"/>' : '');
    Object.keys(extensions).forEach(function (ext) {
      defaults += '<Default Extension="' + ext + '" ContentType="'
        + extensions[ext] + '"/>';
    });
    var overrides = '<Override PartName="/ppt/presentation.xml" ContentType='
      + '"application/vnd.openxmlformats-officedocument.presentationml.'
      + 'presentation.main+xml"/>'
      + '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType='
      + '"application/vnd.openxmlformats-officedocument.presentationml.'
      + 'slideMaster+xml"/>'
      + '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType='
      + '"application/vnd.openxmlformats-officedocument.presentationml.'
      + 'slideLayout+xml"/>'
      + '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/'
      + 'vnd.openxmlformats-officedocument.theme+xml"/>'
      + '<Override PartName="/docProps/core.xml" ContentType="application/'
      + 'vnd.openxmlformats-package.core-properties+xml"/>';
    slides.forEach(function (_, i) {
      overrides += '<Override PartName="/ppt/slides/slide' + (i + 1)
        + '.xml" ContentType="application/vnd.openxmlformats-officedocument.'
        + 'presentationml.slide+xml"/>';
      if (noted[i]) {
        overrides += '<Override PartName="/ppt/notesSlides/notesSlide'
          + (i + 1) + '.xml" ContentType="application/vnd.openxmlformats-'
          + 'officedocument.presentationml.notesSlide+xml"/>';
      }
    });
    if (spec.loop) {
      overrides += '<Override PartName="/ppt/presProps.xml" ContentType="'
        + 'application/vnd.openxmlformats-officedocument.presentationml.'
        + 'presProps+xml"/>';
    }
    if (anyNotes) {
      overrides += '<Override PartName="/ppt/notesMasters/notesMaster1.xml"'
        + ' ContentType="application/vnd.openxmlformats-officedocument.'
        + 'presentationml.notesMaster+xml"/>'
        + '<Override PartName="/ppt/theme/theme2.xml" ContentType="'
        + 'application/vnd.openxmlformats-officedocument.theme+xml"/>';
    }
    charts.forEach(function (_, i) {
      overrides += '<Override PartName="/ppt/charts/chart' + (i + 1)
        + '.xml" ContentType="application/vnd.openxmlformats-'
        + 'officedocument.drawingml.chart+xml"/>';
    });
    chartsEx.forEach(function (_, i) {
      overrides += '<Override PartName="/ppt/charts/chartEx' + (i + 1)
        + '.xml" ContentType="application/vnd.ms-office.chartex+xml"/>'
        + '<Override PartName="/ppt/charts/chartExColors' + (i + 1)
        + '.xml" ContentType="application/vnd.ms-office.chartcolorstyle'
        + '+xml"/><Override PartName="/ppt/charts/chartExStyle' + (i + 1)
        + '.xml" ContentType="application/vnd.ms-office.chartstyle+xml"/>';
    });
    zip.addText('[Content_Types].xml',
      XML_HEAD + '<Types xmlns="http://schemas.openxmlformats.org/package/'
      + '2006/content-types">' + defaults + overrides + '</Types>');

    return { blob: zip.blob(), skipped: skipped, slides: slides.length };
  }

  return { build: build, _zip: Zip, _pic: picParts, _shape: shapeParts,
    _hex: hex, _crc32: crc32, _chart: chartParts };
})();
