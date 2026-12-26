# E1 — Does the starling rule work?

**Owner:** Ahmet Selim Bayram

RQ1: Does outmost push still work with starling-like (topological, k = 7) evaders?
RQ2: Does the topological herder change the result?
RQ3: How does k ∈ {3, 7, 15} affect cohesion and success?

| File | What it does |
|---|---|
| `run_e1.py` | Runs the 2×2 design (metric/topological evaders × herders, m = 2–5) and the k sweep; the same 50 seeds everywhere, resumable |
| `analyze_e1.py` | Tables (`results/e1_summary_A.csv`, `_B.csv`) and figures |
| `herder_mechanism.py` | Follow-up: herder speed, side switches and idle time, m = 3 |
| `rejected_options.py` | Baseline without the goal pen, and with unit-vector cohesion (rejected options) |
| `deadlock_scan.py` | Follow-up: how often two herders get stuck on one straggler (paper's local minimum), m = 3 and 4 |
| `results/e1_k_sweep_seeds1000.csv` | Earlier k sweep on seeds 1000–1049, kept as a second set of starts |
| `results/` | Raw runs and outputs (12 Dec 2026, one machine: `results/environment.txt`; see `docs/NOTES.md`) |

```bash
python experiments/e1_starling/run_e1.py --trials 50
python experiments/e1_starling/analyze_e1.py
python experiments/e1_starling/herder_mechanism.py --seeds 50
python experiments/e1_starling/deadlock_scan.py --seeds 50
python experiments/e1_starling/rejected_options.py --seeds 50
```
