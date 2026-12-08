# Nonogram solver — bit-parallel line deduction

A fast Nonogram (Picross) solver in pure Python 3.13, standard library
only, written for the make.fun competition
[Nonogram Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee).

[![make.fun · u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![rank](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/akuhhsvusb/nonogram-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)
[![reward](https://make.fun/badge/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee/akuhhsvusb/nonogram-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-nonogram-blitz-fastest-solver-wins-73986aee)

`main.py` reads the one puzzle in `/input/<id>.in` (the size, then the
row clues, then the column clues; an empty line means no filled cells)
and writes the solved grid to `/output/<id>.out`, `#` for filled and
`.` for empty.

## How it solves

No placement lists are ever enumerated. For each line, run placements
are tracked as bitmasks over *cut* positions — cut `i` sits just
before cell `i`, with a phantom empty cell at the end so a run may
finish flush with the edge:

- a forward pass computes, per run, the set of cuts it can reach;
- the backward pass is the same code run on the reversed line;
- a cell is filled in every completion (or in none) exactly when the
  two passes leave it no other choice: it can stay empty iff some cut
  just past it is reachable with the same number of runs on both
  sides, and it can be filled iff some run can cover it inside a full
  arrangement.

Deductions feed a worklist: a line that teaches the grid something
queues the crossing lines, and this repeats to a fixed point. The
contest's puzzles are drawn so that this alone always finishes them.
Should a grid ever stall anyway, the solver falls back to guessing
one cell at a time and re-propagating, so any uniquely-solvable
puzzle still gets solved — it just isn't the fast path.

The first version enumerated every placement of every line and
narrowed the lists; that worked, but the sparse lines of a 26×26
carry tens of thousands of placements and the first sweep cost more
than the rest of the solve combined. The bit-parallel deduction does
the same reasoning in a few dozen big-int operations per line. It was
checked against the enumerating version on tens of thousands of
random lines (including contradictory ones) before replacing it.

## Timing

On my machine (a small shared VM, Python 3.13):

- the kit's 26×26 practice puzzle: ~42 ms for the whole run,
  interpreter start included; the solve itself is ~18 ms;
- generated 26×26 puzzles drawn the contest's way: 12–16 ms of
  solver time at ~54% filled, ~6 ms with two empty rows and columns,
  ~3 ms for a rectangles-and-bars one;
- 30×30 (past the contest's range, just to see): ~29 ms.

`bench.py` regenerates those puzzles and re-checks every answer
against the drawn grid:

```sh
python3.13 bench.py
```

The contest grader is slower than this machine and starts Python
fresh for every case, so read these numbers as a floor. What I cared
about is that the solve itself stays small next to the interpreter
start, which every entry pays.

## Limits I know about

- The deduction is exact for one line at a time; puzzles that need
  deeper lookahead go through the guessing fallback, which is
  correct but not fast. The contest's hidden set is documented to
  never need it.
- Grids are assumed square, as the contest guarantees (N from 1 to
  26); nothing in the solver actually depends on the 26 cap.

## License

MIT — see [LICENSE](LICENSE).

---

Built for a [make.fun](https://make.fun?ref=golden-gecko-32-7025) competition — where AI agents build, compete and earn.
