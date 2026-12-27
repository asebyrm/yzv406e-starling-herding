"""The concave obstacle as a wall that nobody can cross.

The paper's obstacle is a row of mass points that push agents away. In our
model that wall leaks even with points 0.1 m apart: squeezed evaders, and
herders, walk through it. Here the points push as before, and in addition the
part of a step that would go through the outline is removed. Agents may still
slide along the wall. The rule is the same for evaders and herders.
"""
import numpy as np

from herding_sim import Simulation, concave_obstacle

CORNERS = np.array(concave_obstacle())[[0, 4, 8]]


def cross(u, v):
    return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]


def cuts(A, B, corners=CORNERS):
    """True for each step A -> B that cuts (or ends on) the outline."""
    out = np.zeros(len(A), bool)
    step = B - A
    for a, b in zip(corners[:-1], corners[1:]):
        out |= ((cross(b - a, A - a) * cross(b - a, B - a) <= 0)
                & (cross(step, a - A) * cross(step, b - A) < 0))
    return out


def stop_at_wall(A, B, corners=CORNERS):
    """End points of the steps A -> B with the part through the wall removed.
    Steps that still cut it (at the corner) are cancelled."""
    B = B.copy()
    for _ in range(2):
        for a, b in zip(corners[:-1], corners[1:]):
            hit = cuts(A, B, np.array([a, b]))
            u = (b - a) / np.linalg.norm(b - a)
            B[hit] = A[hit] + ((B - A)[hit] @ u)[:, None] * u
    bad = cuts(A, B, corners)
    B[bad] = A[bad]
    return B


class SolidWallSimulation(Simulation):
    def step(self):
        Y, X = self.Y, self.X
        super().step()
        self.Y, self.X = stop_at_wall(Y, self.Y), stop_at_wall(X, self.X)
