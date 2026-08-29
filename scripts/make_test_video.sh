#!/bin/bash
set -euo pipefail

ffmpeg -y \
  -f lavfi -i "testsrc2=size=640x360:rate=25:duration=5" \
  -f lavfi -i "color=c=blue:size=640x360:rate=25:duration=4" \
  -f lavfi -i "testsrc2=size=640x360:rate=25:duration=6" \
  -f lavfi -i "testsrc=size=640x360:rate=25:duration=7" \
  -f lavfi -i "color=c=green:size=640x360:rate=25:duration=3" \
  -f lavfi -i "color=c=black:size=640x360:rate=25:duration=1" \
  -filter_complex "[0:v][5:v][1:v][5:v][2:v][5:v][3:v][5:v][4:v]concat=n=9:v=1:a=0[v]" \
  -map "[v]" -c:v libx264 -pix_fmt yuv420p -r 25 \
  /tmp/padel-test.mp4

echo "generated /tmp/padel-test.mp4"