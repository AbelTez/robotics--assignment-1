#!/usr/bin/env bash
# All runs of the report. Runs marked "alone" are not run in parallel, since latency is reported for them.
#   scripts/run_experiments.sh part3 | part6 | part6b
set -uo pipefail
R=$(cd "$(dirname "$0")" && pwd)/run_vins.sh
N=0
bg() { N=$((N + 1)); ROS_DOMAIN_ID=$((50 + N)) "$R" "$@" & [ $((N % 2)) = 0 ] && wait; }
case $1 in
part3)
  for i in 1 2 3; do for m in stereo_imu mono_imu; do "$R" MH_01_easy $m -t ${m}_run$i; done; done ;;   # alone
part6)
  for i in 1 2 3; do
    # B.1 second sequence, B.2 frame policy of the original code
    for m in stereo_imu mono_imu; do
      bg V1_02_medium $m -t ${m}_run$i
      bg V1_02_medium $m -t ${m}_stride2_run$i image_stride=2
    done
    # B.3 number of tracked features (150 is the default, measured above)
    for c in 30 60 100 250; do bg V1_02_medium stereo_imu -t stereo_imu_cnt${c}_run$i max_cnt=$c; done
  done
  wait
  for i in 1 2 3; do for m in stereo_imu mono_imu; do bg MH_01_easy $m -t ${m}_stride2_run$i image_stride=2; done; done
  wait ;;
part6b)   # B.2: does the result depend on the frames used for initialisation?
  # The first sensor message of this bag comes 6 s after its start, so -s 7 skips 1 s of data.
  for s in 1 2 3; do for m in stereo_imu mono_imu; do
    bg V1_02_medium $m -t ${m}_start$s -s $((s + 6))
    bg V1_02_medium $m -t ${m}_stride2_start$s -s $((s + 6)) image_stride=2
  done; done
  wait ;;
esac
