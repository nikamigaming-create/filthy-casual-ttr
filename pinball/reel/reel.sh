#!/bin/bash
# Draws the whole reel in turns of 20 minutes beside the games, then cuts it. It goes on where it stopped.
cd "$(dirname "$0")/.." || exit 1
order="zero plunger bumpers flipper coaster dinky fight strip glide score vault away around ending"
for turn in $(seq 12); do
    left=""
    for shot in $order; do [ -f "art/reel/$shot.mp4" ] || left="$left $shot"; done
    [ -z "$left" ] && break
    HOW=film bash reel/draw.sh $left
    python reel/cut.py shots
done
python reel/cut.py film build/Astr0sFunhouse-Blender-reel.mp4
