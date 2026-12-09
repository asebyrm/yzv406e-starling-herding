"""The six aggregation rules of Table I of the primary paper.

The paper names the rules and cites their sources but gives no formulas
("please refer to the literature in Table I"). The forms below follow those
sources in spirit and are documented in docs/IMPLEMENTATION_NOTES.md.

Every function returns an (n, 2) array of aggregation directions. Rows of
evaders without visible neighbours are zero. Directions are unit vectors (or
zero), so the strength is set only by k_a in the evader dynamics.
"""
import numpy as np


def _unit(v, eps=1e-9):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.where(n > eps, v / np.maximum(n, eps), 0.0)


def ran(Y, V, nbr, D, p, rng):
    """RAN: random movement (baseline)."""
    ang = rng.uniform(0, 2 * np.pi, len(Y))
    return p.ran_noise * np.stack([np.cos(ang), np.sin(ang)], axis=1)


def nn(Y, V, nbr, D, p, rng):
    """NN: move toward the nearest neighbour (Viscido et al. 2002)."""
    Dm = np.where(nbr, D, np.inf)
    j = np.argmin(Dm, axis=1)
    has = np.isfinite(Dm[np.arange(len(Y)), j])
    out = _unit(Y[j] - Y)
    out[~has] = 0.0
    return out


def ha(Y, V, nbr, D, p, rng):
    """HA ("Hamiltonian"): move toward the gap between the two nearest
    neighbours, i.e. their midpoint (Hamilton 1971; Viscido et al. 2002).
    With a single neighbour it reduces to NN."""
    Dm = np.where(nbr, D, np.inf)
    if Dm.shape[1] < 2:                      # single evader: no neighbours
        return np.zeros_like(Y)
    order = np.argsort(Dm, axis=1)[:, :2]
    d2 = np.take_along_axis(Dm, order, axis=1)
    out = np.zeros_like(Y)
    two = np.isfinite(d2[:, 1])
    one = np.isfinite(d2[:, 0]) & ~two
    mid = 0.5 * (Y[order[:, 0]] + Y[order[:, 1]])
    out[two] = _unit(mid[two] - Y[two])
    out[one] = _unit(Y[order[one, 0]] - Y[one])
    return out


def lch(Y, V, nbr, D, p, rng):
    """LCH (local crowded horizon): influence of others decays with distance
    (Viscido et al. 2002). Weighted sum of unit directions, w = exp(-d/L)."""
    W = np.where(nbr, np.exp(-D / p.lch_length), 0.0)
    diff = Y[None, :, :] - Y[:, None, :]          # (i, k) = y_k - y_i
    dirs = _unit(diff)
    return _unit((W[:, :, None] * dirs).sum(axis=1))


def nla(Y, V, nbr, D, p, rng):
    """NLA (non-local aggregation, Fetecau et al. 2011). Exactly the form
    used in App. B of the primary paper: f = (1/N) * sum_k (y_k - y_j),
    i.e. the offset to the local centre of mass; pull grows with distance."""
    cnt = nbr.sum(axis=1, keepdims=True)
    diff = Y[None, :, :] - Y[:, None, :]
    return (nbr[:, :, None] * diff).sum(axis=1) / np.maximum(cnt, 1)


def sac(Y, V, nbr, D, p, rng):
    """SAC: separation, alignment and cohesion (Reynolds 1987).
    First-order model, so alignment uses neighbours' velocities from the
    previous step. Computed with matrix products (W = neighbour weights)."""
    ws, wa, wc = p.sac_weights
    W = nbr.astype(float)
    cnt = W.sum(axis=1, keepdims=True)
    has = cnt[:, 0] > 0
    # cohesion: offset to local centre of mass
    com_off = (W @ Y) / np.maximum(cnt, 1) - Y
    # alignment: average heading of neighbours
    ali = _unit(W @ _unit(V))
    # separation: away from close neighbours, ~ 1/d (direction / d)
    C = np.where(nbr & (D < p.sac_sep_range), 1.0 / np.maximum(D, p.eps) ** 2, 0.0)
    sep = _unit(C.sum(axis=1, keepdims=True) * Y - C @ Y)
    if p.agg_unit:
        out = _unit(ws * sep + wa * ali + wc * _unit(com_off))
    else:
        # cohesion = offset to local centre of mass, the aggregation form
        # written out in App. B of the primary paper
        out = ws * sep + wa * ali + wc * com_off
    out[~has] = 0.0
    return out


RULES = {"RAN": ran, "NN": nn, "HA": ha, "LCH": lch, "NLA": nla, "SAC": sac}
