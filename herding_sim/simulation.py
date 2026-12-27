"""Evader dynamics (Eq. 1-3), outmost push herders (Eq. 4-6) and the
simulation loop of Zhang et al., IEEE T-RO 2024.

All agents are mass points with first-order (single-integrator) dynamics:
the summed force is the velocity, clipped to the maximum speed.
"""
import numpy as np

from .aggregation import RULES, _unit
from .params import Params

GOAL_TOL = 1e-9  # [m] rounding tolerance of the goal border in in_goal()


def _pairwise(A, B):
    diff = A[:, None, :] - B[None, :, :]          # (a, b) = A_a - B_b
    return diff, np.linalg.norm(diff, axis=2)


def _power_law(diff, dist, mask, eps):
    """(1/N) * sum (a - b)/|a - b|^3 over masked pairs (Eq. 2-3).
    `diff` is unused (kept for the call signature); computed with matrix
    products: sum_k M_jk (a_j - b_k) = rowsum(M) a_j - (M b)_j."""
    raise NotImplementedError  # replaced by _power_law_ab


def _power_law_ab(A, B, dist, mask, eps):
    M = np.where(mask, 1.0 / np.maximum(dist, eps) ** 3, 0.0)
    s = M.sum(axis=1, keepdims=True) * A - M @ B
    cnt = mask.sum(axis=1, keepdims=True)
    return np.where(cnt > 0, s / np.maximum(cnt, 1), 0.0)


def _dist(A, B):
    d2 = (A * A).sum(1)[:, None] + (B * B).sum(1)[None, :] - 2 * A @ B.T
    return np.sqrt(np.maximum(d2, 0.0))


def _cap_k(mask, dist, k):
    """Keep at most the k nearest True entries per row (k nearest within range)."""
    if k is None:
        return mask
    Dm = np.where(mask, dist, np.inf)
    kk = min(k, Dm.shape[1])
    idx = np.argpartition(Dm, kk - 1, axis=1)[:, :kk]
    capped = np.zeros_like(mask)
    np.put_along_axis(capped, idx, True, axis=1)
    return capped & mask


def _clip(V, vmax):
    s = np.linalg.norm(V, axis=1, keepdims=True)
    return np.where(s > vmax, V * vmax / np.maximum(s, 1e-12), V)


