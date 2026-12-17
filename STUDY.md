# How the EM32DX's dithering was found and checked

This document tells how the algorithm of [ALGORITHM.md](ALGORITHM.md) was
identified, the evidence for its rules, and how closely it matches the
panel. It uses the notation of that document.

Contents:

1. [How it was identified](#1-how-it-was-identified)
2. [Evidence for single rules](#2-evidence-for-single-rules)
3. [Accuracy](#3-accuracy)
4. [Ink mixes of flat areas](#4-ink-mixes-of-flat-areas)
5. [The inks on the screen](#5-the-inks-on-the-screen)
6. [Relation to the vendors'
   descriptions](#6-relation-to-the-vendors-descriptions)

## 1. How it was identified

**Measurements.** Test cards at the panel's exact size were shown on the
panel and photographed with a macro lens, at 10–12.5 camera pixels per
panel pixel, and the ink of every dot was read: about 16.5 million dots in
all. On most cards, each square or region is bordered by pure black lines.
Black passes through and stops the error, so each one is an independent
dithering problem ([ALGORITHM §4](ALGORITHM.md#4-pure-colours)).

- **Reference set**, about 12.1 million dots: 19,608 flat squares of
  23 × 23 dots, in 9,804 colours; 440 squares of ramps and gradients; and 15
  regions of 408 × 240 dots, 13 of them crops of pictures and two of them
  ramps.
- **Boundary sweep**, 2,221,800 dots: 4,200 squares in 2,925 flat colours,
  between greens and cyans and near the greys, where the rule for negative
  $c_r$ starts and changes.
- **Confirmation sweep**, 904,590 dots: ten cards of squares with flat
  colours, gradients, random pixels and mixes of near-pure colours with
  others. Its first two cards helped choose the pass-through rule. The other
  eight played no part in finding the algorithm.
- **Three further cards**, 245,979 dots, which played no part either: one of
  squares that start at or just off a colour that preprocessing makes pure,
  and two of one region each, without lines, where pure pixels are mixed with
  other colours.
- **Eight full-screen pictures.** They have no lines, so the error runs
  through the picture from its first row. Four are photos (two in
  landscape, two in portrait), one holds extreme colours and noise, one
  text and one-pixel patterns, and two are the versions of a card made of
  pure colours ([section 2.2](#22-pictures-made-only-of-pure-colours)). The
  predicted dots were saved before the pictures were shown. The camera saw
  about 464 × 305 dots of each, among them $(2395, 448)$, one of the places
  where the mask is 0.

**A second panel**, with the same firmware (1050.1), dithers identically: a
card of flat squares shown on both agreed on 33,327 of 33,327 dots.

**The app.** The renderer of Samsung's E-Paper app, analysed statically,
contains a complete dithering of this kind: preprocessing, an ink table, a
blue-noise mask, Floyd–Steinberg. Run unchanged, it already gives most of
the panel's dots, and the dots it misses show where the panel differs. The
table is computed on the 25 pictures of [section
3.1](#31-the-algorithm-with-samsungs-tables), where every dot of the panel is
known. Each dot is predicted from the ones the panel drew before it, so that
each choice is judged alone:

| dots as on the panel | all | $c_b > 0$, $c_r > 0$ (purples) | $c_b \ge 0$, $c_r < 0$ (cyans, blues) | $c_b < 0$, $c_r < 0$ (greens) | other colours | pure K, W, G, Y pixels |
|---|---|---|---|---|---|---|
| number of dots | 1,491,082 | 350,262 | 360,087 | 300,366 | 452,613 | 27,754 |
| the app's algorithm | 69.4 % | 65.0 % | 69.5 % | 82.0 % | 66.0 % | 45.7 % |
| + 1. pass-through | 74.2 % | 70.1 % | 72.8 % | 83.2 % | 71.0 % | **100 %** |
| + 2. blues, cyans and purples | 93.9 % | 97.1 % | 94.6 % | 88.5 % | 94.1 % | **100 %** |
| + 3. greens: the panel's algorithm | **100 %** | **100 %** | **100 %** | **100 %** | **100 %** | **100 %** |

The three changes are those of
[ALGORITHM §9](ALGORITHM.md#9-how-the-panel-differs-from-samsungs-app). Each
one mostly corrects the colours it is about. The others gain too, since a
pixel treated wrongly also passes on a wrong error to its neighbours.

Everything else is the app's, unchanged: its rounding, its lookup, its two
tables, its temperature and its palette (the inks' colours in the error
diffusion).

## 2. Evidence for single rules

### 2.1 Pixels that pass through

The rule is in [ALGORITHM §4.1](ALGORITHM.md#41-pixels-that-pass-through).
On the 25 pictures of [section 3.1](#31-the-algorithm-with-samsungs-tables),
all the 27,754 pixels that meet the rule are in their own ink. The tolerance
holds for yellow only: pixels one level off black do come out in other inks,
as the algorithm predicts. For white it cannot be tested, since no colour of
the picture gives 254 on its three channels after preprocessing.

**Pure red and blue** are dithered. Next to other colours, the error
coming from these can tip a red or blue pixel to another ink: in two
regions where random pure pixels were mixed with other colours, 173 of
11,391 red pixels came out yellow, white or green, and 9 of 10,968 blue
ones in another ink. The algorithm predicts each of these dots, with its
ink.

### 2.2 Pictures made only of pure colours

The rule is in [ALGORITHM
§4.2](ALGORITHM.md#42-pictures-made-only-of-pure-colours). The card made
for this test is about four fifths red and one fifth blue, with small
patches of the four other colours. Its blue pixels are placed where the
mask's value makes the dithering turn them red. Such places have to be
chosen, because dithering a pure picture changes it very little: black,
white, green and yellow pixels pass through and leave no error, and a blue
pixel surrounded by red has only about one chance in 2,000 of coming out
red. The card was sent in two versions, twice each:

| picture | the 51 dots in view that dithering changes | all dots in view |
|---|---|---|
| pure colours only | all 51 as in the picture | 136,700, none different from the picture |
| the same, its last pixel grey (128, 128, 128) | all 51 changed, as predicted | 136,698, none different from the algorithm's |

The grey pixel is the last one in scan order
([ALGORITHM §5](ALGORITHM.md#5-scan-order)), so its own error cannot reach
any other: it acts only by failing the whole-picture test.

**Mixed pictures.** This is computed with the algorithm, not read from the
panel. On 23 pictures that hold untouched photos beside areas dithered
beforehand to pure colours, it changes 0 to 8 dots of those areas per
picture, out of 1.8 to 3.6 million. A solid red or blue area that touches a
photo has 2 to 13 of its 1.8 million dots changed, two of them at the mask's
zero ([section 2.5](#25-the-masks-zero)).

**Interpretation.** Showing pure pictures unchanged lets a picture that
was already dithered survive the panel's single input path. The
per-pixel pass-through keeps black, white, green and yellow text and
lines clean next to a photo.

### 2.3 Scan order

The rule is in [ALGORITHM §5](ALGORITHM.md#5-scan-order).
Both orientations were measured, with test cards of the matching size, and
in both the algorithm, scanning in this order, reproduces the panel's dots
on full-screen pictures ([section 3](#3-accuracy)). In portrait the order of
the two operations is settled too: the picture is turned first, then
dithered. On two portrait photos, 0 of about 136,600 dots are wrong; in any
other order, 59–70 % of the dots are. The mask is indexed in the native frame: shifting it
by one pixel in any direction drops the prediction sharply.

### 2.4 Error at the frame's edges

The rule is in [ALGORITHM §6.1](ALGORITHM.md#61-steps): error that would
fall outside the frame is dropped.

This was measured for the native frame's left and right edges, which in
a portrait picture are its top and bottom. On four full-screen photos,
two in each orientation, dropping the error gives the panel's dots, and any
other treatment at least 7,200 wrong ones out of about 136,700.

The bottom row was not photographed. The error leaving it has no later row
to reach, and is taken as dropped.

### 2.5 The mask's zero

By the rule of [ALGORITHM §6.1](ALGORITHM.md#61-steps), a pixel where the
mask is exactly 0 is drawn in black, unless it passes through. One of the
three such pixels of the frame, $(2395, 448)$, was in the camera's view on
the full-screen pictures. On the card of [ALGORITHM
§4.2](ALGORITHM.md#42-pictures-made-only-of-pure-colours), that pixel is
pure red, among red and blue ones. It was read as red when the card was
shown as it is, and as black when one grey pixel elsewhere made the panel
dither the card, in both photographs of both showings each time.

## 3. Accuracy

### 3.1 The algorithm with Samsung's tables

The algorithm gets the picture and the two tables and dithers from the first
dot to the last. Its dots are then compared with the panel's, one by one.
This is a severe test: one different ink changes the error passed on, and
from there the two dithers drift apart.

**Photograph against photograph.** Each picture was shown twice in front of
the same camera: as it is, for the panel to dither, then as the dots
predicted by the algorithm, which the panel shows unchanged
([section 2.2](#22-pictures-made-only-of-pure-colours)). Everything else is
the same on both photographs, so a dot of another ink stands out, and no ink
has to be read. The two photographs are aligned on the
dots, and slow changes of light are taken out. What is left at a dot is
measured as a share of the step from its ink to another: 0 for the same ink, 1
for another one. As a control, 170 to 230 dots of each predicted picture were
changed to another ink.

There were 25 pictures, made after the algorithm was settled: photos, random,
near-pure, dark, light, grey and pale colours, gradients, text, and squares of
earlier test cards. Twenty were seen in one area of the panel, and five at its
opposite end:

| | dots | found different | share of an ink step |
|---|---|---|---|
| first area, predicted dots | 1,157,575 | **0** | 0.33 at most |
| first area, changed on purpose | 3,539 | 3,539 | 0.32 at least |
| opposite area, predicted dots | 333,507 | **0** | 0.30 at most |
| opposite area, changed on purpose | 1,123 | 1,123 | 0.60 at least |

On every picture, each changed dot has a larger share than all the predicted
ones; the closest case is the darkest photo, with 0.32 against 0.28. The 546
dots cut by the photographs' edges are left out.

With no difference in 1,491,082 dots, the share of different dots is about
2 in a million at most (95 % confidence) for pictures like these. This shows
an exact match on what was tested, not a proof for every picture: the limits
are in [ALGORITHM §8](ALGORITHM.md#8-accuracy-and-limits).

**Dots read one by one.** The cards and full-screen pictures of
[section 1](#1-how-it-was-identified) cover many more colours. The ink read on
their photographs is the algorithm's for more than 99.99 % of 16.4 million
dots, which is the accuracy of the reading itself.

**What the algorithm was fitted on.** The knees of
[ALGORITHM §6.2](ALGORITHM.md#62-chroma-compression) were fitted on the
boundary sweep and on nine tenths of the reference set, and the pass-through
rule was chosen on the reference set and on the first two cards of the
confirmation sweep. The other cards and all the pictures played no part.

**The panel's own tables.** The two tables come from Samsung's app, and were
never read out of the panel. The panel behaves exactly as if it contained
them, everywhere it was tested:

- **The ink table.** Dithering can reach 191,217 of its 274,625 nodes. The
  dots of the reference set, the sweeps and the mixed regions used 190,970 of
  them, 99.9 %.
- **The mask.** The dots read or compared on photographs, all tests together,
  cover about 35 % of its 1024 × 1024 tile, at two opposite ends of the
  screen.

A table that is only close to Samsung's would show: the recipe of
[section 3.2](#32-the-recipe-for-the-ink-table) changes 28 % of the dots. The
rest of the mask, and a deviation too small to change any tested dot, remain
unchecked.

### 3.2 The recipe for the ink table

This is the recipe of
[ALGORITHM §7.1](ALGORITHM.md#71-how-to-make-the-ink-table). It is
compared here with Samsung's table on the 25 pictures of
[section 3.1](#31-the-algorithm-with-samsungs-tables), with Samsung's mask, in
two ways. *Dot by dot*, each dot is predicted from the ones the panel drew
before it, so that each choice is judged alone. *On its own*, the algorithm
dithers the whole picture, as in real use, and one different dot changes those
after it:

| dots different from the panel | Samsung's table | the recipe |
|---|---|---|
| dot by dot | 0 | 0.25 % |
| on its own | 0 | 28 % |

What matters to the eye is the ink mix. With another mask (that of the
[reference program](reference/)), where the dots differ from the panel's in
any case, the recipe does as well as the table:

| compared with the panel, with another mask | Samsung's table | the recipe |
|---|---|---|
| ink-count difference, flat squares | 0.0047 | 0.0047 |
| ink-count difference, regions | 0.0073 | 0.0074 |
| grain, relative to the panel's | 0.98 | 0.98 |

This was computed on the reference set. The ink-count difference is the total
variation between the two ink counts, per square or tile of 24 × 24 dots, from
0 (the same mix) to 1. The grain is the variation of lightness left after a
slight blur. These figures are computed; the result was not shown on the
panel.

**The logits.** The table is slightly irregular from node to node, at the
colours that the five inks B, G, R, Y and W can give exactly, where the
choice among the possible mixes matters. The irregularities are those of a
numerical optimisation started at random. This procedure, inferred from
the table's values alone, reproduces its logits with an rms error of 0.05
(they vary by about 3 from node to node), up to a constant added to all
of them, which has no effect:

1. every node starts from six random logits, Gaussian with a standard
   deviation of 0.1;
2. gradient descent brings the average colour of the mix, the softmax of
   the logits, close to the node's colour, with all six inks;
3. the inks that the node does not allow are excluded, and the descent
   goes on with the others.

The descent fits best with the Adam optimiser, but quite different step
sizes and step counts fit equally well. Most of the error left is what the
random start explains: the standard deviation deduced from each ink is
between 0.0995 and 0.1006 at the nodes of K, B, G and R, where it is measured
best. The recipe is this procedure without the random start.

**The allowed inks.** The recipe allows the same inks as the table at all but
500 of the 274,625 nodes. The limits that fit best are 3.96 and 0.0197, so 4
and 0.02 are probably the exact ones.

**As close as two runs of the same procedure.** Run twice with different
random starts, the procedure gives two tables whose dots differ by 0.26 %
(dot by dot) and 28 % (on its own): as much as the recipe and Samsung's table.
Started from the logits deduced from Samsung's table, it gives 0.02 % dot by
dot, so the random start explains most of the difference.

### 3.3 How the mask was made

The recipe of [ALGORITHM §7.2](ALGORITHM.md#72-how-the-mask-is-made) was
found from the order of the mask's values. Each value occurs once, so that
sorting them gives the order in which the places were taken.

- **The filling.** At any point of that order, the crowding of every free
  place can be computed from the places taken so far, and the place taken
  next compared with the least crowded one. For Gaussians of several widths,
  the two agree only with a standard deviation of 1.
- **The start.** The agreement begins at the 16,385th place. The 16,384
  before it lie one in each cell of 8 × 8 places, evenly spread over the 64
  places of a cell and in no visible order.
- **Check.** The rule was then applied to each of the 1,032,192 other places,
  given those before it. It finds the same place 99.3 % of the time. In
  the other cases, nearly all among the last 1 %, the place it finds and the
  mask's are equally crowded, within the rounding of the computation. Run
  from the 16,384 first places alone, it gives 99.2 % of the mask's values
  exactly.

A mask made this way from another random start has the same properties:

| | Samsung's mask | another start |
|---|---|---|
| correlation with the next pixel, across and down | −0.458, −0.458 | −0.459, −0.458 |
| correlation with the diagonal one | 0.078 | 0.079 |
| power below 0.2 cycles per pixel | 0.04 % | 0.04 % |
| mean distance from a value below 0.1 to the nearest other one | 2.69 | 2.69 |

## 4. Ink mixes of flat areas

Over a flat area of one colour, the panel uses each ink in a fixed
proportion. It follows from the algorithm, and the
[reference program](reference/) gives it for any colour: dither a flat
picture and count the inks. All the values of this section are computed this
way, over large areas. These, like the lists below, are with Samsung's tables:

| colour (sRGB) | K | W | Y | R | B | G |
|---|---|---|---|---|---|---|
| grey (128, 128, 128) | 3 % | 5 % | 4 % | 23 % | 29 % | 36 % |
| cyan (0, 255, 255) | | 68.5 % | | | 31.5 % | |
| magenta (255, 0, 255) | | 22.5 % | | 77.5 % | | |
| light blue (120, 180, 235) | | 35 % | | | 65 % | |
| orange (255, 128, 0) | | | 24 % | 76 % | | |

![Ink mix of flat grey areas, after dithering with the ink table](figures/grey-mix.png)

*Computed with the [reference program](reference/) and its own two tables.
Mid-greys are made of red, green and blue, not of black and white. The
little black between grey 115 and 170 comes after white and yellow dots,
whose error can push the next pixels into dark colours, where black is
allowed. The curves leave out the 8-bit rounding of the preprocessing: they
are 0.3 points away from the rounded ones on average, and 2 at most.*

On the 4,907 colours of an even 17³ lattice over sRGB, the pure inks left
out:

- **Few inks per colour.** 4,391 of the 4,907 colours use at most three inks
  for more than 1 % of the dots.
- **Colours in one ink only.** One ink has more than 99.9 % of the dots for
  316 colours in green, 73 in blue and 68 in red. Part of them are the colours
  that preprocessing makes pure ([ALGORITHM
  §3](ALGORITHM.md#3-preprocessing)): $(255, 255, b)$ is 100 % yellow for
  every $b \le 96$ of the lattice, and red is 100 % red at (255, 48, 0) and
  98 % at (255, 64, 0).

Within 16 levels of a pure ink:

- Red and blue stay that ink alone, green keeps more than 99.9 % of the dots,
  and black at least 97 %.
- White falls off smoothly: 99 % white one level below white, 96 % three
  below, 84 % sixteen below.
- Yellow has a step on the red channel: 100 % yellow at red 253 and above,
  about 68 % yellow and 30 % white at 252. Preprocessing turns 253 into 254,
  which still passes through as yellow
  ([ALGORITHM §4.1](ALGORITHM.md#41-pixels-that-pass-through)), and 252 into
  251, which does not.

![Ink mix of 20 colours over a flat area](figures/ink-mixes.png)

*Computed with the reference program and its own two tables. Dark colours get
black and light ones white. Colours stronger than the inks can show, such as
cyan, orange and magenta, use only two.*

## 5. The inks on the screen

As they look on the panel (indoor light, one panel, rough), the inks
are approximately, in sRGB: K (33, 28, 41), W (144, 150, 149),
Y (142, 136, 0), R (95, 34, 25), B (39, 67, 121), G (45, 69, 64). These
are useful for previews only; they play no part in the algorithm.

They are the mean of six RAW photos, balanced on a grey card and converted
to sRGB.

The white ink is a mid-grey in these colours, about 30 % as bright as a
perfect white, but the eye adapts to the panel and takes it as white. The
figures of [README.md](README.md) that show the panel's dots
therefore scale them, per channel in linear light, until the white ink is
(255, 255, 255): K (66, 55, 77), Y (252, 232, 0), R (172, 65, 50),
B (76, 119, 209), G (86, 122, 115).

**Physical structure.** Under a macro lens the screen shows a fine
honeycomb: the walls of the microcups that hold the pigment particles, as
in E Ink's colour panels. The cups are smaller than a pixel (a pixel is
about 0.27 mm; about two cups fit across it) and are not aligned with the
pixel grid. A pixel is defined by its electrode, not by the cups: its edges
are straight and cut through them, so a cup that lies across an edge shows
a different ink on each side. That is why each pixel reads as one clean
square of colour.

![Macro photo of the screen, enlarged three times: 2 × 2-pixel blocks, a one-pixel checkerboard and a random mosaic of single pixels, with the microcups visible in each](figures/microcups.jpg)

*About 26 × 16 panel pixels, photographed at about 20 camera pixels per
panel pixel, white-balanced on the white ink and enlarged three times.
From left to right: 2 × 2-pixel blocks of the inks separated by black
lines, a one-pixel black-and-white checkerboard, and a random mosaic of
single pixels of all six inks. Small specks on the black areas were retouched.
A pixel is about two microcups wide, and its edges cut through the cups.*

## 6. Relation to the vendors' descriptions

Samsung describes its method as a "Color Imaging Algorithm": "probability
map extraction" followed by "blue-noise-based random sampling", presented
as an alternative to error diffusion ([Samsung Newsroom interview, June
2025](https://news.samsung.com/global/interview-i-thought-it-was-real-paper-the-story-behind-samsung-color-e-paper-the-digital-signage-solution-that-displays-2-5-million-colors-without-continuous-power)).
Both parts are there: the probability map is the ink table through the
softmax, and the sampling draws an ink at a blue-noise threshold. But the
colour sampled is the pixel's colour plus a diffused error, so the method
is error diffusion with a blue-noise choice, not independent sampling of
each pixel.
