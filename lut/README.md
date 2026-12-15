# EM32DX ink-share table

`em32dx-ink-shares.csv` gives, for every sRGB colour, the share of each
of the six inks the Samsung EM32DX uses over a flat area of that colour,
as measured on the panel. It is a measurement of the panel's output, not
the table the panel dithers with (Samsung's logits table, not reproduced
here): see [../ALGORITHM.md](../ALGORITHM.md#10-ink-mixes-of-flat-areas).

## Format

Plain CSV, one header line, then 10,648 rows (22 × 22 × 22 nodes):

| column | meaning |
|---|---|
| `r`, `g`, `b` | the node's sRGB colour, 8-bit scale (0–255), 2 decimals |
| `K`, `W`, `Y`, `R`, `B`, `G` | the share of black, white, yellow, red, blue and green, 4 decimals |

- **Ink order** is K W Y R B G (black, white, yellow, red, blue, green).
- Each row's six shares sum to 1 (within ±0.0002, from rounding).
- **Row order:** by `r`, then `g`, then `b`; `b` varies fastest. Row
  $(i_r \cdot 22 + i_g) \cdot 22 + i_b$ (0-based, after the header) holds
  node $(i_r, i_g, i_b)$.

## Node positions

The same 22 nodes on every axis, in 8-bit values:

- 17 evenly spaced nodes at $255\,i/16$, $i = 0 \ldots 16$:
  0, 15.9375, 31.875, 47.8125, 63.75, 79.6875, 95.625, 111.5625, 127.5,
  143.4375, 159.375, 175.3125, 191.25, 207.1875, 223.125, 239.0625, 255;
- 5 extra nodes at 243, 247, 250, 252 and 253, to follow the panel's
  abrupt yellow step between red 252 and 253.

The CSV rounds the even nodes to 2 decimals (15.94 for 15.9375); using
either value changes the interpolated shares by less than 0.0001.

## Lookup

For an 8-bit colour $(r, g, b)$, per channel $v$:

1. find the cell $n_i \le v < n_{i+1}$ (for $v = 255$, the last cell,
   from 253 to 255);
2. $t = (v - n_i) / (n_{i+1} - n_i)$.

Then interpolate trilinearly: the shares are the sum, over the cell's
eight corners $(i_r + d_r, i_g + d_g, i_b + d_b)$ with each $d$ in
$\lbrace 0, 1 \rbrace$, of the corner's six shares times a weight: the product, over the three
channels, of $t$ where $d = 1$ and $1 - t$ where $d = 0$. The result is
non-negative and sums to 1. Interpolation is on 8-bit sRGB values, not
in linear light.

**Pure colours:** a flat area of exactly `#000000`, `#FFFFFF`,
`#FFFF00`, `#FF0000`, `#0000FF` or `#00FF00` is solid ink on the panel,
and the table holds those corners as 100 % of the ink. Black, white,
yellow and green pixels keep their ink whatever is around them; red and
blue ones are dithered and can change next to other colours (see
[../ALGORITHM.md](../ALGORITHM.md#4-pure-colours)).

[`lookup.py`](lookup.py) does exactly this, with the Python standard library only:

```sh
python3 lookup.py 128 128 128 255 128 0
# (128, 128, 128)  K   2.6%  W   4.7%  Y   3.6%  R  23.4%  B  29.2%  G  36.5%
# (255, 128, 0)  K   0.0%  W   0.0%  Y  23.6%  R  76.4%  B   0.0%  G   0.0%
```

## How it was measured, and how accurate it is

The shares were counted dot by dot on macro photos of the panel showing
flat squares of known colours: all 4,907 colours of an even 17³ lattice
(every node but the six pure inks) measured by a tethered camera rig,
2,964 colours within 16 levels of a pure ink, and about 1,800 more from
hand-photographed test cards. Each rig colour is a flat 23 × 23 square,
counted over its inner 17 × 17 (289 dots). The 22³ nodes were then
fitted to all those counts by maximum a posteriori, with a smoothness
penalty and a weak prior that only matters where no measurement lands.

Held-out accuracy (RMS per ink and colour, percentage points):

| test colours | RMS | sampling floor |
|---|---|---|
| lattice colours | 1.4–1.5 % | 1.5 % |
| near the pure inks | 0.46 % | 0.6 % |
| 7 × 7 flat blocks (49 dots each) | 2.7 % | 4.0 % |
| large flat patches (about 10,000 dots each) | 0.25 % | |

The table is at the sampling floor: it is about as accurate as the
measurements allow. All data come from one panel; a second panel
with the same firmware dithers identically, dot for dot (see
[../ALGORITHM.md](../ALGORITHM.md#8-how-it-was-identified)); other
firmware versions were not checked.

## Raw measurements

`em32dx-measured-counts.csv` holds the rig's direct counts, one row per
measured square, 7,871 rows:

| column | meaning |
|---|---|
| `r`, `g`, `b` | the square's sRGB colour, 8-bit integers |
| `K`, `W`, `Y`, `R`, `B`, `G` | the number of dots of each ink |
| `pixels` | the number of dots counted (289); the six counts sum to it |
| `set` | `lattice17` (4,907 colours of the even 17³ lattice, at $\mathrm{round}(255\,i/16)$) or `nearpure` (2,964 colours within 16 levels of a pure ink) |

Each square is a flat 23 × 23 area, counted over its inner 17 × 17
dots. Squares are separated by black lines, which the panel draws as
they are and which stop the diffused error, so each square is dithered
independently of its neighbours.

The table is a smoothed fit to these counts plus the earlier
hand-photographed cards, so at some colours it sits a few points off
the raw counts. At greys 32 and 48, for example, the table gives about
4–5 points more black than measured (96.9 % against 92.7 %, 86.2 %
against 81.3 %), two to three times the sampling noise of a 289-dot
square.
