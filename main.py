"""Fastest optimal 15-puzzle solver (IDA* with Manhattan + linear conflicts).

Reads a batch of solvable 4x4 boards, one per line as sixteen
space-separated integers 0..15 in row-major order (0 is the blank),
and writes one line per board: the canonical shortest move sequence
in U, D, L, R (the direction the blank moves). The canonical sequence
is the first shortest sequence in the move order D, L, R, U.

Grading mode: reads the single /input/<id>.in file and writes
/output/<id>.out. With file arguments it reads argv[1] and writes
argv[2] (argv[1] only: writes stdout). With no /input file it reads
stdin and writes stdout.

Method: iterative-deepening A* (IDA*). The bound starts at the
heuristic of the start board and rises to the smallest f-value that
exceeded the previous bound, so the first solution found is optimal.
Depth-first search tries moves in D, L, R, U order and stops at the
first solution at the optimal bound, which is the canonical sequence:
no shortest path contains an immediate reversal, so skipping the
reverse of the previous move removes no shortest path, and f-pruning
only removes paths that cannot be shortest.

The heuristic is Manhattan distance plus linear conflicts (2 per
conflicting pair), kept up to date move by move: a move changes the
Manhattan distance of exactly one tile, and changes linear conflicts
only in the two rows (vertical blank move) or two columns
(horizontal blank move) the tile travels between. Row/column
conflict counts are memoised on the row/column tile pattern.
A transposition cut prunes a state revisited in the same iteration
at a depth no smaller than before. Repeated boards in a batch are
solved once (cache).
"""

import os
import sys

sys.setrecursionlimit(10000)

# Goal row / column of each tile (tile 0 unused).
GROW = (0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3)
GCOL = (0, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3)

