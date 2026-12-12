import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from herding_sim import Params, Simulation, count_components  # noqa: E402
from herding_sim.aggregation import RULES  # noqa: E402


def test_steering_point_is_behind_outmost_evader():
    p = Params(n_evaders=3, n_herders=1, seed=0)
    sim = Simulation(p)
    sim.Y = np.array([[10.0, 0.0], [12.0, 0.0], [11.0, 1.0]])
    sim.X = np.array([[13.0, 1.0]])
    sim.herder_velocity()
    assert sim.outmost[0] == 1                       # farthest from goal
    np.testing.assert_allclose(sim.steering_points[0],
                               [12.0 + p.delta * p.R_e, 0.0])


def test_herder_without_visible_evader_stays():
    p = Params(n_evaders=1, n_herders=1)
    sim = Simulation(p)
    sim.Y = np.array([[0.0, 0.0]])
    sim.X = np.array([[10.0, 0.0]])
    V = sim.herder_velocity()
    assert sim.outmost[0] == -1
    np.testing.assert_allclose(V, 0.0)


def test_dispersion_stops_beyond_sensing_range():
    p = Params(n_evaders=2, n_herders=1)
    sim = Simulation(p)
    sim.Y = np.array([[0.0, 0.0], [p.R_e + 0.5, 0.0]])
    sim.X = np.array([[100.0, 100.0]])
    np.testing.assert_allclose(sim.evader_velocity(), 0.0, atol=1e-12)


def test_speed_limits():
    sim = Simulation(Params(seed=1))
    for _ in range(5):
        sim.step()
        assert np.linalg.norm(sim.Vy, axis=1).max() <= sim.p.v_e_max + 1e-9
        assert np.linalg.norm(sim.Vx, axis=1).max() <= sim.p.v_h_max + 1e-9


@pytest.mark.parametrize("rule", list(RULES))
def test_every_rule_runs(rule):
    sim = Simulation(Params(aggregation=rule, n_evaders=20, n_herders=2, seed=2))
    for _ in range(20):
        sim.step()
    assert np.isfinite(sim.Y).all() and np.isfinite(sim.X).all()


def test_neighbour_cap_stays_within_range():
    p = Params(n_evaders=30, n_herders=1, evader_k=3, seed=3)
    sim = Simulation(p)
    sim.X = np.array([[sim.Y[0, 0] + 0.5, sim.Y[0, 1]]])
    sim.evader_velocity()
    D = np.linalg.norm(sim.Y[:, None] - sim.Y[None], axis=2)
    assert sim.evader_nbr.sum(axis=1).max() <= 3
    assert (D[sim.evader_nbr] <= p.R_e).all()


def test_components():
    Y = np.array([[0, 0], [1, 0], [10, 0], [11, 0], [30, 0]], float)
    assert count_components(Y, 2.0) == 3


def test_single_herder_single_evader_reaches_goal():
    r = Simulation(Params(n_evaders=1, n_herders=1, seed=0, max_steps=2000)).run()
    assert r["success"]


def _crowd(seed=4):
    """One focal evader at the origin with 12 evaders inside R_e and 3 outside,
    and a herder close enough to switch aggregation on."""
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, 2 * np.pi, 12)
    rad = rng.uniform(0.3, 1.9, 12)
    inside = np.stack([rad * np.cos(ang), rad * np.sin(ang)], 1)
    outside = np.array([[3.0, 0.0], [0.0, 3.5], [-4.0, 0.0]])
    return np.vstack([[[0.0, 0.0]], inside, outside])


def test_topological_evader_uses_k_nearest_within_range_for_sac_only():
    Y = _crowd()
    p = Params(n_evaders=len(Y), n_herders=1, evader_k=7)
    sim = Simulation(p)
    sim.Y, sim.X = Y, np.array([[0.5, 0.0]])
    sim.evader_velocity()
    D = np.linalg.norm(Y - Y[0], axis=1)
    expected = set(np.argsort(np.where(D > 0, D, np.inf))[:7])
    assert set(np.nonzero(sim.evader_nbr[0])[0]) == expected
    assert (D[sim.evader_nbr[0]] <= p.R_e).all()
    # dispersion still uses every neighbour within R_e: compare with the
    # metric model when the herder is far away (alpha = 0 -> only dispersion)
    sim.X = np.array([[50.0, 50.0]])
    v_topo = sim.evader_velocity()
    sim_m = Simulation(Params(n_evaders=len(Y), n_herders=1))
    sim_m.Y, sim_m.X = Y, np.array([[50.0, 50.0]])
    np.testing.assert_allclose(v_topo, sim_m.evader_velocity())


