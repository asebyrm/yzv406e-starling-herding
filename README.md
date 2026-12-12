# herding-outmost-push

Python + ROS 2 reimplementation of the **outmost push** multi-robot herding
strategy:

> S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, "A Distributed Outmost Push
> Approach for Multirobot Herding," *IEEE Transactions on Robotics*, vol. 40,
> pp. 1706–1723, 2024. doi:10.1109/TRO.2024.3359528

The authors did not release code. This repository is the baseline for our
YZV406E Robotics project (İTÜ), which studies topological (k-nearest)
neighbourhoods in this setting.

> **Status:** with the paper's exact Table II values the trend of Fig. 9 is
> reproduced (more herders → higher success, shorter time, similar times),
> with somewhat lower success at 4–5 herders. Read
> [docs/IMPLEMENTATION_NOTES.md](docs/IMPLEMENTATION_NOTES.md) for every
> assumption.

> **Team:** start with [HANDOFF.md](HANDOFF.md) (Turkish) and [CLAUDE.md](CLAUDE.md).

## What is inside

```
herding_sim/            shared simulator core (pure Python / NumPy, no ROS needed)
  params.py             Table II parameters + documented assumptions
  aggregation.py        the six aggregation rules of Table I
  simulation.py         evader dynamics (Eq. 1-3), outmost push herders (Eq. 4-6)
  metrics.py            success, completion time, coverage, fragmentation
scripts/                shared tools (baseline reproduction)
  run_single.py         one episode -> GIF animation + metrics
  reproduce_fig9.py     success rate / time vs number of herders (Fig. 9)
experiments/
  e1_starling/          E1, starling rule            (Ahmet Selim Bayram)
  e2_sensing_range/     E2, sensing range sweeps     (Mehmet Karakuzu)
  e3_concave_obstacle/  E3, U-shaped obstacle        (Ramazan Hoşgör)
gazebo/                 Gazebo test with two-wheeled robots, part of E2 (Mehmet Karakuzu)
ros2_ws/src/herding_ros ROS 2 node publishing the swarm to RViz
tests/                  unit tests (pytest)
docs/IMPLEMENTATION_NOTES.md   paper vs. our assumptions vs. results
results/                baseline outputs (Fig. 9, example GIF)
report/                 final report (all members)
presentation/           presentation, 30.12.2026 (all members)
```

Each experiment folder has its own README with the research question, the plan
from the proposal, and how to run it. Put your scripts and outputs in your own
folder; changes to `herding_sim/` affect everyone, so add tests for them.

## The model in one paragraph

Evaders disperse from each other when no herder is near, and stop once they no
longer see each other (`R_e = 2 m`). When a herder is within `R_e`, an evader
flees from it and aggregates with its neighbours using one of six rules (RAN,
NN, HA, LCH, NLA, SAC). Each herder looks at the evaders within `R_h = 3 m`,
picks the one **farthest from the goal** (the outmost evader), and moves to a
steering point `δ·R_e = 0.4 m` behind it; herders repel each other to avoid
overlap. All agents are 2-D mass points with first-order dynamics.

## Quick start (Python only)

```bash
pip install -r requirements.txt
python -m pytest -q tests                      # 18 tests

# one episode with an animation
python scripts/run_single.py --herders 4 --rule SAC --seed 1 \
       --out results/run.gif

# Fig. 9 trend (takes a few minutes; failed runs use the full 10^4 steps)
python scripts/reproduce_fig9.py --rules SAC --herders 2 3 4 5 --trials 10 --kd 1.0

# experiment E1 (2x2 design + k sweep), then tables and figures
python experiments/e1_starling/run_e1.py --trials 50
python experiments/e1_starling/analyze_e1.py
```

In your own code:

```python
from herding_sim import Simulation, Params

sim = Simulation(Params(n_herders=4, aggregation="SAC", seed=0))  # paper values
print(sim.run())   # {'success': True, 'completion_time': ..., 'coverage_rate': ...}
```

## ROS 2 + RViz

Tested for syntax only so far; written for ROS 2 Jazzy (Humble should also
work). The node imports `herding_sim` from the repository root, so keep the
folder layout, or set `HERDING_SIM_PATH` to the repository root.

```bash
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
ros2 launch herding_ros herding.launch.py n_herders:=4 aggregation:=SAC k_d:=1.0
```

Topics:

| Topic | Type | Content |
|---|---|---|
| `/herding/markers` | `visualization_msgs/MarkerArray` | evaders (green), herders (red), steering points (orange), goal |
| `/herding/status` | `std_msgs/String` | time, coverage, done flag |

Launch arguments: `n_herders`, `n_evaders`, `aggregation`, `k_d`, `seed`,
`evader_k`, `herder_k` (0 = the paper's metric rule).

## Extension hooks for the project

`Params.evader_k` and `Params.herder_k` cap the neighbour set to the k nearest
agents **within** the sensing range (`None` = original paper). They are not
part of the reproduction.

## License

MIT