class Simulation:
    def __init__(self, params: Params = None):
        self.p = params or Params()
        self.rng = np.random.default_rng(self.p.seed)
        self.c = np.asarray(self.p.goal_center, float)
        self.obs = np.asarray(self.p.obstacles, float).reshape(-1, 2)
        self.reset()

    # ------------------------------------------------------------ setup
    def reset(self):
        p, rng = self.p, self.rng
        start = self.c + np.array([p.init_distance, 0.0])
        self.Y = start + rng.uniform(-p.init_square / 2, p.init_square / 2,
                                     (p.n_evaders, 2))
        # herders on an arc behind the evaders (away from the goal); the
        # paper only requires that each herder initially sees >= 1 evader
        ang = np.linspace(-np.pi / 3, np.pi / 3, p.n_herders) if p.n_herders > 1 \
            else np.array([0.0])
        self.X = start + p.herder_init_radius * np.stack(
            [np.cos(ang), np.sin(ang)], axis=1)
        self.Vy = np.zeros_like(self.Y)
        self.Vx = np.zeros_like(self.X)
        self.t = 0
        self.outmost = np.full(p.n_herders, -1)
        self.alpha = np.zeros(p.n_evaders, bool)
        self.evader_nbr = np.zeros((p.n_evaders, p.n_evaders), bool)
        self.entered = np.zeros(p.n_evaders, bool)
        self.search_dir = np.ones(p.n_herders)      # +1 spiral outwards, -1 inwards

    # ------------------------------------------------------------ evaders
    def evader_velocity(self):
        p = self.p
        Y, X = self.Y, self.X
        D_ee = _pairwise(Y, Y)[1]
        nbr = (D_ee <= p.R_e) & ~np.eye(len(Y), dtype=bool)

        f_dis = _power_law_ab(Y, Y, D_ee, nbr, p.eps)             # Eq. (2)

        f_obs = np.zeros_like(Y)
        if len(self.obs):
            D_eo = _pairwise(Y, self.obs)[1]
            f_obs = _power_law_ab(Y, self.obs, D_eo, D_eo <= p.R_e, p.eps)  # Eq. (3)

        D_eh = _pairwise(Y, X)[1]
        seen_h = D_eh <= p.R_e
        alpha = seen_h.any(axis=1)                                # indicator
        f_esc = _power_law_ab(Y, X, D_eh, seen_h, p.eps)

        agg_nbr = _cap_k(nbr, D_ee, p.evader_k)
        f_agg = RULES[p.aggregation](Y, self.Vy, agg_nbr, D_ee, p, self.rng)

        V = (p.k_d * f_dis + p.k_o * f_obs
             + alpha[:, None] * (p.k_e * f_esc + p.k_a * f_agg))  # Eq. (1)
        V += self._boundary(Y)
        self.alpha, self.evader_nbr = alpha, agg_nbr
        return _clip(V, p.v_e_max)

    def _boundary(self, Y):
        """ASSUMPTION: soft square boundary pushing evaders back inside."""
        L, rel = self.p.arena_half_size, Y - self.c
        over = np.where(rel > L, rel - L, 0.0) + np.where(rel < -L, rel + L, 0.0)
        return -self.p.k_boundary * over

    # ------------------------------------------------------------ herders
    def herder_velocity(self):
        p = self.p
        X, Y, c = self.X, self.Y, self.c
        diff_he, D_he = _pairwise(X, Y)
        in_range = D_he <= p.R_h
        if p.skip_penned:
            in_range &= ~(self.entered | self.in_goal())
        seen = _cap_k(in_range, D_he, p.herder_k)
        dist_goal = np.linalg.norm(Y - c, axis=1)

        score = np.where(seen, dist_goal[None, :], -np.inf)
        out = np.argmax(score, axis=1)
        has = np.isfinite(score[np.arange(len(X)), out])
        self.outmost = np.where(has, out, -1)

        s_out = Y[out]
        s = s_out + p.delta * p.R_e * _unit(s_out - c)            # Eq. (6)
        f_ste = np.where(has[:, None], -(X - s), 0.0)             # Eq. (5)

        D_hh = _pairwise(X, X)[1]
        near = (D_hh <= p.R_h) & ~np.eye(len(X), dtype=bool)
        f_ove = _power_law_ab(X, X, D_hh, near, p.eps)

        f_obs = np.zeros_like(X)
        if len(self.obs):
            D_ho = _pairwise(X, self.obs)[1]
            f_obs = _power_law_ab(X, self.obs, D_ho, D_ho <= p.R_h, p.eps)

        V = p.k_o * f_obs + p.k_v * f_ove + p.k_s * f_ste         # Eq. (4)
        if p.search:
            V += np.where(has[:, None], 0.0, self._search_velocity())
        self.steering_points = s
        return _clip(V, p.v_h_max)

    def _search_velocity(self):
        """Our addition: a spiral around the goal at full speed. One turn moves
        the herder R_h outwards (or back inwards), so its view covers the
        strip between two turns. Uses only its own position and the goal's."""
        p = self.p
        rel = self.X - self.c
        r = np.maximum(np.linalg.norm(rel, axis=1), 1e-9)
        self.search_dir[r >= p.search_radius] = -1.0
        self.search_dir[r <= p.goal_radius + 0.5 * p.R_h] = 1.0
        e_r = rel / r[:, None]
        e_t = np.stack([-e_r[:, 1], e_r[:, 0]], axis=1)
        slope = self.search_dir * p.R_h / (2 * np.pi * r)         # dr / (r dphi)
        return p.v_h_max * _unit(e_t + slope[:, None] * e_r)

    # ------------------------------------------------------------ loop
    def step(self):
        Vy = self.evader_velocity()
        Vx = self.herder_velocity()
        self.Y = self.Y + self.p.dt * Vy
        self.X = self.X + self.p.dt * Vx
        if self.p.goal_wall:
            self._goal_wall()
        self.Vy, self.Vx = Vy, Vx
        self.t += 1

    def _goal_wall(self):
        """Goal region acts as a pen (paper, Sec. VI): an evader that has
        entered cannot cross the border back; herders are kept outside."""
        r, c = self.p.goal_radius, self.c
        rel = self.Y - c
        d = np.linalg.norm(rel, axis=1)
        self.entered |= d <= r
        out = self.entered & (d > r)
        self.Y[out] = c + rel[out] * (r / d[out])[:, None]
        relh = self.X - c
        dh = np.linalg.norm(relh, axis=1)
        inside = dh < r
        self.X[inside] = c + relh[inside] * (r / np.maximum(dh[inside], 1e-9))[:, None]

    def in_goal(self):
        """Evaders within the goal circle. The tolerance covers rounding:
        the pen puts an escaping evader back at distance r, which can come
        out as r + 1e-15 and would otherwise count as outside."""
        return (np.linalg.norm(self.Y - self.c, axis=1)
                <= self.p.goal_radius + GOAL_TOL)

    def run(self, record_every: int = 0, stop_when_done: bool = True):
        """Run until all evaders are in the goal or max_steps is reached.

        Returns a dict of metrics (see metrics.py)."""
        from .metrics import count_components, herd_spread
        frames = []
        max_frag = 1
        max_frag2 = 1
        frag_sum, frag_n = 0, 0
        spread_all, spread_early = [], []
        done_step = None
        for _ in range(self.p.max_steps):
            self.step()
            if self.t % 50 == 0:
                fr = count_components(self.Y, self.p.R_e)
                max_frag = max(max_frag, fr)
                frag_sum += fr
                frag_n += 1
                max_frag2 = max(max_frag2,
                                count_components(self.Y, 2 * self.p.R_e))
                sp = herd_spread(self.Y)
                spread_all.append(sp)
                if self.t * self.p.dt <= 100.0:
                    spread_early.append(sp)
            if record_every and self.t % record_every == 0:
                frames.append((self.Y.copy(), self.X.copy()))
            if done_step is None and self.in_goal().all():
                done_step = self.t
                if stop_when_done:
                    break
        res = {
            "success": done_step is not None,
            "completion_time": done_step * self.p.dt if done_step else np.nan,
            "coverage_rate": float(self.in_goal().mean()),
            "mean_distance_to_goal": float(
                np.linalg.norm(self.Y - self.c, axis=1).mean()),
            "max_fragments": int(max_frag),
            "mean_fragments": frag_sum / max(frag_n, 1),
            "max_fragments_2Re": int(max_frag2),
            # cohesion: mean distance to the herd centre, sampled every 5 s;
            # the first-100-s value is not affected by how long a run lasts
            "spread_100s": float(np.mean(spread_early)) if spread_early else np.nan,
            "spread_mean": float(np.mean(spread_all)) if spread_all else np.nan,
            "steps": self.t,
        }
        if record_every:
            res["frames"] = frames
        return res
