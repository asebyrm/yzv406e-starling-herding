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
