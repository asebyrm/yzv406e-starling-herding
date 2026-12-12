# E2 — Sensitivity to the sensing range

**Owner:** Mehmet Karakuzu

RQ4: How much do the metric and starling versions depend on the sensing range,
and how many evaders are lost?

Plan (from the proposal):
- Main sweep: R_e ∈ {1.5, 2, 3, 4} m with R_h = 1.5 R_e, m = 4 herders.
- Small sweep: R_h ∈ {2, 2.35, 3} m with R_e = 2 m (checks the bound of Proposition 3).
- New metric: lost evaders (end outside the goal and outside every herder's range).
- Best and worst settings repeated in Gazebo (see `gazebo/`).

Put the run and analysis scripts here and outputs in `results/`.
Use `experiments/e1_starling/run_e1.py` as a template; `Params(R_e=..., R_h=...)` sets the ranges.
