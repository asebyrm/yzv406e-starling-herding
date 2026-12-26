"""Statistics shared by all experiments (E1-E3).

Success rates get Wilson 95 % intervals, means get +-1.96 standard errors.
A failed run counts as the full time budget (1000 s), as in the paper
(Sec. VI-C): use `times_with_failures`.
"""
import numpy as np

BUDGET = 1000.0  # [s] 10^4 steps of 0.1 s


def wilson(s, n, z=1.96):
    """Wilson interval (low, high) of a rate with s successes in n runs."""
    if n == 0:
        return (np.nan, np.nan)
    p = s / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def ci95(x):
    """Half-width of the 95 % interval of a mean, 1.96 * SE."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    return 1.96 * x.std(ddof=1) / np.sqrt(len(x))


def times_with_failures(success, time, budget=BUDGET):
    """Completion times with failed runs set to the time budget."""
    return np.where(np.asarray(success, bool), np.asarray(time, float), budget)
