# EM32DX dithering

How the Samsung Color E-Paper EM32DX, a 32-inch E Ink Spectra 6 panel,
renders a picture with its six inks: the [algorithm](ALGORITHM.md) that
turns a full-colour picture into ink dots, checked dot for dot against
the panel, a recipe for each of the two tables it uses, and the study
behind it. A dot is one pixel of the panel, drawn in one ink.

In short:

- **The algorithm is reverse-engineered.** Photographs of the panel's own
  dots and of the predicted ones were compared: none of 1.49 million dots
  differs ([accuracy](STUDY.md#3-accuracy)).
- **It uses two tables**, found in Samsung's app. With them, the algorithm
  gives the panel's exact dots, so the panel very probably holds the same
  ones ([how far this was
  tested](STUDY.md#31-the-algorithm-with-samsungs-tables)).
- **Both tables can be made from scratch** with the recipes given here. By
  computation, they give practically the same ink mixes and grain; only the
  position of the dots differs.

This holds for pictures at the panel's own size, with its default settings
and firmware 1050.1.

## Example

[![A crop of a mountain photo (left) and the panel's dither of it, read dot for dot from the panel (right)](figures/example-alps-panel.png)](figures/example-alps-panel.png)

A 408 × 240 crop of a [photo](figures/example-alps-source.jpg), resized to
the panel's 2560 pixels across (left), and what the panel made of it
(right): its own dither, photographed with a macro lens and read dot for
dot. The dots are drawn in the [colours of the
inks](STUDY.md#5-the-inks-on-the-screen) as measured on the panel,
brightened so that the white ink is white. View the figure at its full
size, since scaling mixes the dots.

![A crop around the summit dithered by Floyd–Steinberg with the colours of the inks (left) and by the panel (right)](figures/example-alps-compare.png)

A crop around the summit, 136 × 120 pixels enlarged three times. Left:
Floyd–Steinberg with the same six ink colours, computed in linear light, not
photographed. Right: the panel's own dots. Floyd–Steinberg takes the nearest
ink each time, which leaves patches of green and scattered yellow dots on the
snow and the rock. The panel draws them with a fine mix of blue, white,
green, red and black. Its sky is also lighter: 57 % blue and 43 % white,
against 71 % and 29 %.

*Photo: "Stunning Alpine Landscape with Majestic Peaks" by [Susanne
Jutzeler](https://www.pexels.com/@suju/) on
[Pexels](https://www.pexels.com/photo/stunning-alpine-landscape-with-majestic-peaks-40414097/),
under the [Pexels licence](https://www.pexels.com/license/); cropped,
resized and dithered.*

## What the panel does to a picture

The panel can only show six inks: black, white, yellow, red, blue and
green. Any other colour is approximated by a fine pattern of ink dots
(dithering).

- **The picture is adjusted first**: a power curve close to linear
  light, 20 % more saturation, a slight lift of the mid-tones.
- **Pure black, white, green and yellow pixels are kept.** A pixel that has
  one of these colours after the adjustment is drawn in that ink, whatever is
  around it. Pure red and blue are dithered like any other colour: an area of
  them is solid (but for a black dot at three fixed places of the screen),
  but next to other colours a few of their pixels can come out in another
  ink.
- **A picture made only of the six pure colours**, red and blue
  included, is shown unchanged if it has the panel's exact size.
- **Every other pixel picks one ink by probability.** A table gives, for
  every colour, a probability for each ink (Samsung calls it a "probability
  map"), and a fixed blue-noise mask decides which ink each pixel picks.
  Mid-tones are built from the coloured inks rather than from black and
  white, which keeps the grain low: mid-grey (128, 128, 128) comes out about
  36 % green, 29 % blue, 23 % red, 5 % white, 4 % yellow and 3 % black.
- **The difference is passed on by Floyd–Steinberg error diffusion**, in a
  [fixed scan order](ALGORITHM.md#5-scan-order). What one pixel's ink misses
  of its colour is added to the pixels not yet drawn, so that, over an area,
  the inks add up to the right colour. Bluish, purplish and greenish colours
  are first made less saturated.

Nothing in this is random: the same picture always gives the same dots.

Other Spectra 6 displays often leave the dithering to the software that
feeds them. The algorithm and its ink table are a starting point for such
software too, though they were checked on this panel only.

## What this repository provides

- [ALGORITHM.md](ALGORITHM.md): the algorithm, step by step, with a recipe
  for [the ink table](ALGORITHM.md#71-how-to-make-the-ink-table) and one
  for [the mask](ALGORITHM.md#72-how-the-mask-is-made). Samsung's own
  tables are described but not included. It also lists [how the panel
  differs from Samsung's
  app](ALGORITHM.md#9-how-the-panel-differs-from-samsungs-app).
- [reference/](reference/): the algorithm as a program, in Python. It runs
  with the tables these recipes give, or, for the panel's exact dots, with
  Samsung's tables, which a second script takes from your own copy of the
  app.
- [STUDY.md](STUDY.md): how the algorithm was identified and measured,
  where the panel differs from the app, its accuracy, and the ink mixes of
  flat areas.

## How it was found

Test pictures were shown on the panel and photographed with a macro lens, at
about ten camera pixels per panel pixel, so that every ink dot could be read:
about 16.5 million dots in all. The preview renderer of Samsung's E-Paper app
turned out to contain the same kind of dithering.
[Three changes](ALGORITHM.md#9-how-the-panel-differs-from-samsungs-app),
found by testing variants against the photographed dots, make it reproduce
them, and new cards shown afterwards confirmed it. A second panel dithers
identically.

## Practical advice

- **Send photos as they are.** It is the simple choice. Saturated
  gradients are the exception (see below).
- **Dither yourself when you need full control.** An image at the panel's
  exact resolution (1440 × 2560 or 2560 × 1440) made only of the six pure
  colours is shown pixel for pixel. Make every pixel pure: a single pixel of
  another colour is enough for the panel to dither the whole picture, and red
  and blue pixels can then change. In practice very few should: by
  computation, a photo beside an area dithered beforehand changes at most a
  few dots of that area.
- **Saturated gradients show flat bands.** Colours beyond what the inks
  can show are clipped to the edge of their range, so a gradient from
  yellow to red ends in a wide band of solid red, and red to green in
  solid red and solid green. For graphics where that matters, dither
  the picture yourself, choosing ink mixes that keep changing along the
  gradient, and send pure colours.

![Two ramps, as sources (top) and as the panel's own dots (bottom)](figures/ramps.png)

*Two ramps of 408 × 240 pixels: the sources (top) and the panel's own dots,
read from photographs (bottom). Left: all hues across, from white at the top
to black at the bottom; the panel shows solid bands of red, green and blue.
Right: a grey ramp, and below it a grey and a slightly cyan grey from black
to white.*

## Disclaimer

This is independent work. The panel's firmware was not accessed or
modified. The algorithm was identified in Samsung's E-Paper app for
Android, a public download, and checked against the panel's output; the
panel's own code was not read, so the description is what matches the
panel, not necessarily its exact code. Samsung's tables and code are not
reproduced here: the script that takes the tables from a copy of the app
holds only their sizes and checksums. The recipe that approximates one of
the tables was found by studying that table.

This project is not affiliated with or endorsed by Samsung or E Ink.
"E Ink" and "Spectra" are trademarks of E Ink Holdings Inc.; "Samsung" is
a trademark of Samsung Electronics Co., Ltd. The dithering method
described here may be covered by patents held by the vendors; check
before using it in a product.

## Licence

[CC0 1.0 Universal](LICENSE): the text, the code and the
figures are dedicated to the public domain.

The one exception is the example's images, `figures/example-alps-*`:
they are derived from a photo by Susanne Jutzeler and are under the
[Pexels licence](https://www.pexels.com/license/), not CC0.

Samsung's tables are not part of this repository, and this licence gives
no right to them. Whether you may take them from the app depends on its
terms and on the law where you live. If you do, keep them for study, and
do not redistribute them.
