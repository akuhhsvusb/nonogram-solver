"""Local checks and timings for the solver in main.py.

Generates puzzles the way the contest describes them -- random grids
kept only when plain line logic solves them completely -- plus a
rectangles-and-bars one and the two edge cases at N = 1, verifies the
solver's output against the drawn grid, and times solve() on each.

    python3.13 bench.py

The numbers are this machine's; the contest grader is slower and
starts Python fresh for every case, so treat them as a floor, not a
promise.
"""

import random
import statistics
import time

from main import propagate, solve


def clues_of(grid):
    def runs(line):
        out, r = [], 0
        for c in line:
            if c:
                r += 1
            elif r:
                out.append(r)
                r = 0
        if r:
            out.append(r)
        return tuple(out)

    n = len(grid)
    rows = [runs(grid[i]) for i in range(n)]
    cols = [runs([grid[i][j] for i in range(n)]) for j in range(n)]
    return rows, cols


def line_solvable(n, rc, cc):
    full = (1 << n) - 1
    rowF = [0] * n
    rowE = [0] * n
    ok = propagate(n, rc, cc, rowF, rowE)
    return ok and all(rowF[i] | rowE[i] == full for i in range(n))


def gen_random(n, fill, seed, empty_lines=False):
    rng = random.Random(seed)
    for _ in range(400):
        grid = [[rng.random() < fill for _ in range(n)] for _ in range(n)]
        if empty_lines:
            for i in rng.sample(range(n), 2):
                grid[i] = [False] * n
            for j in rng.sample(range(n), 2):
                for i in range(n):
                    grid[i][j] = False
        rc, cc = clues_of(grid)
        if line_solvable(n, rc, cc):
            return grid, rc, cc
    raise RuntimeError("no line-solvable puzzle found")


def gen_long_runs(n, seed):
    rng = random.Random(seed)
    for _ in range(400):
        grid = [[False] * n for _ in range(n)]
        for _ in range(rng.randint(6, 10)):
            h = rng.randint(2, 6)
            w = rng.randint(3, 12)
            i0 = rng.randint(0, n - h)
            j0 = rng.randint(0, n - w)
            for i in range(i0, i0 + h):
                for j in range(j0, j0 + w):
                    grid[i][j] = True
        rc, cc = clues_of(grid)
        if line_solvable(n, rc, cc):
            return grid, rc, cc
    raise RuntimeError("no line-solvable puzzle found")


def run(label, case, reps=5):
    grid, rc, cc = case
    n = len(grid)
    want = ["".join("#" if c else "." for c in row) for row in grid]
    times = []
    out = None
    for _ in range(reps):
        t0 = time.perf_counter()
        out = solve(n, rc, cc)
        times.append((time.perf_counter() - t0) * 1000)
    ok = out == want
    print(f"{label}: n={n} median {statistics.median(times):.1f} ms "
          f"(min {min(times):.1f}, max {max(times):.1f}), correct={ok}")
    return ok


def main():
    ok = True
    for s in range(3):
        ok &= run(f"random 26x26, ~54% filled #{s + 1}",
                  gen_random(26, 0.54, 100 + s))
    ok &= run("random 26x26, two empty rows and columns",
              gen_random(26, 0.56, 7, empty_lines=True))
    ok &= run("26x26 of long runs", gen_long_runs(26, 9))
    for n, fill in ((5, 0.6), (10, 0.55), (15, 0.55), (20, 0.54),
                    (25, 0.54), (30, 0.54)):
        ok &= run(f"random {n}x{n}", gen_random(n, fill, 500 + n))
    for grid in ([[False]], [[True]]):
        rc, cc = clues_of(grid)
        ok &= run("1x1", (grid, rc, cc), reps=1)
    print("ALL CORRECT" if ok else "SOME FAILED")


if __name__ == "__main__":
    main()
