"""E2 follow-up (after seeing the main sweep): why does the metric herd reach
the goal in 8 s, the speed limit, once R_e >= 3 m?

Part 1: first 10 s of the main-sweep settings, seeds 0-19: share of evaders
        that see a herder, neighbours used by the aggregation, herd spread.
Part 2: the same sweep from a 6 m start square instead of 2 m (herders on an
        arc of 5 m instead of 2 m), seeds 0-49. The 2 m square (diagonal
        2.8 m) fits inside R_e = 3 m, the 6 m square fits in no R_e tested.

    OMP_NUM_THREADS=1 python experiments/e2_sensing_range/start_size.py
"""
import csv
import os
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

from run_e2 import HERE, M, MAIN, STARLING_K, count_lost  # noqa: E402
from herding_sim import Params, Simulation, herd_spread  # noqa: E402


def params(j, **kw):
    return Params(R_e=j["R_e"], R_h=j["R_h"], n_herders=M, seed=j["seed"],
                  evader_k=STARLING_K if j["evaders"] == "starling" else None, **kw)


def early(j):
    sim = Simulation(params(j))
    al, nb = [], []
    for _ in range(100):
        sim.step()
        al.append(sim.alpha.mean())
        nb.append(sim.evader_nbr.sum(1).mean())
    return dict(j, alerted=np.mean(al), neighbours=np.mean(nb),
                spread_10s=herd_spread(sim.Y))


def wide(j):
    sim = Simulation(params(j, init_square=6.0, herder_init_radius=5.0))
    r = sim.run()
    out, lost = count_lost(sim)
    return dict(j, success=r["success"], completion_time=r["completion_time"],
                outside=out, lost=lost, spread_100s=r["spread_100s"])


def write(name, rows):
    with open(os.path.join(HERE, "results", name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    from analyze_e2 import ci95, times_with_failures, wilson
    J = lambda n: [dict(R_e=re, R_h=rh, evaders=ev, seed=s)  # noqa: E731
                   for re, rh in MAIN for ev in ("metric", "starling")
                   for s in range(n)]
    with ProcessPoolExecutor(max(1, os.cpu_count() - 2)) as ex:
        A = list(ex.map(early, J(20)))
        B = list(ex.map(wide, J(50)))
    write("start_first10s.csv", A)
    write("start_6m_runs.csv", B)
    for re, rh in MAIN:
        for ev in ("metric", "starling"):
            a = [r for r in A if (r["R_e"], r["evaders"]) == (re, ev)]
            b = [r for r in B if (r["R_e"], r["evaders"]) == (re, ev)]
            m = lambda f: np.mean([r[f] for r in a])  # noqa: E731
            ok = np.array([r["success"] for r in b])
            t = times_with_failures(ok, [r["completion_time"] for r in b])
            lo, hi = wilson(ok.sum(), len(ok))
            print(f"R_e={re} {ev:9s} first 10 s: alerted={m('alerted'):.2f} "
                  f"nbrs={m('neighbours'):.0f} spread={m('spread_10s'):.2f} | 6 m start: "
                  f"succ={ok.mean():.2f} [{lo:.2f},{hi:.2f}] time={t.mean():.0f}±{ci95(t):.0f} "
                  f"lost={np.mean([r['lost'] for r in b]):.1f}")


if __name__ == "__main__":
    main()
