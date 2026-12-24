#!/usr/bin/env bash
# Run VINS-Fusion on one EuRoC sequence and store the estimate.
#
#   scripts/run_vins.sh SEQUENCE MODE [-t TAG] [-r RATE] [-s START_OFFSET_S] [--rviz] [key=value ...]
#
#   SEQUENCE  e.g. MH_01_easy         MODE  mono_imu | stereo_imu | stereo
#   key=value overrides one parameter of config/euroc/MODE.yaml (e.g. max_cnt=50)
set -eo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SEQ=$1; MODE=$2; shift 2
TAG=$MODE; RATE=1.0; START=0; RVIZ=0; OVR=()
while [ $# -gt 0 ]; do case $1 in
  -t) TAG=$2; shift 2;; -r) RATE=$2; shift 2;; -s) START=$2; shift 2;; --rviz) RVIZ=1; shift;;
  *=*) OVR+=("$1"); shift;; *) echo "unknown argument $1" >&2; exit 2;; esac; done
WS=${VINS_WS:-$ROOT/work/ws}; BAG=${EUROC_DIR:-$ROOT/work/data}/${SEQ}_ros2
OUT=$ROOT/results/$SEQ/$TAG; mkdir -p "$OUT"
cp "$ROOT"/config/euroc/cam?_mei.yaml "$OUT/"; CFG=$OUT/config.yaml
cp "$ROOT/config/euroc/$MODE.yaml" "$CFG"
for kv in "${OVR[@]}"; do
  grep -q "^${kv%%=*}:" "$CFG" || { echo "no parameter ${kv%%=*}" >&2; exit 2; }
  sed -i "s|^${kv%%=*}:.*|${kv%%=*}: ${kv#*=}   # overridden|" "$CFG"
done
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_DOMAIN_ID=${ROS_DOMAIN_ID:-42}
# One run per ROS domain: a second bag or estimator on the same topics corrupts both results.
exec 9> "/tmp/vins_run_domain_$ROS_DOMAIN_ID.lock"
flock -w 20 9 || { echo "another run uses ROS_DOMAIN_ID=$ROS_DOMAIN_ID; stop it or choose another ID" >&2; exit 3; }
PIDS=()
cleanup() { kill -INT "${PIDS[@]}" 2>/dev/null || true; sleep 1; kill "${PIDS[@]}" 2>/dev/null || true; }
trap cleanup EXIT
NODE=$WS/install/vins_fusion_ros2/lib/vins_fusion_ros2/vins_fusion_ros2_node
/usr/bin/time -v -o "$OUT/time.txt" "$NODE" --ros-args -p config_file:="$CFG" -p use_sim_time:=true > "$OUT/node.log" 2>&1 & PIDS+=($!)
/usr/bin/python3 "$ROOT/scripts/record_odometry.py" "$OUT" & REC=$!; PIDS+=($REC)
if [ $RVIZ = 1 ]; then
  /usr/bin/python3 "$ROOT/scripts/ground_truth_path.py" "${EUROC_DIR:-$ROOT/work/data}/$SEQ.txt" & PIDS+=($!)
  rviz2 -d "$ROOT/config/vins.rviz" --ros-args -p use_sim_time:=true >/dev/null 2>&1 & PIDS+=($!); sleep 4
fi
sleep 2
ros2 bag play "$BAG" --clock 100 --rate "$RATE" --start-offset "$START" --disable-keyboard-controls > "$OUT/play.log" 2>&1
sleep 2
pkill -INT -P "${PIDS[0]}" 2>/dev/null || true   # the node itself, so that time(1) reports
kill -INT $REC; wait $REC || true
wait "${PIDS[0]}" 2>/dev/null || true
trap - EXIT; [ ${#PIDS[@]} -gt 2 ] && kill "${PIDS[@]:2}" 2>/dev/null || true
rm -f "$OUT"/cam?_mei.yaml
echo "$OUT: $(wc -l < "$OUT/estimate.tum") poses"
