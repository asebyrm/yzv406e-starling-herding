"""Simulation parameters.

Default values follow Table II of Zhang et al., "A Distributed Outmost Push
Approach for Multirobot Herding", IEEE T-RO 40, 2024. Values that the paper
does not report are marked "ASSUMPTION" and documented in
docs/NOTES.md.
"""
from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass
class Params:
    # ---- evaders (Table II) ----
    R_e: float = 2.0          # evader sensing range [m]
    v_e_max: float = 1.0      # evader max speed [m/s]
    k_a: float = 2.0          # aggregation strength
    k_d: float = 1.0          # dispersion strength
    k_e: float = 3.0          # escape strength

    # ---- herders (Table II) ----
    R_h: float = 3.0          # herder sensing range [m]
    v_h_max: float = 1.5      # herder max speed [m/s]
    k_v: float = 1.0          # overlap-avoidance strength (Table II: k_o for herders)
    k_s: float = 3.0          # steering strength
    delta: float = 0.2        # push-range factor

    # ---- environment (Table II) ----
    goal_center: Tuple[float, float] = (0.0, 0.0)
    goal_radius: float = 5.0  # r [m]
    dt: float = 0.1           # time step [s]
    max_steps: int = 10_000   # T
    k_o: float = 1.0          # obstacle-avoidance strength

    # ---- setup (Sec. VI text) ----
    n_evaders: int = 100
    n_herders: int = 5
    aggregation: str = "SAC"  # RAN | NN | HA | LCH | NLA | SAC
    init_distance: float = 12.0   # goal centre -> evader square centre [m]
    init_square: float = 2.0      # side of initial evader square [m]

    # ---- ASSUMPTIONS (not reported in the paper) ----
    arena_half_size: float = 30.0   # square soft boundary around goal centre
    k_boundary: float = 2.0         # soft-boundary stiffness
    herder_init_radius: float = 2.0 # herders start on an arc behind the evaders
    sac_weights: Tuple[float, float, float] = (1.0, 1.0, 1.0)  # sep, align, coh
    sac_sep_range: float = 1.0      # separation acts below this distance [m]
    lch_length: float = 1.0         # decay length of LCH weights [m]
    ran_noise: float = 1.0          # magnitude of RAN random direction
    goal_wall: bool = True          # paper Sec. VI: soft boundary keeps evaders that entered the goal inside, keeps herders out
    agg_unit: bool = False          # SAC cohesion: False = mean offset to neighbours (paper App. B form), True = unit vector
    eps: float = 1e-6

    # Optional neighbour cap (None = original metric rule of the paper).
    # If set, an evader aggregates with at most k nearest neighbours *within* R_e.
    evader_k: Optional[int] = None
    # If set, a herder considers at most k_h nearest evaders *within* R_h.
    herder_k: Optional[int] = None

    # Our additions to the paper's herder, off by default (docs/NOTES.md, section 12).
    # An evader in the goal cannot leave and a herder cannot enter, so a herder
    # that keeps targeting it stands at the border for good.
    skip_penned: bool = False       # ignore evaders that are already in the goal
    search: bool = False            # no evader to push: spiral around the goal
    search_radius: float = 25.0     # the spiral turns back at this distance [m]

    seed: Optional[int] = None
    obstacles: list = field(default_factory=list)  # list of (x, y) point obstacles



def paper_params(**kw) -> Params:
    """Table II values with the goal pen and the App. B aggregation form.
    This is the project baseline (see docs/NOTES.md)."""
    return Params(**kw)


calibrated_params = paper_params  # backwards compatibility
