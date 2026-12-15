# How the EM32DX dithers

This document describes how the Samsung EM32DX (E Ink Spectra 6, six
inks) turns a full-colour picture into ink dots. The algorithm is the
one in the preview renderer of Samsung's E-Paper app for Android, with
three changes. Given a picture and Samsung's two tables, it reproduces
the panel's ink dots from the picture alone: on test cards that played no
part in finding it, 15 dots of 969,651 differ, and those look like
reading errors; on six full-screen pictures, landscape and portrait, 1 of
820,085 does ([§9](#9-accuracy)). Each statement is marked by how it is
known:

- **app**: read from the app's renderer;
- **measured**: read from macro photographs of the panel's output;
- **fitted**: a value chosen because it matches the measurements best,
  not read from any code.

The panel's own firmware is encrypted and was not read. Samsung's two
tables (a table of ink logits and a blue-noise mask) are described here
but not reproduced: see [§7](#7-samsungs-tables).

Contents:

1. [Inks and input](#1-inks-and-input)
2. [The algorithm in brief](#2-the-algorithm-in-brief)
3. [Preprocessing](#3-preprocessing)
4. [Pure colours](#4-pure-colours)
5. [Scan order](#5-scan-order)
6. [The dithering step](#6-the-dithering-step)
7. [Samsung's tables](#7-samsungs-tables)
8. [How it was identified](#8-how-it-was-identified)
9. [Accuracy](#9-accuracy)
10. [Ink mixes of flat areas](#10-ink-mixes-of-flat-areas)
11. [Open questions](#11-open-questions)
12. [Relation to the vendors' descriptions](#12-relation-to-the-vendors-descriptions)
13. [Dithering your own pictures](#13-dithering-your-own-pictures)

## 1. Inks and input

The six inks, in the order the algorithm uses them, with the colour each
stands for in the error diffusion (**app**):

| index | ink | pure colour | colour in the error diffusion |
|---|---|---|---|
| 0 | K black | `#000000` | (0, 0, 0) |
| 1 | B blue | `#0000FF` | (0, 36, 154) |
| 2 | G green | `#00FF00` | (20, 85, 16) |
| 3 | R red | `#FF0000` | (154, 0, 0) |
| 4 | Y yellow | `#FFFF00` | (255, 235, 0) |
| 5 | W white | `#FFFFFF` | (255, 255, 255) |

The order matters: it is the order in which the ink probabilities are
accumulated ([§6](#6-the-dithering-step)). The measured table in
[lut/](lut/) uses another order, K W Y R B G.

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

## 2. The algorithm in brief

1. **Native frame.** A portrait picture is turned a quarter-turn
   anticlockwise into the native 2560 × 1440 frame
   ([§5](#5-scan-order)).
2. **Preprocessing.** Each pixel goes through a power curve, a chroma
   gain and a tone curve ([§3](#3-preprocessing)).
3. **Pass-through.** A pixel whose preprocessed colour is pure black,
   white, green or yellow is shown in that ink and takes no part in the
   error diffusion. Pure red and pure blue are dithered like any other
   colour ([§4](#4-pure-colours)).
4. **Dithering.** The other pixels are visited in raster order. Each
   pixel's colour plus the error it has received is rounded, its chroma
   is compressed in some hues, a table gives six ink probabilities for
   that colour, and a fixed blue-noise threshold picks one ink from
   them. The difference between the colour and the chosen ink's colour
   is passed on with the Floyd–Steinberg weights
   ([§6](#6-the-dithering-step)).
5. **Back.** A portrait picture is turned back.

The result is deterministic: a repeated test card read back 99.998 %
identical (**measured**). The same content at another position gives a
different pattern, since the threshold depends on the position.

## 3. Preprocessing

Every pixel of the picture goes through three steps, each from 8-bit
values to 8-bit values (**app**; the panel reports the app's default
picture settings, VIVID mode, gamma 0, and these are the settings
measured here). Steps 2 and 3 are in integer arithmetic, and their
rounding is part of the algorithm: variants that round otherwise predict
the panel worse. As in [§6.2](#62-chroma-compression),
$\lfloor\cdot\rfloor$ rounds down, for negative values too.

1. **Power curve.** Each channel $v$ becomes
   $\mathrm{round}\big(255\,(v/255)^{\gamma}\big)$. The app holds a family
   of such curves, $\gamma = 1 + 0.1\,r$ for $r = 0 \ldots 14$, and picks
   $r = 11 - g$ for the picture setting gamma $g$; at the default
   $g = 0$, $\gamma = 2.1$. This takes the sRGB values to roughly linear
   light: mid-grey 128 becomes 60.
2. **Chroma gain.** Colours are made 20 % more saturated at the same
   luma: with $Y = 0.2126\,R + 0.7152\,G + 0.0722\,B$ (BT.709 luma, on the
   values of step 1), each channel $c$ becomes about $Y + 1.2\,(c - Y)$.
   Exactly, with 1230/1024 for the gain:

   ```math
   \begin{aligned}
   t  &= \lfloor (-44908\,R - 150792\,G - 15244\,B) / 1024 \rfloor, \\
   R' &= \lfloor (1230\,R + t) / 1024 \rfloor, \\
   B' &= \lfloor (1230\,B + t) / 1024 \rfloor, \\
   G' &= G + \lfloor (304\,(R - R') + 103\,(B - B')) / 1024 \rfloor.
   \end{aligned}
   ```

   $t$ is $-0.2\,Y$ in units of 1/1024, and $G'$ is the value that keeps
   the luma, given $R'$ and $B'$. The three results are then clamped to
   0–255, after $G'$ is computed.
3. **Tone curve.** A fixed curve, the same for the three channels, that
   keeps 0 and 255 and lifts the mid-tones by at most 6 levels (128
   becomes 134). It is two quadratic bends, one up and a smaller one
   down, in units of 1/64 of a level, where 255 is 16320:

   ```math
   \begin{aligned}
   u(z) &= z\,(16320 - z), \qquad
   h(z) = \big\lfloor \big(u(z) + \lfloor u(z)/1024 \rfloor + 512\big) / 4096 \big\rfloor, \\
   y_1 &= 64\,v + \lfloor (300\, h(64\,v) + 2048) / 4096 \rfloor, \\
   y_2 &= y_1 - \lfloor (200\, h(y_1) + 2048) / 4096 \rfloor, \qquad
   v' = \lfloor y_2 / 64 \rfloor.
   \end{aligned}
   ```

The preprocessed picture, not the original, is what the dithering sees.
It turns some colours into pure ones: greys up to 13 become pure black,
$(255, 255, b)$ becomes pure yellow up to $b = 106$, $(255, g, 0)$ pure
red up to $g = 55$, $(0, 255, b)$ pure green up to $b = 94$. Pure white
stays the only colour that becomes white.

## 4. Pure colours

Two things happen to pure colours: single pixels of four of them are
left out of the dithering, and a picture made only of the six is shown
unchanged.

### 4.1 Pixels that pass through

**Measured.** A pixel is shown in its own ink, whatever its
surroundings, when its preprocessed colour is

- exactly black $(0, 0, 0)$, green $(0, 255, 0)$ or white
  $(255, 255, 255)$, or
- yellow within one level per channel: red and green at least 254 and
  blue at most 1.

Such a pixel neither receives nor passes on any diffused error: the
error sent to it is dropped. It therefore acts as a wall: a square
surrounded by a one-pixel black line dithers exactly as it does alone.

**Pure red and pure blue do not pass through.** They are dithered like
any other colour, with the error they receive and the error they leave.
On their own the odds are all on their own ink, so a red or blue area is
solid. Next to other colours, the error coming from these can tip a red
or blue pixel to another ink: in two regions where random pure pixels
were mixed with other colours, 173 of 11,391 red pixels came out yellow,
white or green, and 9 of 10,968 blue ones in another ink. The algorithm
predicts each of these dots, with its ink.

The test is made on each pixel after preprocessing, so it also catches
the colours that preprocessing makes pure ([§3](#3-preprocessing)). The
app has no test per pixel: this one is the first of the three changes
([§8](#8-how-it-was-identified)). Evidence, over all the cards of
[§8](#8-how-it-was-identified): 80,423 of 80,426 black pixels, 139,353 of
139,356 green ones, all 12,286 white ones and 50,909 of 50,918 yellow
ones are in their own ink. The tolerance holds for yellow only: pixels
one level off black do come out in other inks, as the algorithm
predicts. For white it cannot be tested, since no colour of the picture
gives 254 on its three channels after preprocessing.

### 4.2 Pictures made only of pure colours

**Measured.** A picture at the panel's exact size made only of the six
pure colours, red and blue included, is displayed unchanged, pixel for
pixel (verified on a card of random pure pixels and on pictures
dithered beforehand).

This is a test on the whole picture, separate from the per-pixel one, and
one pixel of any other colour is enough to fail it: the whole picture is
then dithered, and its red and blue pixels are no longer guaranteed. To
keep control of every dot, make every pixel pure.

Dithering a pure picture would change it very little, which hides the
test: black, white, green and yellow pixels pass through and leave no
error, and the error of red and blue ones rarely tips another red or blue
pixel: a blue pixel surrounded by red has about one chance in 2,000 of
coming out red. The test shows on a card made for it: about four fifths
red and one fifth blue, with blue pixels wherever the threshold of
[§6](#6-the-dithering-step) makes the dithering turn them red, and small
patches of the four other colours. It was sent in two versions, twice
each:

| picture | the 51 dots in view that dithering changes | all dots in view |
|---|---|---|
| pure colours only | all 51 as in the picture | 136,700, none different from the picture |
| the same, its last pixel grey (128, 128, 128) | all 51 changed, as predicted | 136,698, none different from the algorithm's |

The grey pixel is the last one in scan order ([§5](#5-scan-order)), so
its own error cannot reach any other: it acts only by failing the test.

**App.** The app makes the same test, on the picture as received, before
any preprocessing. On the panel, whether colours that only preprocessing
makes pure ([§3](#3-preprocessing)) would pass the test was not measured.

**Interpretation.** Showing pure pictures unchanged lets a picture that
was already dithered survive the panel's single input path. The
per-pixel pass-through keeps black, white, green and yellow text and
lines clean next to a photo.

## 5. Scan order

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
a pixel passes its error to, with the Floyd–Steinberg weights. Inset: a
portrait picture is turned a quarter-turn anticlockwise into the native
frame, dithered, then turned back.*

Both orientations were measured, with test cards of the matching size,
and in both the algorithm, scanning in this order, reproduces the panel's
dots on full-screen pictures ([§9](#9-accuracy)). In portrait the order of
the two operations is settled too: the picture is turned first, then
dithered. On two portrait photos, 0 of about 136,600 dots are wrong; with
the picture turned the other way, or dithered upright and turned
afterwards, 59–70 % of the dots are. The blue-noise threshold of
[§6](#6-the-dithering-step) is indexed in the native frame: shifting it
by one pixel in any direction drops the prediction sharply.

## 6. The dithering step

All of this section is **app**, except the chroma compression
([§6.2](#62-chroma-compression)), which the panel does differently.

### 6.1 Steps

Every pixel that does not pass through
([§4.1](#41-pixels-that-pass-through)) is visited in raster order, in
native coordinates ($x$ to the right, $y$ downward). An error buffer
holds, for every pixel, its preprocessed colour plus the error received
so far, in single-precision floating point.

1. **Read.** $c = \mathrm{clamp}(\mathrm{round}(\text{buffer}), 0, 255)$
   per channel, rounding halves up.
2. **Chroma compression.** $c' = s(c)$ ([§6.2](#62-chroma-compression)).
3. **Lookup.** Six logits $L_k(c')$ are interpolated trilinearly in
   Samsung's table ([§7](#7-samsungs-tables)), at $c'$ clamped to
   0–255.
4. **Probabilities.** $p_k = e^{\tau L_k} / \sum_j e^{\tau L_j}$, with
   the temperature $\tau = 10$.
5. **Choice.** With $u = M(x, y)$ the blue-noise mask's value at the
   pixel ($0 \le u < 1$), the ink is the first $k$, in the order
   K B G R Y W, such that $(1 - u) + p_0 + \ldots + p_k \ge 1$, that is
   $p_0 + \ldots + p_k \ge u$: the inverse of the cumulative
   distribution at a fixed threshold. If rounding leaves none, the ink
   is W.
6. **Error.** $e = c' - P_k$ per channel, with $P_k$ the ink's colour in
   the error diffusion ([§1](#1-inks-and-input)). It is neither clipped
   nor damped.
7. **Diffusion.** $e$ is added to the buffer of the four neighbours with
   the Floyd–Steinberg weights:

| neighbour | weight |
|---|---|
| $(x+1, y)$ | 7/16 |
| $(x-1, y+1)$ | 3/16 |
| $(x, y+1)$ | 5/16 |
| $(x+1, y+1)$ | 1/16 |

Steps 3 to 5 are in single precision too. The interpolation goes along
$R$, then $G$, then $B$, each time as $(1 - w)\, a + w\, b$ with a fused
multiply-add: $w\, b$ is rounded, the rest is not until the sum. The
exponential is taken of $\tau L_k - 10$, and the sum of step 5 runs from
left to right, starting with $1 - u$. This only matters when the sum
falls within rounding of the threshold, which is rare: done in double
precision instead, the algorithm picks another ink at 4 places in the 12
million dots of the reference set, and at each the panel shows the ink
of the single-precision one.

Error that would fall outside the frame is dropped, as in the app.
**Measured** for the native frame's left and right edges, which in a
portrait picture are its top and bottom: on four full-screen photos, two
in each orientation, every other treatment tried at either edge
mispredicts at least 7,200 of about 136,700 dots, where dropping the error
mispredicts at most one. The others: carried on to the other side of the
picture, on the same row or the next; folded back onto the edge pixel
below; mirrored; shared among the neighbours that remain; and edge pixels
that pass on no error at all. The error leaving the bottom row has no
later pixel to reach.

Error that reaches a pixel that passes through is dropped.

Since the buffer is clamped at the read and the error is taken from the
clamped colour, error beyond the 0–255 range is lost: a colour the inks
cannot reach does not pile up error.

### 6.2 Chroma compression

The colour $c$ is converted to BT.601 YCbCr, without the offsets of the
video range. The whole step is in integer arithmetic, and its rounding
matters as much as the rest. $\lfloor\cdot\rfloor$ rounds down, for
negative values too:

```math
\begin{aligned}
y   &= \lfloor (1052\,R + 2065\,G + 401\,B + 512) / 1024 \rfloor, \\
c_b &= \lfloor (-607\,R - 1192\,G + 1799\,B + 512) / 1024 \rfloor, \\
c_r &= \lfloor (1799\,R - 1506\,G - 293\,B + 512) / 1024 \rfloor.
\end{aligned}
```

The coefficients are the standard's (0.257, 0.504, 0.098 for $y$, and so
on) in units of 1/4096, so $y$, $c_b$ and $c_r$ count quarters of a
level, that is 1/1024 of the 8-bit range; $c_b$ and $c_r$ stay within
±448. The chroma is compressed with the curve

```math
t_k(x) = \mathrm{round}\big(k \tanh(x / k)\big),
```

linear near 0 and saturating at $\pm k$, rounded to the nearest integer
with halves away from zero. The knee $k$ is a whole number. The cases are
decided on $c_b$ and $c_r$ before either is changed:

- **$c_b \ge 0$ and $c_r < 0$** (cyans, blues, and the boundary with
  the greens): $c_r \leftarrow t_k(c_r)$, with a knee that slides from
  205 to 51 as $c_b$ grows:

  ```math
  w = \min(25\, c_b,\ 256), \qquad
  k = \big\lfloor \big((256 - w) \cdot 205 + w \cdot 51\big) / 256 \big\rfloor,
  ```

  that is 205, 189, 174, 159, 144, 129, 114, 99, 84, 69, 54 for
  $c_b = 0 \ldots 10$, and 51 from $c_b = 11$ on.
- **$c_b > 0$** (blue, violet, purple, and the cooler cyans and
  magentas): $c_b \leftarrow t_{205}(c_b)$, whatever the sign of $c_r$.
- **$c_b < 0$ and $c_r < 0$** (greens and yellow-greens): with max and
  min taken over $|c_b|$ and $|c_r|$,

  ```math
  g = \lfloor 256\,(\max - \min) / \max \rfloor, \qquad
  c_b \leftarrow \big\lfloor \big(g\, t_{205}(c_b) + (256 - g)\, c_b + 128\big) / 256 \big\rfloor.
  ```

  The compression is full when one component dominates and vanishes when
  both are equal.
- **Otherwise** (yellows, oranges, reds; $c_r \ge 0$ with $c_b \le 0$):
  unchanged.

On the line $c_b = 0$ only $c_r$ is compressed, with the knee 205.

$c'$ is the result converted back to RGB, with $y$ unchanged:

```math
\begin{aligned}
R' &= \lfloor (4769\,y + 6537\,c_r + 8192) / 16384 \rfloor, \\
G' &= \lfloor (4769\,y - 3330\,c_r - 1605\,c_b + 8192) / 16384 \rfloor, \\
B' &= \lfloor (4769\,y + 8263\,c_b + 8192) / 16384 \rfloor.
\end{aligned}
```

$c'$ can leave 0–255; only the lookup clamps it.

Both the lookup and the error use $c'$, so the compression changes both
which inks are drawn and how much error is passed on: a saturated blue
is drawn and accounted for as a less saturated one.

The conversions, the tanh curve and the blend weight $g$ are the app's,
and so is the knee on $c_b$ but for its rounding: the app's is 0.2, that
is 204.8 units. The app, however, compresses only when $c_b > 0$ and
$c_r > 0$, with the weights the other way round, and never touches
$c_r$. The knees 205 and 51 and the slide between them are **fitted**:
found by testing values and forms against the panel's dots, not read
from any code. They are sharply determined: a knee one unit higher or
lower, at any $c_b$ from 0 to 12, predicts the panel worse, and so does
rounding $k$ to the nearest integer instead of down
([§8](#8-how-it-was-identified)).

### 6.3 Pseudocode

```text
inks = [K, B, G, R, Y, W]
P    = [(0,0,0), (0,36,154), (20,85,16), (154,0,0), (255,235,0), (255,255,255)]

if every pixel of picture is exactly one of the six pure colours:
    show picture as it is, and stop                             # section 4.2

img = rotate_anticlockwise(picture) if portrait else picture   # 2560 x 1440
pre = preprocess(img)                                           # section 3, per pixel
buf = float32 copy of pre

for y in 0 .. 1439:
    for x in 0 .. 2559:
        if pre[x, y] passes through:        # section 4.1
            out[x, y] = that ink            # buf[x, y] is discarded
            continue
        c  = clamp(round_half_up(buf[x, y]), 0, 255)   # per channel
        c2 = compress_chroma(c)                         # section 6.2
        L  = trilinear(T, clamp(c2, 0, 255))            # six logits
        p  = softmax(10 * L)                            # float32
        u  = M[x, y]                                    # 0 <= u < 1
        k  = first k such that (1 - u) + p[0] + ... + p[k] >= 1   # or W
        out[x, y] = inks[k]
        e  = c2 - P[k]                                  # per channel
        for (dx, dy, w) in [(+1, 0, 7/16), (-1, +1, 3/16),
                            (0, +1, 5/16), (+1, +1, 1/16)]:
            if (x + dx, y + dy) is inside the frame:
                buf[x + dx, y + dy] += w * e

out = rotate_clockwise(out) if portrait else out
```

The preprocessing of one pixel, in integers after the power curve; `//`
and `>>` round down:

```text
def preprocess(R, G, B):
    R, G, B = (round(255 * (v / 255) ** 2.1) for v in (R, G, B))
    t  = (-44908*R - 150792*G - 15244*B) >> 10
    R2 = (1230*R + t) >> 10
    B2 = (1230*B + t) >> 10
    G2 = G + ((304*(R - R2) + 103*(B - B2)) >> 10)
    return (tone(clamp(v, 0, 255)) for v in (R2, G2, B2))

def tone(v):
    h(z) = (z*(16320 - z) + ((z*(16320 - z)) >> 10) + 512) >> 12
    y1 = 64*v + ((300*h(64*v) + 2048) >> 12)
    y2 = y1   - ((200*h(y1)   + 2048) >> 12)
    return y2 >> 6
```

The chroma compression, all in integers except the tanh:

```text
def compress_chroma(R, G, B):
    y  = ( 1052*R + 2065*G +  401*B + 512) >> 10
    cb = ( -607*R - 1192*G + 1799*B + 512) >> 10
    cr = ( 1799*R - 1506*G -  293*B + 512) >> 10
    t(x, k) = round_half_away_from_zero(k * tanh(x / k))
    cb2, cr2 = cb, cr
    if cb >= 0 and cr < 0:
        w   = min(25 * cb, 256)
        k   = ((256 - w) * 205 + w * 51) >> 8
        cr2 = t(cr, k)
    if cb > 0:
        cb2 = t(cb, 205)
    elif cb < 0 and cr < 0:
        hi, lo = max(|cb|, |cr|), min(|cb|, |cr|)
        g   = ((hi - lo) * 256) // hi
        cb2 = (g * t(cb, 205) + (256 - g) * cb + 128) >> 8
    return ((4769*y + 6537*cr2            + 8192) >> 14,
            (4769*y - 3330*cr2 - 1605*cb2 + 8192) >> 14,
            (4769*y + 8263*cb2            + 8192) >> 14)
```

Output the chosen inks as the pure colours; at the panel's exact size
the panel shows such an image unchanged
([§4.2](#42-pictures-made-only-of-pure-colours)). For a preview, draw
them in the inks' measured colours ([§1](#1-inks-and-input)) instead.

## 7. Samsung's tables

Two tables complete the algorithm. Both are assets of Samsung's public
E-Paper app for Android; they belong to Samsung and are not reproduced
here. The algorithm is the same in app versions 1.1.1 to 1.3.1, and
1.3.1's tables are the ones that match the panel; from 1.3.2 on, the app
no longer renders previews itself and no longer carries them.

- **The logits table $T$.** Six values per colour, one per ink, on a
  65 × 65 × 65 grid over $(R, G, B)$ with nodes every 4 levels (0, 4, …,
  256), in single precision. For a channel value $v$ the cell is
  $\lfloor v/4 \rfloor$ and the weight $(v \bmod 4)/4$; the logits, not
  the probabilities, are interpolated trilinearly. Its colour space is
  that of $c'$: after the power curve, the chroma gain, the tone curve
  and the chroma compression. At some nodes an ink gets a logit so low
  that it is excluded. Through the softmax at temperature 10, it is what
  Samsung calls the "probability map".
- **The blue-noise mask $M$.** One value per native pixel, 2560 × 1440,
  in single precision, uniformly distributed over $[0, 1)$, indexed
  $y \cdot 2560 + x$ in the native frame. It covers the whole frame and
  does not repeat, which is why the panel's perturbation showed no
  period. As blue noise, it varies fast from one pixel to the next, which
  spreads the chosen inks evenly.

Without the tables the algorithm cannot be run exactly. The measured
flat-area ink mixes of [§10](#10-ink-mixes-of-flat-areas) are an
approximation of their combined effect on flat colours.

## 8. How it was identified

**Measurements.** Test cards at the panel's exact size were shown on the
panel and photographed with a macro lens by a tethered camera rig, at
10–12.5 camera pixels per panel pixel, and every ink dot was read: a
reference set, two later sweeps and a set of full-screen pictures, about
16.8 million dots in all. All are in the native landscape frame but two
full-screen pictures, sent in portrait. The reference set:

- 19,608 flat squares of 23 × 23 dots: 9,804 colours, each twice at
  different positions (the 17³ lattice over sRGB; one channel 4 or 8
  levels from 0 or 255; and dense samples of cyans, light blues, light
  yellows and mid-greys);
- 440 squares of 23 × 23 holding ramps and two-dimensional gradients;
- 15 regions of 408 × 240 dots: 13 crops of pictures, a hue × lightness
  ramp and a grey ramp.

Every square and region is bordered by pure black lines, so each is an
independent dithering problem ([§4](#4-pure-colours)): about 12.1 million
dots.

**Reading accuracy.** The rig reads a known card (a picture already
dithered to pure colours, which the panel shows unchanged) every ten
cards: 99.990–99.999 % of its dots read right, the errors being dust
specks and glints. In the 15 regions, each dot is read together with its
eight neighbours, whose light bleeds into it: read alone, a white dot
among blue ones can pass for yellow, and a black one for red. Checked on
eight pure-ink images, which the panel shows unchanged, each
photographed twice, this reading gets 0 to 2 dots wrong out of 97,920
per photo, where reading each dot alone gets up to 1,295 wrong. Each
region was shown and photographed twice: the two reads are identical in
7 of the 15 regions and differ on 1 to 10 dots of 97,920 in the others.
The 40 dots on which they differ, over all the regions, are left out of
the scores.

**A second panel.** A second EM32DX with the same firmware (1050.1)
dithers identically: a flat-squares card shown on both agreed on 33,327
of 33,327 dots. The region reads used here are the second panel's. The
first panel's, made without the neighbours, agree with them on at least
99.99 % of the dithered dots in 11 regions. In the four others, they
take white for yellow, or black for red, on 12–21 % of the dots; apart
from these two confusions, they agree on at least 99.96 %.

**A boundary sweep.** A further 2,925 flat colours, on 20 cards (4,200
squares of 23 × 23, about 2.2 million dots, read on the second panel),
sample the boundary between greens and cyans and the neighbourhood of
the greys, where the rule for negative $c_r$ starts and changes. Each
input is chosen so that its preprocessed colour lands on a target in
the YCbCr of [§6.2](#62-chroma-compression): every $c_b$ from −8 to +8
crossed with $c_r$ from +2 down to −384 and $y$ from 280 to 600 (2,319
colours); every reachable $(c_b, c_r)$ with $|c_b|, |c_r| \le 12$ and
one of them within 3, at eight lightnesses (506); and 100 saturated
controls. The knees were fitted on this sweep and on the part of the
reference set that is not held out ([§9](#9-accuracy)).

**A confirmation sweep.** 1,710 squares of 23 × 23 on ten cards of the
second panel (904,590 dots) cover the slide of the knee and pictures
that are not flat: 480 flats at $c_b$ from 0 to 14 and $c_r$ from −32
down, 370 flats of random colours, 250 gradients between four random
colours, 250 squares of random or jittered pixels, and 360 squares that
mix near-pure colours with others. One more card holds 171 squares
(90,459 dots) that start at or just off a colour that preprocessing
makes pure, and two cards hold one region of 360 × 216 dots each
(155,520 dots), without lines, where exact pure pixels are mixed with
other colours. The first two cards of the sweep helped choose the
pass-through rule; the other eight, and the three further cards, played
no part in finding the algorithm.

**Full-screen pictures.** Eight pictures, shown on the second panel,
fill the whole frame, with no lines to isolate an area, so the error runs
through the picture from its first row. The camera sees a window of about
464 × 305 dots, at native $x$ 2019–2482 and $y$ 218–522: the dots
compared there depend on everything drawn above them, up to the left,
right and top edges of the frame.

- Four photos, two in landscape and two in portrait, chosen so that each
  way of treating the error at the left or right edge
  ([§6.1](#61-steps)) would change thousands of dots in the window.
- A card of extremes, without a single pixel that passes through:
  every-pixel random colours, random near-pure corners of the colour
  cube, near-white and near-black noise, a saturated gradient, and a
  random mix of pure red, blue, magenta and cyan.
- A card of graphics: small anti-aliased text (dark on light, light on
  dark, yellow on blue, white on a photo), one-pixel lines in three
  directions, one-pixel checkerboards and stripes of opposed colours, on
  flat and on photo backgrounds.
- The two versions of the pure-colour card of
  [§4.2](#42-pictures-made-only-of-pure-colours).

The predicted dots were saved before the cards were shown. Each card was
photographed twice. A dot counts as different when both photos disagree
with the prediction, which leaves out most reading errors.

**The app.** The E-Paper app's renderer, analysed statically, contains a
complete dithering of this kind: preprocessing, a logits table, a
blue-noise mask, Floyd–Steinberg. Run on the reference set unchanged, it
predicts the panel's dots only in part (83 % on flat squares, see
[§9](#9-accuracy)), and it drifts: its accuracy falls along each square,
the sign of a small error made at every dot. With three changes it
reproduces them:

1. a pass-through test made per pixel on the preprocessed colour, for
   black, white, green and yellow
   ([§4.1](#41-pixels-that-pass-through));
2. the chroma compression on the whole $c_b > 0$ half-plane, without
   the app's blend, plus the compression of negative $c_r$ there and on
   its edge $c_b = 0$, with a knee that slides with $c_b$
   ([§6.2](#62-chroma-compression));
3. the blended compression in the green quadrant, $c_b < 0$ and
   $c_r < 0$.

Everything else is the app's, unchanged: its rounding, its float32
buffer, its lookup, its table, its temperature and its palette.
Variants that each fitted worse:

- rounding or number formats other than the app's (floor, truncation,
  float64, fixed point), a lookup that adds back the part beyond 0–255,
  error taken from the colour before compression or including the part
  beyond 0–255, clamps on the buffer;
- other gamma rows, other chroma gains, BT.601 luma in the gain;
- other knees on $c_b$ (from 0.1 to 0.5, and 204 or 204.8 units instead
  of 205), compression of $c_r$ also when $c_r > 0$, compression on the
  warm side ($c_b < 0$, $c_r > 0$), the app's blend direction in the
  green quadrant;
- for negative $c_r$: a fixed knee, a knee sliding with $c_b/|c_r|$, an
  exponential or reciprocal profile, a ramp on the compression's weight
  instead of its knee, a slide without the whole-number knees, other
  lengths of the slide, the rule extended into $c_b < 0$, its boundary or
  its slide decided on the unrounded or floored $c_b$;
- pass-through of red or blue, no pass-through of black, white or green,
  a tolerance of one level on black or green, and none or two levels on
  yellow;
- offsets of the palette by 1 or 2 levels, a different temperature,
  per-ink offsets or scales of the logits;
- tables refitted to the panel's dots: none beats the app's table;
- other kernels (Jarvis–Judice–Ninke, Stucki, Burkes, Sierra,
  Atkinson), serpentine scans.

Before the app was analysed, models built from the measurements alone
had also ruled out plain Floyd–Steinberg on colours with any palette,
sharpening before dithering, damping or capping the error, rounding the
input to fewer levels, E Ink's patented methods (mask dithering without
diffusion, US 11,869,451 B2; error diffusion with projection onto the
gamut, US 10,467,984 B2), tone-dependent kernels (Ostromoukhov; Zhou
and Fang) and independent per-pixel sampling of ink shares.

## 9. Accuracy

**Free-running**, the algorithm gets the picture and the two tables and
dithers on its own; its dots are then compared with the panel's, one by
one. This is a severe test: one differing ink changes the error passed
on, and from there the two dithers drift apart.

| cards | dots | different | identical |
|---|---|---|---|
| **not used to find the algorithm** | **969,651** | **15** | **99.998 %** |
| – confirmation sweep, last eight cards | 723,672 | 6 | 99.999 % |
| – squares starting at near-pure colours | 90,459 | 8 | 99.991 % |
| – regions mixing pure pixels with others | 155,520 | 1 | 99.999 % |
| **used to find it** | | | |
| – confirmation sweep, first two cards | 180,918 | 2 | 99.999 % |
| – boundary sweep | 2,221,800 | 9 | > 99.999 % |
| – reference set | 12,074,152 | 686 | 99.994 % |

Cards were used in two ways. The knees of
[§6.2](#62-chroma-compression) were fitted on the boundary sweep and on
the reference set less its held-out part (10 % of the squares and of the
regions' 24 × 24 tiles). The pass-through rule of
[§4.1](#41-pixels-that-pass-through) was chosen on the whole reference
set, held-out part included, and on the first two cards of the
confirmation sweep. So the held-out scores below are independent for the
knees but not for the pass-through, and only the first rows of the table
above are independent of both. As a check that the panel's dots do not
leak into the result, replacing them by random inks before running the
algorithm leaves its output the same.

On full-screen pictures ([§8](#8-how-it-was-identified)), which played no
part in finding the algorithm either and were predicted before they were
shown:

| picture | dots | different, first photo | second photo | in both |
|---|---|---|---|---|
| landscape photo 1 | 136,873 | 4 | 8 | 1 |
| landscape photo 2 | 136,700 | 0 | 3 | 0 |
| portrait photo 1 | 136,633 | 0 | 0 | 0 |
| portrait photo 2 | 136,648 | 1 | 1 | 0 |
| extremes | 136,610 | 1 | 0 | 0 |
| graphics | 136,621 | 2 | 1 | 0 |
| **together** | **820,085** | **8** | **13** | **1** |

The one dot lies on the edge of the window, where a dot is read without
all its neighbours. The pure-colour card that fails the test of
[§4.2](#42-pictures-made-only-of-pure-colours), shown twice, has none
wrong of 136,698.

**The held-out part of the reference set**, against the app's algorithm
unchanged:

| held out | flat squares | ramp squares | regions |
|---|---|---|---|
| dots identical, this algorithm | 99.997 % | 100 % | 99.999 % |
| dots identical, the app's | 75.1 % | 65.4 % | 66.6 % |
| ink-count difference, this algorithm | 0.00003 | 0 | 0.00001 |
| ink-count difference, the app's | 0.053 | 0.094 | 0.024 |
| teacher-forced, this algorithm | 99.98 % | 100 % | 99.99 % |
| teacher-forced, the app's | 83.1 % | 74.1 % | 72.3 % |

The ink-count difference is the total variation between the two ink
counts, per square or 24 × 24 tile: it compares the colours seen rather
than the dots. Teacher-forced, the error buffer is built from the inks
read on the panel instead of the algorithm's own, so that a wrong
prediction does not carry over to the next dots; it is the fairer score
for an algorithm that is only partly right. Here it is slightly lower
than free-running, because one misread dot puts a wrong error into the
buffer and spoils the prediction of the dots after it. In each of the 15
regions, free-running, at most 2 dots of about 97,900 differ.

**What differs.** The remaining differences look like reading errors.
This is a judgement, not a proof; its grounds are:

- They stay isolated. Had the panel really drawn another ink there, its
  error would have changed the dots that follow, and the two dithers
  would have drifted apart.
- The 17 on the confirmation cards were looked at one by one: each time
  the algorithm gave the ink that was read a probability below 0.002.
  Some are on one spot of the panel that reads white on several cards
  (dust, or a stuck dot).
- In the reference set, 385 of the 686 are on four flat squares of
  blue on the first panel, all of two kinds: yellow read for white, and
  green for blue, colours that look alike when a dot is read without its
  neighbours. The 301 others are 0.0025 % of the dots, no more than the
  rig gets wrong on its known cards.

## 10. Ink mixes of flat areas

**Measured.** Over a flat area of one colour, the panel uses each ink in
a fixed proportion. These proportions follow from the algorithm (the
table, the threshold and the diffusion together), but they were measured
directly first, and they remain the simplest summary of what the panel
shows for each colour. They are published in [lut/](lut/) as a
22 × 22 × 22 table over sRGB, fitted to the rig's counts, with the raw
counts; see [lut/README.md](lut/README.md) for the format, a lookup and
its accuracy (1.4–1.5 points per ink, at the measurements' sampling
floor).

Some values:

| colour (sRGB) | K | W | Y | R | B | G |
|---|---|---|---|---|---|---|
| grey (128, 128, 128) | 3 % | 5 % | 4 % | 23 % | 29 % | 36 % |
| cyan (0, 255, 255) | | 68.5 % | | | 31.5 % | |
| magenta (255, 0, 255) | | 22.5 % | | 77.5 % | | |
| light blue (120, 180, 235) | | 36 % | | | 64 % | |
| orange (255, 128, 0) | | | 24 % | 76 % | | |

![Ink shares along the grey ramp](figures/map-grey-ramp.png)

*Ink shares along the grey ramp, from the measured table; dots are
flat-patch measurements. Mid-greys are made of red, green and blue, not
of black and white.*

![The table across colours at B = 128](figures/map-slice-b128.png)

*The measured table across colours at B = 128: each cell shows the input
colour (left) and its six ink shares (right, K at the bottom to G at the
top).*

Their structure, measured on the 4,907 colours of an even 17³ lattice:

- **Few inks per colour.** 4,340 of the 4,907 colours use at most three
  inks.
- **Single-ink volumes.** Whole regions show one ink only: pure green
  for 353 lattice colours, red for 94, blue for 86. Part of them are the
  colours preprocessing makes pure ([§3](#3-preprocessing)): red stays
  100 % red up to at least (255, 56, 0), and preprocessing makes it pure
  red up to (255, 55, 0). Pure red and blue are dithered, but with all
  the odds on their own ink.
- **Floors.** $(255, 255, b)$ is 100 % yellow for every $b \le 96$ of the
  lattice: preprocessing makes it pure yellow up to $b = 106$.
- **Near the pure inks** (2,964 colours within 16 levels of one): black,
  red, green and blue stay 100 % that ink; white falls off smoothly (98 %
  two levels below white, 84 % sixteen below); yellow has a step on the
  red channel, about 100 % yellow at red 253 and above, about Y 68 /
  W 31 at 252 and below: preprocessing turns 253 into 254, which still
  passes through as yellow ([§4.1](#41-pixels-that-pass-through)), and
  252 into 251, which does not.

![Measured ink shares along the grey ramp, one panel per ink](figures/measured-grey-ramp.png)

*What was measured along the grey ramp, one panel per ink: 7 × 7 flat
blocks (faint dots, 49 pixels each), large flat patches (large dots,
about 10,000 pixels each) and the fitted table (line).*

![Measured ink shares of the probe card's colours](figures/measured-probe-colours.png)

*Measured ink shares of a set of test colours, input swatch on the left:
pure inks come out solid, colours outside the gamut use two inks, dark
colours add black.*

![A crop of a camera-rig card and a zoom on the blocks card](figures/test-cards.png)

*Two of the test cards: a crop of a camera-rig card (flat squares of
lattice colours, below the coded squares that locate the camera's view)
and a zoom on an earlier blocks card (7 × 7 blocks between one-pixel
black lines).*

## 11. Open questions

- **The choice of the pass-through.** Why black, white, green and yellow
  pass through but red and blue do not, and why yellow alone has a
  tolerance, is unknown. Whether white has one cannot be tested
  ([§4.1](#41-pixels-that-pass-through)).
- **The test for pure pictures.** Whether it also accepts a picture whose
  colours become pure only in preprocessing was not measured
  ([§4.2](#42-pictures-made-only-of-pure-colours)).
- **The panel's code.** Its firmware is encrypted and was not read, so
  the algorithm is established by its output. Why it differs from the
  app's is unknown, and a case that no test card exercised could differ:
  0.08 % of the reachable $(c_b, c_r)$ pairs never came up.
- **The bottom row.** The error leaving the native frame's bottom row (the
  left edge of a portrait picture) could only matter within that row, if
  it were folded back into it; the row was not photographed.
- **Other settings and panels.** Only the default picture settings were
  measured, on two EM32DX with firmware 1050.1; other firmware versions
  were not tested.

## 12. Relation to the vendors' descriptions

Samsung describes its method as a "Color Imaging Algorithm": "probability
map extraction" followed by "blue-noise-based random sampling",
presented as an alternative to error diffusion
([Samsung Newsroom interview, June 2025](https://news.samsung.com/global/interview-i-thought-it-was-real-paper-the-story-behind-samsung-color-e-paper-the-digital-signage-solution-that-displays-2-5-million-colors-without-continuous-power)).
Both parts are there: the probability map is the logits table through
the softmax, and the sampling draws an ink at a blue-noise threshold.
But the colour sampled is the pixel's colour plus a diffused error, so
the method is error diffusion with a blue-noise choice, not independent
sampling of each pixel.

Samsung's illustration in that article gives, for a pink, W 63, R 27,
Y 6, B 2, K 2, G 0.

## 13. Dithering your own pictures

A picture at the panel's exact size made only of the six pure colours is
shown unchanged ([§4.2](#42-pictures-made-only-of-pure-colours)), so a
picture can be dithered on a computer and sent as pure colours. The
algorithm below does that. It is not the panel's algorithm: it has no
preprocessing, no pass-through, no chroma compression and no table, and
it diffuses a colour error against the inks' measured colours rather than
the nominal ones of [§1](#1-inks-and-input).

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
as with the panel's measured ink mixes ([§10](#10-ink-mixes-of-flat-areas)). The two usual choices do worse on the
panel: linear light ($p = 1$) looks darker than the panel's own dither,
and CIE lightness ($p \approx 1/3$) lighter and flatter. A gamma of about
1.3 is also the usual end-to-end rendering gamma of displays, which
compensates for a screen darker than the original scene.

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
and 48 get 99, 95 and 88 % black dots (the panel's measured mixes: 100, 97 and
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
logits table.

### Dither

Floyd–Steinberg (weights 7, 3, 5 and 1 sixteenths, as in
[§6](#6-the-dithering-step)), in the panel's native raster order: a
portrait picture is first turned a quarter-turn anticlockwise into the
native frame ([§5](#5-scan-order)), and turned back at the end. At each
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
- **Fitted to the panel's measured ink mixes:** the exponent $p$ and the toe $c$,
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

![Two ramps, as sources (top), as the panel's own dots read from the panel (middle) and as this algorithm's output (bottom)](figures/ramp-compare.png)

*Two ramps of 408 × 240 pixels, one figure pixel per panel pixel. Left:
hue across, from red through yellow, green, cyan, blue and magenta back
to red, and from white at the top through the full colour to black at
the bottom. Right: a grey ramp across the top half, and below it a grey
(left) and a slightly cyan grey (right) from black down to white. Top:
the sources. Middle: the panel's own dither, photographed with a macro
lens and read dot for dot; across the middle of the hue ramp it shows
solid bands of red, green and blue. Bottom: this algorithm, whose
pure-colour output the panel shows unchanged. The dots are drawn in the
six nominal colours, far more saturated and contrasted than the inks.*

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
