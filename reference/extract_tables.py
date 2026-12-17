"""Extract Samsung's two dithering tables from your own copy of its app.

    python3 extract_tables.py APP TABLES.npz

APP is the package (.apk, .apkm or .xapk) of Samsung's E-Paper app for
Android. Versions 1.1.1 and 1.3.1 hold the tables; from 1.3.2 on, the app no
longer has them. The tables belong to Samsung: they are not part of this
repository, and its licence does not cover them. Do not redistribute them.

The package is only read: nothing in it is run. The tables are recognised by
their size and SHA-256, so what is written is what matches the panel.
dither.py reads the result with --tables. It needs NumPy.
"""

import hashlib
import io
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path

import numpy as np

# Size in bytes and SHA-256 of each table's file.
LOGITS: tuple[int, str] = (6591000, "c9bf91d6253ab7fa7c941cded0fe07961400018782e6502e2ebccced32107f4a")
MASK: tuple[int, str] = (14745600, "81d83c90e307ad5ab5145ac6b3b2af36b0ee12b5bb3d41051dde3bb0e28981e5")


def files(package: zipfile.ZipFile) -> Iterator[bytes]:
    """The files of a package that have the size of a table, also in the packages it holds."""
    for entry in package.infolist():
        if entry.filename.endswith(".apk"):
            with zipfile.ZipFile(io.BytesIO(package.read(entry))) as inner:
                yield from files(inner)
        elif entry.file_size in (LOGITS[0], MASK[0]):
            yield package.read(entry)


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("usage: python3 extract_tables.py APP TABLES.npz")
    app, output = Path(sys.argv[1]), Path(sys.argv[2])
    if not zipfile.is_zipfile(app):
        sys.exit(f"{app} is not an app package")
    with zipfile.ZipFile(app) as package:
        found = {hashlib.sha256(data).hexdigest(): data for data in files(package)}
    if LOGITS[1] not in found or MASK[1] not in found:
        sys.exit(f"{app} does not hold the tables that match the panel: is it version 1.1.1 or 1.3.1?")
    # Logits: ink, R, G, B in the file; R, G, B, ink here.
    logits = np.moveaxis(np.frombuffer(found[LOGITS[1]], "<f4").reshape(6, 65, 65, 65), 0, -1)
    # Mask: the native frame, which repeats one tile.
    mask = np.frombuffer(found[MASK[1]], "<f4").reshape(1440, 2560)[:1024, :1024]
    with output.open("wb") as f:
        np.savez_compressed(f, logits=logits, mask=mask)
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
