import numpy as np
from numba import njit


class AlgorithmX:
    """Knuth's Algorithm X (exact cover) implemented with integer-index arrays."""

    def __init__(self, cols):
        assert cols >= 0, "Number of columns must be non-negative"

        self.rows = 0
        self.cols = cols
        # node 0 is the header; nodes 1..cols are column nodes; row nodes start at cols+1
        self._L = np.zeros(cols + 1, dtype=np.int64)
        self._R = np.zeros(cols + 1, dtype=np.int64)
        self._U = np.zeros(cols + 1, dtype=np.int64)
        self._D = np.zeros(cols + 1, dtype=np.int64)
        self._C = np.zeros(cols + 1, dtype=np.int64)
        self._S = np.zeros(cols + 1, dtype=np.int64)
        self._tags = [None] * (cols + 1)

        self._L[0] = cols
        self._R[0] = 1
        self._L[1] = 0
        self._R[cols] = 0
        for i in range(1, cols + 1):
            self._U[i] = i
            self._D[i] = i
            self._L[i] = i - 1 if i > 1 else 0
            self._R[i] = i + 1 if i < cols else 0
            self._C[i] = i
        self._L[1] = 0
        self._R[cols] = 0
        self._C[0] = 0
        self._U[0] = 0
        self._D[0] = 0
        self._L[0] = cols
        self._R[0] = 1
        self.h = 0

    def _grow(self):
        new_size = self._S.shape[0] + 1
        self._L = np.pad(self._L, (0, 1))
        self._R = np.pad(self._R, (0, 1))
        self._U = np.pad(self._U, (0, 1))
        self._D = np.pad(self._D, (0, 1))
        self._C = np.pad(self._C, (0, 1))
        self._S = np.pad(self._S, (0, 1))
        self._tags.append(None)
        return new_size - 1

    def appendRow(self, cols, tag=None):
        if tag is None:
            tag = self.rows

        cols = list(sorted(set(cols)))
        first = None
        last = None
        for idx in cols:
            assert 0 <= idx < self.cols, "Column index must be between 0 and number of columns - 1"
            idx += 1  # array index: column node 0..cols-1 -> 1..cols

            self._S[idx] += 1

            new = self._grow()
            self._tags[new] = tag
            self._U[new] = self._U[idx]
            self._D[self._U[idx]] = new
            self._D[new] = idx
            self._U[idx] = new
            self._C[new] = idx

            if first is None:
                first = new
            if last is not None:
                self._R[last] = new
                self._L[new] = last
            last = new

        if first is not None:
            self._R[last] = first
            self._L[first] = last

        self.rows += 1

    def solve(self, limit=None):
        yield from _solve(self._R, self._L, self._U, self._D, self._C, self._S, self._tags, 0, self.cols, limit)


@njit(inline='always')
def _cover(L, U, R, D, C, S, c):
    R[L[c]] = R[c]
    L[R[c]] = L[c]

    i = D[c]
    while i != c:
        j = R[i]
        while j != i:
            D[U[j]] = D[j]
            U[D[j]] = U[j]
            S[C[j]] -= 1
            j = R[j]
        i = D[i]


@njit(inline='always')
def _uncover(L, U, R, D, C, S, c):
    i = U[c]
    while i != c:
        j = L[i]
        while j != i:
            D[U[j]] = j
            U[D[j]] = j
            S[C[j]] += 1
            j = L[j]
        i = U[i]

    R[L[c]] = c
    L[R[c]] = c


def _solve(R, L, U, D, C, S, tags, h, cols, limit):
    if R[h] == h:
        yield []
        return

    if limit is not None:
        limit -= 1
        if limit < 0:
            return

    col = None
    cur = R[h]
    while cur != h:
        if col is None or S[cur] < S[col]:
            col = cur
        cur = R[cur]

    assert col is not None
    _cover(L, U, R, D, C, S, col)

    r = D[col]
    while r != col:
        cur = R[r]
        while cur != r:
            _cover(L, U, R, D, C, S, C[cur])
            cur = R[cur]

        for soln in _solve(R, L, U, D, C, S, tags, h, cols, limit):
            yield [tags[r]] + soln

        cur = L[r]
        while cur != r:
            _uncover(L, U, R, D, C, S, C[cur])
            cur = L[cur]

        r = D[r]

    _uncover(L, U, R, D, C, S, col)
