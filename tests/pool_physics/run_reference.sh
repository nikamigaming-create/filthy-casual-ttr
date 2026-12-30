#!/bin/sh
# From the checkout root in WSL. All compiler output stays in the reference folder.
set -eu
cd "$(dirname "$0")/../../work/release-audit/poolvr-ref"
test "$(git rev-parse FETCH_HEAD)" = af1b7415daadc21a227372f3ca403244a3ab4e74
export PVR="$PWD" PYTHONDONTWRITEBYTECODE=1
lib="$PVR/local/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$lib:$lib/blas:$lib/lapack"
export PYTHONPATH="$PVR:$PVR/py:$PVR/local/usr/lib/python3/dist-packages"
export TMPDIR="$PVR" PYOPENGL_PLATFORM=egl OPENBLAS_NUM_THREADS=1
case "${1:-}" in
build)
    for stem in collisions poly_solvers
    do
        "$PVR/local/usr/bin/x86_64-linux-gnu-gfortran-13" \
            -B"$PVR/local/usr/libexec/gcc/x86_64-linux-gnu/13/" \
            -fPIC -O2 -c "$PVR/poolvr/physics/$stem.f90" -o "$PVR/$stem.o"
        ld -shared -o "$PVR/poolvr/physics/_$stem.so" "$PVR/$stem.o" \
            -L"$lib" -l:libgfortran.so.5 -l:libquadmath.so.0
    done
    cd ../../..
    python3 -B tests/pool_vr_strokes.py "$PVR/control.json"
    python3 -B tests/pool_reference.py "$PVR/reference.json"
    python3 -B tests/pool_reference.py "$PVR/saloon.json" --saloon
    ;;
replay)
    cd ../../..
    python3 -B tests/pool_controller_replay.py replay "${2:?supply the live recording label}"
    python3 -B tests/pool_contact_replay.py "$2"
    ;;
*)
    echo 'Use build, or replay LABEL' >&2
    exit 2
    ;;
esac
