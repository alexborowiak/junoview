# Presentations: slide decks and posters

[← back to the README](README.md)

Junoview presentations combine a general slide and poster editor with content
that remains connected to the notebooks that produced it. A deck can also be
created without a notebook, imported from PowerPoint, exported for presenting
elsewhere, or edited from Python.

Nothing in Present mode executes notebook code. Junoview reads the outputs
already stored in the source documents.

## Contents

- [Create a presentation](#create-a-presentation)
- [Add content](#add-content)
- [Lay out and style slides](#lay-out-and-style-slides)
- [Find and fix inconsistency](#find-and-fix-inconsistency)
- [Keep figures connected to notebooks](#keep-figures-connected-to-notebooks)
- [Animate a slide](#animate-a-slide)
- [Organise the talk](#organise-the-talk)
- [Present and rehearse](#present-and-rehearse)
- [Make a conference poster](#make-a-conference-poster)
- [Review and recover](#review-and-recover)
- [Save, share, import and export](#save-share-import-and-export)
- [Edit a deck from Python](#edit-a-deck-from-python)
- [Useful shortcuts](#useful-shortcuts)

## Create a presentation

Use **File → New → Presentation** to start with a blank presentation. A
presentation opens directly in the slide editor.

There are three other useful starting points:

- **Create slides** beside **Present** in a notebook creates a new presentation
  from the whole notebook, the current section, or pinned and labelled cells.
  Section headings become slide headings and the markdown and figures beneath
  them become slide content. The existing presentation is never overwritten.
- **File → Open** opens a PowerPoint `.pptx` file as a new presentation.
  Text, shapes, pictures, tables, charts, notes, sections, links and builds are
  imported where possible. Junoview lists anything it could not translate
  before opening the deck and never changes the original file.
- Opening a saved `.junoview` file restores a presentation without requiring
  the original notebook to be open.

Add a slide and choose a starting layout: full, halves, rows, quarters, a
title slide, or a blank canvas. Layouts are starting arrangements, not rigid
containers; every object remains movable and resizable.

## Add content

### From a notebook

Choose **From notebook** on the Insert tab, place the empty frame, and then
click the card that should fill it. A frame can contain a figure, markdown,
code or another rendered notebook card. Use **Replace** to point it at a
different card later.

The notebook picker can use any open tab. One slide can therefore compare a
figure from `part1.ipynb` with a figure from `part2.ipynb`, and one deck can
draw from an entire project. Frames identify their source when more than one
document is involved.

### Ordinary slide objects

The editor also provides:

- text boxes, titles, headings, captions, markdown and LaTeX equations;
- rectangles, ellipses, stars, clouds and other shapes;
- straight, curved and elbowed lines with independently styled ends;
- images, tables, charts, freehand drawing, audio and video;
- groups, flip books and reusable components.

Drop or paste an image directly onto the page. Images retain their full-size
originals: cropping changes the view rather than cutting away pixels, so a
cropped export still uses the original resolution. **Change the picture**, on a
picture's right-click menu, puts another in its place with the same width,
frame, caption, link and animations.

Text boxes support ordinary rich text, bullets and numbering. As in
PowerPoint, a bullet belongs to a paragraph: List, Numbered, Tab and
Shift+Tab (or Indent and Outdent) act on the paragraph(s) you are typing in,
and with the box selected on every paragraph in it; **Paragraph ▾ > Box
indent** is the one control that moves the whole box. Type LaTeX
between `$...$` or `$$...$$`, or use the equation editor and its symbol
palette. Equations are baked into standalone HTML and PDF exports, so those
files do not need a network connection to display the maths.

Audio and video can be trimmed, looped, muted and given a poster frame. Media
is stored with self-contained saves and can play in Present mode, standalone
HTML and compatible PowerPoint exports.

## Lay out and style slides

Dragging snaps to the page, other objects, the grid, guides and equal gaps.
Select several objects to align their edges or centres and to distribute them
with equal spacing. **Tidy page** reports almost-aligned edges, almost-equal
gaps and accidental duplicates; it never moves anything until you accept a
specific fix.

**Spacing** on the Design tab makes the gaps between things small (Tight), even
(Normal) or wide (Airy). The layout is kept: the heading stays where it is,
columns stay columns, captions stay with their figures and arrows with what
they join. Pictures change size only when the slide is full. Things that lie
on top of each other are put in rows first.

Three matching tools handle repeated layouts:

- **Match slide** makes the current slide follow another slide's geometry and
  appearance while keeping its own words and figures. Click the command and
  then the model slide's thumbnail.
- **Copy layout** sends the current slide's arrangement to several slides in
  one operation.
- **Arrange these like a group you click** transfers the pattern of a row or
  column to selected objects. Their content and colour stay unchanged.

Use **Copy this look to the next object** or **Copy the next object’s look to
this** when only appearance should travel. Find and replace can change text
or selected formatting across one slide or the whole presentation.

### Styles and reusable design

Named text styles give titles, headings, body text and captions a shared
definition. The deck also carries shared colours, page colours, corner radius
and spacing values. Objects using those values follow a later deck-wide
change instead of keeping disconnected copies.

A component is a linked arrangement such as a figure and caption, a callout,
or a footer block. Reusing the component carries its geometry and appearance;
each instance keeps its own words and figure. An instance can be detached when
it should stop following the others.

Pin an object to a corner or edge when it should retain that relationship as
the page changes shape. Pinning changes what happens on the next resize; it
does not move the object immediately.

The always-visible **Ribbon layouts** control changes how the editor's tools
are arranged. It does not change the current slide. Right-click the ribbon to
hide or reorder individual controls within the chosen arrangement.

## Find and fix inconsistency

Open **Home → Style system → Check consistency** to find things that look as
though they should agree but do not. The check can report:

- a Heading 1, title or other named text box changed by hand after its style
  was applied;
- one heading or text band with a different size, typeface, colour, alignment
  or spacing from the others;
- headings that change width or jump sideways between slides;
- a box a few millimetres away from where the rest of its style sits;
- figure frames with inconsistent size or content zoom;
- different typefaces inside vector SVG figures.

The results are grouped and counted so the exception is visible in context.
Nothing changes automatically: each finding has its own proposed fix, and the
fix is undoable. PNG files do not contain a readable font name, so figure-font
checking applies only to vector figures.

This complements **Match slide**. Consistency checking finds a stray heading
in an otherwise coherent deck; matching deliberately makes one slide take the
arrangement and appearance of a known-good slide.

### See where the text sits

**Placement**, in the Style system, draws every box of one style over a single
page, from all the slides. Boxes in the same spot count as one place, numbered
on the page and in the list beside it. Choose the place to keep and press
**Move … to place 1** to bring the others to it, or drag a place, or type its
millimetres, to move its boxes on every slide at once. Locked boxes stay where
they are, and so does a box that sits beside another on the same slide, such
as the second of two columns. **Individual boxes** shows the same boxes one to
a row, each with its words, place, size and font to type over.

Right-click a text box and choose **Text box → Compare places on other
slides** to open Placement at that box.

## Keep figures connected to notebooks

Every notebook frame records the notebook and stable cell id it came from. A
`#| id:` is the strongest anchor because it survives reordering and copying a
cell between notebooks; otherwise Junoview uses the notebook's built-in cell
id.

Right-click a frame and choose **Where the figure came from** to see:

- the source notebook and cell;
- the cells in the figure's lineage, with links back to them;
- the full plot trace;
- whether the open notebook has changed since the deck's saved copy.

When the notebook has moved on, **Take the notebook's version of this figure**
refreshes the content. Position, size and crop belong to the frame, so they do
not change. Junoview does not run the notebook; re-run it in Jupyter first and
then refresh the stored output.

### Captions, numbering and references

Select a figure and a text box and choose **Attach as caption**.
The caption then moves with the figure and follows its width while remaining
an ordinary editable text box.

A tied caption can contain `{fig}`. References elsewhere can point to the same
figure. Numbers are calculated from the deck's current reading order rather
than stored, so reordering slides updates every caption and “see Figure …”
reference. A reference to a deleted figure says that the target is missing
instead of showing a plausible but incorrect number.

### Saved copies

Self-contained saves include rendered copies of placed notebook cards. If the
source notebook is closed or unavailable on another computer, the saved copy
still presents. When the live notebook is open it remains the source of truth,
and the next save refreshes the stored copy. **Check** reports frames relying
on saved copies and frames that would be blank because no copy exists.

## Animate a slide

The Animation tab says how each object arrives, on which click, and how it
leaves. A text box can arrive as a whole, by bullet or by sentence;
**Highlight** keeps all the text visible and emphasises the current step.

**Preview** plays the slide where it is, as the show will. With something
selected it plays only the clicks on which that does something, and otherwise
all of them. Press it again, or the slide, or Esc, to stop.

### How things arrive and leave

Select something and pick an effect in **Add animation**. The arrow at the end
of the gallery opens all of them: point at one to see it play on the slide,
press it to use it.

| | Coming in | Going out |
| --- | --- | --- |
| Plain | Appear, Fade, Float in, Grow, Fly in | At once, Fade, Float away, Shrink, Fly out |
| Uncover | Wipe, Draw, Split open, Circle, Clock | Wipe away, Rub out, Close up, Circle, Clock |
| Lively | Pop, Drop in, Swing in, Spin in, Roll in, Flip, Page turn | Pop, Fall off, Come loose, Spin out, Roll out, Flip, Page turn |
| Special | Blur in, Flicker on, From dust, Assemble | Blur away, Flicker out, To dust, Shatter |
| Words and numbers | Typewriter, Decode, Count up | Backspace, Scramble, Count down |

- **Direction** and **Duration** are beside the gallery, for the effects that
  have them: Fly in from any side or corner, Page turn on any edge.
- **Draw** draws an arrow, a shape or a chart's lines and writes words out as
  if by hand. **Count up** runs the numbers in a text box up to what they are.
- **Disappear** has the object leave on a click. The arrow beside it has how it
  goes and when: on its own click, some seconds after what is before it, or
  when something else arrives, which is how one picture replaces another.
- Going back a click shows the slide as it was, and plays nothing.
- With your computer set to reduce motion, everything is there, or gone, at
  once.

They play in the show, the presenter's window, the Story, the scrolling page
and a Standalone HTML file. A `.pptx` has PowerPoint's own effect for each, with
its direction and length, and a `.pptx` you import brings its own in the same
way. PowerPoint has nothing like Draw, Blur in, From dust, Assemble, Decode
or Count up: those go as the nearest it has, and the export says so.

### Point something out

Select what you are going to talk about and press **Animation > Point out** (it
is in the right-click menu, in the Animation panel, and in the bar over
highlighted words). Point at a tile to see it on the slide, press it to use it.
It comes on a click of its own.

| | |
| --- | --- |
| Draw on the object | Circle, Underline, Highlight, Box, Arrow, Bracket, Look here, Tick, Wrong, Strike out, Cross out, Scribble out |
| Light up or zoom in | Shine, Glow, Blur the rest, Zoom in, Magnify |
| Move the object | Pulse, Grow, Wobble, Shake, Jump, Spin, Flip over, Blink, Heartbeat, Jelly, Ta-da, Swing, Toss, Dim |

- **Just a part…** takes you to the slide to pick one: press a word, a
  cell, a bar, a symbol of an equation or a line of code, or drag over several.
  In anything else, drag round what you mean. With words highlighted or cells
  picked before you press Point out, it is those.
- **When** is on its own click, with something else, some seconds after what is
  before it, or from the start. **Stays** is to the end of the slide, until the
  next click, or for a number of clicks. A mark has a colour and a thickness,
  and an arrow, a bracket or a tick a side to be on.
- Press another tile to change it, or **Another** to have one more on the next
  click. **Play** shows it again and **Remove** takes it off.
- A mark is a drawing that is on something. It moves, turns and grows with it,
  stays on its words while you type round them, and is copied, hidden and
  deleted with it. Drag it for another place on the same thing, or double-click
  it for its settings.

They are in the Animation panel's order with everything else, and in the show,
the presenter's window, the scrolling page and a Standalone HTML file. A PDF
with a page for each click has a page for each. In a `.pptx` a mark is a
drawing that wipes in, and a move is PowerPoint's own; a zoom, a glow or a
larger copy is not, and the export says so.

### Animated drawings

**Insert > Animated drawing** opens a gallery of more than thirty things that
move by themselves: a circle that draws a wave, Fourier circles, a gas in a
box, a double pendulum, a sort, samples piling up into a bell curve, a random
walk, a network that lights up, falling snow, a countdown. Point at one to see
it play, press it, and it is on the slide.

There it is a picture. Move it, size it, copy it, give it an entrance or a
motion path. Its pane has what can be changed about it as sliders, and how it
plays: how many seconds, over and over or a number of times, there and back,
from when it appears or from a click. **Fill the slide** makes it the slide's
background.

Each is a few lines of JavaScript or Python, under **Its code**, and any of
them can be changed or written from nothing:

```python
from math import pi, sin

turns = 2             # 1 to 4, waves in view
color = "accent"      # colour, the colour of the wave

def draw(t):
    # t goes from 0 to 1
    view(0, 10, -2, 2)
    xs = [10 * t * i / 100 for i in range(101)]
    path(xs, [sin(turns * pi * x / 5) for x in xs], line=color, width=4)
    dot(xs[-1], sin(turns * pi * xs[-1] / 5), size=14, fill=color)
```

- A line at the start of the code with a comment that says what the value may
  be is a control in the pane: `# 1 to 4, waves in view` a slider,
  `# on or off, leave a trail` a tick, `# heart | star, what it draws` a menu,
  `# colour, the colour of the wave` a colour, `# words, under it` a box to type in.
- `accent`, `ink`, `page`, `quiet` and the chart colours `c1` to `c6` are the
  presentation's own, so the drawing changes with its theme and is right on a
  dark slide. `blue`, `#ff8800` and `mix('blue', 'red', 0.3)` are what they
  say.
- `wait(0.5)` has the show stop halfway until the next click. A drawing with
  three of them takes three clicks, each on the slide's click order.
- What it can draw with is listed under the code: circles, lines, arrows,
  paths, areas, text, grids of colour, the axes of a graph, and points in
  space.

The code runs when you press Run or move a slider, in the sealed-off place
code boxes run, and what it drew is kept. That is what plays: in the show, the
presenter's window, the scrolling page and an exported web page, on computers
with no Python and without running anybody's code. A PDF shows one moment of it
(**Use this moment as the picture** picks which) or a page for each click. A
`.pptx` gets a GIF, and **Save as GIF** gives you one for anywhere else.

### Sliders on the slide

Tick a setting under **Sliders on the slide**, in a drawing's pane, and the
slide has a slider for it under the drawing. Drag it while presenting and the
drawing changes in front of everyone. It does in the presenter's window too,
on a drawing that has been enlarged, and for people who follow along through a
live share.

A code box that runs can have them as well. Select it, press **Code > Sliders**
and tick the values: a number is a slider from one value to another, words are
a menu of the choices you type, and `True` or `False` is a tick. Move one and
the code runs again with that value, then the code further down the slide that
uses it.

- While presenting, the file stays as it is: when the show ends, the drawing
  and the code are as you made them. In the editor a slider changes the value
  in the code, and Undo takes it back.
- A line whose comment says what the value may be, `# 0.5 to 6 step 0.5,
  frequency`, has its range and its name from there.
- JavaScript follows the slider as it moves. Python and R do when the code is
  quick, and otherwise run when you let go. Their first run takes a few
  seconds, so a show starts them before the slide with the sliders comes up.
- In a print, a PDF, a `.pptx` and an exported web page the drawing and the
  code are as you made them, with no sliders.

### Moves

**Animation > Moves** makes what you select bounce, swing, roll, fall or fly
apart. Select one object or several and pick a move; each one plays in the
gallery as you look at it.

| For | Moves |
| --- | --- |
| going about the slide | Bounce, Roll, Orbit, Figure of eight, Bump about, Random walk |
| staying on the spot | Pulse, Grow, Wobble, Shake, Jump, Spin, Flip over, Blink, Heartbeat, Jelly, Ta-da, Swing, Toss, Dim |
| coming in | Drop in, Spring up, Swoop in, Spiral in, Like a leaf |
| going away | Throw away, Come loose, Lift off, Down the drain |
| several objects together | Wave, Change places, Shuffle, Line up, Merry-go-round, Planets, Newton's cradle, Dominoes, Come together, Deal them out, Fly apart |

- What can be changed about a move is a slider in the pane: how high, how far,
  how many times. The line on the slide shows where it will go as you drag.
  **Play** plays it on the slide, and the slider beside Play stops it at any
  moment.
- Under **Timing** are when it starts, its seconds, how many times, and
  there and back. With several objects, **Gap between objects** sets them off
  in turn.
- **Then another move** adds one on the click after, from where this one leaves
  the object. **Change…** puts another in its place, and **Remove the move**
  leaves the object where it is on the slide.
- A move that comes in is the object's entrance: the object is not there until
  its click. One that goes away leaves it off the slide or out of sight.
- Objects given a move together stay together: select any one of them, and what
  you change is changed for all of them.

A move is on a click, in the Animation panel's order with everything else. It
plays in the show, the presenter's window, the scrolling page and a Standalone
HTML file. In a `.pptx` it plays as it does here, turns, sizes and fades
too: Pulse, Grow, Spin, Wobble, Blink and Dim are PowerPoint's own emphasis
effects of that kind, and the rest are there as Custom. PowerPoint's Pulse,
Grow/Shrink, Spin, Teeter, Blink and Transparency come in as moves in turn.

### A move of your own

Every move is a few lines of JavaScript or Python, under **Its code**. Change
them, or press **Write your own** in the gallery:

```python
from math import exp, pi, sin

def frame(t, o):
    # t goes from 0 to 1; x and y are percent of the slide
    return dict(x=40 * t, y=-20 * sin(3 * pi * t) * exp(-2 * t), turn=360 * t)
```

In JavaScript it is `function frame(t, o) { return { x: 40 * t }; }`. Return
any of:

| Key | What it is | When left out |
| --- | --- | --- |
| `x`, `y` | percent of the slide, from the object's own place | 0 |
| `turn` | degrees, clockwise | 0 |
| `scale`, or `scaleX` and `scaleY` | times its own size | 1 |
| `opacity` | 0 to 1 | 1 |

`o` says what the function may need to know: `o.i` and `o.n` (which of the
objects this is, counted from the left, and how many), `o.x`, `o.y`, `o.w` and
`o.h` (its box, percent of the slide), `o.all` (every one's box), `o.time` and
`o.dur` (seconds) and `o.aspect` (the slide's width over its height).

A line at the start with a comment that says what the value may be is a slider
in the pane, as in a drawing: `high = 25  # 5 to 80, how high`.

Run works the movement out once, in the same sealed-off place code boxes run,
and keeps it with the object. Presenting plays what was kept, so it needs no
Python and runs nobody's code, and a random movement is the same every time.
Run it again after moving an object whose code reads its place.

### Turn one thing into another

On a click, a chart, an equation, a shape or a text box can turn into something
else. Bars become the points of a line, a symbol goes from one side of an
equation to the other, a square flows into a star, and words that two sentences
share go from their old place to their new one.

Select one thing and press **Animation > Turn into** (it is in its right-click
menu and in the Animation panel too), then **Pick a way**. Every way plays on
the thing you have selected, so you see what you will get before you pick it.

| For | Ways |
| --- | --- |
| a chart, with your numbers | Grow from nothing, One by one, Highlight each, One series at a time, Put in order, Race, Against the average, What if, Add it up, Side by side, stacked, shares, Change since the start, Into their average, Smooth it out, Fit a line, Then the error bars, Zoom in, Change type |
| a chart, from a formula | Turn a dial, Waves add up, A bell curve spreads, Correlation, Samples pile up, Random walks, An outbreak |
| an equation you have | Write it out, Light up each part, Follow each letter, Say what each part is, Put numbers in, Swap the sides, The same to both sides |
| an equation to start from | Line by line, Solve a quadratic, Multiply out, Pythagoras, A derivative, Euler's identity, One more term, Closer and closer, A fraction without end, Turn a matrix |
| a shape you have | Other shapes, Grow from nothing, Progress bar, Fill like a pie, Change colour, Count down, Say one thing, then another, Turn it over, Come to the front |
| a shape, from a formula | More and more sides, Between a square and a circle, Points grow out of it, Blob, Gear, Flower, Snowflake, Flag in the wind |
| a text box | Say something else, Change the last word, Count up, Fall into place, Rearrange the letters, Decode, Come to the front |

- What can be changed about a way is a slider, a list or a colour in the pane,
  and its steps follow as you drag.
- **Steps** has a small picture of each step. Press one to see it on the slide,
  or **Play** to see them all. Taking hold of something on the slide stops it.
- The step that is lit can go earlier or later, be copied or taken out, start
  on a click or by itself so many seconds after the one before, and take as
  long as you say. **All steps like this** gives the others its timing.
- **Change…** puts another way in its place, and **Remove the steps** leaves
  the thing as it is by itself.

You can make the steps by hand, too, or change the ones you picked:

- **A chart, a shape or a text box:** **Add a step** is a step that is the same
  as the one before it. Change what is on the slide while it is lit, with
  whatever you would change it with: drag it, turn it, recolour it, write other
  words, press **Another shape**, or press **Change the look** for a chart's
  type, numbers, title and axes.
- **An equation:** its steps are lines of LaTeX, one under another. Press Enter
  to write the next: it begins as a copy of the line before, picked whole, so
  type another or press an arrow key and change it. A derivation pasted in
  becomes a step for each of its lines. **Equation editor** opens the line on
  the slide in the usual editor.

A step keeps only what is different in it, so a number put right in the first
chart is right in all of them. **Same place in every step** puts all of them
where the one on the slide is.

Steps play in the show, the presenter's window, the Story, the scrolling page
and a Standalone HTML file. A PDF has the last step, or every one of them with
*A page for each click*, and a saved video has the last. PowerPoint cannot turn
one thing into another: it gets an object for each step, one replacing the other
on the click, and the export says so. A starboard and a logbook have no clicks,
so there each thing is as it arrives.

### Steps written as code

Every way is a few lines of JavaScript or Python, under **Its code**. Change
them, or press **Write your own** in the gallery. **Write as code** turns
steps made by hand into code to go on from.

```python
def steps(chart):
    # how it arrives, and then what it is after each click
    return [
        chart,
        dict(type="line"),
        [dict(ylim=[0, top]) for top in (40, 60, 80)],
    ]
```

In JavaScript it is `function steps(chart) { return [chart, { type: 'line' }]; }`.
The list it returns is what the thing goes through: how it arrives, and then one
for each click. A list inside the list plays through on one click, so a curve
can build up or a value can sweep. The first in the list may be such a run too:
it plays by itself as the slide comes up. Each says only what is different from
the one before it.

A line at the start with a comment that says what the value may be is a slider
in the pane, as in a drawing or a move:

```python
top = 80         # 10 to 200, the highest value
kind = "line"    # line | area | bar, turns into
hue = "warm"     # colour, of the bar that is lit
```

A chart has any of:

| Key | What it is |
| --- | --- |
| `type` | `bar`, `hbar`, `line`, `area`, `scatter`, `pie`, `doughnut`, `hist`, `box` or `waterfall` |
| `x`, `y` | the categories, and the numbers: a list, or one for each series by its name. A series that `y` leaves out is hidden, and `None` or `null` is a gap in a line |
| `title`, `xlabel`, `ylabel` | words |
| `xlim`, `ylim` | the lowest and the highest, such as `[0, 10]` |
| `xlog`, `ylog`, `labels` | true or false |
| `stack` | true, or `"percent"` |
| `legend` | `"top"`, `"right"`, `"bottom"`, `"left"`, `"inside"` or false |
| `colors` | a colour, or `{name: colour}`. The name of a series colours all of it, and the name of a category the bar, point or slice there |
| `hide` | the names of the series not to draw |
| `trend` | the names of the series with a straight line through them, or true for all |
| `over` | the names of the series drawn as a line over the bars |
| `errors` | `{name: numbers}`: how far each error bar reaches, or one number for all of them |
| `band` | `{name: [lowest, highest]}`: a band behind the line, each a list of numbers |
| `bins` | how many, on a histogram |
| `seconds` | how long the change takes |
| `after` | seconds it waits, to come with no click |

`chart` is the chart as it was before any of this, with the same keys, so
`chart.y` has its numbers to work from. It has two more that are only to read:
`chart.yaxis` is what the values are read against now, for a `ylim` that keeps
the axis still, and `chart.palette` the presentation's colours for charts.

An equation's function is given its LaTeX and returns LaTeX:

```python
def steps(eq):
    def halves(n):
        terms = [r"\frac{1}{%d}" % 2**k for k in range(1, n + 1)]
        return " + ".join(["1", *terms]) + f" = {2 - 0.5**n:g}"

    # how it arrives, and then one for each click
    return [
        halves(1),
        halves(2),
        [halves(n) for n in (3, 4, 5)],
        r"\sum_{k=0}^{\infty} \frac{1}{2^k} = 2",
    ]
```

The `r` keeps Python's hands off the backslashes; in JavaScript it is
``String.raw`...` ``. In Python an equation can also be anything a notebook shows
as LaTeX, such as one made with SymPy, returned as it is.

A shape's is given the shape, and a text box's the box:

```python
from math import cos, pi, sin

def steps(shape):
    def star(n, deep):
        # n points, as fractions of the shape's box
        turn = [pi * i / n for i in range(2 * n)]
        far = [0.5 - deep * (i % 2) for i in range(2 * n)]
        return [[0.5 + r * sin(a), 0.5 - r * cos(a)]
                for r, a in zip(far, turn)]

    return [
        shape,
        dict(type="circle", fill="warm"),
        [dict(points=star(n, 0.2), turn=6 * n) for n in range(5, 13)],
        dict(type="right arrow", x=shape["x"] + 30, turn=0, text="Next"),
    ]
```

| Key | For | What it is |
| --- | --- | --- |
| `tex` | equation | its LaTeX; LaTeX by itself is `{tex: ...}` |
| `type` | shape | the name of a shape in the gallery, such as `"circle"`, `"star"` or `"right arrow"` |
| `points` | shape | an outline of its own: three or more `[x, y]`, from `[0, 0]` at the top left of its box to `[1, 1]`, or a list of such outlines, one inside another for a hole |
| `fill`, `line` | shape, text box | colours, or `None` or `null` for none |
| `weight` | shape, text box | its line's, in points |
| `text` | shape, text box | the words in it; for a text box, words by themselves are `{text: ...}` |
| `size`, `color` | equation, shape, text box | the size in points and the colour, of the equation or of the words |
| `x`, `y`, `w` | equation, shape, text box | percent of the slide |
| `h` | shape | percent of the slide |
| `turn` | equation, shape, text box | degrees, clockwise |
| `opacity` | equation, shape, text box | 0 to 1 |
| `seconds` | equation, shape, text box | how long the change takes |
| `after` | equation, shape, text box | seconds it waits, to come with no click |

A colour is one CSS knows, or one of the presentation's own, which follow its
theme: `"accent"`, `"warm"`, `"lift"`, `"calm"`, `"quiet"`, `"ink"`,
`"heading"`, `"surface"`, `"line"` or `"page"`.

What the presentation's code boxes have made is there by name, and Python can
read the data folder. The code is not given the variables of a notebook, because
Junoview does not run notebooks: a chart made from a notebook's table has that
table's numbers.

Run works the steps out once, in the same sealed-off place code boxes run, and
keeps them with the thing. Presenting plays what was kept and runs nobody's
code. The thing itself is never changed by it, so it can always be run again.
When its numbers or its words have changed since the last run, the pane says so,
and **Make the steps again** runs the code on what is there now. Steps changed
by hand stay as you left them until you do.

Slide transitions and object builds are used in Present mode. Compatible
build timing and transitions are also written to `.pptx`; effects without a
direct PowerPoint equivalent are simplified and reported during export.

## Organise the talk

Sections group runs of slides. A section can be moved or duplicated as one
unit, and headers and footers can use deck-wide or section-local numbering.

Right-click a slide to mark it **Optional** or assign it to a named version.
Slides with no version assignment appear in every version. This allows short,
long and audience-specific talks to remain one deck rather than several files
that drift apart.

During a talk, **Running late** or `L` skips every remaining optional slide
from the current point. It does not change the saved version and does not
remove optional slides that have already been shown.

The overview map shows every slide grouped by section, with optional slides
labelled and slides outside the current version dimmed. Use it for navigation;
it is not another editing canvas.

### One talk made of several presentations

A long talk can be built from shorter presentations, the way a LaTeX document
pulls in chapters with `\input`. **Contents**, in the **Thumbnails ▾** menu over
the slide list, lists the talk's sections. Drag a row by its handle to reorder
them.

- **Link a presentation in** adds a presentation you already have as a section
  at the end, read only in the talk.
- **New section** adds a section at the end.
- **Move to a new presentation**, on a section's right-click menu, moves the
  section into a file of its own.

A linked section's slides are that presentation's, and are locked in the talk.
Its bottom tab's right-click menu opens the presentation by itself, or has
**Enable edits here**, which changes both, and **Make a copy here**, which makes
the slides the talk's own. Whenever the talk opens, it picks up whatever
changed in the linked presentations. If the slides were also changed inside the
talk, they stay as they are until you press **Discard edits made here**.

The talk stores a copy of every linked presentation's slides. Presenting, PDF,
`.pptx`, the standalone page and the Python API therefore see ordinary slides.
A talk whose linked presentation cannot be found (a different computer, a
deleted presentation) keeps the slides as last copied.

In a project, a presentation stays a file of its own: **File control** lists the
files and opens them.

### A project to show people

**Present** on File control shows a page made for people to look at: the
project's name, its files with a picture of each, and nothing to press but the
files. A presentation, a poster or a board plays; a logbook, notes, a picture,
references or any other file is there to read. Nothing can be changed there.

**Look** on File control's **Present** tab has three of them. **Cards** has a
picture of each file, **Contents** is a contents page, and **Spotlight** has
the names beside one large picture. **About** writes the line under the
project's name.

## Present and rehearse

**Present** plays the chosen version full-screen. Arrow keys and clicks move
through builds and slides. On a slide containing notebook material, the down
arrow opens the vertical code trail: one producing cell per screen in execution
order. Up returns toward the slide, and left or right continues the talk. `B`
makes the screen black and `W` white until the same key or the next step, a
number and `Enter` goes to that slide, and `?` lists every key.

**In a window**, on the Present tab and in the menu beside Present, plays the
talk in the Junoview window and leaves the rest of the screen alone. A video
call stays in view, and the Junoview window is the one to share in it. `F`
during the show goes to full screen and back.

Speaker notes support markdown, links and figure references. A link such as
`[method](#7)` jumps to slide 7 in presenter view, while `{fig:id}` prints the
current number of the referenced figure. The larger notes editor shows the
slide, source text and rendered notes together.

Presenter view includes the current and next slide, notes, a clock and search.
Press `/` while presenting to search visible text, captions, tables and speaker
notes; results found only in notes are labelled as such.

A presentation that reaches a second slide and lasts at least half a minute is
recorded as a rehearsal. Junoview keeps recent per-slide and per-section times
on this computer and compares them with the target duration. Rehearsal history
is not included when the deck is shared.

For prompts that the audience must never see, right-click an object and choose
**More → Show only to me**. It
appears in the editor and presenter view with an amber dashed edge but is
excluded from audience playback, PDF and PowerPoint export. It remains inside
the deck file, just like speaker notes.

## Make a conference poster

A poster is a presentation with big pages: the same slides, versions,
animations and tools, with poster layouts as the default. **File → New →
Poster** opens an A0 portrait page. Each slide can have its own page size: choose **This
slide** beside the sizes in **Design → Page size**, and one slide can be an A0
and the next an A1, one portrait and one landscape. A new slide takes the page
of the slide before it. The View tab provides:

- rulers in millimetres;
- a print margin and twelve-column grid;
- draggable guides and resizable guide boxes;
- snapping to edges, centres and equal gaps;
- a side toolbar and full-screen editing for tall pages.

Guides are saved with the presentation but never printed, exported or shown in
Present mode. **Review** checks for low-resolution figures, content outside the
page or inside the print margin, unreadable contrast and empty frames. Crop
marks add the surrounding sheet area without changing the requested finished
page size.

**File → PDF / print** uses the page's true physical dimensions. An A0 poster is
therefore exported as an actual 841 × 1189 mm page rather than a large-looking
screen slide, and slides of different sizes become pages of those sizes. A
.pptx file has one page size, so it takes the first slide's and fits the others
inside it, unstretched.

## Review and recover

**File → Words for review (.md)** produces markdown containing each slide's words
in reading order, figure sources, captions, notes and timings. It also reports
unreferenced figures, orphan captions, inconsistent terminology and crowded
slides. Private objects are excluded.

**Home › History** records snapshots made when the deck is opened or saved.
Compare any snapshot with the current deck slide by slide; changed, new, gone
and moved slides are identified by slide identity rather than position. Restore
one slide or the whole version. Junoview snapshots the current state first, so
restoring an older state can itself be undone.

Right-click an individual object for **History of this object**. Restoring one
of its earlier states changes only that object and creates an ordinary undoable
edit.

## Save, share, import and export

The Save menu shows where the current presentation lives:

- **Browser** stores and autosaves it in this browser on this machine.
- **A file on your computer** writes a `.junoview` file and remembers the
  chosen file for later saves where browser file access permits it.
- **This project** in the desktop app stores the deck in
  `junoview_project.json` beside the open-tab session.

A new file goes to a folder on your computer, which you pick once. This
browser is the other choice, and the only one in Firefox and Safari, which
cannot write to a folder. While anything is kept only in the browser, Home has
**Save everything to a folder** (**Download everything** in Firefox and Safari,
one `.zip` that Junoview opens again). A project made in those two is kept in
the browser as well, and **File > Download the project as one file** makes a
copy of it that **Open > Project** opens.

Opening a file of something you already have asks when the two differ. **Merge**
brings what changed in the file into your copy, slide by slide, and asks where
both changed the same thing. **Replace your copy** and **Keep both** are there
too, and the copy you had stays in History.

**File > Share a link** makes a link that opens a presentation you have put
online, in a public GitHub repository for example. Whoever follows the link
presents the talk or opens a copy, and Junoview stores nothing.

On File control the link is to the whole project, which opens as **Present**
shows it, read only. **Copy to my files** there makes the reader a copy of
their own to change, and yours stays as it is. The address follows the file and
slide on screen, so a link can be to one of them. A project kept as a folder in
a public GitHub repository needs no copy put online: make the link from the
address of its folder, and it shows what you push there.

**Download a copy** always produces a portable `.junoview` file. The format is
plain JSON and stores embedded copies of placed notebook content. A sidecar
named `<notebook>.junoview` loads beside its notebook.

Export choices serve different purposes:

- **Standalone HTML** is self-contained and plays without the editor or source
  notebook. On a phone or tablet a tap goes on, a swipe goes on or back, and
  **Back** and **End show** come up after a touch.
- **PDF** preserves exact appearance, equations and physical page size.
- **PowerPoint (`.pptx`)** keeps compatible text, shapes, tables and charts
  editable, carries notes, links, crops, builds and transitions, and reports
  anything simplified or omitted instead of dropping it silently.

PowerPoint equations are exported as plain text, and a freehand crop has no
equivalent. Use PDF when exact rendering matters more than later editing.

## Edit a deck from Python

The deck file is documented in [DECK-FORMAT.md](DECK-FORMAT.md). The public
Python API can load, inspect and edit it without opening the browser:

```python
from junoview import open_deck

deck = open_deck("talk.junoview.html", name="Conference talk")
deck.slide(3).figures["toe_map"].place(x=8, w=60)
deck.remove_slide(7)
problems = deck.save("talk.json")
```

See [Editing a deck from Python](DECK-FORMAT.md#editing-a-deck-from-python)
for the complete API example and validation rules.

## Useful shortcuts

| Shortcut | Action |
| --- | --- |
| `Ctrl+Z` / `Ctrl+Shift+Z` | undo / redo |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | copy / cut / paste |
| `Ctrl+Shift+V` | paste at the original coordinates |
| `Ctrl+Alt+V` | paste at the pointer |
| `Ctrl+D` | duplicate; move the copy and press it again for the next as far on |
| `Ctrl+Shift+D` | duplicate without the notebook source |
| `Ctrl+G` | group selected objects |
| `Del` | remove selected objects |
| `Ctrl+M` | new slide; the next words typed are its title |
| `Ctrl+Enter` | on to the next text box, and after the last a new slide |
| `Shift`+`↓` / `↑` with nothing selected | select several slides |
| Arrow keys | nudge; hold `Shift` for a larger step |
| `Shift` / `Ctrl` while resizing | keep the shape (stretch a picture) / resize from the middle |
| `Shift` / `Ctrl` while drawing a shape | equal sides (a square, a circle) / out from its middle |
| `Alt`-drag | clone while dragging |
| `R` / `G` / `H` / `B` | rulers / grid / guides / guide box |
| `/` in Present mode | search slides and notes |
| `B` / `W` in Present mode | black screen / white screen |
| `L` in Present mode | skip remaining optional slides |
| `Esc` | leave the current tool, dialog or mode |

---

[← back to the README](README.md)
