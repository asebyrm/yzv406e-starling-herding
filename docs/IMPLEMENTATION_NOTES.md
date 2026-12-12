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
   - NLA: `(1/N) Σ (y_k − y_j)`, exactly the form in App. B of the paper.
   - SAC: separation (unit, below 1 m) + alignment (unit, neighbours'
     previous velocities) + cohesion (App. B form), equal weights.
2. **Speed limits** are applied by clipping the velocity norm.
3. **Initial herder positions:** on a 2 m arc behind the evader square, facing
   away from the goal (the paper only requires each herder to see ≥ 1 evader).
4. **Arena boundary:** a ±30 m square around the goal, linear restoring force
   on evaders only (never reached in practice). The goal pen is described below.
5. **Fragmentation metric** (extra): connected components of the graph that
   links evaders closer than a threshold, sampled every 5 s. Reported with
   threshold `R_e` (as written in the proposal) and `2 R_e`.
6. **Optional neighbour caps** (`evader_k`, `herder_k`): k nearest agents
   *within* the sensing range. `None` reproduces the paper. These are hooks for
   our project's experiments, not part of the paper.

## Reproduction status

Two details turned out to matter, both taken from the paper's own text:

1. **Goal pen (Sec. VI).** "A closed soft boundary ... prevents the evaders
   from crossing the border ... the boundary pushes the herders outside the
   region." We implement it as: an evader that has entered the goal circle is
   kept inside it; herders are kept outside (`Params.goal_wall = True`).
   Without it, a herded group re-expands into a ~2 m lattice that does not fit
   into the 5 m goal and no run ever succeeds.
2. **Aggregation force form (App. B).** The only aggregation formula the paper
   writes out is `k_a f_agg = -(k_a/N_j) sum_k (y_j - y_k)` (offset to the
   local centre of mass, growing with distance). We use it for NLA and as the
   cohesion term of SAC (`Params.agg_unit = False`). Separation and alignment
   are unit vectors; the three SAC terms have equal weight (the paper gives no
   weights; Table I has descriptions only and refers to the literature).

With the exact Table II values (k_d = 1) and these two details, SAC, 8 runs
per setting:

| herders | ours: success | ours: time (successful runs) | paper (Fig. 9, read off) |
|---|---|---|---|
| 2 | 0.00 | – | 0.00 |
| 3 | 0.12 | 604 s | ≈ 0.25 |
| 4 | 0.75 | 423 s | ≈ 1.00, ≈ 470 s |
| 5 | 0.75 | 220 s | 1.00, ≈ 270 s |

The trend (more herders → higher success, shorter time) and the time scale
match; our success rate at 4–5 herders is lower. Experiment E1 reports the
metric baseline with 50 runs per setting, which supersedes these numbers:
0.00 / 0.14 / 0.86 / 0.82 for 2 / 3 / 4 / 5 herders (paper ≈ 0 / 0.25 / 1 / 1),
mean time with failures counted as 1000 s: 1000 / 942 / 492 / 393 s.

Rejected alternatives (all with k_d = 1): without the goal pen, no run
succeeds even with 4 or 5 herders (50 runs each, coverage ≈ 0.25);
unit-vector cohesion with the goal pen gives 0 / 0.28 / 0.58 / 0.82 (50 runs
each), closer to the paper at 3 herders and further at 4. We keep the App. B
form because it is the formula the paper writes out, not because of these
numbers. Earlier 8-run checks: cohesion weight 1.5 (0 / 0.67 / 0.83 / 0.83,
times far too short); cohesion weight 2 (0.75 success already with 2
herders). The earlier `k_d = 0.3` setting is no longer used.

## Reproducibility

The model is chaotic: tiny floating-point differences between machines or
library versions grow until the same seed gives a different run. All results
in `experiments/e1_starling/results/` (E1 and `herder_mechanism_m3_runs.csv`, 12 Dec 2026) come from
one machine (Python with numpy 2.2.6, Claude Science VM on macOS arm64); on
it, every seed reproduces exactly. An earlier E1 run on another machine gave
0.28 instead of 0.14 for the 3-herder baseline, within the 95 % interval.

## Speed

Forces are computed with matrix products; fragmentation is sampled every
50 steps (5 s). A failed 10^4-step run takes about 7 s on one core.
