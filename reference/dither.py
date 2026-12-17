"""Dither a picture as the Samsung EM32DX e-paper panel does.

    python3 dither.py PICTURE OUTPUT.png [--tables TABLES.npz] [--preview]

PICTURE is 2560 x 1440 (landscape) or 1440 x 2560 (portrait), in sRGB.
OUTPUT holds one ink per pixel, as the six pure colours or, with
--preview, as the inks look on the panel.

This follows ALGORITHM.md; the section numbers are those of that document.
It needs NumPy and Pillow.

The panel uses two tables of Samsung's. With --tables, they are read from
a file made by extract_tables.py, and the dots are the panel's own. By
default, the recipe of section 7.1 and the mask of section 7.2 replace them:
the ink mixes are practically the panel's, but the dots differ. Both take
a while to compute, so they are kept in ink-table.npy and blue-noise.npy.
"""

import argparse
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

HERE: Path = Path(__file__).resolve().parent
INK_TABLE_FILE: Path = HERE / "ink-table.npy"
BLUE_NOISE_FILE: Path = HERE / "blue-noise.npy"

# Section 1. The inks, in the order K B G R Y W.
K, B, G, R, Y, W = range(6)
PURE: np.ndarray = np.array(  # in a picture
    [(0, 0, 0), (0, 0, 255), (0, 255, 0), (255, 0, 0), (255, 255, 0), (255, 255, 255)], np.uint8
)
DIFFUSED: np.ndarray = np.array(  # in the error diffusion
    [(0, 0, 0), (0, 36, 154), (20, 85, 16), (154, 0, 0), (255, 235, 0), (255, 255, 255)]
)
SEEN: np.ndarray = np.array(  # as they look on the panel
    [(66, 55, 77), (76, 119, 209), (86, 122, 115), (172, 65, 50), (252, 232, 0), (255, 255, 255)], np.uint8
)

WIDTH: int = 2560
HEIGHT: int = 1440
DITHERED: int = -1  # not an ink: marks the pixels that do not pass through

# The grid of the ink table: 65 nodes per channel, one every 4 levels.
INK_GRID_SIZE: int = 65
INK_GRID_STEP: int = 4

f32 = np.float32


# Section 3. Preprocessing. Integers; // and >> round down.


def tone(v: np.ndarray) -> np.ndarray:
    """The tone curve: keeps 0 and 255, and lifts the mid-tones by at most 6 levels.

    Computed in units of 1/64 of a level, where 255 is 16320."""

    def h(z: np.ndarray) -> np.ndarray:
        """A parabola: 0 at both ends of the range, about 16272 in the middle."""
        q = z * (16320 - z)
        return (q + (q >> 10) + 512) >> 12

    z = 64 * v
    z1 = z + ((300 * h(z) + 2048) >> 12)  # a bend up, by 300/4096 of the parabola
    z2 = z1 - ((200 * h(z1) + 2048) >> 12)  # a smaller one down
    return z2 >> 6  # back to whole levels


def preprocess(picture: np.ndarray) -> np.ndarray:
    """The preprocessed colours (h x w x 3, int64) of an 8-bit sRGB picture."""
    # Power curve: from sRGB values to roughly linear light.
    curve = np.floor(255 * (np.arange(256) / 255) ** 2.1 + 0.5).astype(np.int64)
    r, g, b = np.moveaxis(curve[picture], -1, 0)
    # Chroma gain: each channel moves away from the luma by a factor 1230/1024, about 1.2.
    t = (-44908 * r - 150792 * g - 15244 * b) >> 10  # -206 times the BT.709 luma, 206 being 1230 - 1024
    r2 = (1230 * r + t) >> 10
    b2 = (1230 * b + t) >> 10
    g2 = g + ((304 * (r - r2) + 103 * (b - b2)) >> 10)  # what keeps the luma, given r2 and b2
    return tone(np.clip(np.stack([r2, g2, b2], -1), 0, 255))


# Section 4. Pure colours.


def pure_inks(picture: np.ndarray) -> np.ndarray | None:
    """The ink of each pixel if all are of the six pure colours, None otherwise."""
    same = (picture[..., None, :] == PURE).all(-1)
    return same.argmax(-1) if same.any(-1).all() else None


def passing(pre: np.ndarray) -> np.ndarray:
    """The ink of each pixel that passes through, DITHERED for the others."""
    r, g, b = np.moveaxis(pre, -1, 0)
    ink = np.full(r.shape, DITHERED)
    ink[(r == 0) & (g == 0) & (b == 0)] = K
    ink[(r == 0) & (g == 255) & (b == 0)] = G
    ink[(r == 255) & (g == 255) & (b == 255)] = W
    ink[(r >= 254) & (g >= 254) & (b <= 1)] = Y
    return ink