def test_topological_evader_with_few_neighbours_equals_metric():
    Y = np.array([[0, 0], [1, 0], [0, 1.5], [5, 5]], float)
    out = []
    for k in (None, 7):
        sim = Simulation(Params(n_evaders=4, n_herders=1, evader_k=k))
        sim.Y, sim.X = Y.copy(), np.array([[0.5, -0.5]])
        out.append(sim.evader_velocity())
    np.testing.assert_allclose(out[0], out[1])


def test_topological_herder_picks_outmost_among_k_nearest_within_range():
    p = Params(n_evaders=4, n_herders=1, herder_k=2)
    sim = Simulation(p)
    # goal at origin; herder at (10, 0)
    sim.Y = np.array([[10.5, 0.0], [9.5, 0.5], [12.5, 0.0], [20.0, 0.0]])
    sim.X = np.array([[10.0, 0.0]])
    sim.herder_velocity()
    # 2 nearest within R_h: evaders 0 and 1 -> farthest from goal is 0
    assert sim.outmost[0] == 0
    sim2 = Simulation(Params(n_evaders=4, n_herders=1))
    sim2.Y, sim2.X = sim.Y.copy(), sim.X.copy()
    sim2.herder_velocity()
    # metric herder sees evader 2 (2.5 m away) as well and picks it
    assert sim2.outmost[0] == 2


def test_goal_pen_keeps_entered_evaders_and_excludes_herders():
    sim = Simulation(Params(n_evaders=1, n_herders=1))
    sim.Y = np.array([[4.9, 0.0]])
    sim.X = np.array([[1.0, 0.0]])
    sim.entered[:] = False
    sim.Vy = np.zeros((1, 2))
    sim.Y = sim.Y + np.array([[0.05, 0.0]])
    sim._goal_wall()
    assert sim.entered[0]
    sim.Y = np.array([[6.0, 0.0]])
    sim._goal_wall()
    np.testing.assert_allclose(np.linalg.norm(sim.Y[0]), sim.p.goal_radius)
    assert np.linalg.norm(sim.X[0]) >= sim.p.goal_radius - 1e-9


def test_evader_pushed_back_to_goal_border_counts_as_in_goal():
    # The pen puts an escaping evader back at distance r, but rounding can
    # leave it at r + 1e-15 (e.g. from (6, 1.5)); it must still count as in.
    sim = Simulation(Params(n_evaders=1, n_herders=1))
    sim.X = np.array([[20.0, 0.0]])
    sim.entered[:] = True
    sim.Y = np.array([[6.0, 1.5]])
    sim._goal_wall()
    assert sim.in_goal()[0]
    r = sim.p.goal_radius
    ang = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    sim = Simulation(Params(n_evaders=360, n_herders=1))
    sim.X = np.array([[20.0, 0.0]])
    sim.entered[:] = True
    sim.Y = 1.3 * r * np.stack([np.cos(ang), np.sin(ang)], axis=1)
    sim._goal_wall()
    assert sim.in_goal().all()
    # an evader clearly outside is still out
    sim.Y = (r + 1e-6) * np.stack([np.cos(ang), np.sin(ang)], axis=1)
    assert not sim.in_goal().any()


def test_herd_spread():
    from herding_sim import herd_spread
    # four points on a unit circle around (3, 4): spread is exactly 1
    Y = np.array([[4.0, 4.0], [2.0, 4.0], [3.0, 5.0], [3.0, 3.0]])
    assert abs(herd_spread(Y) - 1.0) < 1e-12
    r = Simulation(Params(n_herders=4, seed=0, max_steps=1200)).run()
    assert r["spread_100s"] > 0 and r["spread_mean"] > 0
