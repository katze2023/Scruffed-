#!/usr/bin/env bash
# Compiles the game against the Unity stand-in, dumps the scene and plays a ten-minute simulation.
# Needs Mono (mcs and mono) and the two skeleton files, which make_cat.py and make_owner.py write when given a path.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SCRUFFED_ROOT="$(cd "$here/../.." && pwd)"
game="$SCRUFFED_ROOT/Assets/Scruffed"
mkdir -p "$here/out"
cp "$here"/skeleton*.txt "$here/out/"
cd "$here/out"
# Once with the old input manager and once with the Input System package
for define in "" "-d:ENABLE_INPUT_SYSTEM"; do
    mcs -nowarn:0649,0414,0169,0108,0219,0660,0661 -langversion:7.2 $define -out:game.exe "$here"/*.cs "$game"/Scripts/*.cs "$game"/Editor/*.cs
done
SIM=1 mono game.exe