# Section 6.2. Chroma compression.

KNEE: int = 205
LOW_KNEE: int = 51  # what the knee of cr falls to as cb grows


def knee_curve(z: np.ndarray, knee: np.ndarray | int) -> np.ndarray:
    """knee * tanh(z / knee), rounded to nearest, halves away from zero."""
    v = knee * np.tanh(z / knee)
    return (np.sign(v) * np.floor(np.abs(v) + 0.5)).astype(np.int64)


def compress_chroma(c: np.ndarray) -> np.ndarray:
    """c' for colours c (n x 3, integers from 0 to 255)."""
    # To BT.601 YCbCr, in quarters of a level.
    r, g, b = c.T
    luma = (1052 * r + 2065 * g + 401 * b + 512) >> 10
    cb = (-607 * r - 1192 * g + 1799 * b + 512) >> 10
    cr = (1799 * r - 1506 * g - 293 * b + 512) >> 10

    # Cyans and blues: cr is compressed, with a knee that slides from KNEE to LOW_KNEE as cb grows.
    slide = np.clip(25 * cb, 0, 256)
    cr2 = np.where((cb >= 0) & (cr < 0), knee_curve(cr, ((256 - slide) * KNEE + slide * LOW_KNEE) >> 8), cr)

    # Blues and purples (cb > 0): cb is compressed in full. Greens (both negative): in part,
    # the more so as one of cb and cr dominates the other.
    full = knee_curve(cb, KNEE)
    high = np.maximum(np.abs(cb), np.abs(cr))
    low = np.minimum(np.abs(cb), np.abs(cr))
    blend = ((high - low) * 256) // np.maximum(high, 1)
    partial = (blend * full + (256 - blend) * cb + 128) >> 8
    cb2 = np.where(cb > 0, full, np.where((cb < 0) & (cr < 0), partial, cb))

    # Back to RGB, with the same luma.
    return np.stack(
        [
            (4769 * luma + 6537 * cr2 + 8192) >> 14,
            (4769 * luma - 3330 * cr2 - 1605 * cb2 + 8192) >> 14,
            (4769 * luma + 8263 * cb2 + 8192) >> 14,
        ],
        -1,
    )


# Section 6.1. The dithering step, in single precision.

TEMPERATURE: int = 10


