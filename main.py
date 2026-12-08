# Nonogram solver.
#
# Each line (row or column) is deduced on its own, in bit-parallel:
# placements of the clue's runs are tracked as bitmasks over "cut"
# positions (cut i sits just before cell i). A forward pass marks the
# cuts the first runs can reach, a backward pass -- the same code on
# the reversed line -- marks the cuts the last runs can reach, and a
# cell is then filled in every completion, or in none, exactly when
# the two passes leave it no other choice. Fresh facts go to the
# crossing lines and the loop repeats until nothing changes. The
# puzzles in this contest are built to give in to that alone; if a
# grid ever stalls, a plain depth-first guess on one cell at a time
# finishes it.
#
# Bit convention: bit j of a line mask is cell j, counted from the
# left (for a row) or from the top (for a column).

import os
from collections import deque


def _rev(x, width):
    return int(f"{x:0{width}b}"[::-1], 2)


def _forward(n, runs, A, E):
    """f[j] = bitmask of cuts reachable with the first j runs placed.

    A is the can-be-empty mask over cells 0..n (bit n is a phantom
    empty cell past the edge, so a run may end flush with it); E is
    the known-empty mask a run may not cover.
    """
    M = A << 1  # cut i (i >= 1) can be landed on iff cell i-1 can be empty
    G = ~E & ((1 << n) - 1)  # cells a run may cover

    def closure(x):
        # Extend cuts rightwards over cells that can stay empty.
        while True:
            y = x | ((x << 1) & M)
            if y == x:
                return x
            x = y

    def starts_mask(L):
        # Bit s: a run of length L starting at s covers no known empty.
        z = G
        for _ in range(L - 1):
            z &= z << 1
        return z >> (L - 1)

    f = [0] * (len(runs) + 1)
    f[0] = closure(1)
    for j in range(1, len(runs) + 1):
        L = runs[j - 1]
        starts = f[j - 1] & starts_mask(L)
        # Land one separator cell past each placed run, then close.
        f[j] = closure((starts << (L + 1)) & M)
    return f


def deduce(n, runs, F, E):
    """Cells forced by one line's clue and its known cells.

    F and E are the line's known-filled and known-empty masks. Returns
    (filled, empty) masks covering every forced cell, or None when the
    clue can no longer be met.
    """
    k = len(runs)
    full = (1 << n) - 1
    if k == 0:
        return None if F else (0, full)

    A = (~F & full) | (1 << n)  # cells that can be empty, plus phantom
    f = _forward(n, runs, A, E)
    if not (f[k] >> (n + 1)) & 1:
        return None
    # The backward pass is the forward pass on the reversed line.
    Ar = _rev(A & full, n) | (1 << n)
    fR = _forward(n, runs[::-1], Ar, _rev(E, n))

    # A cell can stay empty iff some cut just past it is reachable
    # with j runs before it and with j runs after it (read off the
    # reversed pass, whose cuts run the other way).
    gaps = 0
    for j in range(k + 1):
        u = _rev(fR[k - j], n + 2)
        gaps |= (f[j] >> 1) & (u >> 1)
    filled = full & ~(gaps & A & full)

    # A cell can be filled iff some run can cover it inside a full
    # arrangement: reachable cut before the run, the run clear of
    # known empties, an empty cell after it, and the reversed pass
    # able to place the remaining runs from there.
    G = ~E & full
    covered = 0
    for j in range(k):
        L = runs[j]
        z = G
        for _ in range(L - 1):
            z &= z << 1
        w = _rev(fR[k - j - 1], n + 2)
        starts = f[j] & (z >> (L - 1)) & ((w >> (L + 1)) & (A >> L))
        block = (1 << L) - 1
        while starts:
            low = starts & -starts
            covered |= block << (low.bit_length() - 1)
            starts ^= low
    empty = full & ~covered
    return filled | F, empty | E


def propagate(n, row_clues, col_clues, rowF, rowE):
    """Push every line's deductions around until a fixed point.

    Mutates rowF and rowE. Returns False on a contradiction.
    """
    queue = deque(range(2 * n))
    inqueue = bytearray(b"\x01") * (2 * n)
    while queue:
        idx = queue.popleft()
        inqueue[idx] = 0
        if idx < n:  # a row
            i = idx
            got = deduce(n, row_clues[i], rowF[i], rowE[i])
            if got is None:
                return False
            newF, newE = got
            diff = (newF ^ rowF[i]) | (newE ^ rowE[i])
            if diff:
                rowF[i] = newF
                rowE[i] = newE
                while diff:
                    low = diff & -diff
                    j = low.bit_length() - 1
                    if not inqueue[n + j]:
                        queue.append(n + j)
                        inqueue[n + j] = 1
                    diff ^= low
        else:  # a column: gather its masks out of the rows
            j = idx - n
            F = 0
            E = 0
            bit = 1
            for i in range(n):
                if (rowF[i] >> j) & 1:
                    F |= bit
                elif (rowE[i] >> j) & 1:
                    E |= bit
                bit <<= 1
            got = deduce(n, col_clues[j], F, E)
            if got is None:
                return False
            newF, newE = got
            dF = newF ^ F
            dE = newE ^ E
            if dF or dE:
                bit = 1
                for i in range(n):
                    if dF & bit:
                        rowF[i] |= 1 << j
                    elif dE & bit:
                        rowE[i] |= 1 << j
                    bit <<= 1
                diff = dF | dE
                while diff:
                    low = diff & -diff
                    i = low.bit_length() - 1
                    if not inqueue[i]:
                        queue.append(i)
                        inqueue[i] = 1
                    diff ^= low
    return True


def search(n, row_clues, col_clues, rowF, rowE):
    """Propagate; if that stalls, guess one cell and propagate again."""
    rowF = list(rowF)
    rowE = list(rowE)
    if not propagate(n, row_clues, col_clues, rowF, rowE):
        return None
    full = (1 << n) - 1
    for i in range(n):
        unknown = full & ~(rowF[i] | rowE[i])
        if unknown:
            j = (unknown & -unknown).bit_length() - 1
            for is_fill in (True, False):
                nextF = list(rowF)
                nextE = list(rowE)
                if is_fill:
                    nextF[i] |= 1 << j
                else:
                    nextE[i] |= 1 << j
                solved = search(n, row_clues, col_clues, nextF, nextE)
                if solved is not None:
                    return solved
            return None
    return rowF


def solve(n, row_clues, col_clues):
    rowF = search(n, row_clues, col_clues, [0] * n, [0] * n)
    lines = []
    for i in range(n):
        F = rowF[i]
        lines.append("".join("#" if (F >> j) & 1 else "." for j in range(n)))
    return lines


def main():
    name = None
    for entry in os.listdir("/input"):
        if entry.endswith(".in"):
            name = entry
            break
    with open("/input/" + name, "r") as fh:
        lines = fh.read().split("\n")
    n = int(lines[0])
    clues = []
    for ln in lines[1:2 * n + 1]:
        clues.append(tuple(int(x) for x in ln.split()))
    grid = solve(n, clues[:n], clues[n:])
    with open("/output/" + name[:-3] + ".out", "w") as fh:
        fh.write("\n".join(grid) + "\n")


if __name__ == "__main__":
    main()
