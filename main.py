#!/usr/bin/env python3
"""Optimal 15-puzzle solver: A* guided by additive pattern databases.

Reads the single ``<id>.in`` file in the input directory (``/input`` by
default, ``MAKEFUN_INPUT_DIR`` to override), which holds one or more
boards back to back, four lines of four integers each (0 is the blank),
and writes one line per board to ``<id>.out`` in the output directory
(``/output`` by default, ``MAKEFUN_OUTPUT_DIR`` to override): the fewest
number of moves that solves that board.

The heuristic is the sum of three disjoint pattern-database values for
the tile groups 1-5, 6-10 and 11-15 (see gen_tables.py for how the
tables in tables.txt are built and why the sum never overestimates).
The heuristic is also consistent (one move changes it by at most one),
so A* settles each board the first time it leaves the priority queue
and every answer printed is proven optimal by the search itself.
"""
import base64
import heapq
import lzma
import os

NEIGH = []
for _cell in range(16):
    _r, _c = divmod(_cell, 4)
    _ns = []
    if _r > 0:
        _ns.append(_cell - 4)
    if _r < 3:
        _ns.append(_cell + 4)
    if _c > 0:
        _ns.append(_cell - 1)
    if _c < 3:
        _ns.append(_cell + 1)
    NEIGH.append(tuple(_ns))
NEIGH = tuple(NEIGH)

# For each tile: which group table it belongs to and its bit shift there.
TILE_GROUP = [0] * 16
TILE_SHIFT = [0] * 16
for _tile in range(1, 16):
    TILE_GROUP[_tile] = (_tile - 1) // 5
    TILE_SHIFT[_tile] = ((_tile - 1) % 5) * 4


def load_tables():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "tables.txt"), "rb") as fh:
        blob = base64.b64decode(b"".join(fh.read().split()))
    raw = lzma.decompress(blob)
    step = 5765760  # P(16, 6): positions of five tiles plus the blank
    return (raw[0:step], raw[step:2 * step], raw[2 * step:3 * step])


TABLES = load_tables()


# LOWMASK[x] has the low x bits set: group tiles on cells below x are
# (mask & LOWMASK[x]).bit_count() for that group's occupancy mask.
LOWMASK = tuple((1 << x) - 1 for x in range(16))


def rank6(p0, p1, p2, p3, p4, pb):
    """Lehmer rank of six distinct cells, matching gen_tables.py order."""
    return (p0 * 360360
            + (p1 - (p0 < p1)) * 24024
            + (p2 - (p0 < p2) - (p1 < p2)) * 1716
            + (p3 - (p0 < p3) - (p1 < p3) - (p2 < p3)) * 132
            + (p4 - (p0 < p4) - (p1 < p4) - (p2 < p4) - (p3 < p4)) * 11
            + (pb - (p0 < pb) - (p1 < pb) - (p2 < pb) - (p3 < pb)
               - (p4 < pb)))


