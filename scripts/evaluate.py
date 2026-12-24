#!/usr/bin/env python3
"""ATE and RPE of one or more runs with evo; writes metrics.json, summary.csv and figures.

Usage: evaluate.py SEQUENCE TAG [TAG ...]      (reads results/SEQUENCE/TAG/estimate.tum)
  ATE  position RMSE after SE(3) alignment (Umeyama/Horn, no scale)
  RPE  translation [m, %] and rotation [deg] over 10 m of travel, all pairs
"""
import copy, csv, json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from evo.core import metrics, sync
from evo.core.units import Unit
from evo.tools import file_interface

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("EUROC_DIR", os.path.join(ROOT, "work", "data"))
DELTA = 10.0
BLUE, GREY = "#257de0", "#444444"


def evaluate(seq, tag, figures=True):
    out = os.path.join(ROOT, "results", seq, tag)
    gt = file_interface.read_tum_trajectory_file(os.path.join(DATA, seq + ".txt"))
    est = file_interface.read_tum_trajectory_file(os.path.join(out, "estimate.tum"))
    n = est.num_poses
    ref, est = sync.associate_trajectories(gt, est, max_diff=0.01)
    al = copy.deepcopy(est)
    al.align(ref, correct_scale=False)
    sc = copy.deepcopy(est)
    scale = sc.align(ref, correct_scale=True)[2]
    ape = metrics.APE(metrics.PoseRelation.translation_part)
    ape.process_data((ref, al))
    a = ape.get_all_statistics()
    ape7 = metrics.APE(metrics.PoseRelation.translation_part)
    ape7.process_data((ref, sc))
    m = dict(sequence=seq, tag=tag, poses=n, matched=ref.num_poses,
             gt_length_m=gt.path_length, matched_length_m=ref.path_length,
             est_length_m=al.path_length, duration_s=float(ref.timestamps[-1] - ref.timestamps[0]),
             ate_rmse_m=a["rmse"], ate_mean_m=a["mean"], ate_median_m=a["median"], ate_max_m=a["max"],
             sim3_scale=float(scale),
             ate_sim3_rmse_m=ape7.get_statistic(metrics.StatisticsType.rmse))
    for name, rel in (("trans_m", metrics.PoseRelation.translation_part),
                      ("rot_deg", metrics.PoseRelation.rotation_angle_deg)):
        r = metrics.RPE(rel, delta=DELTA, delta_unit=Unit.meters, all_pairs=True)
        r.process_data((ref, al))
        s = r.get_all_statistics()
        m[f"rpe10m_{name}_rmse"], m[f"rpe10m_{name}_mean"] = s["rmse"], s["mean"]
    m["rpe10m_trans_pct_mean"] = 100 * m["rpe10m_trans_m_mean"] / DELTA
    rt = os.path.join(out, "runtime.json")
    if os.path.exists(rt):
        m.update(json.load(open(rt)))
        if n > m["images_received"]:
            sys.exit(f"{tag}: more poses than images; were two runs active at once?")
    json.dump(m, open(os.path.join(out, "metrics.json"), "w"), indent=2)
    if figures:
        plot(seq, tag, out, ref, al, ape.error)
    return m


def plot(seq, tag, out, ref, al, err):
    t = ref.timestamps - ref.timestamps[0]
    p, q = ref.positions_xyz, al.positions_xyz
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
    for x, (i, j) in zip(ax, ((0, 1), (0, 2))):
        x.plot(p[:, i], p[:, j], color=GREY, lw=2.2, ls="--", label="ground truth")
        x.plot(q[:, i], q[:, j], color=BLUE, lw=1.4, label="VINS-Fusion (aligned)")
        x.plot(*p[0, [i, j]], "o", color="k", ms=6, label="start")
        x.set_xlabel("xyz"[i] + " [m]"); x.set_ylabel("xyz"[j] + " [m]")
        x.set_aspect("equal", "datalim"); x.grid(alpha=.3)
    ax[0].legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(os.path.join(out, "trajectory.pdf")); fig.savefig(os.path.join(out, "trajectory.png"), dpi=130)
    plt.close(fig)
    fig, ax = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, height_ratios=(1.5, 1))
    for k, ls in zip(range(3), ("-", "--", ":")):
        ax[0].plot(t, p[:, k], color=GREY, lw=2, ls=ls)
        ax[0].plot(t, q[:, k], color=BLUE, lw=1.1, ls=ls)
        ax[0].annotate("xyz"[k], (t[-1], p[-1, k]), xytext=(6, 0), textcoords="offset points", va="center")
    ax[0].set_ylabel("position [m]\n(grey: truth, blue: estimate)")
    ax[1].plot(t, err, color=BLUE, lw=1.2)
    ax[1].axhline(np.sqrt(np.mean(err ** 2)), color=GREY, ls="--", lw=1)
    ax[1].annotate(f"RMSE {np.sqrt(np.mean(err**2)):.3f} m", (0, np.sqrt(np.mean(err ** 2))), xytext=(4, 4), textcoords="offset points", fontsize=9)
    ax[1].set_ylabel("position error [m]"); ax[1].set_xlabel("time since first matched pose [s]"); ax[1].set_ylim(0)
    for x in ax: x.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(out, "error.pdf")); fig.savefig(os.path.join(out, "error.png"), dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    rows = [evaluate(sys.argv[1], t) for t in sys.argv[2:]]
    for r in rows:
        print(f"{r['sequence']:14s} {r['tag']:22s} ATE {r['ate_rmse_m']:.3f} m  RPE10 {r['rpe10m_trans_m_rmse']:.3f} m "
              f"{r['rpe10m_rot_deg_rmse']:.2f} deg  scale {r['sim3_scale']:.4f}  poses {r['matched']}/{r['poses']}  "
              f"images {r.get('images_received')}  latency {r.get('latency_ms_mean', float('nan')):.0f} ms")