# MD[t * 16 + p]: Manhattan distance of tile t at position p.
MD = [0] * 256
for _t in range(1, 16):
    _gr, _gc = GROW[_t], GCOL[_t]
    for _p in range(16):
        MD[_t * 16 + _p] = abs(_p // 4 - _gr) + abs(_p % 4 - _gc)

# Moves per blank position, in canonical order D, L, R, U.
# Each entry: (new blank position, letter, is_vertical, move index).
_MOVES = []
for _b in range(16):
    _m = []
    if _b < 12:
        _m.append((_b + 4, "D", True, 0))
    if _b % 4 > 0:
        _m.append((_b - 1, "L", False, 1))
    if _b % 4 < 3:
        _m.append((_b + 1, "R", False, 2))
    if _b >= 4:
        _m.append((_b - 4, "U", True, 3))
    _MOVES.append(tuple(_m))
MOVES = tuple(_MOVES)

# Opposite move index: D(0)<->U(3), L(1)<->R(2). Index -1 (no previous
# move) maps to -1, which no move index equals, so the root tries all
# moves. (OPP[-1] must be -1: with a plain 4-tuple, OPP[-1] is 0 and
# the D move would wrongly be skipped at the root.)
OPP = (3, 2, 1, 0, -1)

INF = 1 << 30

_row_memo = {}
_col_memo = {}


def _lc_count(t0, t1, t2, t3, goal_axis, other_axis, line):
    """Linear conflicts among four tiles of one row/column.

    Tiles whose goal row (for a row) / goal column (for a column) is
    `line`, in left-to-right / top-to-bottom order; count inversions
    of their goal column / goal row. Each conflicting pair costs 2
    moves, applied by the caller.
    """
    cs = []
    if t0 and goal_axis[t0] == line:
        cs.append(other_axis[t0])
    if t1 and goal_axis[t1] == line:
        cs.append(other_axis[t1])
    if t2 and goal_axis[t2] == line:
        cs.append(other_axis[t2])
    if t3 and goal_axis[t3] == line:
        cs.append(other_axis[t3])
    n = 0
    ln = len(cs)
    for i in range(ln):
        ci = cs[i]
        for j in range(i + 1, ln):
            if ci > cs[j]:
                n += 1
    return n


def row_lc(board, r):
    r4 = r * 4
    t0 = board[r4]
    t1 = board[r4 + 1]
    t2 = board[r4 + 2]
    t3 = board[r4 + 3]
    key = (t0 | (t1 << 4) | (t2 << 8) | (t3 << 12) | (r << 16))
    v = _row_memo.get(key)
    if v is None:
        v = _lc_count(t0, t1, t2, t3, GROW, GCOL, r)
        _row_memo[key] = v
    return v


def col_lc(board, c):
    t0 = board[c]
    t1 = board[c + 4]
    t2 = board[c + 8]
    t3 = board[c + 12]
    key = (t0 | (t1 << 4) | (t2 << 8) | (t3 << 12) | (c << 16))
    v = _col_memo.get(key)
    if v is None:
        v = _lc_count(t0, t1, t2, t3, GCOL, GROW, c)
        _col_memo[key] = v
    return v


def heuristic(board):
    md = 0
    for p in range(16):
        t = board[p]
        if t:
            md += MD[t * 16 + p]
    lc = 0
    for r in range(4):
        lc += row_lc(board, r)
    for c in range(4):
        lc += col_lc(board, c)
    return md + 2 * lc


_cache = {}


def solve_one(start):
    """Canonical shortest sequence for one board (list of 16 ints)."""
    key = bytes(start)
    s = _cache.get(key)
    if s is not None:
        return s

    board = list(start)
    blank = board.index(0)
    h0 = heuristic(board)
    if h0 == 0:
        _cache[key] = ""
        return ""

    path = []
    seen = {}
    md = MD  # local aliases: closure lookup beats global lookup
    rlc = row_lc
    clc = col_lc
    moves = MOVES
    opp = OPP

    # Depth-first search bounded by `bound`. Returns -1 when the
    # solution is found (path holds it), else the smallest f-value
    # that exceeded the bound.
    def dfs(g, h, bound, b, prev):
        if g + h > bound:
            return g + h
        if h == 0:
            return -1
        # Transposition cut: this state was already reached in this
        # iteration at a depth <= g, hence explored with at least as
        # much depth left and a lexicographically smaller prefix, so
        # this visit can add no new solution and no smaller excess.
        _k = bytes(board)
        if seen.get(_k, INF) <= g:
            return INF
        seen[_k] = g
        best = INF
        for nb, ch, vert, mi in moves[b]:
            if mi == opp[prev]:
                continue
            t = board[nb]
            # Heuristic delta for swapping the blank with tile t.
            h2 = h + md[t * 16 + b] - md[t * 16 + nb]
            if vert:
                r1 = nb // 4
                r2 = b // 4
                old = rlc(board, r1) + rlc(board, r2)
                board[b] = t
                board[nb] = 0
                new = rlc(board, r1) + rlc(board, r2)
                h2 += 2 * (new - old)
            else:
                c1 = nb % 4
                c2 = b % 4
                old = clc(board, c1) + clc(board, c2)
                board[b] = t
                board[nb] = 0
                new = clc(board, c1) + clc(board, c2)
                h2 += 2 * (new - old)
            # Prune here instead of in a child call: the child would
            # only return this same f-value.
            f2 = g + 1 + h2
            if f2 > bound:
                if f2 < best:
                    best = f2
                board[b] = 0
                board[nb] = t
                continue
            path.append(ch)
            r = dfs(g + 1, h2, bound, nb, mi)
            if r == -1:
                return -1
            if r < best:
                best = r
            path.pop()
            board[b] = 0
            board[nb] = t
        return best

    bound = h0
    while True:
        seen.clear()
        r = dfs(0, h0, bound, blank, -1)
        if r == -1:
            break
        bound = r

    s = "".join(path)
    _cache[key] = s
    return s


def solve_all(boards):
    return [solve_one(b) for b in boards]


def parse(data):
    nums = list(map(int, data.split()))
    boards = []
    for i in range(0, len(nums) - 15, 16):
        boards.append(nums[i:i + 16])
    return boards


def main():
    in_path = None
    out_path = None
    if len(sys.argv) >= 3:
        in_path, out_path = sys.argv[1], sys.argv[2]
    elif len(sys.argv) == 2:
        in_path = sys.argv[1]
    else:
        try:
            names = sorted(
                n for n in os.listdir("/input") if n.endswith(".in")
            )
        except OSError:
            names = []
        if names:
            in_path = os.path.join("/input", names[0])
            out_path = os.path.join(
                "/output", names[0][:-3] + ".out"
            )

    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()

    boards = parse(data)
    out = "\n".join(solve_all(boards))
    if boards:
        out += "\n"

    if out_path is not None:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as f:
            f.write(out)
    else:
        sys.stdout.write(out)


if __name__ == "__main__":
    main()
