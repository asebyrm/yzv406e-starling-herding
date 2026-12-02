# Implementation notes

What follows the paper exactly, what we had to decide ourselves, and where
our reproduction currently differs from the paper's results.

Paper: S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, "A Distributed Outmost Push
Approach for Multirobot Herding", *IEEE Transactions on Robotics*, vol. 40,
pp. 1706–1723, 2024, doi:10.1109/TRO.2024.3359528.

## Taken directly from the paper

| Item | Paper | Code |
|---|---|---|
| Evader dynamics | Eq. (1): `ẏ = k_d f_dis + k_o f_obs + α (k_e f_esc + k_a f_agg)` | `Simulation.evader_velocity` |
| Dispersion, obstacle, escape forces | Eq. (2)–(3): power law `(1/N) Σ (y_j − y_k)/‖·‖³` over neighbours within `R_e` | `_power_law` |
| Danger indicator α | 1 if any herder within `R_e` of the evader | `alpha` |
| Herder controller | Eq. (4): `ẋ = k_o f_obs + k_v f_ove + k_s f_ste` | `Simulation.herder_velocity` |
| Steering force | Eq. (5): `f_ste = −(x_i − s_i)` | same |
| Outmost evader & steering point | Eq. (6): farthest evader from goal centre within `R_h`; `s = s_out + δ R_e (s_out − c)/‖s_out − c‖` | same |
| Herder sees no evader | stays still (Appendix A, Lemma 1 proof) | `f_ste = 0` |
| Overlap avoidance | same power law as dispersion, among herders | `f_ove` |
| Ties | random choice | `argmax` (first index; ties have measure zero) |
| Parameters | Table II | `Params` defaults |
| Setup | 100 evaders in a 2 m square, goal radius 5 m, 12 m away, 10⁴ steps | `Params`, `Simulation.reset` |
| Metrics | success rate, completion time, coverage rate | `metrics.py` |

## Our own decisions (not specified in the paper)

1. **Aggregation formulas.** Table I only names the six rules and cites their
   sources ("please refer to the literature"). Our forms, all returning unit
   vectors scaled by `k_a`:
   - RAN: random unit direction each step.
   - NN: toward the nearest neighbour within `R_e`.
   - HA: toward the midpoint of the two nearest neighbours (NN if only one).
   - LCH: weighted sum of unit directions to neighbours, `w = exp(−d / 1 m)`.
   - NLA: `Σ (y_k − y_j)` (pull grows linearly with distance).
   - SAC: unit(separation + alignment + cohesion), equal weights;
     separation below 1 m; alignment uses neighbours' previous velocities.
2. **Speed limits** are applied by clipping the velocity norm.
3. **Initial herder positions:** on a 2 m arc behind the evader square, facing
   away from the goal (the paper only requires each herder to see ≥ 1 evader).
4. **Soft boundary:** a ±30 m square around the goal, linear restoring force
   on evaders only (the paper mentions a soft boundary without its form).
5. **Fragmentation metric** (extra): connected components of the graph that
   links evaders closer than `R_e`, maximum over the run.
6. **Optional neighbour caps** (`evader_k`, `herder_k`): k nearest agents
   *within* the sensing range. `None` reproduces the paper. These are hooks for
   our project's experiments, not part of the paper.

## Reproduction status (honest)

* One herder, 1–10 evaders: succeeds, side-to-side motion appears (Fig. 7a–c).
* **With the paper's `k_d = 1`, 100 evaders are never herded into the goal with
  2–5 herders** (8 runs per setting, SAC and HA, coverage ≈ 0.22–0.28). The herd
  is driven to the goal but then re-expands into a ~2 m lattice that does not
  fit into a 5 m goal, and the herders cannot hold it.
* **With `k_d = 0.3`** (10 runs per setting, `results/fig9.csv`):

  | herders | SAC success | SAC time | HA success | HA time | Paper (SAC) |
  |---|---|---|---|---|---|
  | 2 | 0.30 | 263 s | 1.00 | 151 s | 0.00 |
  | 3 | 0.90 | 220 s | 1.00 | 83 s | ≈ 0.25 |
  | 4 | 1.00 | 56 s | 0.90 | 86 s | ≈ 1.00, ≈ 470 s |
  | 5 | 0.90 | 61 s | 1.00 | 86 s | 1.00, ≈ 270 s |

  For SAC the trend (more herders → higher success, shorter time) appears, but
  the task is **too easy**: success with 2–3 herders is too high and times are
  far shorter than the paper's, because the herd is pushed before it fully
  disperses. HA shows no clear trend.
* The transition is sharp: `k_d = 0.5` fails for 3–4 herders. A value between
  0.3 and 0.5 may match Fig. 9 better; this calibration is open work.

Most likely causes of the gap, in order of suspicion:

1. The aggregation forces are probably **not unit vectors** in the paper. If
   `f_agg` grows with distance (as in NLA or an unnormalised Reynolds
   cohesion), aggregation beats dispersion more easily and the herd stays
   compressible with `k_d = 1`.
2. The initial herder placement and the soft boundary differ.
3. Possible differences in how forces are normalised (`1/N` averaging) or
   clipped.

`calibrated_params()` (k_d = 0.3) is a working starting point, **not yet a
faithful reproduction**. Next steps: (1) try unnormalised aggregation forces
with `k_d = 1`; (2) sweep `k_d ∈ [0.3, 0.5]`; (3) place herders and evaders as
in Fig. 8. Any report should state the calibration explicitly.
