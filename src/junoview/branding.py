"""Marks, icons and links that identify Junoview in a rendered page.

The icon set is inline SVG rather than emoji on purpose: emoji render as tofu
boxes in this app's monospace font. One 16x16 grid, one stroke style, so every
button reads as the same family.
"""

from __future__ import annotations

import functools
import json
import re
import urllib.parse

# ko-fi.com/plotline is the page under the old name; it still answers,
# still titled "Support Plotline"
KOFI_URL = "https://ko-fi.com/junoview"
# where a problem is reported: a new issue on the project's GitHub
REPORT_URL = "https://github.com/alexborowiak/junoview/issues/new"


# The Junoview mark: a peacock-feather "ocellus" (eye), with concentric
# teal / amber / blue / dark rings inside twelve barbs with three amber
# dots. Inline SVG so it stays crisp and self-contained in every runtime
# (juno-view-ocellus).
# --- the chrome icon set -------------------------------------------------
# Inline SVG, never emoji: emoji render as tofu boxes in this app's mono
# font. One grid (16x16), one style (stroke, currentColor), so every
# button reads as the same family. Markup uses <i data-ic="key"></i>
# tokens which icons() expands, so the templates stay readable and the
# artwork lives in exactly one place.
#
# The same table feeds every runtime, with no copied path data anywhere:
#   * templates + items.py: build-time. Templates carry tokens that
#     icons() expands; items.py calls icon_svg() directly so its card
#     chrome is final markup on every path (page, server routes, widget).
#   * app.js / deck.js: runtime-built DOM. page.py injects a <script>
#     from icons_js() defining window.SemIcons (key -> the same finished
#     <svg class="bic"> markup icons() stamps). Each script has a
#     two-line bic(key) accessor that returns '' when the map is absent,
#     so a page without the block degrades to missing icons, not a dead
#     script.
#   * widget.js: anywidget has no page.py, so widget.py ships icons_map()
#     inside the synced `data` dict and widget.js reads it from there
#     (with the same soft fallback).
_ICON_PATHS = {
    # files / app
    "open": '<path d="M1.8 12.6V4.2a1 1 0 0 1 1-1h3.1l1.4 1.6h6a1 1 0 0 1 1 '
            '1v6.8a1 1 0 0 1-1 1H2.8a1 1 0 0 1-1-1Z"/>',
    "reload": '<path d="M13.4 8a5.4 5.4 0 1 1-1.6-3.8"/>'
              '<path d="M13.6 2.2v3.1h-3.1"/>',
    # ways in and out: each a sketch of what it does
    "splitopen": '<rect x="2" y="3.4" width="12" height="9.2" rx="1"/>'
                 '<path d="M6.4 3.4v9.2M9.6 3.4v9.2"/>'
                 '<path d="M4.9 8H3.6M11.1 8h1.3"/>',
    "iris": '<rect x="2" y="3" width="12" height="10" rx="1"/>'
            '<circle cx="8" cy="8" r="2.9"/>',
    "clockwipe": '<circle cx="8" cy="8" r="5.8"/>'
                 '<path d="M8 2.2V8l4.1 4.1A5.8 5.8 0 0 0 8 2.2Z" '
                 'fill="currentColor" fill-opacity=".45"/>',
    "drawon": '<path d="M2 11.6c1.4-5 3-5 3.6-2s2 2.6 2.8.2"/>'
              '<path d="m8.6 9.6.5-2.4 4.1-4.1 1.8 1.8-4.1 4.1z"/>',
    "popin": '<rect x="5" y="5" width="6" height="6" rx="1"/>'
             '<path d="M8 1.6v1.6M8 12.8v1.6M1.6 8h1.6M12.8 8h1.6"/>'
             '<path d="m3.5 3.5 1 1M11.5 11.5l1 1M12.5 3.5l-1 1'
             'M4.5 11.5l-1 1"/>',
    "dropin": '<path d="M2 13.6h12"/>'
              '<rect x="4.6" y="7.2" width="6.8" height="4.6" rx=".9"/>'
              '<path d="M8 1.8v3.6M6.4 3.9 8 5.5l1.6-1.6"/>',
    "hang": '<circle cx="8" cy="2.6" r=".9"/>'
            '<path d="M8 3.5 3.4 6.4M8 3.5l3.9 3.8"/>'
            '<path d="m3.2 6.2 9 .9-.6 5.4-9-.9z"/>',
    "spinin": '<path d="M13.6 8A5.6 5.6 0 1 1 11.4 3.6"/>'
              '<path d="M11.9 1.4v2.6H9.3"/>'
              '<rect x="6" y="6" width="4" height="4" rx=".7"/>',
    "rollin": '<path d="M1.8 13.6h12.4"/><circle cx="10" cy="9.2" r="3.4"/>'
              '<path d="M10 9.2V5.8M1.8 7h2.8M1.8 10h2"/>',
    "flipover": '<path d="M8 1.8v12.4" stroke-dasharray="1.8 1.6"/>'
                '<path d="M6 4 2.2 5.4v5.2L6 12z"/>'
                '<path d="m10 4 3.8 1.4v5.2L10 12z" fill="currentColor" '
                'fill-opacity=".45"/>',
    "blurin": '<rect x="5.4" y="5.4" width="5.2" height="5.2" rx="1"/>'
              '<rect x="2" y="2" width="12" height="12" rx="2.4" '
              'stroke-dasharray="1.2 2.1"/>',
    "neon": '<path d="M5.6 12.4V6.2a2.4 2.4 0 0 1 4.8 0v6.2"/>'
            '<path d="M4.4 12.4h2.4M9.2 12.4h2.4"/>'
            '<path d="M8 1v1.2M2.9 3l.9.9M13.1 3l-.9.9M1.8 7.4H3'
            'M13 7.4h1.2"/>',
    "dust": '<path d="M2 3.4h4.6v9.2H2z"/>'
            '<path d="M8.6 4.6h.9M9 8h1M8.6 11.4h.9M11.2 3.6h.6M11.6 6.4h.6'
            'M11.4 9.8h.6M13.6 5h.4M13.8 8.4h.4M13.4 11.6h.4"/>',
    "shatter": '<path d="M2.4 2.4h6L6.6 6.6 2.4 8.2z"/>'
               '<path d="M10.6 2.8h3v4.4L9 6.6z"/>'
               '<path d="m2.6 10.4 4.6-1.8.8 4.8H3.4z"/>'
               '<path d="m9.6 8.8 4 .8-1.4 4h-1.8z"/>',
    "scramble": '<path d="M1.8 12 4.2 5.4 6.6 12M2.7 9.8h3"/>'
                '<path d="M9.2 6.2h5M9.2 9h5M10.7 4.6 9.9 10.8'
                'M13.5 4.6l-.8 6.2"/>',
    "countup": '<path d="m2 6.2 1.6-1.4V12M2 12h3.2"/>'
               '<path d="M7 6.4c.2-2 3.2-2 3.2 0C10.2 8 7 9.6 7 12h3.4"/>'
               '<path d="M13.4 12V4.6M11.9 6.1l1.5-1.5 1.5 1.5"/>',
    # three more entrances and three loops
    "flyin": '<path d="M1.8 8h8.4"/><path d="M7.2 5l3 3-3 3"/>'
             '<path d="M12.2 3.4h2v9.2h-2"/>',
    "pageturn": '<path d="M2.4 2.6h11.2v10.8H2.4z"/>'
                '<path d="M8 2.6c3 2.6 3 8.2 0 10.8"/>'
                '<path d="M8 2.6c-3 2.6-3 8.2 0 10.8"/>',
    "typewriter": '<path d="M2.2 11.6h6.6"/><path d="M2.2 8h4"/>'
                  '<path d="M2.2 4.4h9"/><path d="M11.4 7.6v5.4"/>',
    "wobble": '<path d="M1.8 8c1.6-3 3.4-3 5 0s3.4 3 5 0 2.2-2 2.4-1"/>',
    "bob": '<path d="M8 2.4v11.2"/><path d="M4.8 5.6L8 2.4l3.2 3.2"/>'
           '<path d="M4.8 10.4L8 13.6l3.2-3.2"/>',
    "pulse": '<circle cx="8" cy="8" r="2.2"/><circle cx="8" cy="8" r="5.6"/>',
    # ten more movements, six of which needed artwork of their own (spin
    # borrows rotr, tilt rotl, breathe fade, glow star)
    "sway": '<path d="M1.8 8h12.4"/><path d="M4.6 5.2L1.8 8l2.8 2.8"/>'
            '<path d="M11.4 5.2L14.2 8l-2.8 2.8"/>',
    "shake": '<path d="M2 8l2.4-4 2.4 8 2.4-8 2.4 8 2.4-4"/>',
    "swing": '<circle cx="8" cy="2.8" r="1"/><path d="M8 3.8v5.2"/>'
             '<circle cx="8" cy="11.4" r="2.4"/>',
    "jelly": '<ellipse cx="8" cy="8" rx="6.1" ry="3.4"/>'
             '<ellipse cx="8" cy="8" rx="3.4" ry="6.1"/>',
    "drift": '<path d="M2.6 10.8c-1.6-3.4 2-6.6 4.6-5.2s2.2 5.2-.4 5.8'
             '-4.4-2.6-2-4.4 5.6-.6 6.6 1.8"/>',
    "flicker": '<circle cx="8" cy="8" r="2.4"/><path d="M8 1.8v2.2"/>'
               '<path d="M12.4 8h1.8"/><path d="M4.8 4.8l1.5 1.5"/>'
               '<path d="M8 12v2.2"/>',
    # an animated drawing: a point on its way along a curve
    "drawing": '<path d="M1.6 11.4c1.9-8.4 4.4-8 6.4-3.4s4.5 5 6.4-3.4"/>'
               '<circle cx="8" cy="8" r="1.9" fill="currentColor"/>',
    # the animation story: three frames of a strip
    "story": '<path d="M1.6 4.2h3.6v7.6H1.6z"/><path d="M6.2 4.2h3.6v7.6H6.2z"/>'
             '<path d="M10.8 4.2h3.6v7.6h-3.6z"/>',
    # the talk's tools
    "laser": '<circle cx="8" cy="8" r="2.4"/><path d="M8 1.8v2.2"/>'
             '<path d="M8 12v2.2"/><path d="M1.8 8H4"/><path d="M12 8h2.2"/>',
    "blackout": '<path d="M2.4 2.4h11.2v11.2H2.4z" fill="currentColor"/>',
    # a window onto a picture, and pictures that zoom together
    "callout": '<path d="M1.8 2.6h6.4v5.2H1.8z"/><path d="M3.6 4.4h2.6v1.8H3.6z"/>'
               '<path d="M8.4 8.4h5.8v5.2H8.4z"/><path d="M6.2 6.2l2.2 2.2"/>',
    "zoomlink": '<circle cx="5" cy="8" r="3"/><circle cx="11" cy="8" r="3"/>'
                '<path d="M8 8h0"/><path d="M7.2 6.4l1.6 3.2"/>',
    "info": '<circle cx="8" cy="8" r="6.2"/><path d="M8 7.4v4"/>'
            '<path d="M8 4.9v.1"/>',
    # filters: one per content type
    "plots": '<path d="M2.4 13.2h11.2"/><path d="M4.6 13.2V8.1"/>'
             '<path d="M8 13.2V3.6"/><path d="M11.4 13.2V6.3"/>',
    "markdown": '<path d="M2.6 4.2h10.8"/><path d="M2.6 7.4h10.8"/>'
                '<path d="M2.6 10.6h7.2"/>',
    "code": '<path d="M5.6 5.2 2.4 8l3.2 2.8"/>'
            '<path d="M10.4 5.2 13.6 8l-3.2 2.8"/>',
    # an HTML box: the code brackets with a tag's slash
    "html": '<path d="M5.2 5.2 2.2 8l3 2.8"/><path d="M10.8 5.2 13.8 8'
            'l-3 2.8"/><path d="M9.2 3.6 6.8 12.4"/>',
    "output": '<rect x="2.2" y="3.2" width="11.6" height="9.6" rx="1.2"/>'
              '<path d="M4.6 6.6 6.4 8l-1.8 1.4"/><path d="M8.4 10h3"/>',
    # a sub-picker: a funnel, the universal "narrow this down"
    "types": '<path d="M2.6 3.6h10.8L9.4 8.2v4.3l-2.8-1.6V8.2Z"/>',
    # scope + reset
    "scope": '<path d="M6.4 4.2h7.2"/><path d="M6.4 8h7.2"/>'
             '<path d="M6.4 11.8h7.2"/><path d="m2.2 4.2.9.9 1.6-1.7"/>'
             '<path d="m2.2 8 .9.9L4.7 7.2"/>',
    # an open eye: Unhide all
    "eye": '<path d="M1.8 8s2.3-4.2 6.2-4.2S14.2 8 14.2 8s-2.3 4.2-6.2 '
           '4.2S1.8 8 1.8 8Z"/><circle cx="8" cy="8" r="1.9"/>',
    "reset": '<path d="M2.6 8a5.4 5.4 0 1 0 1.6-3.8"/>'
             '<path d="M2.4 2.2v3.1h3.1"/>',
    "inherit": '<path d="M8 2.6v8.2"/><path d="m4.8 7.6 3.2 3.2 3.2-3.2"/>'
               '<path d="M2.6 13.4h10.8"/>',
    # sizes
    "minus": '<path d="M3.6 8h8.8"/>',
    "plus": '<path d="M8 3.6v8.8"/><path d="M3.6 8h8.8"/>',
    # navigation: plain chevrons, distinct from z-order and drawing arrows
    "prev": '<path d="m10.4 3.2-4.8 4.8 4.8 4.8"/>',
    "next": '<path d="m5.6 3.2 4.8 4.8-4.8 4.8"/>',
    # views
    "raw": '<path d="M6.2 3.2 4 12.8"/><path d="M9.8 3.2 12 12.8"/>'
           '<path d="M2.6 6.4h10.8"/><path d="M2.6 9.6h10.8"/>',
    "tree": '<rect x="5.8" y="1.8" width="4.4" height="3.2" rx=".8"/>'
            '<rect x="1.6" y="11" width="4.4" height="3.2" rx=".8"/>'
            '<rect x="10" y="11" width="4.4" height="3.2" rx=".8"/>'
            '<path d="M8 5v3.2M3.8 11V8.2h8.4V11"/>',
    "doc": '<path d="M3.4 2.4h6l3.2 3.2v8a.8.8 0 0 1-.8.8H3.4a.8.8 0 0 1-.8'
           '-.8V3.2a.8.8 0 0 1 .8-.8Z"/><path d="M9.2 2.4v3.4h3.4"/>'
           '<path d="M5.4 9h5.2M5.4 11.4h3.4"/>',
    "present": '<rect x="1.8" y="2.8" width="12.4" height="9" rx="1"/>'
               '<path d="m6.8 6.1 3 1.9-3 1.9Z"/><path d="M8 11.8v1.6"/>',
    # the presenting bar's own controls
    "outline": '<rect x="1.8" y="2.6" width="12.4" height="10.8" rx="1.2"/>'
               '<path d="M6.2 2.6v10.8"/><path d="M3.2 5.6h1.8M3.2 8h1.8"/>',
    "docktop": '<rect x="1.8" y="2.4" width="12.4" height="11.2" rx="1.2"/>'
               '<path d="M1.8 6.2h12.4"/><path d="M4.4 4.3h5.4"/>',
    "dockright": '<rect x="1.8" y="2.4" width="12.4" height="11.2" rx="1.2"/>'
                 '<path d="M9.8 2.4v11.2"/><path d="M11.5 5h1.2M11.5 7.4h1.2"/>',
    # its mirror, the open files listed down the left
    "dockleft": '<rect x="1.8" y="2.4" width="12.4" height="11.2" rx="1.2"/>'
                '<path d="M6.2 2.4v11.2"/><path d="M3.3 5h1.2M3.3 7.4h1.2"/>',
    # ...and along the bottom, and a window with a panel on each side
    "dockfoot": '<rect x="1.8" y="2.4" width="12.4" height="11.2" rx="1.2"/>'
                '<path d="M1.8 9.8h12.4"/><path d="M4.4 11.7h5.4"/>',
    "panels": '<rect x="1.8" y="2.4" width="12.4" height="11.2" rx="1.2"/>'
              '<path d="M5.4 2.4v11.2M10.6 2.4v11.2"/>',
    # a sheet with two sliders on it: every setting of what is selected
    "format": '<rect x="2.4" y="2.6" width="11.2" height="10.8" rx="1.6"/>'
              '<path d="M4.8 6.1h6.4M4.8 9.9h6.4"/>'
              '<circle cx="9.3" cy="6.1" r="1.25" fill="currentColor"/>'
              '<circle cx="6.6" cy="9.9" r="1.25" fill="currentColor"/>',
    # a panel put away to its tab: turned to point at its side (deck.css)
    "chevs": '<path d="M7.6 3.8 3.4 8l4.2 4.2"/>'
             '<path d="M12.6 3.8 8.4 8l4.2 4.2"/>',
    "autohide": '<rect x="1.8" y="2.4" width="4" height="11.2" rx="1"/>'
                 '<path d="M14.2 8H8"/><path d="M10.4 5.8 8 8l2.4 2.2"/>',
    "pin": '<path d="M6 1.9h4l-.6 4.2 2.4 2.3H4.2l2.4-2.3Z"/>'
           '<path d="M8 8.4v5.7"/>',
    "exit": '<path d="M4 4l8 8"/><path d="M12 4l-8 8"/>',
    # a live server: two units in a rack, each with its light
    "server": '<rect x="2.2" y="2.4" width="11.6" height="4.6" rx="1"/>'
              '<rect x="2.2" y="9" width="11.6" height="4.6" rx="1"/>'
              '<path d="M4.6 4.7h.1M4.6 11.3h.1"/>',
    # app
    # an eye dropper: take a colour from the screen
    "dropper": '<path d="M10.1 2.8a1.8 1.8 0 0 1 3 3l-1.7 1.7-3-3z"/>'
    '<path d="M7.5 4.6l3.9 3.9"/>'
    '<path d="M9.1 6.2 3.9 11.4l-.5 1.3 1 1 1.3-.5 5.2-5.2"/>',
    # the classic format painter: a short handle, and pointed bristles that
    # start and end on its corners, so the handle's own edge closes them
    "brush": '<path d="m9.8 2.2 4 4-5.6 5.6-4-4Z"/>'
             '<path d="M4.2 7.8c-2.4.5-2.7 2.1-2.2 3.5.6 1.7-.7 2.5-.7 2.5'
             's3.8.3 6.9-2"/>',
    # a palette: the colour-scheme picker
    "palette": '<circle cx="8" cy="8" r="5.8"/>'
              '<circle cx="6" cy="6" r="1" fill="currentColor"/>'
              '<circle cx="10" cy="6" r="1" fill="currentColor"/>'
              '<circle cx="10.5" cy="9.5" r="1" fill="currentColor"/>',
    "theme": '<circle cx="8" cy="8" r="5.6"/><path d="M8 2.4v11.2"/>'
             '<path d="M8 4.6a3.4 3.4 0 0 1 0 6.8"/>',
    "heart": '<path d="M8 13.3S2.2 9.9 2.2 6.3A2.9 2.9 0 0 1 8 4.7a2.9 2.9 0 '
             '0 1 5.8 1.6c0 3.6-5.8 7-5.8 7Z"/>',
    "smile": '<circle cx="8" cy="8" r="5.8"/>'
             '<path d="M5.4 9.6c.7 1 1.6 1.5 2.6 1.5s1.9-.5 2.6-1.5"/>'
             '<path d="M5.8 6.4h.1M10.1 6.4h.1"/>',
    "tag": '<path d="M2.4 3.4h6.1l4.9 4.6-4.9 4.6H2.4Z"/>'
           '<circle cx="5.3" cy="6.3" r=".8"/>',
    # custom views
    "style": '<path d="M10.6 2.6 13.4 5.4 6.2 12.6H3.4V9.8Z"/>'
             '<path d="m9.2 4 2.8 2.8"/>',
    # tree-view controls: arrows OUT of a box = expand, into it = collapse,
    # and a left-right measure = width
    "expand": '<path d="M6 2.6H2.6V6"/><path d="M10 13.4h3.4V10"/>'
              '<path d="M2.6 2.6 6.8 6.8"/><path d="M13.4 13.4 9.2 9.2"/>',
    "collapse": '<path d="M2.6 6.4H6V3"/><path d="M13.4 9.6H10V13"/>'
                '<path d="M6 6.4 2.6 3"/><path d="M10 9.6l3.4 3.4"/>',
    "width": '<path d="M1.6 8h12.8"/><path d="M4.2 5.4 1.6 8l2.6 2.6"/>'
             '<path d="M11.8 5.4 14.4 8l-2.6 2.6"/>',
    # a row's height, the same arrow standing up
    "rowheight": '<path d="M8 1.6v12.8"/><path d="M5.4 4.2 8 1.6l2.6 2.6"/>'
                 '<path d="M5.4 11.8 8 14.4l2.6-2.6"/>',
    # the three "+ New ..." rail buttons. Each shows what it makes, so
    # that collapsed to icons they are not three near-identical glyphs.
    "newdeck": '<rect x="1.6" y="3.2" width="9.6" height="7.2" rx="1"/>'
               '<path d="M3.6 12.8h5.6"/><path d="M13.4 4.6v5.2"/>'
               '<path d="M10.8 7.2h5.2"/>',
    "newposter": '<rect x="2.4" y="1.8" width="7.6" height="12.4" rx="1"/>'
                 '<path d="M4.2 5h4M4.2 7.4h4M4.2 9.8h2.4"/>'
                 '<path d="M13.4 4.6v5.2"/><path d="M10.8 7.2h5.2"/>',
    "newview": '<path d="M2.4 2.6h5.8l2.6 2.6v8.2H2.4Z"/>'
               '<path d="M4.6 8.4h4M4.6 10.8h2.6"/>'
               '<path d="M13.9 2.4 15.4 3.9 12 7.3h-1.5V5.8Z"/>',
    # the deck editor's toolbar: each insert button shows what it inserts,
    # in the same 16-grid stroke style as the app ribbon.
    "play": '<path d="M5.2 3.2v9.6l7.8-4.8Z"/>',
    "cellcard": '<rect x="2.2" y="2.8" width="11.6" height="10.4" rx="1.2"/>'
                '<path d="M2.2 5.6h11.6"/><path d="M4.8 11.2V8.6"/>'
                '<path d="M7.6 11.2V7.2"/><path d="M10.4 11.2V9.4"/>',
    "text": '<path d="M3.4 4.6V3.2h9.2v1.4"/><path d="M8 3.2v9.6"/>'
            '<path d="M6.2 12.8h3.6"/>',
    "arrow": '<path d="M3.4 12.6 12.6 3.4"/><path d="M7.8 3.4h4.8v4.8"/>',
    "hline": '<path d="M2 8h12"/><path d="M2 5.8v4.4"/>'
             '<path d="M14 5.8v4.4"/>',
    # the same rule stood on end. A vertical guide drawn with the
    # horizontal glyph would be wrong, and the two rows sit side by side in
    # the canvas menu's guides section, where the difference between them
    # is the only thing being said.
    "vline": '<path d="M8 2v12"/><path d="M5.8 2h4.4"/>'
             '<path d="M5.8 14h4.4"/>',
    # a spiral-bound page: the notebooks pane
    "nb": '<rect x="4" y="2.6" width="9" height="10.8" rx="1.2"/>'
          '<path d="M6.8 2.6v10.8"/><path d="M2.6 5h1.4"/>'
          '<path d="M2.6 8h1.4"/><path d="M2.6 11h1.4"/>',
    # a nib on a stroke: freehand drawing
    "pen": '<path d="M2.4 13.6c2.6.4 4-1 4.6-2.4"/>'
           '<path d="m5.6 10.4 5.8-5.8a1.6 1.6 0 0 1 2.3 2.3l-5.8 5.8z"/>',
    "shapes": '<rect x="2.2" y="5.6" width="7" height="7" rx="1"/>'
              '<circle cx="10.6" cy="5.8" r="3.4"/>',
    # an object that moves along a path
    "motionpath": '<circle cx="3.4" cy="12.2" r="1.8"/>'
                  '<path d="M4.3 9.8C5.2 5.4 8.6 3.7 12.6 5.2"/>'
                  '<path d="M10.5 2.6l2.9 2.8-3.4 2.1"/>',
    # a ball that bounces: the moves to pick from
    "moves": '<circle cx="12" cy="5" r="2"/>'
             '<path d="M2.2 13.2C2.6 8 5.2 8 5.8 13.2 6.3 9.6 8 8.2 9.4 7"/>'
             '<path d="M2.2 13.6h11.6"/>',
    # a ring drawn round a word: Point out
    "pointout": '<path d="M5.2 8h5.4" stroke-width="2"/>'
                '<path d="M12.4 4.7C10.2 2.8 5 2.9 2.9 5.2.8 7.6 2 11.3 6 12.3'
                'c4.2 1 8.6-1.1 8.3-4.4-.2-2.3-2.4-3.9-5.2-4.3"/>',
    # off the ground and down again
    "jump": '<circle cx="8" cy="4.6" r="2.6"/><path d="M3 13.4h10"/>'
            '<path d="M6 9.4v1.6M10 9.4v1.6M8 9.8v1.8"/>',
    # thrown up, over and over
    "toss": '<rect x="6.2" y="2.2" width="5" height="5" rx=".8" '
            'transform="rotate(24 8.7 4.7)"/>'
            '<path d="M3 13.6c.2-3 .9-5.2 2.2-6.9M13 13.6c0-1.8-.2-3.3-.7-4.6"'
            '/>',
    # one thing turning into another
    "steps": '<circle cx="3.9" cy="5.2" r="2.3"/>'
             '<rect x="9.4" y="8.4" width="4.8" height="4.8" rx=".8"/>'
             '<path d="M8 3.4h2.4a1.6 1.6 0 0 1 1.6 1.6v1"/>'
             '<path d="M10.6 4.9 12 6.3l1.4-1.4"/>',
    # a shape's yellow handle, dragged
    "adjust": '<path d="M2.4 13.4V8A4 4 0 0 1 6.4 4h7.2v9.4z"/>'
              '<circle cx="6.4" cy="4" r="1.9" fill="currentColor"/>',
    "image": '<rect x="2" y="3" width="12" height="10" rx="1.2"/>'
             '<circle cx="5.7" cy="6.4" r="1.1"/>'
             '<path d="m4 12 3.3-3.8 2.2 2.3 1.9-2L14 12"/>',
    # a photo album: a picture with another behind it
    "album": '<path d="M4.6 2.4h8a1 1 0 0 1 1 1v7.4"/>'
             '<rect x="2" y="4.6" width="9.6" height="9" rx="1.1"/>'
             '<circle cx="5" cy="7.6" r="1"/>'
             '<path d="m3.4 12.4 2.6-3 1.9 1.9 1.4-1.5 1.8 2"/>',
    # a strip of film with a play mark: video and audio
    "film": '<rect x="2" y="3" width="12" height="10" rx="1.2"/>'
            '<path d="M4.6 3v10M11.4 3v10M2 6h2.6M2 10h2.6M11.4 6H14'
            'M11.4 10H14"/><path d="M7 6.3v3.4L9.7 8Z"/>',
    # a video camera: the computer's camera, live on a slide
    "camera": '<rect x="1.8" y="4.2" width="8.6" height="7.6" rx="1.2"/>'
              '<path d="m10.4 7 3.8-2.2v6.4L10.4 9"/>',
    # a phone: the phone remote
    "phone": '<rect x="4.4" y="1.6" width="7.2" height="12.8" rx="1.4"/>'
             '<path d="M7 12.2h2"/>',
    "layouts": '<rect x="2" y="2.6" width="5.2" height="4.6" rx=".8"/>'
               '<rect x="8.8" y="2.6" width="5.2" height="4.6" rx=".8"/>'
               '<rect x="2" y="8.8" width="12" height="4.6" rx=".8"/>',
    "pagep": '<rect x="4" y="1.8" width="8" height="12.4" rx="1"/>',
    # a logbook: a page with a bound spine and lines of running text, the
    # word processor beside the slides
    "logbook": '<path d="M4.4 1.8h7.2a.8.8 0 0 1 .8.8v10.8a.8.8 0 0 1-.8.8H4.4"/>'
               '<path d="M4.4 1.8v12.4M2.8 4.2h3.2M2.8 11.8h3.2"/>'
               '<path d="M7 5h3.6M7 7.4h3.6M7 9.8h2.4"/>',
    # a starboard: a star on an open board that runs off past its edges
    # (the corners only), endless in every direction
    "starboard": '<path d="M1.8 5V2.6a.8.8 0 0 1 .8-.8H5M11 1.8h2.4a.8.8 0'
                 ' 0 1 .8.8V5M14.2 11v2.4a.8.8 0 0 1-.8.8H11M5 14.2H2.6a.8.8'
                 ' 0 0 1-.8-.8V11"/><path d="m8 4.4 1.1 2.3 2.5.3-1.8 1.7.5 2.5'
                 'L8 10l-2.3 1.2.5-2.5L4.4 7l2.5-.3Z"/>',
    # a notes page: a note with its corner turned up, and lines of words
    # on it
    "notes": '<path d="M2.4 3.2a.8.8 0 0 1 .8-.8h9.6a.8.8 0 0 1 .8.8v6.6l-3.8'
             ' 3.8H3.2a.8.8 0 0 1-.8-.8Z"/><path d="M13.6 9.8h-3a.8.8 0 0 0'
             '-.8.8v3"/><path d="M5 5.6h6M5 8.2h3.6"/>',
    # a checklist: a ticked box and an open one, a line beside each
    "checklist": '<rect x="2" y="2.4" width="4.2" height="4.2" rx=".8"/>'
                 '<path d="m3 4.5.8.8 1.5-1.7"/>'
                 '<rect x="2" y="9.4" width="4.2" height="4.2" rx=".8"/>'
                 '<path d="M8.4 4.5H14M8.4 11.5H14"/>',
    # put away: a box with its lid, and the slot in its front
    "archive": '<path d="M2 3h12v3H2Z"/><path d="M3 6v6.2a.8.8 0 0 0 .8.8h8.4'
               'a.8.8 0 0 0 .8-.8V6"/><path d="M6.4 8.6h3.2"/>',
    "objects": '<path d="M8 2.4 14 5.6 8 8.8 2 5.6Z"/>'
               '<path d="m2 9.2 6 3.2 6-3.2"/>',
    # a month on a page: the rings at its top, days in rows
    "calendar": '<rect x="2" y="3.2" width="12" height="10.6" rx="1.2"/>'
                '<path d="M2 6.6h12M5.2 1.8v2.6M10.8 1.8v2.6"/>'
                '<path d="M4.6 9h1.2M7.4 9h1.2M10.2 9h1.2M4.6 11.4h1.2'
                'M7.4 11.4h1.2"/>',
    # the types a note may be of: a person (a head and shoulders), a book
    # (its covers and its pages), an idea (a bulb)
    "person": '<circle cx="8" cy="5.4" r="2.8"/>'
              '<path d="M2.8 13.6a5.2 5.2 0 0 1 10.4 0Z"/>',
    "book": '<path d="M2.4 3.2c2-.8 3.9-.8 5.6.6 1.7-1.4 3.6-1.4 5.6-.6v9.6'
            'c-2-.8-3.9-.8-5.6.6-1.7-1.4-3.6-1.4-5.6-.6Z"/>'
            '<path d="M8 3.8v9.6"/>',
    "bulb": '<path d="M5.6 10.4C4.4 9.5 3.6 8.1 3.6 6.6a4.4 4.4 0 0 1 8.8 0'
            'c0 1.5-.8 2.9-2 3.8v1.4H5.6Z"/><path d="M6.2 14h3.6"/>',
    # today: the same page, one day on it marked
    "today": '<rect x="2" y="3.2" width="12" height="10.6" rx="1.2"/>'
             '<path d="M2 6.6h12M5.2 1.8v2.6M10.8 1.8v2.6"/>'
             '<rect x="8.6" y="8.6" width="3" height="3" rx=".5"/>',
    # ------------------------------------------------------------------
    # Icons for the deck ribbon and the second-tier chrome (layers pane,
    # welcome list, open dialog, tab strip), which would otherwise show
    # raw unicode glyphs and emoji.
    # insert tab
    "flipbook": '<rect x="2" y="3.2" width="12" height="9.6" rx="1.2"/>'
                '<path d="m6.4 6.1-1.9 1.9 1.9 1.9"/>'
                '<path d="m9.6 6.1 1.9 1.9-1.9 1.9"/>',
    # a flip book's pages: one page with another behind it
    "pages": '<rect x="5" y="2.4" width="8.6" height="10.4" rx="1.2"/>'
             '<path d="M2.6 5v7.6a1.6 1.6 0 0 0 1.6 1.6h6.4"/>',
    "table": '<rect x="2.2" y="3" width="11.6" height="10" rx="1"/>'
             '<path d="M2.2 6.2h11.6"/><path d="M8 6.2V13"/>'
             '<path d="M2.2 9.6h11.6"/>',
    # an integral sign: the LaTeX equation tools
    "maths": '<path d="M10.9 3c-1.9-.9-2.9.2-2.9 2v6c0 1.8-1 2.9-2.9 '
             '2"/>',
    # view group: a ruler on the diagonal, and a plain grid
    "rulers": '<path d="M1.8 11.4 11.4 1.8l2.8 2.8-9.6 9.6Z"/>'
              '<path d="m4.6 8.6 1.2 1.2M7 6.2l1.2 1.2M9.4 3.8l1.2 '
              '1.2"/>',
    "grid": '<path d="M5.4 2.4v11.2M10.6 2.4v11.2"/>'
            '<path d="M2.4 5.4h11.2M2.4 10.6h11.2"/>',
    # Your own guides, as opposed to the fixed 12-column "grid": a page
    # with two dashed lines you put there. It has to read apart from both
    # its neighbours in the View group -- "grid" is a hash of solid rules
    # with no page round it, and "frame" (the guide-box TOOL) is the
    # dashed box with no page and no lines.
    "guides": '<rect x="2.2" y="2.6" width="11.6" height="10.8" rx="1"/>'
              '<path d="M6.2 2.6v10.8" stroke-dasharray="2.4 2"/>'
              '<path d="M2.2 9.6h11.6" stroke-dasharray="2.4 2"/>',
    # a flag on a pole: the print check
    "flag": '<path d="M3.8 14.2V2.2"/><path d="M3.8 3h8.4v5H3.8"/>',
    # document furniture (Design tab). Header reuses "docktop" above.
    "footer": '<rect x="1.8" y="2.4" width="12.4" height="11.2" '
              'rx="1.2"/><path d="M1.8 9.8h12.4"/>'
              '<path d="M4.4 11.7h5.4"/>',
    "wmark": '<rect x="3" y="2.2" width="10" height="11.6" rx="1"/>'
             '<path d="m5.2 11.6 5.6-5.6"/><path d="m5.2 8.2 2.6-2.6"/>',
    # a slide with a page number on it
    "numbers": '<rect x="2.4" y="2.8" width="11.2" height="10.4" '
               'rx="1.2"/><path d="m6.6 6.9 1.8-1.4v5"/>'
               '<path d="M6.4 10.5h4"/>',
    # "Aa": the named text styles
    "styles": '<path d="M2.4 12 5.6 4l3.2 8"/><path d="M3.5 9.2h4.2"/>'
              '<circle cx="11.8" cy="9.9" r="2.1"/>'
              '<path d="M13.9 7.8V12"/>',
    # "A" turning into "a": Change case, told apart from Styles by the
    # arrow over it
    "textcase": '<path d="M1.8 13 4.6 5.4 7.4 13"/><path d="M2.8 10.4h3.6"/>'
                '<circle cx="11.6" cy="11" r="1.9"/><path d="M13.5 9.1V13"/>'
                '<path d="M5.4 2.8h6.2"/><path d="m10.2 1.4 1.4 1.4-1.4 1.4"/>',
    # Office's lightning bolt: AutoCorrect
    "autocorrect": '<path d="M9.4 1.6 3.6 9.2h4l-1 5.2 5.8-7.6h-4Z"/>',
    # one line of the page lit, the lines above and below it dim: Focus
    "focus": '<path d="M2.4 3.4h11.2M2.4 12.6h11.2" opacity=".45"/>'
             '<path d="M2.4 8h11.2" stroke-width="2.2"/>',
    # a short bold word and then its meaning, three times: Abbreviations
    "abbr": '<path d="M2.2 4h2.8M2.2 8h2.8M2.2 12h2.8" stroke-width="2.2"/>'
            '<path d="M7.4 4h6.4M7.4 8h6.4M7.4 12h4.2"/>',
    # a capital sigma: a table's total
    "sum": '<path d="M12.2 4.2V2.8H3.8L8.2 8l-4.4 5.2h8.4v-1.4"/>',
    # a pair of braces round the dot they hold: a named value
    "values": '<path d="M5.6 2.6C4.2 2.6 4 3.4 4 4.4v1.8c0 .9-.5 1.5-1.4 1.8'
              '.9.3 1.4.9 1.4 1.8v1.8c0 1 .2 1.8 1.6 1.8"/>'
              '<path d="M10.4 2.6c1.4 0 1.6.8 1.6 1.8v1.8c0 .9.5 1.5 1.4 1.8'
              '-.9.3-1.4.9-1.4 1.8v1.8c0 1-.2 1.8-1.6 1.8"/>'
              '<circle cx="8" cy="8" r="1.1" fill="currentColor" '
              'stroke="none"/>',
    # lines of text read through, and the tick under them: Proofread
    "proof": '<path d="M2.4 3.4h11.2M2.4 6.8h8.2M2.4 10.2h4"/>'
             '<path d="m8.2 11.4 2 2 3.6-4.2"/>',
    # an eraser at an angle over the line it rubs out: Clear formatting
    "eraser": '<path d="m9.2 2.4 4.4 4.4-6 6-4.4-4.4Z"/>'
              '<path d="m6.2 5.4 4.4 4.4"/><path d="M8.6 13.4H14"/>',
    # a highlighter's chisel tip over the band it lays down, and the tick
    # that puts a tool down
    # what a click can do to one thing: it lights up, a band goes across it
    "glow": '<circle cx="8" cy="8" r="2.7" fill="currentColor" '
            'fill-opacity=".45"/>'
            '<path d="M8 1.6v1.8M8 12.6v1.8M1.6 8h1.8M12.6 8h1.8'
            'M3.5 3.5l1.2 1.2M11.3 11.3l1.2 1.2M12.5 3.5l-1.2 1.2'
            'M4.7 11.3l-1.2 1.2"/>',
    "shine": '<rect x="2" y="3" width="12" height="10" rx="1.2"/>'
             '<path d="M4.6 13 9 3h2.8L7.4 13z" fill="currentColor" '
             'fill-opacity=".45"/>',
    "highlighter": '<path d="m5.4 9.4 5.4-5.4 2.2 2.2-5.4 5.4Z"/>'
                   '<path d="m5.4 9.4-1.6 2.8 1.2 1.2 2.8-1.6"/>'
                   '<path d="M2 14h12" stroke-width="2.2" opacity=".5"/>',
    "tick": '<path d="m3 8.4 3.2 3.2L13 4.8"/>',
    # a speech bubble: a comment left on the slide
    "comment": '<path d="M2.4 3.4h11.2v7.4H8.2L5 13.4v-2.6H2.4z"/>'
               '<path d="M5 6.2h6M5 8.2h4"/>',
    # a microphone, and the recording bar's Pause and Stop
    "mic": '<rect x="6" y="1.8" width="4" height="7.6" rx="2"/>'
           '<path d="M3.6 7.8a4.4 4.4 0 0 0 8.8 0M8 12.2v2.2M5.6 14.4h4.8"/>',
    "pause": '<path d="M5.6 3.6v8.8M10.4 3.6v8.8"/>',
    # a speaker: the face of a sound on a slide
    "sound": '<path d="M2.6 6h2.6l3.4-2.8v9.6L5.2 10H2.6z"/>'
             '<path d="M10.8 5.8a3.2 3.2 0 0 1 0 4.4M12.6 4a5.8 5.8 0 0 1 0 8"/>',
    "stop": '<rect x="4" y="4" width="8" height="8" rx="1.2"/>',
    # three boxes, one over two: a diagram
    "diagram": '<rect x="5.6" y="1.8" width="4.8" height="3.4" rx=".7"/>'
               '<rect x="1.6" y="10.8" width="4.8" height="3.4" rx=".7"/>'
               '<rect x="9.6" y="10.8" width="4.8" height="3.4" rx=".7"/>'
               '<path d="M8 5.2v2.8M4 10.8V8h8v2.8"/>',
    # three plain lines: the generic list / overflow menu (never the
    # markdown filter, whose third line is short)
    "menu": '<path d="M2.6 4.2h10.8M2.6 8h10.8M2.6 11.8h10.8"/>',
    # a folder with the line of its flap: a .junoview folder of
    # presentations, logbooks and starboards (the open file's icon has no
    # flap line, so the two are told apart)
    "folder": '<path d="M1.8 12.6V4.2a1 1 0 0 1 1-1h3.1l1.4 1.6h6a1 1 0 '
              '0 1 1 1v6.8a1 1 0 0 1-1 1H2.8a1 1 0 0 1-1-1Z"/>'
              '<path d="M1.8 6.6h12.4"/>',
    # three sliders, each line broken by its knob: settings
    "settings": '<path d="M2.6 4.4h1.4M6.8 4.4h6.6M2.6 8h6.4M11.8 8h1.6'
                'M2.6 11.6h2.6M8 11.6h5.4"/><circle cx="5.4" cy="4.4" '
                'r="1.4"/><circle cx="10.4" cy="8" r="1.4"/><circle '
                'cx="6.6" cy="11.6" r="1.4"/>',
    # a house: Junoview's home page
    "home": '<path d="m2.4 7.6 5.6-4.8 5.6 4.8"/>'
            '<path d="M4 6.6v6.6h8V6.6"/>',
    # a curve and the slider that changes it: Sliders
    "slider": '<path d="M2.2 5.4c1.5-3.6 3.3-3.6 5.8 0s4.3 3.6 5.8 0"/>'
              '<path d="M2.2 12h5.4M11.4 12h2.4"/>'
              '<circle cx="9.5" cy="12" r="1.9"/>',
    # a card with the edges of the stack behind it: poster versions
    "versions": '<rect x="2.2" y="8.2" width="11.6" height="5.2" '
                'rx="1"/><path d="M3.6 5.8h8.8"/><path d="M5 3.4h6"/>',
    # slide actions
    "copy": '<rect x="5.6" y="5.6" width="8.2" height="8.2" rx="1.2"/>'
            '<path d="M10.4 2.4H3.6a1.2 1.2 0 0 0-1.2 1.2v6.8"/>',
    "cut": '<circle cx="3.7" cy="4" r="1.7"/>'
           '<circle cx="3.7" cy="12" r="1.7"/>'
           '<path d="m5.1 5 7.3 6.5M5.1 11l7.3-6.5"/>',
    # a clipboard with its clip -- the other half of copy, and distinct
    # from it at 16px because the clip reads even when the body does not
    "paste": '<rect x="3.4" y="3" width="9.2" height="11" rx="1.2"/>'
             '<path d="M6.2 3.4V2.6a1 1 0 0 1 1-1h1.6a1 1 0 0 1 1 1v.8Z"/>',
    "swap": '<path d="M2.4 5.3h9.6"/><path d="m9.6 2.9 2.4 2.4-2.4 '
            '2.4"/><path d="M13.6 10.7H4"/>'
            '<path d="m6.4 8.3-2.4 2.4 2.4 2.4"/>',
    # arrange: to the front bar / to the back bar, align to an edge, a
    # marquee round two shapes = group
    "front": '<path d="M2.8 2.8h10.4"/><path d="M8 13.6V5.8"/>'
             '<path d="m4.9 8.9 3.1-3.1 3.1 3.1"/>',
    "back": '<path d="M2.8 13.2h10.4"/><path d="M8 2.4v7.8"/>'
            '<path d="m4.9 7.1 3.1 3.1 3.1-3.1"/>',
    # alignment and lists: the four ribbon buttons that had no icon
    "alignleft": '<path d="M2.4 3.4h11.2M2.4 6.6h7M2.4 9.8h11.2M2.4 13h7"/>',
    "aligncentre": '<path d="M2.4 3.4h11.2M4.5 6.6h7M2.4 9.8h11.2M4.5 13h7"/>',
    "alignright": '<path d="M2.4 3.4h11.2M6.6 6.6h7M2.4 9.8h11.2M6.6 13h7"/>',
    # Justify: every line meets both edges
    "alignjustify": '<path d="M2.4 3.4h11.2M2.4 6.6h11.2M2.4 9.8h11.2'
                    'M2.4 13h7"/>',
    "bookmark": '<path d="M4 2.2h8v11.6l-4-3.2-4 3.2Z"/>',
    # a table's cells merged and split, its borders, where a cell's words
    # stand, its rows sorted
    "cellmerge": '<rect x="1.8" y="3.4" width="12.4" height="9.2" rx="1"/>'
                 '<path d="M3.8 8h2.6M12.2 8H9.6M5.3 6.7 6.6 8 5.3 9.3'
                 'M10.7 6.7 9.4 8l1.3 1.3"/>',
    "cellfit": '<rect x="1.8" y="3.4" width="12.4" height="9.2" rx="1"/>'
               '<path d="M4.4 8h7.2M4.4 8l1.5-1.5M4.4 8l1.5 1.5'
               'M11.6 8l-1.5-1.5M11.6 8l-1.5 1.5"/>',
    "cellsplit": '<rect x="1.8" y="3.4" width="12.4" height="9.2" rx="1"/>'
                 '<path d="M8 3.4v9.2M6 8H3.6M10 8h2.4M4.9 6.7 3.6 8l1.3 1.3'
                 'M11.1 6.7 12.4 8l-1.3 1.3"/>',
    "borders": '<rect x="2.4" y="2.4" width="11.2" height="11.2" '
               'stroke-width="2"/><path d="M8 2.4v11.2M2.4 8h11.2" '
               'stroke-width="1"/>',
    "celltop": '<rect x="2" y="2" width="12" height="12" rx="1"/>'
               '<path d="M4.6 4.9h6.8M4.6 7.1h4.4"/>',
    "cellmid": '<rect x="2" y="2" width="12" height="12" rx="1"/>'
               '<path d="M4.6 6.9h6.8M4.6 9.1h4.4"/>',
    "cellbot": '<rect x="2" y="2" width="12" height="12" rx="1"/>'
               '<path d="M4.6 8.9h6.8M4.6 11.1h4.4"/>',
    "sortaz": '<path d="M2 7 4 2.2 6 7M2.7 5.4h2.6M2.4 9.4h3.4l-3.4 4.2h3.4"/>'
              '<path d="M11 2.6v10.6m-2.2-2.3 2.2 2.3 2.2-2.3"/>',
    "sortza": '<path d="M2.4 2.4h3.4L2.4 6.6h3.4M2 13.8 4 9l2 4.8M2.7 12.2h2.6"/>'
              '<path d="M11 2.6v10.6m-2.2-2.3 2.2 2.3 2.2-2.3"/>',
    "bullets": '<circle cx="3.4" cy="4.6" r="1.2"/><circle cx="3.4" cy="11.4" r="1.2"/>'
               '<path d="M6.6 4.6h7M6.6 11.4h7"/>',
    "numlist": '<path d="M2.6 3.2h1.6v3.2M2.6 6.4h1.6M2.4 9.6h2.2l-2.2 2.6h2.4"/>'
               '<path d="M6.6 4.6h7M6.6 11.4h7"/>',
    "align": '<path d="M2.6 2v12"/>'
             '<rect x="4.8" y="3.6" width="8.8" height="2.8" rx=".8"/>'
             '<rect x="4.8" y="9.6" width="5.4" height="2.8" rx=".8"/>',
    "group": '<rect x="1.8" y="1.8" width="12.4" height="12.4" rx="1.6" '
             'stroke-dasharray="2.6 2.3"/>'
             '<rect x="4.2" y="4.2" width="4.2" height="4.2" rx=".8"/>'
             '<circle cx="10.2" cy="10.2" r="2.1"/>',
    # ungroup: the same two shapes with the marquee let go -- only the
    # opposite corners of it are left
    "ungroup": '<path d="M1.6 5.2V1.6h3.6"/><path d="M14.4 10.8v3.6h-3.6"/>'
               '<rect x="3" y="3" width="4.6" height="4.6" rx=".8"/>'
               '<circle cx="11" cy="11" r="2.3"/>',
    # merge shapes: a square and a circle joined into one outline
    "unite": '<path d="M2 2h7v3.3a4.6 4.6 0 1 1-3.7 3.7H2Z"/>',
    # One place, not all the way: front/back's arrow against a short
    # step instead of the full bar. Reusing front/back here put the
    # same icon on two neighbouring buttons that do different things.
    "forward": '<path d="M2.4 10.6 8 7.5l5.6 3.1L8 13.7Z"/>'
               '<path d="M8 5.2V1.6"/><path d="m6.1 3.5 1.9-1.9 1.9 1.9"/>',
    "backward": '<path d="M2.4 5.4 8 2.3l5.6 3.1L8 8.5Z"/>'
                '<path d="M8 10.8v3.6"/><path d="m6.1 12.5 1.9 1.9 1.9-1.9"/>',
    # rotate: an object under a turning arc. The circular-arrow icons
    # this borrowed before (reset, reload) read as undo and refresh.
    "rotl": '<rect x="3.8" y="7.4" width="8.4" height="6.4" rx="1"/>'
            '<path d="M12.4 5.4A5 5 0 0 0 3.8 4.9"/>'
            '<path d="M3.4 2.2v2.9h2.9"/>',
    "rotr": '<rect x="3.8" y="7.4" width="8.4" height="6.4" rx="1"/>'
            '<path d="M3.6 5.4A5 5 0 0 1 12.2 4.9"/>'
            '<path d="M12.6 2.2v2.9H9.7"/>',
    # text block controls
    "outdent": '<path d="M7.8 3.8h5.6M7.8 8h5.6M7.8 12.2h5.6"/>'
               '<path d="M5.4 5.6 3 8l2.4 2.4"/>',
    "indent": '<path d="M7.8 3.8h5.6M7.8 8h5.6M7.8 12.2h5.6"/>'
              '<path d="m3 5.6 2.4 2.4L3 10.4"/>',
    "spacing": '<path d="M2.6 2.6h10.8M2.6 13.4h10.8"/>'
               '<path d="M8 4.9v6.2"/>'
               '<path d="M6.1 6.6 8 4.7l1.9 1.9"/>'
               '<path d="M6.1 9.4 8 11.3l1.9-1.9"/>',
    # line & shape: weight steps, dash styles, an elbowed route, a
    # half-filled square
    "weight": '<path d="M2.6 3.4h10.8" stroke-width="1"/>'
              '<path d="M2.6 7.7h10.8" stroke-width="2"/>'
              '<path d="M2.6 12.2h10.8" stroke-width="3.2"/>',
    "dashes": '<path d="M2.6 3.8h10.8"/>'
              '<path d="M2.6 8h10.8" stroke-dasharray="3 2.4"/>'
              '<path d="M2.6 12.2h10.8" stroke-dasharray="0 2.8"/>',
    "route": '<path d="M3.2 13.4V7.6a2.4 2.4 0 0 1 2.4-2.4h6.6"/>'
             '<path d="m9.8 2.8 2.4 2.4-2.4 2.4"/>',
    # a swatch book, and a page to be filled in
    "brandkit": '<rect x="2.4" y="2.6" width="5.4" height="10.8" rx="1.2"/>'
                '<path d="m7.8 5 2.8-1.5 3 8-5.8 2.1"/>'
                '<circle cx="5.1" cy="10.8" r=".8"/>',
    "template": '<rect x="2.4" y="3" width="11.2" height="10" rx="1.2" '
                'stroke-dasharray="2.2 1.8"/><path d="M8 5.8v4.4M5.8 8h4.4"/>',
    # two branches that become one
    "merge": '<path d="M3.8 2.6v10.8"/>'
             '<path d="M12.2 2.6v2a3.6 3.6 0 0 1-3.6 3.6H4.6"/>'
             '<path d="m7 5.8-2.4 2.4L7 10.6"/>',
    "fill": '<rect x="2.6" y="2.6" width="10.8" height="10.8" '
            'rx="1.4"/><path d="M12.4 6v5.6a.8.8 0 0 1-.8.8H6Z" '
            'fill="currentColor"/>',
    # animation builds: one by one (steps) / all at once (one bracket)
    "stagger": '<path d="M2.4 3.8h4.6"/><path d="M5.7 8h4.6"/>'
               '<path d="M9 12.2h4.6"/>',
    "together": '<path d="M4.6 2.6H2.8v10.8h1.8"/>'
                '<path d="M6.6 4.2h6.8M6.6 8h6.8M6.6 11.8h6.8"/>',
    # a circle with a bar through it: no animation
    "none": '<circle cx="8" cy="8" r="5.7"/><path d="M4 4l8 8"/>',
    # Appear: a box that is simply there, with the little rays of
    # something arriving all at once
    "appear": '<rect x="4.4" y="5.4" width="7.2" height="5.2" rx="1"/>'
              '<path d="M8 1.8v1.5M8 12.7v1.5M1.8 8h1.5M12.7 8h1.5"/>',
    # the three builds, each drawn as what it does to the thing:
    # solid giving way to dashed, an arrow coming up into it, and a
    # small one pushing its corners out
    "fade": '<path d="M2.8 3.2v9.6"/>'
            '<path d="M6.5 3.2v9.6" stroke-dasharray="3.4 1.7"/>'
            '<path d="M10.1 3.2v9.6" stroke-dasharray="1.7 2.3"/>'
            '<path d="M13.4 3.2v9.6" stroke-dasharray="0 3.1"/>',
    "rise": '<rect x="3.4" y="2.4" width="9.2" height="6" rx="1"/>'
            '<path d="M8 14.4v-3.6"/><path d="m6.1 12.6 1.9-1.8 1.9 1.8"/>',
    "zoom": '<rect x="5.2" y="5.2" width="5.6" height="5.6" rx=".9"/>'
            '<path d="M2.4 6V2.4h3.6"/><path d="M13.6 10v3.6H10"/>',
    # figure/image tools
    "crop": '<path d="M4.6 1.8v9.6h9.6"/><path d="M1.8 4.6h9.6v9.6"/>',
    "locate": '<circle cx="8" cy="8" r="4.2"/>'
              '<path d="M8 1.6v2.4M8 12v2.4M1.6 8H4M12 8h2.4"/>',
    "lock": '<rect x="3.2" y="7.2" width="9.6" height="6.6" rx="1.2"/>'
            '<path d="M5.4 7.2V5.1a2.6 2.6 0 0 1 5.2 0v2.1"/>'
            '<path d="M8 9.7v1.6"/>',
    # a second window in front of the first: Open in a new window
    "window": '<rect x="1.6" y="2.2" width="9.4" height="7.8" rx="1"/>'
              '<path d="M1.6 4.6h9.4"/><path d="M5 12.2v1a1 1 0 0 0 1 '
              '1h7.4a1 1 0 0 0 1-1V7a1 1 0 0 0-1-1H13"/>',
    "unlock": '<rect x="3.2" y="7.2" width="9.6" height="6.6" '
              'rx="1.2"/><path d="M5.4 7.2V5.1a2.6 2.6 0 0 1 5.1-.6"/>'
              '<path d="M8 9.7v1.6"/>',
    # an empty flip-book frame (dashed = nothing in it yet)
    "frame": '<rect x="2.4" y="3.2" width="11.2" height="9.6" rx="1" '
             'stroke-dasharray="2.7 2.3"/>',
    # document-wide actions in the thin top bar
    # a broken chain: untie. `link` on its own would say the opposite of
    # what the row does, and reusing a neighbour's glyph is a defect.
    "unlink": '<path d="M6.6 9.4a2.9 2.9 0 0 1 .3-3.8l1.6-1.6a2.9 2.9 '
              '0 0 1 4.1 4.1l-.9.9"/>'
              '<path d="M9.4 6.6a2.9 2.9 0 0 1-.3 3.8l-1.6 1.6a2.9 2.9 '
              '0 0 1-4.1-4.1l.9-.9"/>'
              '<path d="M2.4 2.4l11.2 11.2"/>',
    # links coming in: an arrow into a page, for what links to a note
    "backlink": '<path d="M9.4 2.6h3a1 1 0 0 1 1 1v8.8a1 1 0 0 1-1 1h-3"/>'
                '<path d="M2.4 8h7.4M7.2 5.3 9.9 8l-2.7 2.7"/>',
    # notes joined by their links: three dots and the lines
    "graph": '<circle cx="4" cy="4.4" r="1.8"/><circle cx="12" cy="5.8" r="1.8"/>'
             '<circle cx="7.2" cy="12" r="1.8"/>'
             '<path d="M5.8 4.7l4.4.8M10.9 7.3 8.2 10.5M4.7 6.1l1.7 4.1"/>',
    # a tag in the words: the sign it is typed with
    "hash": '<path d="M6.3 2.6 5.1 13.4M10.9 2.6 9.7 13.4M2.8 6h10.6'
            'M2.4 10h10.6"/>',
    # a note shown inside another: a page with a page in it
    "embed": '<rect x="1.8" y="2.2" width="12.4" height="11.6" rx="1.2"/>'
             '<path d="M4.2 4.8h7.6"/>'
             '<rect x="4.2" y="7" width="7.6" height="4.4" rx=".6"/>',
    # a picture with a line of words under it: a caption is a text box
    # that belongs to a figure, and neither `text` nor `image` says that
    "caption": '<rect x="2.2" y="2.4" width="11.6" height="7.2" rx="1"/>'
               '<path d="M2.2 12.2h8.4"/><path d="M2.2 14.2h5.6"/>',
    # a picture, said out loud: alt text is what is read instead of it,
    # which neither `caption` (words everyone reads) nor `eye` (hide and
    # show) says
    # a pattern fill, and one thing mixed with what is under it
    "pattern": '<rect x="2.2" y="2.2" width="11.6" height="11.6" rx="1"/>'
               '<path d="M2.6 8.4 8.4 2.6M2.6 13.4 13.4 2.6M7.6 13.4'
               ' 13.4 7.6"/>',
    "blend": '<circle cx="6.2" cy="8" r="4.2"/>'
             '<circle cx="9.8" cy="8" r="4.2"/>',
    # a picture, half of it brightened
    "picfix": '<rect x="2" y="3" width="12" height="10" rx="1.2"/>'
              '<path d="M8 3v10"/><path d="M9.6 5.4h2.6M9.6 8h2.6'
              'M9.6 10.6h2.6"/>',
    # Collections: a bookmark that takes something in, a stack of kept
    # cards, a note of your own, and moving a card up or down
    "collect": '<path d="M4.2 2.4h7.6v11.2L8 10.8l-3.8 2.8Z"/>'
               '<path d="M8 4.6v3.8M6.1 6.5h3.8"/>',
    "newcol": '<rect x="2.4" y="5.4" width="11.2" height="8.2" rx="1"/>'
              '<path d="M3.8 3.6h8.4M5.4 1.9h5.2"/>',
    "newnote": '<path d="M3 2.4h7.4l2.6 2.6v8.6H3Z"/>'
               '<path d="M5.4 7.2h5.2M5.4 9.8h3.4"/>',
    "up": '<path d="M8 13V3.4"/><path d="m4.2 7.2 3.8-3.8 3.8 3.8"/>',
    "down": '<path d="M8 3v9.6"/><path d="m4.2 8.8 3.8 3.8 3.8-3.8"/>',
    # the arrow beside code and its output that collapses and expands it,
    # as Jupyter's does; pointing down while it is open
    "chev": '<path d="m4 6 4 4 4-4"/>',
    # notes in columns, as a kanban board's
    "kanban": '<rect x="1.8" y="2.4" width="3.6" height="11.2" rx=".7"/>'
              '<rect x="6.2" y="2.4" width="3.6" height="7.2" rx=".7"/>'
              '<rect x="10.6" y="2.4" width="3.6" height="9.2" rx=".7"/>',
    # only some of them: a funnel
    "filter": '<path d="M2.2 3h11.6L9.4 8.2v4.6l-2.8 1.4V8.2Z"/>',
    # slides laid out in a grid
    "sorter": '<rect x="1.6" y="2.6" width="5.6" height="4.2" rx=".6"/>'
              '<rect x="8.8" y="2.6" width="5.6" height="4.2" rx=".6"/>'
              '<rect x="1.6" y="9.2" width="5.6" height="4.2" rx=".6"/>'
              '<rect x="8.8" y="9.2" width="5.6" height="4.2" rx=".6"/>',
    # slides one under the other, and the way you scroll them
    "scrollview": '<rect x="1.6" y="1.8" width="9.4" height="5.4" rx=".6"/>'
                  '<rect x="1.6" y="8.8" width="9.4" height="5.4" rx=".6"/>'
                  '<path d="M13.8 3.2v9.6M12.2 11.2l1.6 1.6 1.6-1.6"/>',
    # the same, side by side, and the thumbnails along the foot
    "scrollacross": '<rect x="1.6" y="2.2" width="5.6" height="6" rx=".6"/>'
                    '<rect x="8.8" y="2.2" width="5.6" height="6" rx=".6"/>'
                    '<path d="M3.2 12.4h9.6M11.2 10.8l1.6 1.6-1.6 1.6"/>',
    "thumbrail": '<rect x="1.8" y="1.8" width="12.4" height="7.6" rx=".8"/>'
                 '<rect x="1.8" y="11.4" width="3.4" height="2.8" rx=".4"/>'
                 '<rect x="6.3" y="11.4" width="3.4" height="2.8" rx=".4"/>'
                 '<rect x="10.8" y="11.4" width="3.4" height="2.8" rx=".4"/>',
    # a slide pushed in from the right, and one uncovered
    "push": '<rect x="6" y="3.6" width="8.6" height="8.8" rx="1"/>'
            '<path d="M1.4 8h6.2M5.2 5.6 7.6 8l-2.4 2.4"/>',
    "wipe": '<rect x="1.8" y="3.6" width="12.4" height="8.8" rx="1"/>'
            '<path d="M8 3.6v8.8M2.6 7.4 5.8 4.2M2.6 11.2l5-5"/>',
    # two letters and the room between them
    "charspace": '<path d="M1.8 9.4 4.2 3h.8l2.4 6.4M2.6 7.4h4"/>'
                 '<path d="M8.6 3l2.4 6.4h.8L14.2 3"/>'
                 '<path d="M2.2 12.8h11.6M4 11.2l-1.8 1.6L4 14.4"/>'
                 '<path d="m12 11.2 1.8 1.6-1.8 1.6"/>',
    # ...and a letter with its outline and its glow
    "textfx": '<path d="M3.2 13 7.4 3h1.2l4.2 10M4.8 9.4h6.4"/>'
              '<path d="M13.4 2v2.4M12.2 3.2h2.4M2.4 4.4v1.6M1.6 5.2h1.6"/>',
    # a line of words with a gap to fill in, and a sheet of a handout
    "blanks": '<path d="M2 4.2h12M2 8h3.4M10.8 8H14M2 11.8h7.6"/>'
              '<path d="M6 10.2h4.2" stroke-width="1.9"/>',
    "handout": '<rect x="3" y="1.6" width="10" height="12.8" rx="1"/>'
               '<rect x="5" y="3.8" width="3.4" height="2.4"/>'
               '<rect x="5" y="8.4" width="3.4" height="2.4"/>'
               '<path d="M9.8 4.4h1.6M9.8 6h1.6M9.8 9h1.6M9.8 10.6h1.6"/>',
    # a slide sliding in over another, one sliding off it, one opening
    # from the middle and one closing to it, and a fade whose middle is
    # black
    "cover": '<path d="M7 12.4H2.6a.8.8 0 0 1-.8-.8V4.4a.8.8 0 0 1 .8-.8H7"/>'
             '<rect x="7" y="2.2" width="7.4" height="11.6" rx=".8"/>'
             '<path d="M12.6 8H9M10.6 6.2 8.8 8l1.8 1.8"/>',
    "uncover": '<rect x="1.6" y="2.2" width="7.4" height="11.6" rx=".8"/>'
               '<path d="M9 3.6h4.4a.8.8 0 0 1 .8.8v7.2a.8.8 0 0 1-.8.8H9"/>'
               '<path d="M7 8H3.4M5.2 6.2 3.4 8l1.8 1.8"/>',
    "splitout": '<path d="M8 2.4v11.2"/>'
                '<path d="M6 8H1.8M3.8 5.8 1.6 8l2.2 2.2"/>'
                '<path d="M10 8h4.2M12.2 5.8 14.4 8l-2.2 2.2"/>',
    "splitin": '<path d="M8 2.4v11.2"/>'
               '<path d="M1.6 8h4.2M3.8 5.8 6 8l-2.2 2.2"/>'
               '<path d="M14.4 8h-4.2M12.2 5.8 10 8l2.2 2.2"/>',
    "fadeblack": '<rect x="1.8" y="3.2" width="12.4" height="9.6" rx=".8"/>'
                 '<path d="M6.4 3.4h3.2v9.2H6.4z" fill="currentColor"/>',
    # a box with its shadow down and to the right
    "shadow": '<rect x="2" y="2" width="9" height="9" rx="1"/>'
              '<path d="M13.6 5.2v8.4H5.2"/>',
    # a slide struck through: PowerPoint's Hide Slide
    "hideslide": '<rect x="2" y="3.4" width="12" height="9.2" rx="1"/>'
                 '<path d="M2.6 13.8 13.4 2.2"/>',
    "alttext": '<rect x="1.8" y="3.6" width="8.4" height="8.8" rx="1"/>'
               '<path d="m2.6 11.2 2.6-3 1.8 1.9 1.5-1.6 1.6 1.7"/>'
               '<path d="M11.8 6.3a2.4 2.4 0 0 1 0 3.4"/>'
               '<path d="M13.4 4.8a4.6 4.6 0 0 1 0 6.4"/>',
    "find": '<circle cx="7" cy="7" r="4.3"/>'
            '<path d="m10.2 10.2 3.6 3.6"/>',
    "undo": '<path d="M3 6.2h7.2a3.3 3.3 0 0 1 0 6.6H6.6"/>'
            '<path d="M5.8 3.4 3 6.2 5.8 9"/>',
    "redo": '<path d="M13 6.2H5.8a3.3 3.3 0 0 0 0 6.6h3.6"/>'
            '<path d="M10.2 3.4 13 6.2 10.2 9"/>',
    # a five-pointed star: one of the marks you can put on a cell
    "star": '<path d="m8 2.2 1.8 3.7 4 .6-2.9 2.8.7 4L8 11.4l-3.6 1.9'
            ' .7-4-2.9-2.8 4-.6Z"/>',
    # a hooked back-arrow: leave the editor / stop presenting
    "return": '<path d="M13.2 3.6v2.6a3 3 0 0 1-3 3H3.4"/>'
              '<path d="M6.2 6.3 3.3 9.2l2.9 2.9"/>',
    # the reset arc wearing clock hands: automatic version history
    "clock": '<circle cx="8" cy="8" r="6"/>'
             '<path d="M8 4.6V8l2.4 1.5"/>',
    "history": '<path d="M2.6 8a5.4 5.4 0 1 0 1.6-3.8"/>'
               '<path d="M2.4 2.2v3.1h3.1"/>'
               '<path d="M8 5.2V8l2.2 1.3"/>',
    # a chain: open from a URL
    "link": '<path d="M6.9 9.1a2.9 2.9 0 0 1 0-4.1l1.6-1.6a2.9 2.9 0 0 '
            '1 4.1 4.1l-.9.9"/>'
            '<path d="M9.1 6.9a2.9 2.9 0 0 1 0 4.1l-1.6 1.6a2.9 2.9 0 '
            '0 1-4.1-4.1l.9-.9"/>',
    # a bound book with a ribbon: a whole repository
    # Export view: an arrow leaving a page
    "export": '<path d="M9.4 2.4H3.4v11.2h9.2V8.4"/>'
              '<path d="M8 8.6 14 2.6M10.4 2.4H14v3.6"/>',
    # a project's files (into it, out of it, gone) and its references, as
    # a pair of quotation marks
    "upload": '<path d="M8 10.6V2.6M4.8 5.6 8 2.4l3.2 3.2"/>'
              '<path d="M2.4 10.4v2.4a1 1 0 0 0 1 1h9.2a1 1 0 0 0 1-1v-2.4"/>',
    "download": '<path d="M8 2.4v8M4.8 7.6 8 10.8l3.2-3.2"/>'
                '<path d="M2.4 10.4v2.4a1 1 0 0 0 1 1h9.2a1 1 0 0 0 1-1v-2.4"/>',
    "trash": '<path d="M2.6 4.2h10.8M6.2 4.2V2.6h3.6v1.6"/>'
             '<path d="M3.8 4.2l.7 9.2h7l.7-9.2M6.6 6.6v4.6M9.4 6.6v4.6"/>',
    "quote": '<path d="M3 7.4h3v4H3zM3 7.4c0-2 .8-3.2 2.6-3.8"/>'
             '<path d="M9.6 7.4h3v4h-3zM9.6 7.4c0-2 .8-3.2 2.6-3.8"/>',
    "repo": '<path d="M3.2 12.4V3.2a1 1 0 0 1 1-1h8.6v9.2"/>'
            '<path d="M12.8 11.4H4.2a1 1 0 0 0 0 2h2.4"/>'
            '<path d="M8.6 12.4v2.2l1.2-.9 1.2.9v-2.2"/>',
}


