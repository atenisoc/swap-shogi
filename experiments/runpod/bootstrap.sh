#!/usr/bin/env bash
# Run the 30-first-move Pie Shogi experiment on a fresh Linux CPU machine (e.g. a RunPod CPU pod).
# Usage: bash bootstrap.sh [N_PER_MOVE=1000] [NODES=30000]
# Results: /work/out/pie_firstmove_pod.jsonl, then served on port 8888 (and progress.txt).
set -uo pipefail
N=${1:-1000}; NODES=${2:-30000}
W=/work; mkdir -p $W/out; cd $W
nohup python3 -m http.server 8888 --directory $W/out >/dev/null 2>&1 &
( while sleep 30; do cp /b.log $W/out/b.log.txt 2>/dev/null; done ) &
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq git g++ make python3 python3-pip curl >/dev/null
[ -d swap-shogi ] || git clone -q https://github.com/atenisoc/swap-shogi
[ -d YaneuraOu ] || { git clone -q https://github.com/yaneurao/YaneuraOu; git -C YaneuraOu checkout -q c779cd8; }
if [ ! -x yo ]; then
  (cd YaneuraOu/source && make -j"$(nproc)" COMPILER=g++ TARGET_CPU=AVX2 YANEURAOU_EDITION=YANEURAOU_ENGINE_NNUE >/dev/null 2>&1)
  cp YaneuraOu/source/YaneuraOu-by-gcc yo
fi
if [ ! -f eval/nn.bin ]; then
  mkdir -p eval
  curl -sL -o eval/s5.cpp.gz https://github.com/mizar/YaneuraOu/releases/download/resource/suisho5_20211123.halfkp.nnue.cpp.gz
  python3 swap-shogi/tools/extract_nn_from_cpp.py eval/s5.cpp.gz eval/nn.bin
fi
echo "ac493583e40fd03d5143ce72eae79002  eval/nn.bin" | md5sum -c
pip install -q --break-system-packages cshogi 2>/dev/null || pip install -q cshogi
MOVES=$(python3 - <<'PY'
import cshogi; b=cshogi.Board(); print(",".join(cshogi.move_to_usi(m) for m in b.legal_moves))
PY
)
WORKERS=$(nproc)
echo "start $(date -u) N=$N NODES=$NODES WORKERS=$WORKERS moves=$(echo $MOVES | tr ',' '\n' | wc -l)" > out/progress.txt
( while sleep 60; do echo "$(date -u) games=$(wc -l < out/pie_firstmove_pod.jsonl 2>/dev/null || echo 0)" >> out/progress.txt; done ) &
timeout 20h python3 swap-shogi/experiments/run_pie_firstmove.py ./yo eval out/pie_firstmove_pod.jsonl "$MOVES" "$N" "$WORKERS" "$NODES"
echo "done $(date -u)" >> out/progress.txt
# keep serving results for 3 hours, then stop this pod so it does not keep billing
sleep 3h
command -v runpodctl >/dev/null && [ -n "${RUNPOD_POD_ID:-}" ] && runpodctl stop pod "$RUNPOD_POD_ID"
sleep infinity
