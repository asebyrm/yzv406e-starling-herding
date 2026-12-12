# CLAUDE.md — context for anyone (or any Claude) working in this repo

YZV406E Robotics (İTÜ, Fall 2026) term project, 3 people. The team writes in
Turkish; code, comments and the report are in English.

**Project:** starling-inspired (topological, k-nearest) neighbourhoods in
multi-robot herding. Primary paper: Zhang, Lei, Duan, Peng, Pan, "A Distributed
Outmost Push Approach for Multirobot Herding," IEEE T-RO 40:1706–1723, 2024.
The authors released no code; `herding_sim/` is our reimplementation.

## Who owns what

| Part | Owner | Folder |
|---|---|---|
| Simulator core, E1 (starling rule: 2×2 design + k sweep) | Ahmet Selim Bayram | `herding_sim/`, `experiments/e1_starling/` |
| E2 (sensing range sweeps, lost evaders) and the Gazebo test | Mehmet Karakuzu | `experiments/e2_sensing_range/`, `gazebo/`, `ros2_ws/` |
| E3 (U-shaped obstacle, stuck runs), shared scripts and statistics | Ramazan Hoşgör | `experiments/e3_concave_obstacle/`, `scripts/` |
| Baseline reproduction, final report, presentation (30.12.2026) | everyone | `results/`, `report/`, `presentation/` |

Each experiment folder has a README with its research question and plan.

## Working rules

- Work in your own `experiments/eX_*` folder; put scripts and outputs there.
- Changes to `herding_sim/` affect everyone: do them on a branch, add or update
  tests in `tests/`, run `python -m pytest -q tests`, and open a pull request.
- **Run all runs of one experiment on one machine.** The model is chaotic: the
  same seed gives a different run on another machine or library version
  (seen in E1: 3-herder baseline success 0.28 on one machine, 0.14 on another).
  Within one machine every seed reproduces exactly. Record the machine and the
  numpy version with your results.
- Report rates with Wilson 95 % intervals and times as mean ± 1.96·SE, with
  failed runs counted as 1000 s (as the paper does).
- Do not commit large raw outputs (> a few MB); keep CSVs of per-run results.

## Decisions already made (do not silently change)

Details and numbers: `docs/IMPLEMENTATION_NOTES.md`, `docs/REPORT_NOTES.md`.

- Paper's Table II values exactly (k_d = 1, R_e = 2 m, R_h = 3 m, ...).
- **Goal pen** (paper Sec. VI): an evader that enters the goal stays inside;
  herders are kept out. Without it no run succeeds.
- **Aggregation form** (paper App. B): offset to the local centre of mass,
  `-(k_a/N_j) Σ (y_j − y_k)`. Chosen because the paper writes it out.
- **SAC weights** (separation, alignment, cohesion) = (1, 1, 1); the paper gives none.
- **Topological rule** = the k nearest *within* the original sensing range
  (`Params.evader_k`, `Params.herder_k`); for evaders it caps only the
  aggregation neighbour set. k = 7 by default.
- **Fragmentation** (proposal's metric, chain of evaders closer than R_e) does
  not measure splitting in this model: without a herder nearby, evaders stop at
  ≈ R_e spacing, exactly at the threshold. We report it but do not compare
  variants with it. This matters for E3 too.

## Status (12 Dec 2026, handed over by Ahmet Selim — see HANDOFF.md)

- E1 done (950 runs): `experiments/e1_starling/results/`; report section in
  `report/e1_section.tex`. Topological herder is the strongest result
  (3 herders: success 0.14 → 0.76).
- Cohesion is measured as herd spread (`spread_100s`: mean distance to the
  herd centre over the first 100 s), not fragmentation.
- Herder mechanism (m = 3): fewer side switches (−18 %), same speed; partly explains it.
- Known failure of the paper's method (not our bug): two herders can get stuck on
  one straggler (local minimum, paper Sec. VI-D). Explained in the report, not
  shown in the presentation; the demo uses seed 15.
- Open: the ROS 2 / RViz node in `ros2_ws/` has never been run; E2, E3 and the
  Gazebo test not started; final report format and deadline to be confirmed.

## Commands

```bash
pip install -r requirements.txt
python -m pytest -q tests
python scripts/run_single.py --herders 4 --rule SAC --seed 1 --out results/run.gif
python scripts/demo_side_by_side.py --herders 3 --seed 15  # live demo
python experiments/e1_starling/run_e1.py --trials 50
python experiments/e1_starling/analyze_e1.py
```
