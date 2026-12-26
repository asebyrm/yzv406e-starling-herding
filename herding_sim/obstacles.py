"""Obstacles built from points (the paper treats obstacles as mass points)."""
import numpy as np

# Concave obstacle of Fig. 10(b), read off the figure (the paper gives no
# coordinates): two arms of five points that share the corner (8, 8), open
# towards the start at (10.6, 10.6), which is 15 m from the goal centre.
PAPER_ENDS = ((7.0, 11.0), (8.0, 8.0), (11.0, 7.0))
PAPER_START_DISTANCE = 15.0  # [m]


def polyline(corners, spacing):
    """Points along a chain of straight segments, at most `spacing` apart."""
    corners = np.asarray(corners, float)
    pts = [corners[0]]
    for a, b in zip(corners[:-1], corners[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / spacing - 1e-9)))
        pts += [a + (b - a) * i / n for i in range(1, n + 1)]
    return np.array(pts)


def concave_obstacle(spacing=0.8):
    """The paper's concave obstacle as a list for `Params.obstacles`.

    Turned by -45 deg about the goal centre, because our start square lies on
    the +x axis and the paper's on the diagonal. The default spacing gives the
    paper's nine points; use it with init_distance = PAPER_START_DISTANCE."""
    c = np.sqrt(0.5)
    R = np.array([[c, c], [-c, c]])
    return [tuple(p) for p in polyline(PAPER_ENDS, spacing) @ R.T]
