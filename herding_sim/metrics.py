"""Evaluation metrics.

success rate, completion time and coverage rate follow Sec. VI of the
primary paper; fragmentation (connected components of the evaders'
proximity graph) is an extra cohesion metric.
"""
import numpy as np


def count_components(Y, radius):
    """Number of connected components of the graph linking evaders closer
    than `radius`."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    D = np.linalg.norm(Y[:, None] - Y[None], axis=2)
    n_comp, _ = connected_components(csr_matrix(D <= radius), directed=False)
    return int(n_comp)


def summarize(results):
    """Aggregate a list of run dicts into mean / 95% CI values."""
    succ = np.array([r["success"] for r in results], float)
    times = np.array([r["completion_time"] for r in results if r["success"]])
    cov = np.array([r["coverage_rate"] for r in results])
    frag = np.array([r["max_fragments"] for r in results], float)

    def ci(x):
        if len(x) < 2:
            return np.nan
        return 1.96 * x.std(ddof=1) / np.sqrt(len(x))

    return {
        "runs": len(results),
        "success_rate": succ.mean(),
        "completion_time_mean": times.mean() if len(times) else np.nan,
        "completion_time_ci95": ci(times),
        "coverage_rate_mean": cov.mean(),
        "max_fragments_mean": frag.mean(),
    }


def herd_spread(Y):
    """Cohesion measure: mean distance of the evaders to their centre [m].

    Smaller means a tighter herd. Used for RQ3 (effect of k on cohesion)."""
    Y = np.asarray(Y, dtype=float)
    return float(np.linalg.norm(Y - Y.mean(0), axis=1).mean())
