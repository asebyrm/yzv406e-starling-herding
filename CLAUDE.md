# CLAUDE.md — context for anyone (or any Claude) working in this repo

YZV406E Robotics (İTÜ, Fall 2026) term project, 2 people. The team writes in
Turkish; code, comments and the report are in English. Scope = the project
proposal (10.11.2026). What the project is: [README.md](README.md). Every
decision and number: [docs/NOTES.md](docs/NOTES.md) — keep numbers only there.

## Who owns what

| Part | Owner | Folder |
|---|---|---|
| Simulator core, E1 (starling rule: 2×2 design + k sweep), E3 (concave obstacle, stuck runs), shared scripts and statistics | Ahmet Selim Bayram | `herding_sim/`, `experiments/e1_starling/`, `experiments/e3_concave_obstacle/`, `scripts/` |
| E2 (sensing range sweeps, lost evaders), ROS 2/RViz and the Gazebo test | Mehmet Karakuzu | `experiments/e2_sensing_range/`, `ros2_ws/` |
| Baseline reproduction, final report, presentation (30.12.2026) | everyone | `results/`, `report/`, `presentation/` |

Tasks for each member are GitHub issues.

## Working rules

- Work in your own `experiments/eX_*` folder; put scripts and outputs there.
- Changes to `herding_sim/` affect everyone: do them on a branch, add or update
  tests in `tests/`, run `python -m pytest -q tests`, and open a pull request.
- **Run all runs of one experiment in one environment** (same machine, Python
  and libraries). The model is chaotic: the same seed gives a different run
  elsewhere. Record the machine and the numpy version with your results.
- Rates with Wilson 95 % intervals, times as mean ± 1.96·SE, failed runs
  counted as 1000 s (as the paper does).
- Choose seeds and examples by a rule fixed in advance, and show
  counter-examples too; never pick a seed because its result looks good.
- Do not commit large raw outputs (> a few MB); keep CSVs of per-run results.

## Decisions already made (do not silently change; reasons in docs/NOTES.md)

- Paper's Table II values exactly (k_d = 1, R_e = 2 m, R_h = 3 m, ...).
- **Goal pen** (paper Sec. VI): an evader that enters the goal stays inside;
  herders are kept out. `in_goal()` allows 1e-9 m for rounding at the border.
- **Aggregation form** (paper App. B): `-(k_a/N_j) Σ (y_j − y_k)`.
- **SAC weights** = (1, 1, 1); the paper gives none.
- **Topological rule** = the k nearest *within* the original sensing range
  (`Params.evader_k`, `Params.herder_k`); for evaders it caps only the SAC
  aggregation neighbours. k = 7 by default.
- **Cohesion** is measured as herd spread (`spread_100s`), not fragmentation:
  with the R_e threshold, fragmentation does not measure splitting in this model.
- **Straggler deadlock** (two herders stuck on one evader) is the paper's known
  local minimum (Sec. VI-D), not our bug; explained in the report.

## Open (12 Dec 2026)

- E1 rerun in one environment (12 Dec 2026, this Mac); see docs/NOTES.md.
- Slides and narration are in `presentation/` (slide 8 shows seed 1, rule in docs/NOTES.md, section 9);
  edit `presentation/build/build_slides.js` (text) and `draw_slides.py`/`look.py` (pictures), not the .pptx.
  The look and its rules: docs/NOTES.md, section 13. The design before 28 Dec 2026 is in `presentation/v1/`.
- E3 done; obstacle runs repeated with a solid wall on 27 Dec 2026 (the first wall leaked);
  see docs/NOTES.md, section 8.
- E2, ROS 2/RViz and the Gazebo test done (26 Dec 2026, by Mehmet); see docs/NOTES.md, section 11.
- Herders stuck at the goal border (27 Dec 2026): optional fix `skip_penned` + `search`, off by default,
  used only in the Gazebo test; E1-E3 keep the paper's rule. See docs/NOTES.md, section 12.
- Report is in the course's IEEE template (`report/main.tex`, 5-8 pages); no open
  TODOs. Video (max 7 min) + Q&A replace the live talk. Everything is due 28.12.2026.

## Commands

```bash
pip install -r requirements.txt
python -m pytest -q tests
python scripts/run_single.py --herders 4 --rule SAC --seed 1 --out results/run.gif
python experiments/e1_starling/run_e1.py --trials 50
python experiments/e1_starling/analyze_e1.py
python experiments/e2_sensing_range/run_e2.py --trials 50   # OMP_NUM_THREADS=1
python experiments/e2_sensing_range/analyze_e2.py
```
