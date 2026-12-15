# EM32DX dithering

How the Samsung Color E-Paper EM32DX, a 32-inch E Ink Spectra 6 panel,
renders a picture with its six inks: the [algorithm](ALGORITHM.md) that
turns a full-colour picture into ink dots, checked dot for dot against
the panel, and a measured table of the ink mix it uses for every colour.

## Example

[![A crop of a mountain photo (left) and the panel's dither of it, read dot for dot from the panel (right)](figures/example-alps-panel.png)](figures/example-alps-panel.png)

A 408 × 240 crop of a [photo](figures/example-alps-source.jpg), resized
to the panel's 2560 pixels across (left), and what the panel made of it
(right): its own dither, photographed with a macro lens and read dot for
dot, one figure pixel per panel pixel. The dots are drawn in the six
nominal colours (pure black, white, yellow, red, blue and green), far
more saturated and contrasted than the inks themselves, so the right
half shows which ink is where, not how the panel looks.

![The summit and the building beside it, source (left) and the panel's dots (right), enlarged four times](figures/example-alps-detail.png)

The summit and the building beside it, 104 × 80 panel pixels enlarged
four times with nearest neighbour, so that each ink dot is visible.

![A crop around the summit dithered by naive Floyd–Steinberg against the six nominal colours (left) and by the panel (right)](figures/example-alps-compare.png)

A wider crop around the summit, 136 × 120 pixels enlarged three times:
naive Floyd–Steinberg in sRGB against the six nominal colours (left,
computed; the panel shows a picture made only of pure colours unchanged)
and the panel's own dots (right). Naive Floyd–Steinberg takes the nearest
colours: the sky comes out 60 % white, 27 % blue and 13 % green, paler
and greener than the photo. The panel chooses the mix of each colour,
and uses all the inks where that helps: its sky is 57 % blue and 43 %
white, an even weave, and its rock a fine mix of blue, green, red and
white.

*Photo: "Stunning Alpine Landscape with Majestic Peaks" by
[Susanne Jutzeler](https://www.pexels.com/@suju/) on
[Pexels](https://www.pexels.com/photo/stunning-alpine-landscape-with-majestic-peaks-40414097/),
under the [Pexels licence](https://www.pexels.com/license/); cropped,
resized and dithered.*

## What the panel does to a picture

The panel can only show six inks: black, white, yellow, red, blue and
green. Any other colour is approximated by a fine pattern of ink dots
(dithering).

- **The picture is adjusted first**: a power curve close to linear
  light, 20 % more saturation, a slight lift of the mid-tones.
- **Pure black, white, green and yellow pixels are kept.** A pixel that
  is, after that adjustment, exactly black, white or green (`#000000`,
  `#FFFFFF`, `#00FF00`), or yellow (`#FFFF00`) to within one level, is
  drawn in that ink, whatever is around it. Very dark greys, and greens
  and yellows a little off the pure ones, become pure in the adjustment
  and are kept too. Pure red and blue are dithered like any other colour:
  an area of them is solid, but next to other colours a few of their
  pixels can come out in another ink.
- **A picture made only of the six pure colours**, red and blue
  included, is shown unchanged if it has the panel's exact size.
- **Every other pixel picks one ink by fixed odds.** A table
  gives, for every colour, a probability for each ink (Samsung calls it a
  "probability map"), and a fixed blue-noise pattern decides which ink
  each pixel picks. Mid-tones are built from the coloured inks rather than
  from black and white: mid-grey (128, 128, 128) comes out about 36 %
  green, 29 % blue, 23 % red, 5 % white, 4 % yellow and 3 % black, which
  is why the panel's grain is so discreet.
- **The difference is passed on by error diffusion** in a fixed scan
  order: in the panel's native landscape frame, row by row from the top,
  each row from left to right. A portrait picture is first turned a
  quarter-turn anticlockwise into that frame, so in the picture it runs
  from the top-right corner down each column, columns from right to left.
  What one pixel's ink misses of its colour is added to the pixels not
  yet drawn, so that, over an area, the inks add up to the right colour.
  Bluish, purplish and greenish colours are first made less saturated,
  for the probabilities and the error alike.

The result is deterministic: the same picture always gives the same dots.
It is the dithering of the preview in Samsung's E-Paper app, with three
changes. Run with Samsung's tables from the picture alone, it reproduces
the panel's dots: on test cards that played no part in finding it, all
but 15 of 969,651 are the same, and those look like reading errors. On
six full-screen pictures, in landscape and in portrait, all but 1 of
820,085 are.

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
- **Designing for the panel.** Flat areas of the six pure colours are
  solid, and every other colour has a fixed mix. Knowing which colours
  come out clean and which turn grainy helps when choosing colours for
  text, lines and graphics.
- **Little is published.** Vendors mention the "probability map" only in
  general terms; this describes the whole algorithm and how closely it
  matches the panel.

## What this repository provides

- [ALGORITHM.md](ALGORITHM.md): the full technical description of the
  algorithm, how it was identified and measured, its accuracy, open
  questions, and an algorithm for dithering your own pictures. Samsung's
  two tables, which the algorithm needs to run exactly, are described but
  not included.
- [lut/](lut/): the measured ink mix of flat areas of every colour
  (22 × 22 × 22 nodes over sRGB), its format, and a small Python lookup.
- [lut/em32dx-measured-counts.csv](lut/em32dx-measured-counts.csv): the
  raw ink-dot counts of the 7,871 rig-measured colours the table was fitted to.
- [figures/](figures/): charts of the table and of the measurements,
  and crops of the panel's output read dot for dot.

## How it was found

By observing the panel's output, then by comparing it with Samsung's
E-Paper app. Test pictures (flat patches, small blocks of colours,
gradients, crops of photos) were shown on the panel and photographed
with a macro lens, at about ten camera pixels per panel pixel, so that
every ink dot could be read: a tethered camera rig displayed and
photographed test cards automatically, about seventeen million dots in
all. In the crops of pictures, each dot is read together with its eight
neighbours, whose light bleeds into it; on pure-ink images, which the
panel shows unchanged, this gets at most 2 dots wrong out of 97,920. The
app's preview renderer turned out to contain the same kind of
dithering. Three changes, found by testing variants against the
photographed dots, make it reproduce them, and new cards shown
afterwards confirmed it
([accuracy](ALGORITHM.md#9-accuracy)). A second panel dithers
identically.

## Practical advice

- **Send photos as they are.** For photos the panel's own dithering is
  the best option: none of the pre-dithering methods tried, error
  diffusion variants and direct binary search included, looked better on
  the panel. Saturated gradients are the exception (see below).
- **Preview on a computer** ([why](#why-it-is-worth-knowing)): the
  algorithm, run with Samsung's tables from the app, shows what the panel
  will draw, dot for dot; the measured table in [lut/](lut/) shows
  which colours turn grainy and which ones it cannot reach.
- An image at the panel's exact resolution (1440 × 2560 or 2560 × 1440)
  made only of the six pure colours is shown pixel for pixel, so you can
  also dither yourself when you need full control. Make every pixel pure:
  a single pixel of another colour is enough for the panel to dither the
  whole picture, and red and blue pixels can then change.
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

This is independent work. The panel's firmware was not accessed or
modified. The algorithm was identified in Samsung's E-Paper app for
Android, a public download, and checked against the panel's output; the
panel's own code was not read, so the description is what matches the
panel, not necessarily its exact code. Samsung's tables and code are not
reproduced here.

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
