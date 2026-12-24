#!/usr/bin/env bash
# Fetch, patch and build VINS-Fusion for ROS 2, and create the Python environment for the evaluation.
set -eo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
COMMIT=0cdd0224b210ec40fdd951eca8a1973c18a7dc26
SRC=$ROOT/work/ws/src/vins_fusion_ros2
mkdir -p "$ROOT/work/ws/src"
if [ ! -d "$SRC" ]; then
  git clone https://github.com/yangfuyuan/vins_fusion_ros2 "$SRC"
  git -C "$SRC" checkout -q $COMMIT
  git -C "$SRC" apply "$ROOT/patches/vins_fusion_ros2_jazzy_ceres22.patch"
fi
[ -x "$ROOT/work/venv/bin/evo_ape" ] || {
  python3 -m venv --system-site-packages "$ROOT/work/venv"
  "$ROOT/work/venv/bin/python" -m pip install -r "$ROOT/requirements.txt"
}
source /opt/ros/jazzy/setup.bash
cd "$ROOT/work/ws" && colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release
