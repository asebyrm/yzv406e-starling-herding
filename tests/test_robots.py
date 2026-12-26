"""Two-wheeled robots of the Gazebo test (no ROS or Gazebo needed)."""
import os
import sys
import xml.etree.ElementTree as ET

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ros2_ws",
                                "src", "herding_ros"))
from herding_ros.robots import (MIN_START_GAP, W_MAX, RobotHerding,  # noqa: E402
                                names, spaced_start, to_twist, world_sdf)
from herding_sim import Params  # noqa: E402


def test_twist_aligned_sideways_and_behind():
    U = np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, 0.0]])
    v, w = to_twist(U, np.zeros(4))
    np.testing.assert_allclose(v, [1, 0, 0, 0], atol=1e-12)
    assert w[0] == 0 and w[1] == W_MAX and abs(w[2]) == W_MAX and w[3] == 0


def test_twist_turns_the_short_way():
    # heading 170 deg, target -170 deg: turn left by 20 deg, not right by 340
    a = np.deg2rad(-170)
    _, w = to_twist([[np.cos(a), np.sin(a)]], np.deg2rad([170.0]), w_max=100)
    np.testing.assert_allclose(w, 5.0 * np.deg2rad(20), atol=1e-9)


def test_start_keeps_the_gap_and_the_seed():
    p = Params(n_evaders=20, n_herders=5, seed=3)
    Y = spaced_start(p).Y
    D = np.linalg.norm(Y[:, None] - Y[None], axis=2) + 9 * np.eye(20)
    assert D.min() >= MIN_START_GAP
    np.testing.assert_array_equal(Y, spaced_start(p).Y)


def test_world_has_every_robot_with_its_own_command_topic():
    p = Params(n_evaders=20, n_herders=5, seed=0)
    root = ET.fromstring(world_sdf(p, camera=True))
    models = {m.get("name") for m in root.iter("model")}
    topics = {t.text for t in root.iter("topic")}
    for n in names(20, 5):
        assert n in models and f"/{n}/cmd_vel" in topics


def test_ideal_unicycles_are_herded_and_stay_in_the_pen():
    p = Params(n_evaders=20, n_herders=5, seed=0, R_e=3.0, R_h=4.5)
    ctl = RobotHerding(p)
    P = ctl.start_poses()
    for _ in range(2000):
        v, w = ctl.control(P)
        assert (v[:20] <= p.v_e_max + 1e-9).all() and (v <= p.v_h_max + 1e-9).all()
        P = P + p.dt * np.column_stack([v * np.cos(P[:, 2]), v * np.sin(P[:, 2]), w])
        if ctl.sim.in_goal().all():
            break
    assert ctl.sim.in_goal().all()
    assert ctl.lost() == (0, 0)
