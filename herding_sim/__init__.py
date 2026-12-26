"""Reproduction of the outmost push herding strategy
(Zhang et al., IEEE Transactions on Robotics 40, 2024)."""
from .params import Params, paper_params, calibrated_params
from .simulation import Simulation
from .metrics import summarize, count_components, herd_spread
from .obstacles import PAPER_START_DISTANCE, concave_obstacle

__all__ = ["Params", "paper_params", "calibrated_params", "Simulation",
           "summarize", "count_components", "herd_spread",
           "PAPER_START_DISTANCE", "concave_obstacle"]
