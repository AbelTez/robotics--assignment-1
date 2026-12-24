#!/usr/bin/env bash
# Download EuRoC sequences (ROS 1 bag + ground truth) and convert them to ROS 2 bags.
#   scripts/download_euroc.sh MH_01_easy V1_02_medium
# Only the requested bag is read out of the mirror's 6-13 GB archives (HTTP range requests).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); DIR=${EUROC_DIR:-$ROOT/work/data}; mkdir -p "$DIR"
HF=https://huggingface.co/datasets/GlowBond/EuRoC_MAV_Dataset/resolve/main
GT=https://raw.githubusercontent.com/rpng/open_vins/master/ov_data/euroc_mav
for s in "$@"; do
  case $s in MH_*) z=machine_hall;; V1_*) z=vicon_room1;; V2_*) z=vicon_room2;; *) echo "unknown $s"; exit 2;; esac
  [ -s "$DIR/$s.txt" ] || curl -fL -o "$DIR/$s.txt" "$GT/$s.txt"
  if [ ! -d "$DIR/${s}_ros2" ]; then
    [ -f "$DIR/$s.bag" ] || { python3 "$ROOT/scripts/remote_zip.py" get "$HF/$z.zip" "$z/$s/$s.bag" "$DIR/$s.part"; mv "$DIR/$s.part" "$DIR/$s.bag"; }
    "${ROSBAGS_CONVERT:-$ROOT/work/venv/bin/rosbags-convert}" --src "$DIR/$s.bag" --dst "$DIR/${s}_ros2"
  fi
done