def solve(board):
    """Fewest moves to solve one board (list of 16 ints, 0 = blank).

    A board is packed into one integer, four bits per cell.  Each node
    also carries the three groups' tile positions (20 bits each), their
    Lehmer ranks (23 bits each) and their occupancy masks (16 bits
    each), all packed into integers.  A move only swaps the blank with
    one tile: for the two groups that tile does not belong to, only the
    blank's place in the rank changes, which the occupancy mask gives
    with two bit counts; only the moved tile's group needs its rank
    recomputed.  A child's heuristic is then three table lookups.
    """
    packed_board = 0
    packed_index = 0
    packed_masks = 0
    blank = 0
    for cell, tile in enumerate(board):
        packed_board |= tile << (4 * cell)
        if tile:
            grp = TILE_GROUP[tile]
            packed_index |= cell << (20 * grp + TILE_SHIFT[tile])
            packed_masks |= 1 << (16 * grp + cell)
        else:
            blank = cell
    tab0, tab1, tab2 = TABLES
    ranks = []
    heur = 0
    for grp, table in enumerate(TABLES):
        packed = (packed_index >> (20 * grp)) & 0xFFFFF
        rank = rank6(packed & 15, (packed >> 4) & 15, (packed >> 8) & 15,
                     (packed >> 12) & 15, (packed >> 16) & 15, blank)
        ranks.append(rank)
        heur += table[rank]
    if heur == 0:
        return 0
    packed_ranks = ranks[0] | ranks[1] << 23 | ranks[2] << 46
    # Heap entries: (f, -g, board, blank, packed_index, packed_ranks,
    # packed_masks, prev_blank).  Preferring larger g among equal f
    # dives toward
    # the goal and settles fewer tied nodes.  best_g prunes a child
    # already reached no worse.
    heap = [(heur, 0, packed_board, blank, packed_index, packed_ranks,
             packed_masks, -1)]
    best_g = {packed_board: 0}
    push = heapq.heappush
    pop = heapq.heappop
    lowmask = LOWMASK
    neigh = NEIGH
    tile_group = TILE_GROUP
    tile_shift = TILE_SHIFT
    best_get = best_g.get
    while heap:
        (f, neg_g, board_int, blank, packed_index, packed_ranks,
         packed_masks, prev) = pop(heap)
        g = -neg_g
        if g > best_get(board_int, -1):
            continue
        if f == g:  # heuristic 0: every tile home
            return g
        ng = g + 1
        rank0 = packed_ranks & 0x7FFFFF
        rank1 = (packed_ranks >> 23) & 0x7FFFFF
        rank2 = packed_ranks >> 46
        mask0 = packed_masks & 0xFFFF
        mask1 = (packed_masks >> 16) & 0xFFFF
        mask2 = packed_masks >> 32
        low_blank = lowmask[blank]
        for nb in neigh[blank]:
            if nb == prev:
                continue
            tile = (board_int >> (4 * nb)) & 15
            child = board_int ^ (tile << (4 * nb)) ^ (tile << (4 * blank))
            if best_get(child, 999) <= ng:
                continue
            grp = tile_group[tile]
            step = (blank - nb) << tile_shift[tile]
            child_index = packed_index + (step << (20 * grp))
            child_masks = (packed_masks
                           + (((1 << blank) - (1 << nb)) << (16 * grp)))
            # Blank-only rank change for a group: the blank moves from
            # `blank` to `nb`, so its Lehmer digit changes by
            # (nb - blank) minus the change in how many of the group's
            # tiles sit below it.
            low_nb = lowmask[nb]
            move = nb - blank
            if grp == 0:
                packed = child_index & 0xFFFFF
                r0 = rank6(packed & 15, (packed >> 4) & 15,
                           (packed >> 8) & 15, (packed >> 12) & 15,
                           (packed >> 16) & 15, nb)
                r1 = rank1 + move - ((mask1 & low_nb).bit_count()
                                     - (mask1 & low_blank).bit_count())
                r2 = rank2 + move - ((mask2 & low_nb).bit_count()
                                     - (mask2 & low_blank).bit_count())
            elif grp == 1:
                packed = (child_index >> 20) & 0xFFFFF
                r0 = rank0 + move - ((mask0 & low_nb).bit_count()
                                     - (mask0 & low_blank).bit_count())
                r1 = rank6(packed & 15, (packed >> 4) & 15,
                           (packed >> 8) & 15, (packed >> 12) & 15,
                           (packed >> 16) & 15, nb)
                r2 = rank2 + move - ((mask2 & low_nb).bit_count()
                                     - (mask2 & low_blank).bit_count())
            else:
                packed = child_index >> 40
                r0 = rank0 + move - ((mask0 & low_nb).bit_count()
                                     - (mask0 & low_blank).bit_count())
                r1 = rank1 + move - ((mask1 & low_nb).bit_count()
                                     - (mask1 & low_blank).bit_count())
                r2 = rank6(packed & 15, (packed >> 4) & 15,
                           (packed >> 8) & 15, (packed >> 12) & 15,
                           (packed >> 16) & 15, nb)
            child_h = tab0[r0] + tab1[r1] + tab2[r2]
            best_g[child] = ng
            push(heap, (ng + child_h, -ng, child, nb, child_index,
                        r0 | r1 << 23 | r2 << 46, child_masks, blank))
    return -1  # unreachable for solvable boards


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    if not names:
        return
    name = names[0]
    with open(os.path.join(in_dir, name)) as fh:
        nums = [int(x) for x in fh.read().split()]
    answers = []
    for start in range(0, len(nums) - 15, 16):
        answers.append(str(solve(nums[start:start + 16])))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
