#!/usr/bin/env python3
"""Generate additive (disjoint) pattern-database tables for the 15-puzzle.

Tiles are split into three disjoint groups: 1-5, 6-10 and 11-15.
For one group the abstract state is the board positions of its five
tiles plus the blank; the other ten tiles are indistinguishable.
Sliding a group tile into the blank costs 1; sliding any other tile
into the blank (the blank moves to a neighbouring cell holding no
group tile) costs 0.  Projecting a real solution onto a group gives a
legal abstract solution whose cost is exactly the number of moves of
that group's tiles, so each group's abstract optimum lower-bounds that
count and the three optima sum to a lower bound on the total number of
moves: an admissible, consistent heuristic for A*.

During the search a table is indexed by the six positions packed in
base 16 (the five tiles in the low 20 bits, the blank in the next 4).
For storage only the reachable entries are kept, in Lehmer-rank order
of the position tuple (tile positions first, blank last): that order
puts similar values next to each other, so lzma squeezes each
5765760-entry table to roughly 190 KB.  The three stored tables are
concatenated, compressed with lzma and base64-encoded into tables.txt
as a few very long lines.  The three groups are built in parallel
processes; building is a one-off cost paid here, never at solve time.
"""
import base64
import itertools
import lzma
from collections import deque
from multiprocessing import Pool

GROUPS = [(1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)]

# Orthogonal neighbours of each of the 16 cells (row-major).
NEIGH = []
for cell in range(16):
    r, c = divmod(cell, 4)
    ns = []
    if r > 0:
        ns.append(cell - 4)
    if r < 3:
        ns.append(cell + 4)
    if c > 0:
        ns.append(cell - 1)
    if c < 3:
        ns.append(cell + 1)
    NEIGH.append(tuple(ns))
NEIGH = tuple(NEIGH)

SHIFTS = (0, 4, 8, 12, 16)
BLANK_SHIFT = 20
UNSEEN = 255


def build_table(group):
    """0-1 BFS from the goal arrangement of one group plus the blank."""
    dist = bytearray([UNSEEN]) * (16 ** 6)
    start = 15 << BLANK_SHIFT  # blank home on cell 15
    for tile, sh in zip(group, SHIFTS):  # tile t belongs on cell t-1
        start |= (tile - 1) << sh
    dist[start] = 0
    queue = deque([start])
    neigh = NEIGH
    while queue:
        state = queue.popleft()
        d = dist[state]
        blank = state >> BLANK_SHIFT
        pos = (state & 15, (state >> 4) & 15, (state >> 8) & 15,
               (state >> 12) & 15, (state >> 16) & 15)
        occupied = 0
        for p in pos:
            occupied |= 1 << p
        for nb in neigh[blank]:
            if occupied >> nb & 1:
                # A group tile slides into the blank: cost 1.  Find
                # which tile sits on nb and swap it with the blank.
                for i in range(5):
                    if pos[i] == nb:
                        nxt = (state & ~(15 << SHIFTS[i])
                               & ~(15 << BLANK_SHIFT)
                               | (blank << SHIFTS[i])
                               | (nb << BLANK_SHIFT))
                        break
                if dist[nxt] > d + 1:
                    dist[nxt] = d + 1
                    queue.append(nxt)
            else:
                # The blank slides past a non-group tile: cost 0.
                nxt = (state & ~(15 << BLANK_SHIFT)) | (nb << BLANK_SHIFT)
                if dist[nxt] > d:
                    dist[nxt] = d
                    queue.appendleft(nxt)
    # Keep only reachable entries, in Lehmer-rank order of the tuple
    # (p0, p1, p2, p3, p4, blank): itertools.permutations yields the
    # distinct-position tuples in exactly that lexicographic order.
    seq = bytearray()
    append = seq.append
    for p0, p1, p2, p3, p4, pb in itertools.permutations(range(16), 6):
        append(dist[p0 | p1 << 4 | p2 << 8 | p3 << 12 | p4 << 16
                    | pb << BLANK_SHIFT])
    return bytes(seq)


def main():
    with Pool(3) as pool:
        tables = pool.map(build_table, GROUPS)
    raw = b"".join(tables)
    print("raw bytes:", len(raw), "max value:", max(raw))
    blob = lzma.compress(raw, preset=9 | lzma.PRESET_EXTREME,
                         check=lzma.CHECK_NONE)
    print("lzma bytes:", len(blob))
    encoded = base64.b64encode(blob).decode()
    third = (len(encoded) + 2) // 3
    lines = [encoded[i:i + third] for i in range(0, len(encoded), third)]
    with open("tables.txt", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("tables.txt lines:", len(lines),
          "chars:", sum(len(x) for x in lines))


if __name__ == "__main__":
    main()
