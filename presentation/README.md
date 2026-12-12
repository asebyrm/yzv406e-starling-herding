# Presentation (all members) — 30.12.2026

- `demo_side_by_side.mp4`: backup video of the live demo (metric vs topological
  herders, 3 herders, seed 15). Made on the same machine as E1.
- Live demo: `python scripts/demo_side_by_side.py --herders 3 --seed 15`.
  The outcome of a seed can differ between machines: try it on the
  presentation laptop beforehand and pick a seed where the difference shows.
- E1 figures for slides: `experiments/e1_starling/results/` and `report/figures/`.
- Do not use seed 0 in the presentation: there two metric herders get stuck on one
  straggler (the paper's known local minimum, Sec. VI-D). It is explained in the
  report, not shown in the talk.
