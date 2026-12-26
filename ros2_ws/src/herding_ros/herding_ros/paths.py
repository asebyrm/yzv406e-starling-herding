"""Find the repository's `herding_sim` package from the colcon workspace.

Import this module before `herding_sim`. realpath follows colcon's
--symlink-install links back to the source tree; an installed copy sits up to
7 levels below the repository root. HERDING_SIM_PATH overrides the search."""
import os
import sys

_here = os.path.dirname(os.path.realpath(__file__))
for _up in range(1, 10):
    _cand = os.path.abspath(os.path.join(_here, *([".."] * _up)))
    if os.path.isdir(os.path.join(_cand, "herding_sim")):
        sys.path.insert(0, _cand)
        break
if os.environ.get("HERDING_SIM_PATH"):
    sys.path.insert(0, os.environ["HERDING_SIM_PATH"])
