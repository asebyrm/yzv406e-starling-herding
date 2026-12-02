"""Simulation parameters.

Default values follow Table II of Zhang et al., "A Distributed Outmost Push
Approach for Multirobot Herding", IEEE T-RO 40, 2024. Values that the paper
does not report are marked "ASSUMPTION" and documented in
docs/IMPLEMENTATION_NOTES.md.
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
    eps: float = 1e-6

    # Optional neighbour cap (None = original metric rule of the paper).
    # If set, an evader aggregates with at most k nearest neighbours *within* R_e.
    evader_k: Optional[int] = None
    # If set, a herder considers at most k_h nearest evaders *within* R_h.
    herder_k: Optional[int] = None

    seed: Optional[int] = None
    obstacles: list = field(default_factory=list)  # list of (x, y) point obstacles


def paper_params(**kw) -> Params:
    """Exactly the Table II values (k_d = 1). See IMPLEMENTATION_NOTES:
    with our reading of the unreported details this setting does not yet
    reproduce Fig. 9 (no herder count succeeds)."""
    return Params(**kw)


def calibrated_params(**kw) -> Params:
    """Table II values except k_d = 0.3, which reproduces the qualitative
    trend of Fig. 9 (2 herders fail, 3 succeed slowly, 4-5 succeed) in our
    implementation. Use this for the project's baseline until the gap with
    the paper is resolved."""
    kw.setdefault("k_d", 0.3)
    return Params(**kw)
