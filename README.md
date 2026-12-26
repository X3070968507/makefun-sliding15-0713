# makefun-sliding15-0713

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/X3070968507/makefun-sliding15-0713/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/X3070968507/makefun-sliding15-0713/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Optimal 15-puzzle solver in pure Python: A* guided by additive
(disjoint) pattern databases for the tile groups 1-5, 6-10 and 11-15,
each table holding the exact abstract cost of its five tiles plus the
blank. The tables are precomputed by `gen_tables.py`, stored
lzma-compressed and base64-encoded in `tables.txt` in Lehmer-rank
order, and loaded once at startup. Every answer is the proven fewest
number of moves.

## Run it

```sh
python3 main.py
```

It reads the single `<id>.in` file in `/input` (override with
`MAKEFUN_INPUT_DIR`), holding one or more boards back to back, four
lines of four integers each with 0 as the blank, and writes one line
per board — the fewest moves that solves it — to `<id>.out` in
`/output` (override with `MAKEFUN_OUTPUT_DIR`).

To rebuild the pattern-database tables from scratch (a one-off cost,
never paid at solve time):

```sh
python3 gen_tables.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
