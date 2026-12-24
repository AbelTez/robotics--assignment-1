#!/usr/bin/env python3
"""Build report/generated/*.tex and the Appendix B figures from results/*/*/metrics.json."""
import glob, json, os, re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "generated")
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, INK = "#257de0", "#f47230", "#444444"
MH, V1 = "MH_01_easy", "V1_02_medium"


def runs(seq, tag):
    m = [json.load(open(f)) for f in sorted(glob.glob(f"{ROOT}/results/{seq}/{tag}_run[0-9]/metrics.json"))]
    assert len(m) == 3, (seq, tag, len(m))
    return m


def one(seq, tag):
    return json.load(open(f"{ROOT}/results/{seq}/{tag}/metrics.json"))


def mean(m, k): return float(np.mean([x[k] for x in m]))
def spread(m, k): return max(x[k] for x in m) - min(x[k] for x in m)


def cpu(seq, tag):
    v, mem = [], []
    for f in glob.glob(f"{ROOT}/results/{seq}/{tag}_run[0-9]/time.txt"):
        s = open(f).read()
        v.append(int(re.search(r"CPU this job got: (\d+)", s)[1]))
        mem.append(int(re.search(r"Maximum resident set size \(kbytes\): (\d+)", s)[1]) / 1024)
    return np.mean(v), np.mean(mem)


def write(name, rows): open(f"{OUT}/{name}.tex", "w").write("\n".join(r + r"\\" for r in rows) + "\n")


NAMES = {"stereo_imu": "stereo + IMU", "mono_imu": "mono + IMU"}

rows = []
for t in NAMES:
    m = runs(MH, t); c, mem = cpu(MH, t)
    rows.append(f"{NAMES[t]} & {mean(m,'ate_rmse_m'):.3f} & {mean(m,'ate_max_m'):.3f} & {mean(m,'rpe10m_trans_m_rmse'):.3f} & "
                f"{mean(m,'rpe10m_rot_deg_rmse'):.2f} & {mean(m,'sim3_scale'):.3f} & {mean(m,'ate_sim3_rmse_m'):.3f} & "
                f"{mean(m,'latency_ms_mean'):.0f} / {mean(m,'latency_ms_p95'):.0f} & {c/100:.1f} & {mem:.0f}")
write("part3", rows)

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
# Part 3 figure: both configurations against the ground truth
from evo.core import sync
from evo.tools import file_interface as fi
fig, ax = plt.subplots(1, 2, figsize=(8.2, 3.5), width_ratios=(1, 1.25))
gt = fi.read_tum_trajectory_file(os.path.join(os.environ.get("EUROC_DIR", f"{ROOT}/work/data"), MH + ".txt"))
for t, col in (("stereo_imu", BLUE), ("mono_imu", ORANGE)):
    ref, est = sync.associate_trajectories(gt, fi.read_tum_trajectory_file(f"{ROOT}/results/{MH}/{t}_run1/estimate.tum"))
    est.align(ref)
    p, q, T = ref.positions_xyz, est.positions_xyz, ref.timestamps - gt.timestamps[0]
    if t == "stereo_imu": ax[0].plot(p[:, 0], p[:, 1], "--", color=INK, lw=2, label="ground truth")
    ax[0].plot(q[:, 0], q[:, 1], color=col, lw=1.2, label=NAMES[t])
    ax[1].plot(T, np.linalg.norm(p - q, axis=1), color=col, lw=1.6, label=NAMES[t])
ax[0].plot(*gt.positions_xyz[0, :2], "o", color="k", ms=6, label="start")
ax[0].set(xlabel="x [m]", ylabel="y [m]"); ax[0].set_aspect("equal", "datalim"); ax[0].legend(frameon=False, fontsize=8, loc="upper right")
ax[1].axvspan(0, 45, color="#dddddd", alpha=.5, lw=0); ax[1].text(22.5, .015, "before the\nmain flight", ha="center", color=INK, fontsize=8)
ax[1].set(xlabel="time [s]", ylabel="position error after alignment [m]", ylim=(0, .56)); ax[1].legend(frameon=False, fontsize=8, loc="upper right", ncols=2)
for a in ax: a.grid(alpha=.25)
fig.tight_layout(); fig.savefig(f"{ROOT}/report/figures/part3.pdf"); fig.savefig(f"{ROOT}/report/figures/part3.png", dpi=130)

