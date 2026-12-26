# E3 — Concave obstacle

**Planned owner:** Ramazan Hoşgör · **Done by:** Ahmet Selim Bayram

RQ5: Can a medium k avoid both problems seen in the paper, getting stuck
(compact groups) and breaking apart (loose groups)?

Plan (from the proposal):
- The paper's U-shaped obstacle between start and goal (obstacle and boundary forces go into `herding_sim/`).
- Five evader rules from loose to compact: HA, topological SAC with k = 3, 7, 15, metric SAC; m ∈ {3, 5}.
- New metric: share of stuck runs (group centre gets no closer to the goal for a fixed time window).

Note: fragmentation with the R_e threshold does not measure splitting in this model
(evaders stop at ≈ R_e spacing when no herder is near). See docs/NOTES.md, section 7.

## Files

| File | What it does |
|---|---|
| `run_e3.py` | All runs, with and without the obstacle (about 15 min on 12 cores) |
| `analyze_e3.py` | `results/e3_summary.csv` and the figure |
| `sac_ablation.py` | Follow-up: which SAC term keeps the herd out of the obstacle |

Decisions and results: docs/NOTES.md, section 8. The obstacle in the paper's
figure is a wide V, not a U. `e3_runs_centre.npz` (herd centre per second,
4 MB) is written by `run_e3.py` and not committed.

```bash
python experiments/e3_concave_obstacle/run_e3.py --seeds 50
python experiments/e3_concave_obstacle/analyze_e3.py
```
