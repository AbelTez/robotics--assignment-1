#!/usr/bin/env bash
# Run a sequence with RViz on a virtual display and record that display to MP4.
#   scripts/record_rviz.sh SEQUENCE MODE OUT.mp4 [run_vins.sh options]
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd); SEQ=$1; MODE=$2; OUT=$3; shift 3
D=:97
Xvfb $D -screen 0 1600x900x24 >/dev/null 2>&1 & X=$!
sleep 1
export DISPLAY=$D QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1; unset WAYLAND_DISPLAY
ffmpeg -y -loglevel error -f x11grab -framerate 15 -video_size 1600x900 -i $D \
  -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p "$OUT" </dev/null & F=$!
trap 'kill -INT $F 2>/dev/null; wait $F 2>/dev/null; kill $X 2>/dev/null' EXIT
"$ROOT/scripts/run_vins.sh" "$SEQ" "$MODE" -t "${MODE}_rviz" --rviz "$@"