PAPER = {(MH, "stereo_imu"): .24, (MH, "mono_imu"): .18, (V1, "stereo_imu"): .10, (V1, "mono_imu"): .09}
rows = []
for s in (MH, V1):
    for t in NAMES:
        a, b, p = mean(runs(s, t), "ate_rmse_m"), mean(runs(s, t + "_stride2"), "ate_rmse_m"), PAPER[s, t]
        rows.append(f"{s.replace('_', chr(92) + '_')} & {NAMES[t]} & {p:.2f} & {a:.3f} & {b:.3f}")
write("stride", rows)

cnt = [30, 60, 100, 150, 250]
sweep = {c: runs(V1, "stereo_imu" + ("" if c == 150 else f"_cnt{c}")) for c in cnt}
write("sweep", [f"{c}{' (default)' if c == 150 else ''} & {mean(m,'ate_rmse_m'):.3f} & {mean(m,'rpe10m_trans_m_rmse'):.3f} & "
                f"{mean(m,'rpe10m_rot_deg_rmse'):.2f} & {mean(m,'latency_ms_mean'):.0f}" for c, m in sweep.items()])

rows, start = [], {}
for t in NAMES:
    for x, lab in (("", "every frame"), ("_stride2", "every 2nd")):
        v = [mean(runs(V1, t + x), "ate_rmse_m")] + [one(V1, f"{t}{x}_start{s}")["ate_rmse_m"] for s in (1, 2, 3)]
        start[t, x] = v
        rows.append(f"{NAMES[t]} & {lab} & " + " & ".join(f"{a:.3f}" for a in v) + f" & {np.mean(v):.3f}")
write("start", rows)

fig, ax = plt.subplots(1, 2, figsize=(8.2, 2.9), width_ratios=(1, 1.15))
y = [mean(sweep[c], "ate_rmse_m") for c in cnt]
ax[0].plot(cnt, y, "-o", color=BLUE, lw=2, ms=6)
for c, v in zip(cnt, y): ax[0].annotate(f"{v:.3f}", (c, v), xytext=(0, 7), textcoords="offset points", ha="center", color=INK)
ax[0].set(xlabel="maximum number of tracked features (max_cnt)", ylabel="ATE RMSE [m]", ylim=(0, .22), xlim=(10, 270), title="stereo + IMU")
labels = []
for i, ((t, x), v) in enumerate(start.items()):
    ax[1].plot(v, [i] * 4, "o", ms=7, color=BLUE if x == "" else ORANGE, mec="white", mew=1, alpha=.9)
    ax[1].plot([np.mean(v)] * 2, [i - .28, i + .28], color=INK, lw=1.5)
    labels.append(f"{NAMES[t]}\n{'every frame' if x == '' else 'every 2nd frame'}")
ax[1].set(yticks=range(4), yticklabels=labels, xlabel="ATE RMSE [m]; one dot per start time, bar = mean", title="four start times")
ax[1].set_xlim(0); ax[1].invert_yaxis()
for a in ax: a.grid(alpha=.25); a.set_axisbelow(True)
fig.tight_layout(); fig.savefig(f"{ROOT}/report/figures/appendix_b.pdf"); fig.savefig(f"{ROOT}/report/figures/appendix_b.png", dpi=130)

for t in ("stereo_imu", "mono_imu"):
    print(t, "spread of ATE over 3 runs [m]:", round(spread(runs(MH, t), "ate_rmse_m"), 5))
for f in sorted(glob.glob(OUT + "/*.tex")): print("==", os.path.basename(f)); print(open(f).read())
