"""E2, Gazebo test (owner: Mehmet Karakuzu): 5 herders and 20 evaders as
two-wheeled robots, against the point-mass model with the same settings,
start positions and seeds.

Settings, chosen from the main sweep by a rule fixed before any of these runs:
  best   highest success rate, then shortest mean time      -> metric, R_e = 4 m
  worst  lowest success rate, then longest mean time, then
         most lost evaders                                  -> metric, R_e = 1.5 m
  paper  the paper's ranges, as a midpoint                  -> metric, R_e = 2 m
Seeds 0 .. trials-1 for each.

Herder rule (--herder):
  paper  the paper's rule                                -> results/gazebo_runs.csv
  fixed  also skips evaders that are already in the goal and searches when it
         sees no other (see pen_fix.py; added 27 Dec 2026 after herders got
         stuck at the goal border)                       -> results/gazebo_fixed_runs.csv

Needs a sourced ROS 2 Jazzy + Gazebo Harmonic environment and a built ros2_ws:
    python experiments/e2_sensing_range/run_gazebo.py --herder fixed --trials 20 --parallel 5
"""
import argparse
import csv
import datetime
import os
import platform
import signal
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "ros2_ws", "src", "herding_ros"))
from herding_ros.robots import RobotHerding  # noqa: E402
from herding_sim import Params, herd_spread  # noqa: E402

N, M, MAX_TIME = 20, 5, 1000.0
SETTINGS = {"best": (4.0, 6.0), "paper": (2.0, 3.0), "worst": (1.5, 2.25)}


def point_mass(job):
    name, seed, fixed = job
    re, rh = SETTINGS[name]
    ctl = RobotHerding(Params(n_evaders=N, n_herders=M, seed=seed, R_e=re, R_h=rh,
                              skip_penned=fixed, search=fixed))
    sim, spread, done = ctl.sim, [], False
    while sim.t < sim.p.max_steps and not done:
        sim.step()
        if sim.t % 50 == 0 and sim.t <= 1000:
            spread.append(herd_spread(sim.Y))
        done = bool(sim.in_goal().all())
    out, lost = ctl.lost()
    return dict(model="point mass", setting=name, R_e=re, R_h=rh, seed=seed,
                success=done, completion_time=round(sim.t * sim.p.dt, 2) if done else "nan",
                coverage_rate=float(sim.in_goal().mean()), outside=out, lost=lost,
                spread_100s=round(float(np.mean(spread)), 4) if spread else "nan")


def gazebo(job, rtf, slot_id):
    name, seed, fixed = job
    re, rh = SETTINGS[name]
    tmp = os.path.join(HERE, "results", f".gz_{name}_{seed}.csv")
    if os.path.exists(tmp):
        os.remove(tmp)
    # own Gazebo partition and ROS domain, so parallel runs do not hear each other
    env = dict(os.environ, GZ_PARTITION=f"e2_{name}_{seed}", ROS_DOMAIN_ID=str(slot_id))
    cmd = ["ros2", "launch", "herding_ros", "gazebo.launch.py", "gui:=false",
           f"rtf:={rtf}", f"n_evaders:={N}", f"n_herders:={M}", f"seed:={seed}",
           f"r_e:={re}", f"r_h:={rh}", f"pen_fix:={str(fixed).lower()}", f"max_time:={MAX_TIME}", f"result:={tmp}"]
    pr = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        pr.wait(timeout=MAX_TIME + 60)
    except subprocess.TimeoutExpired:
        os.killpg(pr.pid, signal.SIGINT)
        pr.wait(timeout=30)
    if not os.path.exists(tmp):
        raise RuntimeError(f"no result from Gazebo for {name}, seed {seed}")
    with open(tmp) as f:
        r = next(csv.DictReader(f))
    os.remove(tmp)
    return dict(r, model="gazebo", setting=name)


FIELDS = ["model", "setting", "R_e", "R_h", "seed", "success", "completion_time",
          "coverage_rate", "outside", "lost", "spread_100s", "control_dt_mean",
          "control_dt_max", "cmd_delay_mean", "cmd_delay_p99", "cmd_delay_max"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--parallel", type=int, default=5, help="Gazebo runs at once")
    ap.add_argument("--rtf", type=float, default=5.0)
    ap.add_argument("--herder", choices=["paper", "fixed"], default="fixed")
    a = ap.parse_args()
    fixed = a.herder == "fixed"
    stem = os.path.join(HERE, "results", "gazebo_fixed" if fixed else "gazebo")
    a.out = stem + "_runs.csv"
    jobs = [(s, i, fixed) for i in range(a.trials) for s in SETTINGS]
    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {(r["model"], r["setting"], int(r["seed"])) for r in csv.DictReader(f)}
    else:
        with open(stem + "_environment.txt", "w") as f:
            gz = subprocess.run(["gz", "sim", "--versions"], capture_output=True,
                                text=True).stdout.strip()
            f.write(f"started: {datetime.datetime.now():%Y-%m-%d %H:%M}\n"
                    f"machine: {platform.platform()}\npython: {platform.python_version()}\n"
                    f"numpy: {np.__version__}\nros: {os.environ.get('ROS_DISTRO')}\n"
                    f"gz sim: {gz}\nreal-time factor asked: {a.rtf}, "
                    f"{a.parallel} runs at once\n")
    with open(a.out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if not done:
            w.writeheader()
        with ProcessPoolExecutor(4) as ex:
            for r in ex.map(point_mass, [j for j in jobs if ("point mass", *j[:2]) not in done]):
                w.writerow(r)
        f.flush()
        todo = [j for j in jobs if ("gazebo", *j[:2]) not in done]
        with ThreadPoolExecutor(a.parallel) as ex:
            futs = [ex.submit(gazebo, j, a.rtf, 50 + k % 100) for k, j in enumerate(todo)]
            for k, fu in enumerate(futs, 1):
                try:
                    r = fu.result()
                except RuntimeError as e:
                    print(e, flush=True)
                    continue
                w.writerow(r)
                f.flush()
                print(f"{k}/{len(todo)} {r['setting']} seed {r['seed']}: "
                      f"success={r['success']} t={r['completion_time']}", flush=True)


if __name__ == "__main__":
    main()