def between(a: np.ndarray, b: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """(1 - alpha) a + alpha b, where only alpha b and the sum are rounded."""
    return ((1 - alpha).astype(np.float64) * a + alpha * b).astype(f32)


def lookup(table: np.ndarray, c: np.ndarray) -> np.ndarray:
    """The six logits (n x 6) of colours c (n x 3): trilinear, along R, G, then B."""
    # The node at or below the colour, and how far the colour is from it to the next, from 0 to 1.
    r, g, b = (c // INK_GRID_STEP).T
    ar, ag, ab = ((c % INK_GRID_STEP) / INK_GRID_STEP).astype(f32).T[..., None]
    # The 8 nodes around the colour give 4 values along R, then 2 along G, then 1 along B.
    along_r = [[between(table[r, g + i, b + j], table[r + 1, g + i, b + j], ar) for i in (0, 1)] for j in (0, 1)]
    along_g = [between(low, high, ag) for low, high in along_r]
    return between(along_g[0], along_g[1], ab)


def choose(logits: np.ndarray, u: np.ndarray) -> np.ndarray:
    """The ink of each pixel: the first whose cumulative probability reaches u."""
    # The softmax of the logits, at this temperature. The - 10 cancels out, but for the rounding.
    e = np.exp((f32(TEMPERATURE) * logits - f32(10)).astype(np.float64)).astype(f32)
    total = e[:, 0]
    for k in range(1, 6):
        total = total + e[:, k]
    # The shares are added to 1 - u, one ink after the other, until the sum reaches 1.
    reached = 1 - u
    ink = np.full(len(u), W)  # if rounding keeps the sum below 1
    waiting = np.ones(len(u), bool)
    for k in range(6):
        reached = reached + e[:, k] / total
        ink[waiting & (reached >= 1)] = k
        waiting &= reached < 1
    return ink


def dither(pre: np.ndarray, table: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """The inks (h x w) of a preprocessed picture in the native frame.

    In raster order, a pixel waits only for its left neighbour and the three
    above. All the pixels of a line x + 2 y = constant can therefore be done
    at once, which gives the same result as one by one, and much faster."""
    height, width = pre.shape[:2]
    out = passing(pre)
    # One column more on each side and one row below take the error that is dropped.
    buf = np.zeros((height + 1, width + 2, 3), f32)
    buf[:height, 1:-1] = pre
    for line in range(width + 2 * (height - 1)):
        y = np.arange(max(0, (line - width + 2) // 2), min(height - 1, line // 2) + 1)
        x = line - 2 * y
        todo = out[y, x] == DITHERED
        y, x = y[todo], x[todo]
        # The colour, with the error received so far.
        c = np.clip(np.floor(buf[y, x + 1] + 0.5), 0, 255).astype(np.int64)
        c2 = compress_chroma(c)
        ink = choose(lookup(table, c2), mask[y, x])
        out[y, x] = ink
        # The error goes to the four neighbours, with the Floyd-Steinberg weights.
        e = (c2 - DIFFUSED[ink]).astype(f32)
        # These sums are exact, all the values being multiples of 1/16: their order has no effect.
        buf[y + 1, x + 2] += e * f32(1 / 16)
        buf[y + 1, x + 1] += e * f32(5 / 16)
        buf[y + 1, x] += e * f32(3 / 16)
        buf[y, x + 2] += e * f32(7 / 16)
    return out


# Section 7.1. How to make the ink table.

# Adam's constants.
BETA_1: float = 0.9
BETA_2: float = 0.999
EPSILON: float = 0.23  # far above the usual 1e-8; part of the recipe

EXCLUDED: float = -1e9  # the logit of an ink that is not allowed


def shares(logits: np.ndarray, allowed: np.ndarray) -> np.ndarray:
    """The share (n x 6) that logits give to each ink, 0 to those not allowed."""
    logits = np.where(allowed, logits, -np.inf)
    e = np.exp(logits - logits.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


def descend(logits: np.ndarray, colours: np.ndarray, allowed: np.ndarray, rate: float, steps: int) -> np.ndarray:
    """Logits brought by Adam's method to a mix of the allowed inks close to each colour."""
    inks = DIFFUSED / 255
    m = v = np.zeros_like(logits)
    for i in range(1, steps + 1):
        w = shares(logits, allowed)
        pull = (w @ inks - colours) @ inks.T
        slope = w * (pull - (w * pull).sum(1, keepdims=True))  # of |mix - colour|^2 / 2
        m = BETA_1 * m + (1 - BETA_1) * slope
        v = BETA_2 * v + (1 - BETA_2) * slope**2
        logits = logits - rate * (m / (1 - BETA_1**i)) / (np.sqrt(v / (1 - BETA_2**i)) + EPSILON)
    return logits


def node_logits(colours: np.ndarray) -> np.ndarray:
    """The logits (n x 6) of nodes of these colours (n x 3, from 0 to 1)."""
    # A first descent, with all six inks.
    every = np.ones((len(colours), 6), bool)
    first = descend(np.zeros((len(colours), 6)), colours, every, rate=0.9, steps=2800)
    w = shares(first, every)
    # Its shares decide the inks allowed: always B, G and R; for the dark colours K, for the
    # others W, and Y if its share is above 2 %.
    allowed = every.copy()
    dark = w[:, K] > 4 * (w[:, W] + w[:, Y])
    allowed[:, K] = dark
    allowed[:, W] = ~dark
    allowed[:, Y] = ~dark & (w[:, Y] > 0.02)
    # A second descent from there, with these inks only.
    return np.where(allowed, descend(first, colours, allowed, rate=0.5, steps=12000), EXCLUDED)


def ink_table() -> np.ndarray:
    """The logits (65 x 65 x 65 x 6, single precision) that the recipe gives."""
    nodes = np.arange(INK_GRID_SIZE) * INK_GRID_STEP / 255
    colours = np.stack(np.meshgrid(nodes, nodes, nodes, indexing="ij"), -1).reshape(-1, 3)
    with Pool() as pool:
        parts = pool.map(node_logits, np.array_split(colours, 256), chunksize=1)
    return np.concatenate(parts).reshape(INK_GRID_SIZE, INK_GRID_SIZE, INK_GRID_SIZE, 6).astype(f32)


# Section 7.2. A mask with the properties of Samsung's.

TILE_SIZE: int = 1024  # pixels per side
CELL_SIZE: int = 8  # pixels per side of the cells of the random start
BLOCK_SIZE: int = 32  # the emptiest place is searched by blocks of this side
REACH: int = 12  # pixels on each side beyond which a taken place does not count


def blue_noise() -> np.ndarray:
    """A blue-noise tile made as Samsung's is, from another random start."""
    crowding = np.zeros((TILE_SIZE, TILE_SIZE))  # how near the taken places are; infinite where taken
    least = np.zeros((TILE_SIZE // BLOCK_SIZE, TILE_SIZE // BLOCK_SIZE))  # the least crowding of each block
    rank = np.zeros((TILE_SIZE, TILE_SIZE))
    around = np.arange(-REACH, REACH + 1)
    bump = np.exp(-(around[:, None] ** 2 + around**2) / 2)  # Gaussian, sigma 1

    def block_at(by: int, bx: int) -> np.ndarray:
        """The crowding in a block, given by its row and column."""
        return crowding[by * BLOCK_SIZE : (by + 1) * BLOCK_SIZE, bx * BLOCK_SIZE : (bx + 1) * BLOCK_SIZE]

    def take(y: int, x: int, i: int) -> None:
        """Gives the rank i to a place, and crowds the places around it; the tile's edges wrap."""
        rank[y, x] = i
        rows, columns = (y + around) % TILE_SIZE, (x + around) % TILE_SIZE
        crowding[np.ix_(rows, columns)] += bump
        crowding[y, x] = np.inf
        for by in {rows[0] // BLOCK_SIZE, rows[-1] // BLOCK_SIZE}:
            for bx in {columns[0] // BLOCK_SIZE, columns[-1] // BLOCK_SIZE}:
                least[by, bx] = block_at(by, bx).min()

    # One random place in each 8 x 8 cell, the cells in random order.
    rng = np.random.RandomState(1)  # always the same numbers
    cells = rng.permutation((TILE_SIZE // CELL_SIZE) ** 2)
    corners = np.stack(np.divmod(cells, TILE_SIZE // CELL_SIZE), 1) * CELL_SIZE
    places = corners + rng.randint(0, CELL_SIZE, (len(cells), 2))
    for i, (y, x) in enumerate(places.tolist()):
        take(y, x, i)
    # Then always the least crowded place.
    for i in range(len(places), TILE_SIZE**2):
        by, bx = divmod(int(least.argmin()), TILE_SIZE // BLOCK_SIZE)
        block = block_at(by, bx)
        y, x = divmod(int(block.argmin()), BLOCK_SIZE)
        take(by * BLOCK_SIZE + y, bx * BLOCK_SIZE + x, i)
    # The half step keeps the values above 0, where the rule of section 6.1 would draw black.
    return ((rank + 0.5) / TILE_SIZE**2).astype(f32)


# Section 7. The two tables: logits 65 x 65 x 65 x 6, and a square blue-noise tile.


def own_tables() -> tuple[np.ndarray, np.ndarray]:
    """The tables that the recipes give, computed the first time and saved next to this program."""
    if not INK_TABLE_FILE.exists():
        print("computing a custom ink table ...", flush=True)
        np.save(INK_TABLE_FILE, ink_table())
    if not BLUE_NOISE_FILE.exists():
        print("computing a custom blue-noise mask ...", flush=True)
        np.save(BLUE_NOISE_FILE, blue_noise())
    return np.load(INK_TABLE_FILE), np.load(BLUE_NOISE_FILE)


def samsung_tables(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Samsung's tables, from the file that extract_tables.py writes."""
    with np.load(path) as tables:
        return tables["logits"], tables["mask"]


# Section 2. The whole algorithm.


def panel(picture: np.ndarray, logits: np.ndarray, tile: np.ndarray) -> np.ndarray:
    """The inks the panel shows for an 8-bit sRGB picture (h x w x 3)."""
    # A picture made only of the six pure colours is shown as it is.
    pure = pure_inks(picture)
    if pure is not None:
        return pure
    # A portrait picture is dithered turned to the native landscape frame.
    portrait = picture.shape[0] > picture.shape[1]
    native = np.rot90(picture) if portrait else picture  # anticlockwise
    height, width = native.shape[:2]
    # The tile repeats over the frame, from its top left corner.
    mask = tile[np.arange(height)[:, None] % len(tile), np.arange(width) % len(tile)]
    inks = dither(preprocess(native), logits, mask)
    return np.rot90(inks, -1) if portrait else inks


def main() -> None:
    parser = argparse.ArgumentParser(description="Dither a picture as the Samsung EM32DX does.")
    parser.add_argument("picture", type=Path)
    parser.add_argument("output", type=Path, help="a PNG file")
    parser.add_argument("--tables", type=Path, help="Samsung's tables, from extract_tables.py")
    parser.add_argument("--preview", action="store_true", help="draw the inks as they look on the panel")
    args = parser.parse_args()

    picture = np.asarray(Image.open(args.picture).convert("RGB"))
    if picture.shape[:2] not in ((HEIGHT, WIDTH), (WIDTH, HEIGHT)):
        parser.error(f"the picture is {picture.shape[1]} x {picture.shape[0]}, not {WIDTH} x {HEIGHT} or {HEIGHT} x {WIDTH}")
    logits, tile = samsung_tables(args.tables) if args.tables else own_tables()
    inks = panel(picture, logits, tile)
    Image.fromarray((SEEN if args.preview else PURE)[inks]).save(args.output, format="PNG")


if __name__ == "__main__":
    main()
