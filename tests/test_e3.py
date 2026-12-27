import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "e3_concave_obstacle"))
from herding_sim import (PAPER_START_DISTANCE, Params, Simulation,  # noqa: E402
                         concave_obstacle)
from stats import ci95, times_with_failures, wilson  # noqa: E402


def test_wilson_known_value():
    # 18 of 50, value checked by hand from the Wilson formula
    lo, hi = wilson(18, 50)
    np.testing.assert_allclose((lo, hi), (0.2414, 0.4986), atol=5e-4)
    lo, hi = wilson(0, 50)
    assert abs(lo) < 1e-12 and 0.07 < hi < 0.072


def test_ci95_and_failed_runs():
    np.testing.assert_allclose(ci95([1.0, 3.0]), 1.96)     # sd = sqrt(2), n = 2
    np.testing.assert_allclose(
        times_with_failures([True, False], [120.0, np.nan]), [120.0, 1000.0])


def test_concave_obstacle_matches_paper_figure():
    P = np.array(concave_obstacle())
    assert len(P) == 9
    r = np.linalg.norm(P, axis=1)                          # rotation keeps these
    np.testing.assert_allclose(r[[0, 4, 8]], [170 ** .5, 128 ** .5, 170 ** .5])
    np.testing.assert_allclose(P[4, 1], 0, atol=1e-12)     # corner on the x axis
    np.testing.assert_allclose(P[:, 1], -P[::-1, 1], atol=1e-12)   # symmetric
    assert (P[[0, 8], 0] > P[4, 0]).all()                  # opens to the start
    gaps = np.linalg.norm(np.diff(concave_obstacle(0.2), axis=0), axis=1)
    assert gaps.max() <= 0.2 + 1e-9


def test_start_is_clear_of_the_obstacle_and_in_front_of_it():
    sim = Simulation(Params(obstacles=concave_obstacle(), seed=0, n_herders=5,
                            init_distance=PAPER_START_DISTANCE))
    d = np.linalg.norm(sim.Y[:, None] - sim.obs[None], axis=2)
    assert d.min() > 1.0
    assert sim.Y[:, 0].min() > sim.obs[:, 0].max()


def test_nobody_crosses_the_solid_wall():
    from run_e3 import RULES, crossings
    from solid_wall import CORNERS, SolidWallSimulation, stop_at_wall
    # head-on through one arm: slides along it, does not cross
    mid = CORNERS[:2].mean(0)
    n = np.array([1.0, 0.0])
    end = stop_at_wall((mid + .05 * n)[None], (mid - .05 * n)[None])
    assert crossings((mid + .05 * n)[None], end, CORNERS) == 0
    # steps that do not reach the wall are left alone
    A, B = np.array([[5.0, 5.0]]), np.array([[5.1, 5.0]])
    assert (stop_at_wall(A, B) == B).all()
    s = SolidWallSimulation(Params(n_herders=5, seed=100, init_distance=PAPER_START_DISTANCE,
                                   obstacles=concave_obstacle(0.1), **RULES["NLA"]))
    for _ in range(300):
        Y, X = s.Y, s.X
        s.step()
        assert crossings(Y, s.Y, CORNERS) == crossings(X, s.X, CORNERS) == 0
