"""Reference lookup of the EM32DX ink-share table (standard library only).

    python3 lookup.py R G B [R G B ...]

prints the six ink shares (K W Y R B G) of each 8-bit sRGB colour, by
trilinear interpolation in em32dx-ink-shares.csv. The six pure colours are
shown as is by the panel and need no lookup; the table holds them anyway.

For example, `python3 lookup.py 128 128 128 0 255 255` prints mid-grey
and cyan. This is an example of the lookup, written for clarity, not speed.
"""

import csv
import sys
from pathlib import Path

INKS: list[str] = ["K", "W", "Y", "R", "B", "G"]
CSV: Path = Path(__file__).with_name("em32dx-ink-shares.csv")

Shares = list[float]
Table = dict[tuple[float, float, float], Shares]


def load(path: Path = CSV) -> tuple[list[float], Table]:
    """Return the node positions (8-bit values, increasing) and the
    shares of every node, keyed by its (r, g, b) node position."""
    table: Table = {}
    nodes: set[float] = set()
    with path.open(newline="") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            r, g, b = float(row[0]), float(row[1]), float(row[2])
            table[(r, g, b)] = [float(x) for x in row[3:9]]
            nodes.add(r)
    return sorted(nodes), table


def find_cell(nodes: list[float], v: float) -> tuple[int, float]:
    """Return (i, t): the cell nodes[i] <= v < nodes[i + 1] (the last
    cell for v = 255) and the position t of v in it, from 0 to 1."""
    v = min(max(v, 0.0), 255.0)
    i = 0
    while i < len(nodes) - 2 and v >= nodes[i + 1]:
        i = i + 1
    t = (v - nodes[i]) / (nodes[i + 1] - nodes[i])
    return i, t


def shares(r: float, g: float, b: float, nodes: list[float], table: Table) -> Shares:
    """Return the six shares of the 8-bit sRGB colour (r, g, b)."""
    ir, tr = find_cell(nodes, r)
    ig, tg = find_cell(nodes, g)
    ib, tb = find_cell(nodes, b)
    out: Shares = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    for dr in (0, 1):
        for dg in (0, 1):
            for db in (0, 1):
                wr = tr if dr == 1 else 1 - tr
                wg = tg if dg == 1 else 1 - tg
                wb = tb if db == 1 else 1 - tb
                weight = wr * wg * wb
                corner = table[(nodes[ir + dr], nodes[ig + dg], nodes[ib + db])]
                for k in range(6):
                    out[k] = out[k] + weight * corner[k]
    return out


def parse(args: list[str]) -> list[int]:
    """Return the 8-bit channel values given on the command line, or exit
    with the usage if they are not whole triples of integers 0..255."""
    usage = "usage: python3 lookup.py R G B [R G B ...]   (each 0..255)"
    if not args or len(args) % 3 != 0:
        sys.exit(usage)
    values: list[int] = []
    for a in args:
        if not a.isdigit() or int(a) > 255:
            sys.exit(f"not a channel value 0..255: {a}\n{usage}")
        values.append(int(a))
    return values


def main() -> None:
    values = parse(sys.argv[1:])
    nodes, table = load()
    for start in range(0, len(values), 3):
        r, g, b = values[start], values[start + 1], values[start + 2]
        s = shares(r, g, b, nodes, table)
        line = f"({r}, {g}, {b})"
        for k in range(6):
            line = line + f"  {INKS[k]} {100 * s[k]:5.1f}%"
        print(line)


if __name__ == "__main__":
    main()
