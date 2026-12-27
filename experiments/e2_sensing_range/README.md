# E2 — Sensitivity to the sensing range

**Owner:** Mehmet Karakuzu

RQ4: How much do the metric and starling versions depend on the sensing range,
and how many evaders are lost?

- Main sweep: R_e ∈ {1.5, 2, 3, 4} m with R_h = 1.5 R_e, metric and starling (k = 7) evaders, m = 4 herders.
- Bound sweep: R_h ∈ {2, 2.35, 3} m with R_e = 2 m (Proposition 3 asks for R_h ≥ 2.35 m).
- Lost evaders: outside the goal and out of every herder's range at the end of a run.
- Gazebo test: 5 herders and 20 evaders as two-wheeled robots.

Results and decisions: `docs/NOTES.md`, sections 11 and 12.

| File | What it does |
|---|---|
| `run_e2.py` | Both sweeps, 600 runs, resumable (about 4 min on 8 workers) |
| `analyze_e2.py` | `results/e2_summary.csv` and `results/e2_range.png` |
| `start_size.py` | Follow-up: why metric evaders finish in 8 s once R_e ≥ 3 m; same sweep from a 6 m start square |
| `pen_fix.py` | Follow-up: herders stuck at the goal border, the fix, and whether the main results depend on it |
| `run_gazebo.py` | Gazebo test: best, worst and paper setting, 20 seeds, against the point-mass model; `--herder paper` or `fixed` |
| `analyze_gazebo.py` | `results/gazebo_summary.csv` and `results/gazebo_vs_points.png` |
| `results/environment.txt`, `gazebo_environment.txt` | Machine and versions |

```bash
export OMP_NUM_THREADS=1
python experiments/e2_sensing_range/run_e2.py --trials 50
python experiments/e2_sensing_range/analyze_e2.py
python experiments/e2_sensing_range/start_size.py
python experiments/e2_sensing_range/pen_fix.py

# in the ROS 2 environment, after building ros2_ws (see the main README)
python experiments/e2_sensing_range/run_gazebo.py --herder paper --trials 20 --parallel 5
python experiments/e2_sensing_range/run_gazebo.py --herder fixed --trials 20 --parallel 5
python experiments/e2_sensing_range/analyze_gazebo.py
```

## How the robots are driven

The model runs unchanged on the measured robot poses, every 0.1 s of simulated
time. `herding_ros/robots.py` turns each desired velocity u into

    v = |u| max(0, cos e),   w = 5 e  (at most 6 rad/s),   e = angle from the heading to u

so a robot turns towards u and drives only the part of u along its heading. The
gains and the robot's size and acceleration limits are our choices. Differences
from the point-mass runs of the sweeps: 20 evaders and 5 herders instead of 100
and 4, evaders start at least 0.3 m apart (robots cannot overlap), and headings
at the start are random. The point-mass runs in `gazebo_runs.csv` use the same
counts, start positions and seeds as the Gazebo runs.

With the paper's rule a herder can stand at the goal border for good, because it
still targets an evader that is already inside. The fixed herder (`Params.skip_penned`
and `Params.search`, `pen_fix` in the launch file) skips those evaders and spirals
around the goal when it sees no other. It is on by default in the Gazebo launch file
and off everywhere else, so E1-E3 use the paper's rule.
