#!/bin/bash
# [HOW=stills|pair|film] still.sh [shot...]: runs film.py beside whatever game is running
cd "$(dirname "$0")/.." || exit 1
bash D:/code/OpenNV/local/bench/lane2.sh 1 20 "D:/SteamLibrary/steamapps/common/Blender/blender.exe" -b --factory-startup -P reel/film.py -- "${HOW:-stills}" "$@" > art/reel/still.log 2>&1
