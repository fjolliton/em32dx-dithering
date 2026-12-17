# How the EM32DX dithers

**Abstract.** The Samsung EM32DX e-paper panel renders full-colour
pictures with six inks (E Ink Spectra 6). Its dithering is based on
Floyd–Steinberg error diffusion, but picks each ink by probability instead
of taking the nearest one: after a fixed colour adjustment, a table turns
each pixel's colour, plus the error received from its neighbours, into six
ink probabilities, and a fixed blue-noise mask selects one ink from them.
With Samsung's table and mask, the algorithm gives the panel's exact dots
wherever it was tested: pictures at the panel's own size, with its default
settings and firmware 1050.1 ([§8](#8-accuracy-and-limits)).

Version of 16 December 2026.

Contents:

1. [Inks and input](#1-inks-and-input)
2. [The algorithm in brief](#2-the-algorithm-in-brief)
3. [Preprocessing](#3-preprocessing)
4. [Pure colours](#4-pure-colours)
5. [Scan order](#5-scan-order)
6. [The dithering step](#6-the-dithering-step)
7. [The two tables](#7-the-two-tables)
8. [Accuracy and limits](#8-accuracy-and-limits)
9. [How the panel differs from Samsung's
   app](#9-how-the-panel-differs-from-samsungs-app)
10. [Sources](#10-sources)
11. [References](#11-references)

## 1. Inks and input

The six inks, in the order the algorithm uses them, with the colour each
stands for in the error diffusion:

| index | ink | pure colour | colour in the error diffusion |
|---|---|---|---|
| 0 | K black | `#000000` | (0, 0, 0) |
| 1 | B blue | `#0000FF` | (0, 36, 154) |
| 2 | G green | `#00FF00` | (20, 85, 16) |
| 3 | R red | `#FF0000` | (154, 0, 0) |
| 4 | Y yellow | `#FFFF00` | (255, 235, 0) |
| 5 | W white | `#FFFFFF` | (255, 255, 255) |

The order matters: it is the order in which the ink probabilities are
accumulated ([§6](#6-the-dithering-step)). How the inks look on the screen
is described in [STUDY.md](STUDY.md#5-the-inks-on-the-screen).

The panel's native resolution is 2560 × 1440, landscape; its native rows
are the long side. Its orientation setting is either landscape or
portrait, and the picture's size follows it: 2560 × 1440 or 1440 × 2560
(width × height). All statements below are for an 8-bit sRGB picture at
the panel's exact size; how the panel scales other sizes was not
studied.

**Notation.** The symbols used in more than one section:

| symbol | meaning |
|---|---|
| $(x, y)$ | a pixel's column and row in the native frame, from 0 at the top left |
| $k$ | the index of an ink, in the order above |
| $P_k$ | the colour of ink $k$ in the error diffusion |
| $c$, $c'$ | the colour being dithered, before and after the chroma compression |
| $T$, $L_k$ | Samsung's ink table, and the six logits read from it |
| $p_k$ | the probability of ink $k$ |
| $M$, $u$ | the blue-noise mask, and its value at the pixel |
| $\lfloor\cdot\rfloor$ | rounding down, for negative values too |

Colours are $(R, G, B)$ on the 8-bit scale. In formulas, $R$, $G$ and $B$
are always the three channels of a colour; as inks, the letters appear
only in lists of inks and as indices. A prime marks the result of a step.

## 2. The algorithm in brief

1. **Whole-picture test.** A picture made only of the six pure colours is
   shown unchanged, and the steps below are skipped
   ([§4.2](#42-pictures-made-only-of-pure-colours)).
2. **Native frame.** A portrait picture is turned a quarter-turn
   anticlockwise into the native 2560 × 1440 frame
   ([§5](#5-scan-order)).
3. **Preprocessing.** Each pixel goes through a power curve, a chroma
   gain and a tone curve ([§3](#3-preprocessing)).
4. **Pass-through.** A pixel whose preprocessed colour is pure black,
   white, green or yellow is shown in that ink and takes no part in the
   error diffusion. Pure red and pure blue are dithered like any other
   colour ([§4](#4-pure-colours)).
5. **Dithering.** The other pixels are visited in raster order. Each
   pixel's colour plus the error it has received is rounded, its chroma is
   compressed in some hues, a table gives six ink probabilities for that
   colour, and a fixed blue-noise mask picks one ink from them. The
   difference between the colour and the chosen ink's colour is passed on
   with the Floyd–Steinberg weights ([§6](#6-the-dithering-step)).
6. **Back.** A portrait picture is turned back.

The algorithm has no random part: the same picture always gives the same
dots. The same content at another position gives a different pattern,
since the mask's value depends on the position.

## 3. Preprocessing

Every pixel of the picture goes through three steps, each from 8-bit
values to 8-bit values, with the panel's default picture settings (VIVID
mode, gamma 0). Steps 2 and 3 are in integer arithmetic, and their
rounding is part of the algorithm: variants that round otherwise predict
the panel worse.

**1. Power curve.** Each channel $v$ becomes
$\mathrm{round}(255 \cdot (v/255)^{\gamma})$, with $\gamma = 2.1$ at the
default settings. This takes the sRGB values to roughly linear light:
mid-grey 128 becomes 60. In the app, the exponent is $1 + 0.1 \cdot r$, with
$r$ from 0 to 14, and 11 at the default; other settings were not tested on
the panel.

**2. Chroma gain.** Colours are made 20 % more saturated at the same
luma: with $\ell = 0.2126 \cdot R + 0.7152 \cdot G + 0.0722 \cdot B$, each
channel $v$ becomes about $\ell + 1.2 \cdot (v - \ell)$. Here $\ell$ is the
BT.709 luma of the values of step 1; the luma of
[§6.2](#62-chroma-compression) has other weights.
Exactly, with 1230/1024 for the gain:

$$\begin{alignedat}{2}
&t &&= \left\lfloor \frac{-44908 \cdot R - 150792 \cdot G - 15244 \cdot B}{1024} \right\rfloor \rule[-2em]{0em}{2em} \\
&R' &&= \left\lfloor \frac{1230 \cdot R + t}{1024} \right\rfloor \rule[-2em]{0em}{2em} \\
&B' &&= \left\lfloor \frac{1230 \cdot B + t}{1024} \right\rfloor \rule[-2em]{0em}{2em} \\
&G' &&= G + \left\lfloor \frac{304 \cdot (R - R') + 103 \cdot (B - B')}{1024} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

Here $t$ is $\lfloor -206 \cdot \ell \rfloor$, the luma's share of the
result in 1024ths of a level ($206 = 1230 - 1024$), with the luma weights
rounded to 1024ths: $\ell = (218 \cdot R + 732 \cdot G + 74 \cdot B) / 1024$.
These weights add up to 1024, so greys stay grey. $G'$ is the value that
keeps the luma, given $R'$ and $B'$. It is computed from $R'$ and $B'$ as
they are; only then are the three results clamped to 0–255.

**3. Tone curve.** A fixed curve, applied to each clamped channel $v$, that
keeps 0 and 255 and lifts the mid-tones by at most 6 levels (128
becomes 134). It is two quadratic bends, one up and a smaller one
down, in units of 1/64 of a level, where 255 is 16320:

$$\begin{alignedat}{2}
&q(z) &&= z \cdot (16320 - z) \rule[-1.2em]{0em}{1.2em} \\
&h(z) &&= \left\lfloor \frac{q(z) + \lfloor q(z) / 1024 \rfloor + 512}{4096} \right\rfloor \rule[-2em]{0em}{2em} \\
&z_1 &&= 64 \cdot v + \left\lfloor \frac{300 \cdot h(64 \cdot v) + 2048}{4096} \right\rfloor \rule[-2em]{0em}{2em} \\
&z_2 &&= z_1 - \left\lfloor \frac{200 \cdot h(z_1) + 2048}{4096} \right\rfloor \rule[-2em]{0em}{2em} \\
&v' &&= \left\lfloor \frac{z_2}{64} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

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

A pixel is shown in its own ink, whatever its surroundings, when its
preprocessed colour is

- exactly black $(0, 0, 0)$, green $(0, 255, 0)$ or white
  $(255, 255, 255)$, or
- yellow within one level per channel: red and green at least 254 and
  blue at most 1.

Such a pixel neither receives nor passes on any diffused error: the
error sent to it is dropped. It therefore acts as a wall: a square
surrounded by a one-pixel black line dithers exactly as it does alone.

**Pure red and pure blue do not pass through.** They are dithered like
any other colour, with the error they receive and the error they leave.
On their own, all the probability is on their own ink, so a red or blue
area is solid, but for a black dot where the mask is 0
([§6.1](#61-steps)). Next to other colours, the error coming from these can
tip a red or blue pixel to another ink
([evidence](STUDY.md#21-pixels-that-pass-through)).

The test is made on each pixel after preprocessing, so it also catches
the colours that preprocessing makes pure ([§3](#3-preprocessing)).

### 4.2 Pictures made only of pure colours

A picture at the panel's exact size made only of the six pure colours, red
and blue included, is **displayed unchanged**, pixel for pixel (verified on
a card of random pure pixels and on pictures dithered beforehand).

This is a test on the whole picture, separate from the per-pixel one, and
one pixel of any other colour is enough to fail it: the whole picture is
then dithered, and its red and blue pixels are no longer guaranteed, though
very few of them change
([evidence](STUDY.md#22-pictures-made-only-of-pure-colours)).

The test is made on the picture as received, before any preprocessing, as
in the app. Whether the panel would also accept colours that only
preprocessing makes pure ([§3](#3-preprocessing)) was not measured.

## 5. Scan order

The panel dithers in its native frame, 2560 × 1440 landscape, in plain
raster order: native rows from top to bottom, each from left to right.

**Landscape orientation.** A 2560 × 1440 picture is the native frame and
is dithered as is, with no rotation.

**Portrait orientation.** A 1440 × 2560 picture is first turned a
quarter-turn anticlockwise into the native frame: its right edge becomes
the native top row, so its top-right corner becomes the native top-left.
Seen in the picture's own coordinates, the native raster scan therefore
starts at the top-right corner, goes down each column, and takes the
columns from right to left.

![The scan lines of a portrait picture, down its columns from the right, and the same lines in the native frame, along its rows](figures/scan-order.png)

*Scan order of a portrait picture: it is turned into the native frame,
dithered row by row from the dot, then turned back.*

The mask of [§6](#6-the-dithering-step) is indexed in the native frame too
([evidence](STUDY.md#23-scan-order)).

## 6. The dithering step

### 6.1 Steps

Every pixel that does not pass through
([§4.1](#41-pixels-that-pass-through)) is visited in raster order, in
native coordinates ($x$ to the right, $y$ downward). An error buffer
holds, for every pixel, its preprocessed colour plus the error received
so far.

1. **Read.** $c = \mathrm{clamp}(\mathrm{round}(\text{buffer}), 0, 255)$
   per channel, rounding halves up.
2. **Chroma compression.** $c$ becomes $c'$
   ([§6.2](#62-chroma-compression)).
3. **Lookup.** Six logits $L_k$ are interpolated trilinearly in
   Samsung's table $T$ at $c'$ ([§7](#7-the-two-tables)).
4. **Probabilities.**
   $p_k = \exp(\tau \cdot L_k) / \sum_j \exp(\tau \cdot L_j)$, with the
   temperature $\tau = 10$.
5. **Choice.** With $u = M(x, y)$ the blue-noise mask's value at the
   pixel ($0 \le u < 1$), the ink is the first $k$, in the order
   K B G R Y W, such that $(1 - u) + p_0 + \ldots + p_k \ge 1$.
   Mathematically this is $p_0 + \ldots + p_k \ge u$, inverse-CDF sampling
   with $u$ as the uniform number, but the first form is the one to
   compute. If rounding leaves no ink, the ink is W. Where the mask is
   exactly 0, the test already holds for the first ink, so the ink is K
   whatever the colour, even if $p_0 = 0$: this happens at three pixels of
   the native frame, $(347, 448)$, $(1371, 448)$ and $(2395, 448)$ (seen on
   the panel at the last one, [evidence](STUDY.md#25-the-masks-zero)).
6. **Error.** $e = c' - P_k$ per channel, $k$ being the chosen ink. It is
   neither clipped nor damped.
7. **Diffusion.** $e$ is added to the buffer of the four neighbours with
   the Floyd–Steinberg weights:

| | $x-1$ | $x$ | $x+1$ |
|---|---|---|---|
| $y$ | | **pixel** | 7/16 |
| $y+1$ | 3/16 | 5/16 | 1/16 |

Error that would fall outside the frame is dropped
([evidence](STUDY.md#24-error-at-the-frames-edges)).

Since the buffer is clamped at the read and the error is taken from the
clamped colour, error beyond the 0–255 range is lost: a colour the inks
cannot reach does not pile up error.

**Number formats.** The buffer needs no special care. The preprocessed
colours and the errors are whole numbers and the weights are sixteenths, so
every value in it is a multiple of 1/16: single or double precision holds
it exactly, and the order of the additions does not matter.

Steps 3 to 5 are in single precision, and every operation is rounded to it.
The probabilities are computed as

$$E_k = \exp(\tau \cdot L_k - 10), \qquad
p_k = \frac{E_k}{E_0 + E_1 + E_2 + E_3 + E_4 + E_5},$$

which is the same as step 4 but for the rounding. In detail:

- **Interpolation.** It goes along $R$, then $G$, then $B$. Between two
  values $a$ and $b$, at the position $\alpha$ from $a$ to $b$, it is a fused
  multiply-add: the product $\alpha \cdot b$ is rounded first, then
  $(1 - \alpha) \cdot a$ is added to it with a single rounding.
- **Exponential.** The product $\tau \cdot L_k$ and the subtraction of 10 are
  rounded one after the other. The reference program computes the exponential
  itself in double precision, then rounds it to single.
- **Sums.** $E_0$ to $E_5$ are added in that order. The sum of step 5 starts
  from $1 - u$, and $p_0$, $p_1$ and so on are added to it in that order.

This only matters when the sum of step 5 falls within rounding of 1, which
is rare: done in double precision instead, the algorithm picks another ink
at 4 places in the 12 million dots of the reference set, and at each the
panel shows the ink of the single-precision one.

### 6.2 Chroma compression

The colour $c$ is converted to BT.601 YCbCr, without the offsets of the
video range. The whole step is in integer arithmetic but for the tanh, and
its rounding matters as much as the rest. With $\ell$ the luma:

$$\begin{alignedat}{2}
&\ell &&= \left\lfloor \frac{1052 \cdot R + 2065 \cdot G + 401 \cdot B + 512}{1024} \right\rfloor \rule[-2em]{0em}{2em} \\
&c_b &&= \left\lfloor \frac{-607 \cdot R - 1192 \cdot G + 1799 \cdot B + 512}{1024} \right\rfloor \rule[-2em]{0em}{2em} \\
&c_r &&= \left\lfloor \frac{1799 \cdot R - 1506 \cdot G - 293 \cdot B + 512}{1024} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

The coefficients are the standard's (0.257, 0.504, 0.098 for $\ell$, and so
on) in units of 1/4096, so $\ell$, $c_b$ and $c_r$ count quarters of a
level, that is 1/1024 of the 8-bit range; $c_b$ and $c_r$ stay within
±448. The chroma is compressed with the curve

$$f_\kappa(z) = \mathrm{round}\left(\kappa \cdot \tanh \frac{z}{\kappa}\right),$$

linear near 0 and saturating at $\pm \kappa$, rounded to the nearest integer
with halves away from zero, the tanh being computed in double precision.
The knee $\kappa$ is a whole number. The cases are decided on $c_b$ and $c_r$
before either is changed, and the first two apply together where both
conditions hold:

**$c_b \ge 0$ and $c_r < 0$** (cyans, blues, and the boundary with
the greens): $c_r \leftarrow f_\kappa(c_r)$, with a knee that slides from
205 to 51 as $c_b$ grows:

$$\begin{alignedat}{2}
&\sigma &&= \min(25 \cdot c_b, \ 256) \rule[-1.2em]{0em}{1.2em} \\
&\kappa &&= \left\lfloor \frac{(256 - \sigma) \cdot 205 + \sigma \cdot 51}{256} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

that is 205, 189, 174, 159, 144, 129, 114, 99, 84, 69, 54 for
$c_b = 0 \ldots 10$, and 51 from $c_b = 11$ on.

**$c_b > 0$** (blue, violet, purple, and the cooler cyans and
magentas): $c_b \leftarrow f_{205}(c_b)$, whatever the sign of $c_r$.

**$c_b < 0$ and $c_r < 0$** (greens and yellow-greens): with max and
min taken over $|c_b|$ and $|c_r|$,

$$\begin{alignedat}{2}
&\beta &&= \left\lfloor \frac{256 \cdot (\max - \min)}{\max} \right\rfloor \rule[-2em]{0em}{2em} \\
&c_b &&\leftarrow \left\lfloor \frac{\beta \cdot f_{205}(c_b) + (256 - \beta) \cdot c_b + 128}{256} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

The compression is full when one component dominates and vanishes when
both are equal.

**Otherwise** (yellows, oranges, reds; $c_r \ge 0$ with $c_b \le 0$):
unchanged.

On the line $c_b = 0$ only $c_r$ is compressed, with the knee 205.

$c'$ is the result converted back to RGB, from the new $c_b$ and $c_r$, with
$\ell$ unchanged:

$$\begin{alignedat}{2}
&R' &&= \left\lfloor \frac{4769 \cdot \ell + 6537 \cdot c_r + 8192}{16384} \right\rfloor \rule[-2em]{0em}{2em} \\
&G' &&= \left\lfloor \frac{4769 \cdot \ell - 3330 \cdot c_r - 1605 \cdot c_b + 8192}{16384} \right\rfloor \rule[-2em]{0em}{2em} \\
&B' &&= \left\lfloor \frac{4769 \cdot \ell + 8263 \cdot c_b + 8192}{16384} \right\rfloor \\
&\qquad\enspace &&\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad\qquad
\end{alignedat}$$

$c'$ needs no clamping: for each of the $256^3$ values of $c$, the result
is within 0–255 (computed).

**Values to check an implementation**, one for each case above: the
picture's colour, the same after [§3](#3-preprocessing), taken as $c$, and
$c'$. Rounding towards zero instead of down gives another $c'$ in the
first, fourth and fifth; leaving $\kappa$ unrounded does in the second.

| case | sRGB | $c$ | $(c_b, c_r)$ | $c'$ |
|---|---|---|---|---|
| $c_b > 0$, $c_r < 0$ | (40, 40, 240) | (1, 2, 255) | (445, −74) | (12, 20, 131) |
| the same, on the slide ($\kappa = 84$) | (0, 160, 140) | (0, 105, 74) | (8, −176) | (38, 86, 74) |
| $c_b > 0$, $c_r \ge 0$ | (120, 40, 240) | (58, 0, 255) | (414, 29) | (58, 21, 146) |
| $c_b < 0$, $c_r < 0$ | (220, 240, 60) | (190, 232, 0) | (−383, −7) | (190, 214, 93) |
| unchanged | (240, 240, 160) | (229, 230, 74) | (−273, 43) | (229, 230, 74) |

Both the lookup and the error use $c'$, so the compression changes both
which inks are drawn and how much error is passed on: a saturated blue
is drawn and accounted for as a less saturated one.

### 6.3 Pseudocode

The whole algorithm, with the formulas of the sections above.
[reference/dither.py](reference/dither.py) is a complete program that does
the same, section by section.

```text
inks = [K, B, G, R, Y, W]
P    = [(0,0,0), (0,36,154), (20,85,16), (154,0,0), (255,235,0), (255,255,255)]

if every pixel of picture is exactly one of the six pure colours:
    show picture as it is, and stop                             # section 4.2

img = rotate_anticlockwise(picture) if portrait else picture   # 2560 x 1440
pre = preprocess(img)                                           # section 3, per pixel
buf = copy of pre                                               # holds multiples of 1/16

for y in 0 .. 1439:
    for x in 0 .. 2559:
        if pre[x, y] passes through:        # section 4.1
            out[x, y] = that ink            # buf[x, y] is discarded
            continue
        c  = clamp(round_half_up(buf[x, y]), 0, 255)   # per channel
        c2 = compress_chroma(c)                         # section 6.2
        L  = trilinear(T, c2)                           # six logits, float32
        E  = [exp(10 * L[j] - 10) for j in 0 .. 5]      # float32, as p and the sum below
        p  = [E[j] / (E[0] + E[1] + ... + E[5]) for j in 0 .. 5]   # summed left to right
        u  = M[x, y]                                    # 0 <= u < 1
        k  = first k such that (1 - u) + p[0] + ... + p[k] >= 1   # or W; K if u = 0
        out[x, y] = inks[k]
        e  = c2 - P[k]                                  # per channel
        for (dx, dy, weight) in [(+1, 0, 7/16), (-1, +1, 3/16),
                                 (0, +1, 5/16), (+1, +1, 1/16)]:
            if (x + dx, y + dy) is inside the frame:
                buf[x + dx, y + dy] += weight * e

out = rotate_clockwise(out) if portrait else out
```

Output the chosen inks as the pure colours; at the panel's exact size
the panel shows such an image unchanged
([§4.2](#42-pictures-made-only-of-pure-colours)). For a preview, draw
them in the inks' measured colours
([STUDY.md](STUDY.md#5-the-inks-on-the-screen)) instead.

## 7. The two tables

Two tables complete the algorithm. What follows says what they hold and
how the algorithm reads them.

- **The ink table $T$.** Six logits per colour, one per ink, on a
  65 × 65 × 65 grid over $(R, G, B)$ with nodes every 4 levels (0, 4, …,
  256), in single precision. For a channel value $v$ the cell is
  $\lfloor v/4 \rfloor$ and the weight $(v \bmod 4)/4$; the logits, not
  the probabilities, are interpolated trilinearly. Its colour space is
  that of $c'$: after the power curve, the chroma gain, the tone curve
  and the chroma compression. At some nodes an ink gets a logit so low
  that it is excluded. Through the softmax at temperature 10, it is what
  Samsung calls the "probability map".
- **The blue-noise mask $M$.** One value per native pixel, in single
  precision. It is a 1024 × 1024 tile repeated over the 2560 × 1440
  frame from its top-left corner: $M(x, y)$ is the tile's value at
  $(x \bmod 1024,\ y \bmod 1024)$, in native coordinates. The tile holds
  each of the values $i / 2^{20}$, for $i = 0 \ldots 2^{20} - 1$, exactly
  once, so it is uniform over $[0, 1)$. As blue noise, it varies fast from
  one pixel to the next, which spreads the chosen inks evenly. Another
  blue-noise tile would give different dots. Its value 0 has a side
  effect, a black dot whatever the colour ([§6.1](#61-steps)).

Without the tables the algorithm cannot be run exactly. The mask can be
replaced by one made the same way ([§7.2](#72-how-the-mask-is-made)), or
by any other blue-noise tile, and the ink table by the recipe of
[§7.1](#71-how-to-make-the-ink-table): the dots then
differ, but the ink mixes stay practically the same. The
[reference program](reference/) runs with these replacements, or with
Samsung's tables taken from one's own copy of its app.

### 7.1 How to make the ink table

This recipe was found by studying Samsung's table, not from the panel's
dots alone. It imitates how the table was probably computed, but the panel
uses the table itself.

The logits of a node stand for a mix of the inks, with the shares
$w_k = \exp(L_k) / \sum_j \exp(L_j)$, before the temperature. A numerical
descent brings the average colour of that mix close to the node's. For a
node of colour $c$, with $P_k$ the inks' colours in the error diffusion
([§1](#1-inks-and-input)), both divided by 255, it lowers

$$\frac{1}{2} \Big\lVert \sum_k w_k P_k - c \Big\rVert^2,$$

the plain distance in $(R, G, B)$, by changing the logits $L_k$ with
Adam's method (Kingma and Ba): $\beta_1 = 0.9$, $\beta_2 = 0.999$ and
$\varepsilon = 0.23$. Each node is computed alone, in double precision. With
so large an $\varepsilon$, the scale of the distance matters: a program that
handles many nodes at once must add up their distances, not average them.

For each node:

1. Start with six logits of 0, and run the descent with all six inks:
   2,800 steps at a rate of 0.9.
2. Choose the allowed inks from the mix reached. If
   $w_K > 4 (w_W + w_Y)$, they are K, B, G and R. Otherwise they are B, G,
   R and W, plus Y if $w_Y > 0.02$.
3. From the logits reached, run a new descent with the allowed inks only:
   12,000 steps at a rate of 0.5, with Adam's moments and step count back to
   zero. Its result, stored in single precision, is the node's logits. The
   other inks get $-10^9$, which excludes them.

With five or six inks, many mixes can give a colour exactly. The descent
stops at one of them, which depends on the start, the rates and the numbers
of steps: that is why they are part of the recipe. They were fitted to
Samsung's table, and rounded.

The interpolation and the temperature of [§6.1](#61-steps) then apply
unchanged. The temperature raises the shares to the 10th power, which
favours the mix's main inks; error diffusion makes up for the difference
in colour. The recipe never allows both black and white at one node, which
keeps the grain low: greys are made from the coloured inks, with a little
white or a little black. An area can still hold both, since the diffused
error moves its pixels between nodes: mid-grey (128, 128, 128) has 5 % of
white and 3 % of black.

The allowed inks are the table's at all but 500 of the 274,625 nodes
(0.2 %), and those 500 all lie where the allowed inks change from one node
to the next.

With this recipe and Samsung's mask, the ink mixes stay practically the
same as the panel's, but about 28 % of the dots of a picture differ, because
one different dot changes those after it. Judged one by one, only 0.25 % of
the choices differ. The recipe cannot give the table exactly: Samsung's
descent most likely started from random logits, which are not known
([evidence](STUDY.md#32-the-recipe-for-the-ink-table)).

### 7.2 How the mask is made

The mask is made by taking its 1024 × 1024 places one after the other: the
$i$-th place taken, counting from 0, gets the value $i / 2^{20}$. The tile
wraps around: its right edge touches its left one, and its bottom edge its
top one.

1. **Random start.** The tile is cut into 128 × 128 cells of 8 × 8 places.
   One place is taken at random in each cell, the cells in random order.
   These are the first 16,384 places.
2. **Filling.** Then the next place is always the least crowded of those
   left, where the crowding of a place $p$ is the sum, over the places $q$
   already taken, of

$$e^{-\lVert p - q \rVert^2 / 2}.$$

Where several places are equally crowded, any of them will do.

This is the void-and-cluster method of Ulichney, with a Gaussian of
standard deviation 1 and a simpler start. Samsung's mask follows the second
step from its 16,385th place to its last, up to ties
([evidence](STUDY.md#33-how-the-mask-was-made)). Its random start is not
known otherwise than from the mask itself, so this gives a mask with the
same properties, not the same mask.

The [reference program](reference/) uses $(i + 0.5) / 2^{20}$ instead of
$i / 2^{20}$, so that no value is 0: this avoids the black dots of
[§6.1](#61-steps).

## 8. Accuracy and limits

The panel was photographed twice from the same place: showing a picture that
it dithered itself, then showing the algorithm's dots for that picture, which
it draws unchanged ([§4.2](#42-pictures-made-only-of-pure-colours)).
Everything else is the same on both photographs, so only a dot of another ink
makes a difference. On 25 pictures, at two opposite ends of the panel,
**none of 1,491,082 dots differs**, while all the 4,662 dots changed on
purpose were found.

On test cards and full-screen pictures, which cover many more colours, the ink
read on the photographs is the algorithm's for more than 99.99 % of 16.4
million dots, which is the accuracy of the reading itself. [STUDY.md](STUDY.md#3-accuracy) gives the methods and the details.

This is an exact match on what was tested, not a proof for every picture.
Not tested, or not known:

- pictures of another size, which the panel scales first;
- picture settings other than the default, and firmware other than
  1050.1;
- the native frame's bottom row, which was not photographed: error that
  leaves it is taken as dropped, as in the app;
- 0.08 % of the $(c_b, c_r)$ pairs that a picture can reach, which no
  test card exercised;
- whether a picture whose colours become pure only in preprocessing
  passes the test of [§4.2](#42-pictures-made-only-of-pure-colours).

## 9. How the panel differs from Samsung's app

Samsung's E-Paper app for Android has a preview renderer with the same
algorithm: the same preprocessing, conversions, tables, softmax, order of
the inks, colours in the error diffusion, diffusion and whole-picture test.
It differs in three places:

1. **Pass-through.** The app has no per-pixel test. If the whole picture is
   not pure, it dithers every pixel.
2. **Blues, cyans and purples.** The panel compresses $c_b$ in full wherever
   it is positive, and it compresses negative $c_r$ where $c_b \ge 0$, with a
   knee that slides with $c_b$. The app compresses $c_b$ only, in part, and
   only where $c_r$ is positive too.
3. **Greens.** The panel compresses $c_b$ in part; the app changes nothing.

| where | the panel ([§6.2](#62-chroma-compression)) | the app |
|---|---|---|
| $c_b > 0$, $c_r > 0$ | $c_b \leftarrow f_{205}(c_b)$ | $c_b$ in part, by the formula below |
| $c_b > 0$, $c_r = 0$ | $c_b \leftarrow f_{205}(c_b)$ | unchanged |
| $c_b \ge 0$, $c_r < 0$ | $c_r \leftarrow f_\kappa(c_r)$, $\kappa$ from 205 to 51, and $c_b \leftarrow f_{205}(c_b)$ if $c_b > 0$ | unchanged |
| $c_b < 0$, $c_r < 0$ | $c_b$ in part, with the weight $\beta$ on $f_{205}$ | unchanged |
| otherwise ($c_b \le 0$, $c_r \ge 0$) | unchanged | unchanged |
| pure black, white, green or yellow pixel ([§4.1](#41-pixels-that-pass-through)) | passes through | dithered |

**The app's formula**, where $c_b$ and $c_r$ are both strictly positive, with
max and min taken over the two:

$$\gamma = \left\lfloor \frac{256 \cdot (\max - \min)}{\max} \right\rfloor, \qquad
c_b \leftarrow \left\lfloor \frac{(256 - \gamma) \cdot f(c_b) + \gamma \cdot c_b + 128}{256} \right\rfloor,$$

where $f(z) = 204.8 \cdot \tanh(z / 204.8)$, rounded to the nearest integer
with halves away from zero. This $\gamma$ is not the exponent of
[§3](#3-preprocessing). The compression is full when $c_b$ and $c_r$ are
equal and vanishes when one dominates. This is the opposite of the panel's
rule in the greens, where the same quantity, $\beta$, is the weight of the
compressed value.

**Effect.** Run unchanged, the app's algorithm gives about two thirds of the
panel's dots: 66 % on the 25 pictures of [§8](#8-accuracy-and-limits).
[STUDY.md](STUDY.md#1-how-it-was-identified)
shows what each of the three differences brings, by colour. Why the two differ
is unknown.

**How well the panel's rule is known.** The knee of 205 is the app's 204.8,
rounded. The knees 205 and 51 and the slide between them were found by
testing values and forms against the panel's dots, not read from any code.
They are sharply determined: a knee one unit higher or lower, at any $c_b$
from 0 to 12, predicts the panel worse, and so does rounding $\kappa$ to the
nearest integer instead of down.

## 10. Sources

The algorithm was worked out from two sources: macro photographs of the
panel's output, and Samsung's public E-Paper app for Android. The panel's
own firmware is encrypted and was not read.

**From the app.** The preprocessing, the whole-picture test, the dithering
step and the two tables were read from the app's renderer, and the
photographs show that the panel follows them. The renderer is the same in
app versions 1.1.1 to 1.3.1. The tables that match the panel are in 1.3.1,
and the same files are already in 1.1.1, of March 2025. From 1.3.2 on, the
app no longer renders previews itself and no longer holds the tables; nor
does 1.4.5, of December 2026.
[reference/extract_tables.py](reference/extract_tables.py) takes the tables
from a copy of the app, recognising them by their checksums.

**From the panel.** The scan order, the turn of portrait pictures and the
three differences of [§9](#9-how-the-panel-differs-from-samsungs-app) were
measured on the photographs. [STUDY.md](STUDY.md) gives the evidence for the
rules and the accuracy.

## 11. References

- R. W. Floyd and L. Steinberg, "An adaptive algorithm for spatial
  greyscale", *Proceedings of the Society for Information Display* 17(2),
  1976, pp. 75–77: the error diffusion and its weights.
- D. P. Kingma and J. Ba, "Adam: A method for stochastic optimization",
  *ICLR* 2015, [arXiv:1412.6980](https://arxiv.org/abs/1412.6980): the
  descent of [§7.1](#71-how-to-make-the-ink-table).
- R. A. Ulichney, "Dithering with blue noise", *Proceedings of the IEEE*
  76(1), 1988, pp. 56–79: blue-noise thresholds.
- R. A. Ulichney, "The void-and-cluster method for dither array
  generation", *Proceedings of SPIE* 1913, 1993, pp. 332–343: the method of
  [§7.2](#72-how-the-mask-is-made).
- Recommendation [ITU-R BT.601](https://www.itu.int/rec/R-REC-BT.601): the
  YCbCr of [§6.2](#62-chroma-compression).
- Recommendation [ITU-R BT.709](https://www.itu.int/rec/R-REC-BT.709): the
  luma of [§3](#3-preprocessing).
- Samsung Newsroom, [interview on Samsung Color
  E-Paper](https://news.samsung.com/global/interview-i-thought-it-was-real-paper-the-story-behind-samsung-color-e-paper-the-digital-signage-solution-that-displays-2-5-million-colors-without-continuous-power),
  June 2025: the "probability map" and the blue-noise sampling, in
  Samsung's words
  ([compared](STUDY.md#6-relation-to-the-vendors-descriptions)).
