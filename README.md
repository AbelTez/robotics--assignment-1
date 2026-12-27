# Odometry from Papers to Real Data: VINS-Fusion on EuRoC

Abel Tezare, UGR/6341/16. Introduction to Robotics and Intelligent Systems, Addis Ababa University.
Combination 24: **VINS-Fusion** (replicated here) and **Kimera-VIO** (compared from its paper). Bonus: Part 6.

| | |
|---|---|
| Report | [`report/main.pdf`](report/main.pdf) |
| RViz recordings | [`media/`](media) |
| Presentation | [`presentation/slides.pptx`](presentation/slides.pptx), also as [PDF](presentation/slides.pdf), with the [speaking script](presentation/script.md) |
| Results of every run | `results/<sequence>/<run>/` (estimate, configuration, metrics, plots) |

ATE RMSE [m] on MH_01_easy after SE(3) alignment, mean of three runs:

| Configuration | Paper | This port | Port with the original frame policy |
|---|---|---|---|
| stereo + IMU | 0.24 | 0.297 | 0.254 |
| mono + IMU | 0.18 | 0.242 | 0.216 |

## Reproduce

Tested on Ubuntu 24.04 with ROS 2 Jazzy, 16 GB RAM, no GPU. You need about 10 GB of free disk space.

**1. System packages**

```bash
sudo apt install ros-jazzy-desktop python3-colcon-common-extensions python3-venv git time \
  libceres-dev libgoogle-glog-dev libsuitesparse-dev libopencv-dev libeigen3-dev \
  xvfb ffmpeg texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended latexmk
```

`xvfb` and `ffmpeg` are only for the recording, TeX only for the report.

**2. Build.** Clones [`yangfuyuan/vins_fusion_ros2`](https://github.com/yangfuyuan/vins_fusion_ros2) at commit `0cdd022`,
applies [`patches/`](patches), builds it, and installs evo in a virtual environment. Everything goes to `work/`.

```bash
scripts/setup.sh
```

**3. Data.** Downloads the bag (2 GB) and its ground truth, and converts the bag to ROS 2.

```bash
scripts/download_euroc.sh MH_01_easy
```

**4. Run with RViz.** Takes as long as the sequence, about 3 minutes.

```bash
scripts/run_vins.sh MH_01_easy stereo_imu --rviz      # or mono_imu
```

**5. Evaluate** (ATE, RPE and plots with evo):

```bash
work/venv/bin/python scripts/evaluate.py MH_01_easy stereo_imu
```

## All experiments of the report

```bash
scripts/download_euroc.sh MH_01_easy V1_02_medium
scripts/run_experiments.sh part3      # 6 runs, 20 min
scripts/run_experiments.sh part6      # 30 runs, 30 min
scripts/run_experiments.sh part6b     # 12 runs, 10 min
for s in MH_01_easy V1_02_medium; do ls results/$s | xargs work/venv/bin/python scripts/evaluate.py $s; done
work/venv/bin/python scripts/make_report_assets.py
(cd report && latexmk -pdf main.tex)
scripts/record_rviz.sh MH_01_easy stereo_imu media/rviz_MH_01_easy_stereo_imu.mp4
```

Any parameter of `config/euroc/*.yaml` can be overridden: `scripts/run_vins.sh V1_02_medium stereo_imu -t test max_cnt=60`.

## Notes

- Do not run two sequences in the same ROS domain: a second bag on the same topics corrupts both results. `run_vins.sh` refuses
  to start in that case; set another `ROS_DOMAIN_ID` for parallel runs.
- `image_stride: 2` restores the frame policy of the original HKUST code (report, Problem 5 and Appendix B).
- VINS-Fusion is licensed under GPLv3, and so is the patch. The EuRoC data belongs to ETH Zurich and is not redistributed here.
