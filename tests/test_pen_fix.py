"""The optional herder rules `skip_penned` and `search`: a herder must not
stand at the goal border because of evaders that are already inside."""
import numpy as np

from herding_sim import Params, Simulation

FIX = dict(skip_penned=True, search=True)


def pen_scene(**kw):
    """One evader in the goal next to the border, one lost far away, one herder
    at the border that sees only the first."""
    sim = Simulation(Params(n_evaders=2, n_herders=1, seed=0, **kw))
    sim.Y = np.array([[4.8, 0.0], [0.0, 12.0]])
    sim.X = np.array([[5.0, 0.0]])
    sim.entered[:] = [True, False]
    return sim


def test_paper_rule_stands_at_the_border():
    sim = pen_scene()
    for _ in range(300):
        sim.step()
    assert sim.outmost[0] == 0
    assert np.linalg.norm(sim.X[0]) < 6.0
    assert not sim.in_goal()[1]


def test_fixed_herder_leaves_the_border_and_brings_the_lost_evader():
    sim = pen_scene(**FIX)
    sim.herder_velocity()
    assert sim.outmost[0] == -1                 # the evader inside is no target
    for _ in range(4000):
        sim.step()
        if sim.in_goal().all():
            break
    assert sim.in_goal().all()


def test_search_moves_at_full_speed_and_stays_near_the_goal():
    sim = Simulation(Params(n_evaders=1, n_herders=1, seed=0, search_radius=12.0, **FIX))
    sim.Y, sim.entered[:] = np.array([[0.0, 0.0]]), True
    sim.X = np.array([[5.0, 0.0]])
    r = []
    for _ in range(6000):
        V = sim.herder_velocity()
        np.testing.assert_allclose(np.linalg.norm(V), sim.p.v_h_max)
        sim.X = sim.X + sim.p.dt * V
        r.append(np.linalg.norm(sim.X))
    assert min(r) >= 5.0 and 11.5 < max(r) < 12.5
    late = np.array(r[3000:])                   # it goes out and comes back
    assert late.min() < 7.5 and late.max() > 11.5


def test_rules_are_off_by_default():
    p = Params()
    assert not p.skip_penned and not p.search
