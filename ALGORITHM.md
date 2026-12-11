# How the EM32DX dithers

This document describes how the Samsung EM32DX (E Ink Spectra 6, six
inks) turns a full-colour picture into ink dots, as reconstructed from
macro photographs of its output. Each statement is marked by how it is
known:

- **measured**: read directly from photos of the panel;
- **modelled**: a description that reproduces the measurements, not
  necessarily what the firmware does;
- **hypothesis**: a plausible explanation, not tested directly.

Contents:

1. [Inks and input](#1-inks-and-input)
2. [Pure colours pass through](#2-pure-colours-pass-through)
3. [Scan order](#3-scan-order)
4. [Error diffusion: what is known](#4-error-diffusion-what-is-known)
5. [The ink-share table](#5-the-ink-share-table)
6. [How the measurements were made](#6-how-the-measurements-were-made)
7. [A reference algorithm](#7-a-reference-algorithm)
8. [Accuracy](#8-accuracy)
9. [What it is not](#9-what-it-is-not)
10. [Compact approximations of the table](#10-compact-approximations-of-the-table)
11. [Open questions](#11-open-questions)
12. [Relation to the vendors' descriptions](#12-relation-to-the-vendors-descriptions)
13. [Dithering your own pictures](#13-dithering-your-own-pictures)

## 1. Inks and input

The six inks, in the order used throughout (and in the table):

| index | ink | pure colour |
|---|---|---|
| 0 | K black | `#000000` |
| 1 | W white | `#FFFFFF` |
| 2 | Y yellow | `#FFFF00` |
| 3 | R red | `#FF0000` |
| 4 | B blue | `#0000FF` |
| 5 | G green | `#00FF00` |

The panel's native resolution is 2560 × 1440, landscape; its native rows
are the long side. Its orientation setting is either landscape or
portrait, and the picture's size follows it: 2560 × 1440 or 1440 × 2560
(width × height). All statements below are for an 8-bit sRGB picture at
the panel's exact size; how the panel scales other sizes was not
studied.

As they look on the panel (indoor light, one panel, rough), the inks
are approximately, in sRGB: K (33, 28, 41), W (144, 150, 149),
Y (142, 136, 0), R (95, 34, 25), B (39, 67, 121), G (45, 69, 64). These
are useful for previews only; they play no part in the algorithm.

**Physical structure.** Under a macro lens the screen shows a fine
honeycomb: the walls of the microcups that hold the pigment particles,
as in E Ink's colour panels. The cups are smaller than a pixel (a pixel
is about 0.27 mm; about three cups fit across it) and are not aligned with the
pixel grid: a pixel is defined by its electrode, and every cup over it
shows the same ink. That is why each pixel reads as one clean colour, and
why dithering is the only way to show anything else.

![Macro photo of the screen, enlarged three times: 2 × 2-pixel blocks, a one-pixel checkerboard and a random mosaic of single pixels, with the microcups visible in each](figures/microcups.jpg)

*About 26 × 16 panel pixels, photographed at about 20 camera pixels per
panel pixel, white-balanced on the white ink and enlarged three times.
From left to right: 2 × 2-pixel blocks of the inks separated by black
lines, a one-pixel black-and-white checkerboard, and a random mosaic of
single pixels of all six inks. Dust specks on black areas were retouched.
A pixel spans about three by three
microcups, all showing the same ink.*

## 2. Pure colours pass through

**Measured.** A pixel whose 8-bit value is exactly one of the six pure
colours is shown in that ink, whatever its surroundings (verified pixel
for pixel on a card of random pure pixels). Such a pixel neither receives
nor passes on any diffused error: pure pixels act as walls that cut the
picture into independent regions. A square next to another, separated by
a one-pixel pure line, dithers exactly as it does alone.

As a consequence, a picture at the panel's exact size made only of the
six pure colours is displayed unchanged, pixel for pixel.

The pass-through is exact-match only: (254, 255, 0) or (255, 255, 1) are
not pure, and go through the dithering (they happen to come out 100 %
yellow anyway, see [§5](#near-the-pure-inks)).

**Interpretation.** The panel takes a single kind of input, so the
pass-through is presumably what lets an already dithered picture survive
it: with error diffused in colour space against the inks' real colours,
which are far from the nominal ones, a pure pixel would otherwise leave a
residual and the picture would be dithered again. The window of solid
yellow ([§5](#near-the-pure-inks)) looks like the same accommodation for
colours a few levels off: the table's regular rule lightens near-yellows
with white, and would make pure yellow pale and grainy. Both also keep
pure-colour text and lines clean next to a photo. A photo inherits them
anyway: residual is dropped at every pixel that happens to be exactly
pure, and near-yellows jump between about 68 % and 100 % yellow over one
level of red. The solid zones around black, red, green and blue are a
different matter: they follow the edge of the inks' gamut far beyond 16
levels (red stays 100 % up to (255, 56, 0)), so they come from clipping
colours the inks cannot reach, not from a special case.

## 3. Scan order

**Measured.** The panel dithers in its native frame, 2560 × 1440
landscape, in plain raster order: native rows from top to bottom, each
from left to right, with the usual Floyd–Steinberg neighbours.

**Landscape orientation.** A 2560 × 1440 picture is the native frame and
is dithered as is, with no rotation.

**Portrait orientation.** A 1440 × 2560 picture is first turned a
quarter-turn anticlockwise into the native frame: its right edge becomes
the native top row, so its top-right corner becomes the native top-left.
Seen in the picture's own coordinates, the native raster scan therefore
starts at the top-right corner, goes down each column, and takes the
columns from right to left.

![Raster scan order in the native frame and the four neighbours receiving a pixel's residual](figures/scan-order.png)

*Raster scan order in the native landscape frame and the four neighbours
a pixel passes its residual to, with the Floyd–Steinberg weights of the
reference model. Inset: a portrait picture is turned a quarter-turn
anticlockwise into the native frame, dithered, then turned back.*

Both orientations were measured, with test cards of the matching size.
In portrait, small blocks read pixel by pixel give the column order
above. In landscape:

- In two squares joined without a separating line, error leaks only from
  the upper square into the lower one (no pixel of the upper square
  changes with the lower one's colour: 0 of 12,696), and from the left
  square into the right one. The small backward effect in side-by-side
  pairs lies entirely in Floyd–Steinberg's down-left neighbour, never on
  the first row.
- In isolated flat squares, the top-left pixel is the most predictable
  from one copy to another: it is scanned first.
- Of the scan orders tried, plain raster order fits the pixels best.

The test field was small (two pairs of squares per condition, eight flat
colours), and the fit separates rows from columns only narrowly; the
direction of the leak is the stronger evidence.

## 4. Error diffusion: what is known

**Measured:**

- **Deterministic.** The same picture at the same position always gives
  the same dots: a repeated test card read back 99.998 % identical. The
  same content at another position on the panel gives a different (but
  statistically equivalent) pattern. So there is a perturbation, but it
  is a fixed function of position and content, not random from one
  refresh to the next.
- **The error carried is a colour error, not an ink count.** A
  one-pixel checkerboard of dark grey (40, 40, 40) and light grey
  (215, 215, 215) prints exactly 50 % black and 50 % white, each pixel
  close to its own colour, although each grey on its own dithers with
  some chromatic inks (about 10 % and 35 %). And next to a green square
  (40, 200, 60), which prints 100 % green, the first row of a magenta
  square (200, 60, 180) receives extra white (47 % against 23 %) and no
  green: the leftover error shows up in the neighbour's own inks.
- **Part of the error is diffused.** Fitting Floyd–Steinberg-shaped taps
  pixel by pixel to photographed blocks gives, along the scan, 0.414 to
  the next pixel, then on the next scan line 0.145 one pixel behind,
  0.281 beside and 0.005 one pixel ahead: 0.845 in total. Simulations of
  colour error diffusion fit best with about 83 % of the error diffused.
  So about 80–85 % of each pixel's error is passed on.
- **The perturbation is not periodic** over any period up to 128 pixels.
  It is neither an additive colour noise field nor a threshold (ordered
  dither) map. It was not recovered.

**Modelled:** simulations that diffuse a colour difference in linear
light (RGB with the sRGB transfer curve removed) reproduce the
checkerboards and the leak; simulations that diffuse ink-share vectors
do not.

What is *not* settled is how this colour diffusion produces the exact ink
mixes of flat areas, which follow the table of [§5](#5-the-ink-share-table)
to within measurement noise. See [§11](#11-open-questions).

## 5. The ink-share table

**Measured.** Over a flat area of one colour $c$, the panel uses each ink
$k$ in a fixed proportion $w_k(c)$, with $\sum_k w_k(c) = 1$. This table
(Samsung's "probability map") fixes the colours the panel shows; the
diffusion only decides where each ink goes. It is published in
[lut/](lut/) as a 22 × 22 × 22 lattice over sRGB.

Some values:

| colour (sRGB) | K | W | Y | R | B | G |
|---|---|---|---|---|---|---|
| grey (128, 128, 128) | 3 % | 5 % | 4 % | 23 % | 29 % | 36 % |
| cyan (0, 255, 255) | | 68.5 % | | | 31.5 % | |
| magenta (255, 0, 255) | | 22.5 % | | 77.5 % | | |
| light blue (120, 180, 235) | | 36 % | | | 64 % | |
| orange (255, 128, 0) | | | 24 % | 76 % | | |

![Ink shares along the grey ramp](figures/map-grey-ramp.png)

*Ink shares along the grey ramp, from the table; dots are flat-patch
measurements. Mid-greys are made of red, green and blue, not of black
and white.*

![The table across colours at B = 128](figures/map-slice-b128.png)

*The table across colours at B = 128: each cell shows the input colour
(left) and its six ink shares (right, K at the bottom to G at the top).*

### Structure

**Measured** on the 4,907 colours of an even 17 × 17 × 17 lattice:

- **Few inks per colour.** 4,340 of the 4,907 colours use at most three
  inks, and those three always form a face of the inks' gamut (WYR, WRB,
  WBG, WYG, KRB, KBG, KRG, YRG) or one of its edges.
- **Single-ink volumes.** Whole regions collapse onto one ink, as colours
  outside the gamut clip onto it: pure green for 353 lattice colours, red
  for 94, blue for 86.
- **Mid-greys from R, G and B**, with little black or white (see the
  grey ramp above).
- **Floors.** Below a threshold that depends on the other two channels,
  lowering a channel no longer changes the shares: (255, 255, $b$) is
  100 % yellow for every $b \le 96$; (128, 128, $b$) is constant for
  $b \le 80$.

A few zones depart from that regular structure. They look hand-tuned
(**hypothesis**):

- **white added to light yellow-greens**, about 24 % (for example
  (223, 239, 32) was measured at about W 24, Y 51, G 25);
- **near-white greys** spread over all chromatic inks rather than mixed
  from white and one or two inks;
- **the yellow step** described next.

### Near the pure inks

**Measured** on 2,964 colours within 16 levels of each pure ink (each
channel moved 1, 2, 3, 5, 8, 12 or 16 levels inwards):

- **Black, red, green, blue:** 100 % that ink everywhere within 16 levels.
- **White:** a smooth ramp: about 100 % white one level below white, 98 %
  at two or three levels, 84 % at sixteen, the rest spread over the
  chromatic inks.
- **Yellow:** a real step, on the red channel only. With red at 253 or
  more (green 239 or more, blue 16 or less) the panel shows about 100 %
  yellow; at red 252 or less, abruptly about Y 68 / W 31, as further
  down. Lowering green brings full yellow back, so the full-yellow region
  is a wedge ending between red 252 and 253.

To follow the step, the table has five extra nodes on every axis, at 243,
247, 250, 252 and 253.

### Measured charts

![Measured ink shares along the grey ramp, one panel per ink](figures/measured-grey-ramp.png)

*What was measured along the grey ramp, one panel per ink: 7 × 7 flat
blocks (faint dots, 49 pixels each), large flat patches (large dots,
about 10,000 pixels each) and the fitted table (line).*

![Measured ink shares of the probe card's colours](figures/measured-probe-colours.png)

*Measured ink shares of a set of test colours, input swatch on the left:
pure inks pass whole, colours outside the gamut use two inks, dark
colours add black.*

## 6. How the measurements were made

- **Test cards.** Pictures at the panel's exact size, shown on the panel
  and photographed with a macro lens at 8–12 camera pixels per panel
  pixel, so that each ink dot can be classified. A *probe card* holds
  large flat patches (ink fractions counted over about 10,000 pixels
  each). A *blocks card* holds 7 × 7 blocks of flat colours, gradients and
  random pixels, separated by one-pixel black lines (pure, so each block
  is dithered independently); its 844 flat blocks give 844 colours and
  its pixels the scan order and diffusion weights. A *map card* holds
  flat 23 × 23 squares, counted over their inner 17 × 17, for dark,
  light, saturated and near-pure colours. Diagnostic cards hold
  checkerboards and squares touching across a missing line. The
  scan-order tests ([§3](#3-scan-order)) used each orientation setting
  with cards of the matching size.
- **Camera rig.** A camera with a macro lens on a tripod, tethered to a
  computer, about 10 camera pixels per panel pixel. It pushes a card of
  231 test squares, waits for the refresh to settle (about a minute),
  shoots, reads every pixel and checks itself on known lines and colours.
  In this way it measured all 4,907 colours of the 17³ lattice (all but
  the six pure inks) and the 2,964 near-pure colours directly.
- **Fit.** The table is a maximum a posteriori fit of the 22³ nodes to
  all these ink counts, with a smoothness penalty and, per node, a weak
  prior (the shares a simple colour-space error diffusion gives) that
  only matters where no measurement lands, at the corners and faces of
  the colour cube. Measurement noise is about 0.3 % per ink.

![A crop of a camera-rig card and a zoom on the blocks card](figures/test-cards.png)

*Two of the test cards: a crop of a camera-rig card (flat squares of
lattice colours, below the coded squares that locate the camera's view)
and a zoom on the blocks card (7 × 7 blocks between one-pixel black
lines).*

## 7. A reference algorithm

**Modelled.** The following algorithm diffuses the *ink shares* instead
of the colour. It reproduces the panel closely: the ink proportions of
flat areas exactly (to measurement noise), smooth areas and whole
pictures very closely by eye. It differs on one-pixel detail, where the
panel's colour diffusion (see [§4](#4-error-diffusion-what-is-known))
places dots differently; it is not pixel-exact, since the panel's
perturbation is unknown.

The ink proportions hold on photos too, within about 0.2–1.4 points per
ink. The dot placement does not: only about 41–45 % of the model's dots
match the panel's, and shown on the panel in blind viewing, the model's
output looks grainier than the panel's own dither.

### Steps

1. **Native frame.** If the picture is portrait (1440 × 2560), turn it a
   quarter-turn anticlockwise, giving a 2560 × 1440 image whose top-left
   pixel is the picture's top-right one. A landscape picture is used as
   is. All coordinates below are native: $x$ to the right, $y$ downward.
2. **Pure pixels.** If a pixel's 8-bit value is exactly one of the six
   pure colours, output that ink. It receives nothing (any residual sent
   to it is dropped) and diffuses nothing.
3. **Lookup.** For every other pixel, look up its colour's six shares
   $w(c)$ in the table (see [Lookup](#lookup) below).
4. **Scan.** Visit pixels in raster order: rows from top to bottom, each
   from left to right.
5. **Choice.** Each pixel keeps a six-value accumulator $a$, starting at
   $w(c)$ plus the residuals it receives. Draw, for each ink $j$, an
   independent $u_j$ uniform in $[-0.12, 0.12]$, and choose
   $k = \arg\max_j (a_j + u_j)$ (first index on ties, ink order
   K W Y R B G).
6. **Residual.** $r = a - e_k$, with $e_k$ the unit vector of ink $k$,
   computed without the noise $u$. Spread it with the standard
   Floyd–Steinberg weights (table below). Residuals leaving the image or
   reaching a pure pixel are dropped.
7. **Back.** If the picture was portrait, turn the result a quarter-turn
   clockwise, back to the picture's own orientation.

From pixel $(x, y)$, in native coordinates (the only frame the dithering
runs in):

| neighbour | weight |
|---|---|
| $(x+1, y)$ | 7/16 |
| $(x-1, y+1)$ | 3/16 |
| $(x, y+1)$ | 5/16 |
| $(x+1, y+1)$ | 1/16 |

Residual that would fall outside the frame (past the right or left
edge, or below the last row) is dropped, with no wrap and no
reweighting of the remaining neighbours; how the panel itself behaves
at the borders was not measured.

### Pseudocode

```text
inks = [K, W, Y, R, B, G]

if picture is portrait:
    img = rotate_anticlockwise(picture)         # 2560 x 1440, native frame
else:
    img = picture
acc[p] = 0 for every pixel p of img             # six values each

for y in 0 .. height-1:                         # raster order
    for x in 0 .. width-1:
        p = (x, y)
        if colour[p] is one of the six pure colours:
            out[p] = that ink                   # acc[p] is discarded
            continue
        a = acc[p] + shares(colour[p])
        k = argmax_j (a[j] + uniform(-0.12, 0.12))  # independent draw per ink
        out[p] = k
        r = a - onehot(k)
        for (dx, dy, weight) in [(+1, 0, 7/16), (-1, +1, 3/16),
                                 (0, +1, 5/16), (+1, +1, 1/16)]:
            q = (x + dx, y + dy)
            if q is inside img and colour[q] is not pure:
                acc[q] += weight * r

if picture is portrait:
    out = rotate_clockwise(out)                 # back to 1440 x 2560
```

Output the chosen inks as the pure colours; at the panel's exact size
the panel shows such an image unchanged. For a preview, draw them in the
inks' measured colours ([§1](#1-inks-and-input)) instead.

Over a flat area the counts of each ink converge to its share, so the
table alone fixes the colours; the diffusion and the noise only arrange
the dots. The noise (here ±0.12, uniform) breaks the diagonal "worms" of
plain Floyd–Steinberg and gives a texture close to the panel's; any
generator will do.

### Lookup

Each axis has the same 22 nodes. In 8-bit values:

- 17 evenly spaced nodes at $255\,i/16$ for $i = 0 \ldots 16$: 0, 15.9375,
  31.875, …, 239.0625, 255;
- 5 extra nodes at 243, 247, 250, 252 and 253.

Sorted: 0, 15.9375, …, 239.0625, 243, 247, 250, 252, 253, 255.

For a channel value $v$ (0–255), find the cell $n_i \le v < n_{i+1}$ (for
$v = 255$, the last cell) and
$t = (v - n_i) / (n_{i+1} - n_i)$. Do this for $r$, $g$ and $b$, then
interpolate the six shares trilinearly over the cell's eight corners:

```math
w(c) = \sum_{d_r, d_g, d_b \in \lbrace 0, 1 \rbrace} \Big(\prod_{ch \in \lbrace r,g,b \rbrace} (d_{ch}\, t_{ch} + (1 - d_{ch})(1 - t_{ch}))\Big)\, W[i_r + d_r,\ i_g + d_g,\ i_b + d_b]
```

The interpolated shares are non-negative and sum to 1. The interpolation
is done on 8-bit sRGB values, not in linear light. The file format is in
[lut/README.md](lut/README.md), with a Python lookup in
[lut/lookup.py](lut/lookup.py).

## 8. Accuracy

Share errors are RMS over inks and colours, in percentage points.

| what | result | reference |
|---|---|---|
| table, held-out lattice colours | 1.4–1.5 % | sampling floor 1.5 % |
| table, held-out colours near the pure inks | 0.46 % | floor 0.6 % |
| table, held-out map-card colours | about 2.0 % | |
| table, held-out 7 × 7 flat blocks | 2.7 % | floor 4.0 % (49 pixels each) |
| model, flat patches of the probe card | 0.25 % per ink and patch | |
| model, texture distance on flat patches | 0.59 | 0.53 between two halves of one photo; 0.81 colour Floyd–Steinberg with noise; about 1.0 plain Floyd–Steinberg |
| model, single pixels of 7 × 7 blocks (each pixel predicted from the panel's own previous pixels) | 69 % | 77–80 % for colour-space Floyd–Steinberg variants |

**Whole pictures**, photographed beside the panel's own rendering of the
same crops (sky, foliage, water), compared after a model of the eye's
blur (S-CIELAB, ΔE2000):

- the mean colour matches within 2 ΔE;
- at about 1 m, the model is 15–35 % further from the panel than the
  panel is from itself at another position (for example sky 3.9 against
  3.1 ΔE);
- from 3–4 m, they are equal.

The difference is texture: the model clumps dark dots a little more,
the panel scatters more isolated light dots, as expected from diffusing
shares rather than colour error.

So the table is right on what the eye sees over areas; per-pixel
placement is only approximate, and on 1-pixel detail colour-space
diffusion predicts the panel better.

## 9. What it is not

**Measured**, ruled out by the photos:

- plain Floyd–Steinberg on colours, with any palette: colours right on
  average, but cyan and magenta wrong and diagonal "worms" in skies;
- sharpening before dithering; damping or capping the error; rounding
  the input to fewer levels;
- E Ink's patented methods: mask dithering without diffusion
  (US 11,869,451 B2) and error diffusion with projection onto the gamut
  (US 10,467,984 B2);
- tone-dependent kernels (Ostromoukhov; Zhou and Fang), wider kernels
  (Jarvis–Judice–Ninke, Stucki, Sierra, Atkinson), serpentine scans;
- independent per-pixel random sampling of the shares (Samsung's
  illustration suggests it; the photos refute it).

## 10. Compact approximations of the table

No closed formula reproduces the table as well as the table itself.
Held out on the 4,907 measured lattice colours:

| model | constants | held-out RMS |
|---|---|---|
| the table (22³ nodes) | 63,888 values | 1.4–1.5 % |
| convex model with colour-dependent costs | 63 | 1.96 % |
| simulation, clamp bounds affine in the other channels | 44 | 2.27 % |
| simulation | 28 | 2.44 % |
| sparsemax on hinge features | 57 | 2.9 % |
| maximum entropy, gamut projection, barycentric tetrahedra and similar | | 3.8–4.4 % |

Measurement noise is about 0.3 %, so the remaining 2 % of the best
formula is model error. Its largest errors are on the floor below pure
yellow and the light yellow-greens.

**The convex model.** With $x$ the linear-light colour raised to a
per-channel power, $z = Lx$ ($L$ lower triangular), and
$f = (\max x, \min x, Y, \max^2 x, \min^2 x)$ with $Y$ the Rec. 709
luminance of $x$, the shares are

```math
w = \arg\min_{w \ge 0,\ \sum_k w_k = 1} \lVert P^\top w - z \rVert^2 + \sum_k d_k w_k^2 + w \cdot (\beta + G^\top f)
```

solved exactly by trying the 63 non-empty ink subsets. It fits but is
not physical: its fitted "palette" $P$ is not the inks' colours, and the
cost terms do most of the work.

**The simulation.** Take a flat square of the colour, dither it with
plain Floyd–Steinberg in linear light against a fitted six-ink palette
(each pixel plus its incoming error clamped per channel, the nearest ink
under a fitted metric after a little noise, a fitted share of the error
diffused), and count the inks. The table has exactly the structure such
a simulation produces (three-ink faces, single-ink volumes from
clipping), which suggests (**hypothesis**) that the vendor built its
table this way, then tuned the light colours by hand: the simulation
misses exactly the white in light yellow-greens, the near-white greys
and the yellow wedge.

The constants of these formulas are not published here; for any
practical use, the table in [lut/](lut/) is more accurate.

## 11. Open questions

- **The mechanism.** Plain colour-space error diffusion (linear light,
  fitted palette and metric, about 83 % of the error) gets the
  checkerboards and the leak right and predicts about 82 % of block
  pixels, but misses flat-area shares by 2.5–3 %. Models steered by the
  table reproduce flat areas to under 1 % but fail the checkerboards and
  the leak. No single model tried fits all three. How the panel combines
  a colour error with the exact ink mixes of the table is unknown.
- **The perturbation.** Fixed per position, not periodic up to 128
  pixels, not a simple noise field or threshold map. Not recovered.
- **The borders.** Whether the panel drops the residual that would
  leave the frame, as the reference algorithm does, wraps it or
  reweights it onto the remaining neighbours was not measured.
- **Other panels.** All measurements come from one EM32DX. Whether other
  units, sizes or firmware versions use the same table is unknown.

## 12. Relation to the vendors' descriptions

Samsung describes its method as a "Color Imaging Algorithm": "probability
map extraction" followed by "blue-noise-based random sampling",
presented as an alternative to error diffusion
([Samsung Newsroom interview, June 2025](https://news.samsung.com/global/interview-i-thought-it-was-real-paper-the-story-behind-samsung-color-e-paper-the-digital-signage-solution-that-displays-2-5-million-colors-without-continuous-power)).
The probability map matches what is measured here. The "sampling", as
observed, behaves like error diffusion with a fixed perturbation, not
like independent sampling of each pixel.

Samsung's illustration in that article gives, for a pink, W 63, R 27,
Y 6, B 2, K 2, G 0.

## 13. Dithering your own pictures

A picture at the panel's exact size made only of the six pure colours is
shown unchanged ([§2](#2-pure-colours-pass-through)), so a picture can be
dithered on a computer and sent as pure colours. The algorithm below
does that. It is not the panel's algorithm: it has none of its special
cases (no pass-through, no plateaus, no window of solid yellow), and it
diffuses a colour error against the inks' real colours.

### Inks

The ink colours $P_k$ are in linear RGB, relative to the white ink,
measured from one RAW photo of flat patches:

| ink | $P_k$ |
|---|---|
| K black | (0.104, 0.096, 0.157) |
| W white | (1, 1, 1) |
| Y yellow | (1.075, 0.954, 0.113) |
| R red | (0.536, 0.150, 0.153) |
| B blue | (0.147, 0.251, 0.709) |
| G green | (0.276, 0.375, 0.349) |

They depend on the panel and on the light. The black, as measured under
this light, likely includes stray light.

### Wanted colour

Let $x$ be the input colour in linear light (sRGB with its transfer curve
removed), and $Y(c) = 0.2126\, c_r + 0.7152\, c_g + 0.0722\, c_b$ the
luminance of a colour $c$. With $Y_W = Y(P_W)$ the white ink's luminance
($Y_W = 1$ with the inks above, which are relative to white), lightness is
measured as

```math
\ell(c) = \left(\frac{Y(c)}{Y_W}\right)^p, \qquad p = \frac{1}{1.3},
```

that is, luminance with a gamma of 1.3. The exponent is fitted to the
panel: with it, the targets of three photos have the same mean luminance
as with the panel's own table. The two usual choices do worse on the
panel: linear light ($p = 1$) looks darker than the panel's own dither,
and CIE lightness ($p \approx 1/3$) lighter and flatter. A gamma of about
1.3 is also the usual end-to-end rendering gamma of displays, which
compensates for a screen darker than the original scene; that may be what
the panel's table aims for.

The input's lightness, bent by a shadow toe, is mapped onto the range the
inks can show, from black ink to white ink:

```math
\ell' = \frac{(1 + c)\, \ell(x)^2}{\ell(x) + c}, \qquad c = 0.05, \qquad
\ell_\mathrm{out} = \ell_K + (1 - \ell_K)\, \ell', \qquad Y_\mathrm{out} = Y_W\, \ell_\mathrm{out}^{1/p},
```

where $\ell_K = \ell(P_K)$ is the black ink's lightness. The toe leaves
black with zero slope, $\ell' \approx \ell^2 / c$, and joins
$\ell' \approx \ell$ higher up, with white unchanged. The darkest greys
thus stay close to solid black ink, as on the panel: flat greys 16, 32
and 48 get 99, 95 and 88 % black dots (the panel's table: 100, 97 and
86 %), where a straight line gives 95, 88 and 79 %. Faint strokes on a
near-black background then show as a few dots on clean black instead of
among scattered coloured dots. $c$ is fitted to those dark greys.

The wanted colour keeps the input's proportions between the black and
white inks, scaled to that luminance:

```math
v = P_K + g\, (P_W - P_K) \odot x, \qquad g = \frac{Y_\mathrm{out} - Y(P_K)}{Y\big((P_W - P_K) \odot x\big)},
```

where $\odot$ is the per-channel product. At $x = 0$ the formula reads
0/0; its limit is $P_K$.

### Target

The target is the mix of inks closest to $v$:

```math
s = \arg\min_{s \ge 0,\ \sum_k s_k = 1} \Big\lVert \sum_k s_k P_k - v \Big\rVert^2,
```

a non-negative least-squares problem, and the target colour is
$t = \sum_k s_k P_k$. Black and white give their own ink exactly. Pure
red, yellow and green do not give a single ink: step 1 maps them to
colours the inks cannot make, whose nearest mix lies on an edge of the
inks' range (pure red gives 75 % red ink and 25 % yellow), so a hue ramp
passes through them without flat bands. Pure blue does not: sRGB blue
lies far beyond the blue ink, which is darker and greener, and the blues
from about 225° to 255° of hue all have the blue ink itself as nearest
mix, a solid band narrower than the panel's. Projecting towards grey
instead removes the band but bleaches bright colours (pure yellow comes
out mostly white), so the nearest point is kept. The map from $x$ to
$t$ is continuous and depends on the input colour only, so it can be
computed once on a grid of colours and interpolated, like the panel's
table.

### Dither

Floyd–Steinberg (weights 7, 3, 5 and 1 sixteenths, as in
[§7](#7-a-reference-algorithm)), in the panel's native raster order: a
portrait picture is first turned a quarter-turn anticlockwise into the
native frame ([§3](#3-scan-order)), and turned back at the end. At each
pixel, with $e$ the error received from earlier pixels:

```math
w = \mathrm{clip}(t + e,\ -0.3,\ 1.4)
```

per channel, and the ink is

```math
k^* = \arg\min_k \big\lVert D\,\big(w + a\, n(x, y) - P_k\big) \big\rVert^2, \qquad a = 0.1,
```

with

```math
D = \begin{pmatrix} 2 & 0 & 0 \\ 0 & 1 & 0 \\ 0 & 0 & 1 \end{pmatrix} \begin{pmatrix} 0.2126 & 0.7152 & 0.0722 \\ 1 & -1 & 0 \\ \tfrac12 & \tfrac12 & -1 \end{pmatrix}:
```

an opponent space (luminance, red–green, yellow–blue) in which lightness
counts twice as much as colour. $n(x, y)$ is a fixed jitter, one value
per channel, read from three 64 × 64 blue-noise tiles (white noise,
high-pass filtered, mapped to a uniform distribution over
$[-\tfrac12, \tfrac12]$) by pixel position, so the result is
deterministic. The error passed on is $w - P_{k^*}$, without the jitter;
error leaving the frame is dropped.

Send the chosen inks as the pure colours, at the panel's exact size.

### Constants

- **Measured:** the ink colours and the scan order.
- **Standard:** the sRGB transfer curve, the Rec. 709 luminance weights
  and Floyd–Steinberg's weights.
- **Fitted to the panel's table:** the exponent $p$ and the toe $c$,
  then confirmed by eye on the panel.
- **Tuned by eye** on the panel: the lightness weight 2 and the jitter
  amplitude $a$.
- **Chosen, not varied:** the clip bounds.

### Results

Blind A/B comparisons on the panel, by one observer, judged on overall
preference (grain, contrast, gradients, faithfulness to the original):

- **Hue ramps** (yellow, red, magenta, blue, cyan, green): this algorithm
  is smoother. The panel shows flat bands near red, blue and green; this
  algorithm only a narrower one at blue.
- **Ordinary photos:** mostly level. With the shadow toe, a mountain
  landscape was preferred to the panel's own dither, and the toe was
  preferred to a straight lightness line on a dark photo. The panel still
  shows faint dark detail (grey strokes on a near-black background)
  better, against every variant tried.

![A saturated hue ramp dithered by the model of the panel (top) and by this algorithm (bottom)](figures/ramp-compare.png)

*A saturated hue ramp, from yellow through red, magenta, blue, cyan and
green back to yellow, 720 × 96 pixels enlarged twice, drawn in the
inks' measured colours, brightened as in the README's examples. Top: the
reference model of [§7](#7-a-reference-algorithm) with the panel's table
and pass-through, a simulation, not a photo of the panel; its flat bands
of red, blue and green come from the table's plateaus and the
pass-through, which the model reproduces. Bottom: this algorithm.*

Variants that did not do better:

- colour error diffusion with a larger jitter (0.2–0.35);
- edge-enhanced threshold modulation (Eschbach);
- barycentric thresholding within a Delaunay split of the inks
  (E Ink US 11,265,443), which produced runaway streaks;
- choosing the ink within one tetrahedron of inks, as in MBVQ.

References:

- E Ink, [US 11,265,443](https://patents.google.com/patent/US11265443):
  barycentric thresholding;
- E Ink, [US 12,249,291](https://patents.google.com/patent/US12249291):
  blooming;
- Eschbach, [US 5,045,952](https://patents.google.com/patent/US5045952):
  edge-enhanced error diffusion.

For photos, the panel's own dither is as good or better: send them as
they are. For gradients and flat colour art, dithering with this
algorithm avoids the panel's bands.
