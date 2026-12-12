# Herding a starling-like flock

YZV406E Robotics (İTÜ, Fall 2026) term project: topological (k-nearest)
neighbourhoods in the **outmost push** multi-robot herding method of

> S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, "A Distributed Outmost Push
> Approach for Multirobot Herding," *IEEE Transactions on Robotics*, vol. 40,
> pp. 1706–1723, 2024. doi:10.1109/TRO.2024.3359528

The authors did not release code; `herding_sim/` is our reimplementation.
Every decision, assumption and result is in [docs/NOTES.md](docs/NOTES.md)
(Turkish). Working rules for the team: [CLAUDE.md](CLAUDE.md).

## The model in one paragraph

Evaders push each other away when no herder is near, and stop once they no
longer see each other (`R_e = 2 m`). When a herder is within `R_e`, an evader
flees from it and moves towards its neighbours (aggregation, e.g. SAC). Each
herder looks at the evaders within `R_h = 3 m`, picks the one **farthest from
the goal** (the outmost evader), and moves to a point `δ·R_e = 0.4 m` behind
it; herders push each other away. All agents are 2-D points whose velocity is
the sum of these forces. **Our change:** an agent uses only its `k` nearest
neighbours *within* its sensing range (`Params.evader_k`, `Params.herder_k`;
`None` = the paper's rule).

## What is where

```
herding_sim/            simulator core (Python / NumPy, no ROS needed)
  params.py             Table II parameters and our assumptions
  aggregation.py        aggregation rules of Table I (SAC, HA, ...)
  simulation.py         evaders (Eq. 1-3), outmost push herders (Eq. 4-6), run loop
  metrics.py            fragmentation and herd spread
tests/                  unit tests (pytest)
scripts/                one run with animation, Fig. 9 trend, side-by-side demo
experiments/
  e1_starling/          E1, starling rule            (Ahmet Selim Bayram)
  e2_sensing_range/     E2, sensing range + Gazebo   (Mehmet Karakuzu)
  e3_concave_obstacle/  E3, U-shaped obstacle        (Ramazan Hoşgör)
ros2_ws/                ROS 2 node that shows the swarm in RViz
report/                 final report (LaTeX)
presentation/           backup video of the demo
results/                baseline outputs (Fig. 9, example GIF)
docs/NOTES.md           decisions, numbers, notes for the report
```

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q tests

# one run with an animation
python scripts/run_single.py --herders 4 --rule SAC --seed 1 --out results/run.gif

# experiment E1, then tables and figures
python experiments/e1_starling/run_e1.py --trials 50
python experiments/e1_starling/analyze_e1.py

# the report as a PDF (brew install tectonic; report/main.pdf is not committed)
cd report && tectonic main.tex
```

In your own code:

```python
from herding_sim import Simulation, Params

sim = Simulation(Params(n_herders=4, aggregation="SAC", seed=0))  # paper values
print(sim.run())   # {'success': ..., 'completion_time': ..., 'coverage_rate': ...}
```

## ROS 2 + RViz

**Not run yet.** Written for ROS 2 Jazzy. The node imports `herding_sim` from
the repository root, so keep the folder layout or set `HERDING_SIM_PATH`.

```bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash      # setup.zsh on macOS
ros2 launch herding_ros herding.launch.py n_herders:=3 herder_k:=7 seed:=0
```

| Topic | Type | Content |
|---|---|---|
| `/herding/markers` | `visualization_msgs/MarkerArray` | evaders (green), herders (red), steering points (orange), goal |
| `/herding/status` | `std_msgs/String` | time, coverage, done flag |

Launch arguments: `n_herders`, `n_evaders`, `aggregation`, `k_d`, `seed`,
`evader_k`, `herder_k` (0 = the paper's metric rule).

## License

MIT
