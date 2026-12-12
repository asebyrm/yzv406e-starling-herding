# E3 — Concave obstacle

**Owner:** Ramazan Hoşgör

RQ5: Can a medium k avoid both problems seen in the paper, getting stuck
(compact groups) and breaking apart (loose groups)?

Plan (from the proposal):
- The paper's U-shaped obstacle between start and goal (obstacle and boundary forces go into `herding_sim/`).
- Five evader rules from loose to compact: HA, topological SAC with k = 3, 7, 15, metric SAC; m ∈ {3, 5}.
- New metric: share of stuck runs (group centre gets no closer to the goal for a fixed time window).

Note: fragmentation with the R_e threshold does not measure splitting in this model
(evaders stop at ≈ R_e spacing when no herder is near). See "Rapora eklenecekler" / E1 notes.

Put the run and analysis scripts here and outputs in `results/`.
