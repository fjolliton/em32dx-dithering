# EM32DX dithering

How the Samsung Color E-Paper EM32DX, a 32-inch E Ink Spectra 6 panel,
renders a picture with its six inks: the [algorithm](ALGORITHM.md) that
turns a full-colour picture into ink dots, and a measured table of the
ink mix it uses for every colour.

## Example

[![A mountain landscape dithered to the six inks, in the inks' measured colours](figures/example-alps-panel.png)](figures/example-alps-panel.png)

A photo dithered by the
[reference model](ALGORITHM.md#7-a-reference-algorithm) and drawn in the
inks' measured colours, uniformly brightened (the panel's white, measured
at about 150 of 255, is drawn at 200): roughly what the panel shows, as a
simulation, not a photo of the panel. It is dithered at half the panel's
resolution, 1280 × 720, so that the grain shows at page size. The source
for comparison is [here](figures/example-alps-source.jpg).

![Detail at the panel's resolution, 341 × 221 panel pixels enlarged three times: a rocky peak against the sky](figures/example-alps-detail.png)

The rocky peak on the left against the sky, dithered at the panel's full
resolution, 2560 × 1440: 341 × 221 panel pixels enlarged three times, so
that each ink dot is visible.

![The same crop dithered by naive Floyd–Steinberg against the six nominal colours (left) and by the panel's algorithm (right)](figures/example-alps-compare.png)

The same peak (a narrower crop), dithered by naive Floyd–Steinberg in
sRGB against the six nominal colours (left) and by the panel's algorithm
(right), both drawn in the same ink colours. Naive Floyd–Steinberg takes
the nearest colours, so a grey is mostly black and white. The panel's
table chooses the mix of each colour, and uses all the inks where that
helps: a mid grey is about 90 % red, blue and green, which gives a finer,
less contrasted grain.

*Photo: "Stunning Alpine Landscape with Majestic Peaks" by
[Susanne Jutzeler](https://www.pexels.com/@suju/) on
[Pexels](https://www.pexels.com/photo/stunning-alpine-landscape-with-majestic-peaks-40414097/),
under the [Pexels licence](https://www.pexels.com/license/); cropped,
resized and dithered.*

## What the panel does to a picture

The panel can only show six inks: black, white, yellow, red, blue and
green. Any other colour is approximated by a fine pattern of ink dots
(dithering).

- **Pure colours are shown as they are.** A pixel that is exactly black,
  white, yellow, red, blue or green (`#000000`, `#FFFFFF`, `#FFFF00`,
  `#FF0000`, `#0000FF`, `#00FF00`) is drawn in that ink, untouched.
- **Every other colour gets a fixed ink mix.** Each colour corresponds to
  a share of each ink, for example mid-grey (128, 128, 128) is about 36 %
  green, 29 % blue, 23 % red, 5 % white, 4 % yellow and 3 % black. Samsung
  calls this table a "probability map". Mid-tones are built from the
  coloured inks rather than from black and white, which is why the
  panel's grain is so discreet.
- **The dots are placed by error diffusion** in a fixed scan order: in
  the panel's native landscape frame, row by row from the top, each row
  from left to right. A portrait picture is first turned a quarter-turn
  anticlockwise into that frame, so in the picture it runs from the
  top-right corner down each column, columns from right to left. What
  one pixel cannot show is passed on to the pixels not yet drawn, so
  that, over an area, the inks add up to the intended mix.

The result is deterministic: the same picture always gives the same dots.

## Why it is worth knowing

- **Preview before sending.** The panel dithers by itself and offers no
  preview, and each refresh is slow. Knowing its algorithm lets a
  computer show beforehand what the panel will draw.
- **Better dithering elsewhere.** Other E Ink Spectra 6 displays leave
  the dithering to the software that feeds them, usually naive
  Floyd–Steinberg against the six nominal colours. The panel shows what
  works better with these inks: a mix chosen per colour, using the
  coloured inks even for greys. The table is a starting point for that,
  though it was measured on this panel only.
- **Designing for the panel.** Pure colours pass untouched, and every
  other colour has a fixed mix. Knowing which colours come out clean and
  which turn grainy helps when choosing colours for text, lines and
  graphics.
- **Little is published.** Vendors mention the "probability map" only in
  general terms; this describes what it actually does, measured.

## What this repository provides

- [ALGORITHM.md](ALGORITHM.md): the full technical description, what is
  measured and what is modelled, a reference algorithm that reproduces
  the panel closely, accuracy figures, open questions, and an algorithm
  for dithering your own pictures.
- [lut/](lut/): the measured colour-to-ink-share table (22 × 22 × 22
  nodes over sRGB), its format, and a small Python lookup.
- [lut/em32dx-measured-counts.csv](lut/em32dx-measured-counts.csv): the
  raw ink-dot counts of the 7,871 rig-measured colours the table was fitted to.
- [figures/](figures/): charts of the table and of the measurements.

## How it was found

Only by observing the panel's output. Test pictures (flat patches, small
blocks of colours, gradients, checkerboards) were shown on the panel and
photographed with a macro lens, at about ten camera pixels per panel
pixel, so that every ink dot could be read. A tethered camera rig then
displayed and photographed test cards automatically, measuring the ink
mix of every colour of a 17 × 17 × 17 lattice over sRGB and about 3,000
colours near the pure inks. The table was fitted to those counts.

## Practical advice

- **Send photos as they are.** For photos the panel's own dithering is
  the best option: none of the pre-dithering methods tried, error
  diffusion variants and direct binary search included, looked better on
  the panel. Saturated gradients are the exception (see below).
- **Use the table for preview** ([why](#why-it-is-worth-knowing)): run
  the reference algorithm with the table on a computer to see roughly
  what the panel will show, which colours turn grainy and which ones it
  cannot reach.
- An image at the panel's exact resolution (1440 × 2560 or 2560 × 1440)
  made only of the six pure colours is shown pixel for pixel, so you can
  also dither yourself when you need full control.
- **Saturated gradients show flat bands.** Colours beyond what the inks
  can show are clipped to the edge of their range, so a gradient from
  yellow to red ends in a wide band of solid red, and red to green in
  solid red and solid green. For graphics where that matters, dither
  yourself with a gamut compression (mapping the whole colour range
  smoothly into the inks' range) and send pure colours.
  [ALGORITHM.md](ALGORITHM.md#13-dithering-your-own-pictures) describes
  such an algorithm: on the panel, its gradients are smoother than the
  panel's own, while photos are best sent as they are.

## Disclaimer

This is independent reverse-engineering from the outside, by observing
the panel's output only. No firmware was accessed, decompiled or
modified. The description is a model that matches the panel closely, not
the manufacturer's code.

This project is not affiliated with or endorsed by Samsung or E Ink.
"E Ink" and "Spectra" are trademarks of E Ink Holdings Inc.; "Samsung" is
a trademark of Samsung Electronics Co., Ltd. The dithering method
described here may be covered by patents held by the vendors; check
before using it in a product.

## Licence

[CC0 1.0 Universal](LICENSE): the text, the table, the code and the
figures are dedicated to the public domain.

The one exception is the example's images, `figures/example-alps-*`:
they are derived from a photo by Susanne Jutzeler and are under the
[Pexels licence](https://www.pexels.com/license/), not CC0.
