"""Per-index trailing means over the months available (causal-credit spec 4.4).

`Trailing(months, n)` keeps the last `months` rows of n whole-coin values in a ring buffer.
`mean(available)` is, per index i, the floor of the mean of the last kᵢ rows, with
kᵢ = min(availableᵢ, months, rows pushed), and 0 where kᵢ = 0 (no division by zero): a young
firm or an heir is judged on the months it has. `mean_with(current, available)` is the same
mean taken over `current` plus the last kᵢ - 1 rows, kᵢ = min(availableᵢ + 1, months,
rows + 1), for a test that includes this month. `sums(available)` gives the sums and kᵢ
behind `mean` (without `full`); `sum_at(i, available)` the same for one index.

With `full=True` both divide by `months` instead of kᵢ: the months outside kᵢ (before a firm's
founding, an heir's start or the first push) count as zero, so a short history gives a small
mean (causal-credit spec 4.4, amended 2026-11-21: credit grows with the track record).
"""

import numpy as np


def ring_sum(column: np.ndarray, end: int, k: int) -> int:
    """The sum of the k whole numbers of ring `column` that end just before position `end`
    (0 <= end < len(column), 0 <= k <= len(column)): one stretch, or two where the ring wraps.
    Whole numbers, so the order of the sum does not matter; short windows, so a plain sum."""
    if k <= end:
        return sum(column[end - k:end].tolist())
    return sum(column[:end].tolist()) + sum(column[end - k:].tolist())


class Trailing:
    def __init__(self, months: int, n: int) -> None:
        if isinstance(months, bool) or not isinstance(months, (int, np.integer)) or months < 1:
            raise ValueError(f"months must be a whole number >= 1, got {months!r}")
        self.months = int(months)
        self.n = int(n)
        self._rows = np.zeros((self.months, self.n), dtype=np.int64)
        self._next = 0  # ring position of the next push
        self._count = 0  # rows pushed, at most `months`

    def push(self, values: np.ndarray) -> None:
        values = np.asarray(values)
        if values.shape != (self.n,):
            raise ValueError(f"values must have shape ({self.n},), got {values.shape}")
        self._rows[self._next] = values  # copies
        self._next = (self._next + 1) % self.months
        self._count = min(self._count + 1, self.months)

    def _sums(self, k: np.ndarray) -> np.ndarray:
        """Per index, the sum of its last kᵢ rows (0 <= kᵢ <= rows pushed)."""
        if self._count == 0:
            return np.zeros(self.n, dtype=np.int64)
        newest_first = (self._next - 1 - np.arange(self._count)) % self.months
        cum = np.cumsum(self._rows[newest_first], axis=0)
        cum = np.vstack([np.zeros((1, self.n), dtype=np.int64), cum])
        return cum[k, np.arange(self.n)]

    def sums(self, available: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Per index, the sum of the last kᵢ rows and kᵢ (as in `mean`), for a caller that
        needs the exact mean sum / k rather than its floor."""
        available = np.maximum(np.asarray(available, dtype=np.int64), 0)
        k = np.minimum(np.minimum(available, self.months), self._count)
        return self._sums(k), k

    def sum_at(self, i: int, available: int) -> tuple[int, int]:
        """`sums` for the one index i: the sum of its last k rows and k."""
        k = min(max(int(available), 0), self.months, self._count)
        if k == 0:
            return 0, 0
        return ring_sum(self._rows[:, i], self._next, k), k

    def mean(self, available: np.ndarray, full: bool = False) -> np.ndarray:
        available = np.maximum(np.asarray(available, dtype=np.int64), 0)
        k = np.minimum(np.minimum(available, self.months), self._count)
        if full:
            return self._sums(k) // self.months
        out = np.zeros(self.n, dtype=np.int64)
        has = k > 0
        out[has] = self._sums(k)[has] // k[has]
        return out

    def mean_with(
        self, current: np.ndarray, available: np.ndarray, full: bool = False
    ) -> np.ndarray:
        current = np.asarray(current, dtype=np.int64)
        available = np.maximum(np.asarray(available, dtype=np.int64), 0)
        k = np.minimum(np.minimum(available + 1, self.months), self._count + 1)
        return (current + self._sums(k - 1)) // (self.months if full else k)