def icon_svg(key: str) -> str:
    """One icon's finished markup — the one wrapper every consumer gets.

    ``icons()`` (template tokens), :mod:`junoview.render.items` (card
    chrome built in Python) and :func:`icons_map` (the runtime-JS map)
    all come through here, so the ``.bic`` class, the viewBox and the
    aria attributes cannot drift apart between build-time and runtime
    icons. Unknown keys are loud for the same reason they are in
    ``icons()``.
    """
    body = _ICON_PATHS.get(key)
    if body is None:
        raise ValueError(
            "unknown icon token <i data-ic=\"" + key
            + "\"></i> — add it to _ICON_PATHS in branding.py")
    return ('<svg class="bic" viewBox="0 0 16 16" aria-hidden="true" '
            'focusable="false">' + body + '</svg>')


def icons_map() -> dict[str, str]:
    """Every icon's finished markup, keyed by name — for runtime DOM."""
    return {k: icon_svg(k) for k in _ICON_PATHS}


@functools.cache
def icons_js() -> str:
    """A script-block body defining ``window.SemIcons``.

    page.py injects this before app.js/deck.js run, so DOM built at
    runtime stamps the same artwork the templates got at build time —
    no path data is ever copied into a .js file. ``</`` is escaped so no
    icon could ever close the inline <script> early.

    Cached: the table is Python constants, so it cannot change while
    the process runs, and one object per process is what lets the app
    serve it as a content-hashed file without rehashing it per page.
    """
    return ("window.SemIcons="
            + json.dumps(icons_map(), ensure_ascii=False,
                         sort_keys=True).replace("</", "<\\/")
            + ";")


