# Reference implementation

`dither.py` draws the dots that the EM32DX draws for a picture. It follows
[ALGORITHM.md](../ALGORITHM.md) section by section, and is written to be
read beside it. It needs Python 3.10 or later, NumPy and Pillow.

```sh
python3 dither.py picture.png dots.png             # the six pure colours
python3 dither.py picture.png preview.png --preview  # the inks as they look
```

The picture must have the panel's exact size, 2560 × 1440 or 1440 × 2560:
how the panel scales other sizes is not known. Its pixel values are taken as
sRGB, whatever colour profile the file holds. A picture takes about three
seconds. The first run also computes the table of
[§7.1](../ALGORITHM.md#71-how-to-make-the-ink-table) and
the mask of [§7.2](../ALGORITHM.md#72-how-the-mask-is-made), and keeps
them in `ink-table.npy` and `blue-noise.npy`. The table takes about six
minutes of computation, shared between the processor's cores, and the mask
about 15 seconds.

## The panel's exact dots

By default, two replacements stand in for Samsung's tables: the recipe of
§7.1, and a mask made as Samsung's was (§7.2) from another random start,
with values that are never 0, which avoids a few black dots.
The ink mixes and the grain are practically the panel's, but the dots
differ.

Samsung's tables belong to Samsung and are not included. If you have the
app's package (`.apk`, `.apkm` or `.xapk`), `extract_tables.py` takes them
from it. Versions 1.1.1 and 1.3.1 hold them, and those in between probably
do too; from 1.3.2 on, the app no longer has them. The script only reads
the package, and runs nothing in it:

```sh
python3 extract_tables.py app.apk samsung.npz
python3 dither.py picture.png dots.png --tables samsung.npz
```

Keep the result for study, and do not redistribute it: the licence of this
repository does not cover it.

With these tables, the program gives the panel's dots: none differs out of
1,491,082, on the 25 pictures of
[STUDY.md](../STUDY.md#31-the-algorithm-with-samsungs-tables).