def icons(markup: str) -> str:
    """Swap every ``<i data-ic="key"></i>`` token for its inline SVG.

    Failures here are loud, so a bad token cannot reach the page silently:

    * the pattern accepts keys with digits (``theme2``), so a raw token
      never goes to the page as an inert element;
    * an unknown key stops the build and names the key, instead of
      deleting the icon;
    * a token wrapped across two lines is still found. The final guard
      asks whether any element is left carrying a data-ic, however it is
      spelt.
    """
    def sub(m: re.Match) -> str:
        return icon_svg(m.group(1))
    out = re.sub(r'<i data-ic="([a-z][a-z0-9-]*)"></i>', sub, markup)
    leftover = re.search(r'<i\b[^>]*?\bdata-ic\s*=\s*"([^"]*)"', out)
    if leftover:
        raise ValueError(
            "icon token for key \"" + leftover.group(1) + "\" survived "
            "substitution — it must be written EXACTLY "
            "'<i data-ic=\"key\"></i>' on ONE line, with keys "
            "[a-z][a-z0-9-]*. A token split across lines renders as an "
            "inert <i> and the button silently has no icon.")
    return out


LOGO_SVG = (
    '<svg class="jv-logo" viewBox="0 0 200 200" '
    'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Junoview">'
    '<g stroke="#1D9E75" stroke-width="2.5" stroke-linecap="round" '
    'opacity="0.8">'
    '<line x1="169.55" y1="118.64" x2="186.93" y2="123.29"/>'
    '<line x1="150.91" y1="150.91" x2="163.64" y2="163.64"/>'
    '<line x1="118.64" y1="169.55" x2="123.29" y2="186.93"/>'
    '<line x1="81.36" y1="169.55" x2="76.71" y2="186.93"/>'
    '<line x1="49.09" y1="150.91" x2="36.36" y2="163.64"/>'
    '<line x1="30.45" y1="118.64" x2="13.07" y2="123.29"/>'
    '<line x1="30.45" y1="81.36" x2="13.07" y2="76.71"/>'
    '<line x1="49.09" y1="49.09" x2="36.36" y2="36.36"/>'
    '<line x1="81.36" y1="30.45" x2="76.71" y2="13.07"/>'
    '<line x1="118.64" y1="30.45" x2="123.29" y2="13.07"/>'
    '<line x1="150.91" y1="49.09" x2="163.64" y2="36.36"/>'
    '<line x1="169.55" y1="81.36" x2="186.93" y2="76.71"/>'
    '</g>'
    '<circle cx="100" cy="100" r="66" fill="#0F6E56"/>'
    '<circle cx="100" cy="100" r="66" fill="none" stroke="#EF9F27" '
    'stroke-width="3.5"/>'
    '<circle cx="100" cy="100" r="42" fill="#185FA5"/>'
    '<circle cx="100" cy="100" r="18" fill="#04342C"/>'
    '<circle cx="100" cy="12" r="7.5" fill="#EF9F27"/>'
    '<circle cx="176.21" cy="144" r="7.5" fill="#EF9F27"/>'
    '<circle cx="23.79" cy="144" r="7.5" fill="#EF9F27"/>'
    '</svg>'
)


FAVICON = "data:image/svg+xml," + urllib.parse.quote(LOGO_SVG)
