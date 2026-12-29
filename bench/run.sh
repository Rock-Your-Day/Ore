#!/bin/sh
# Runs every benchmark next to its C baselines. Usage: bench/run.sh [WEIGHTS]
cd "$(dirname "$0")/.." || exit 1
t=$(mktemp -d); ore=tools/ore; w=${1:-lm/model.bin}
$ore build -o $t/mm lib/linalg.ore bench/matmul.ore
$ore build -o $t/mi lib/amx.ore bench/matmul_i8.ore
$ore build -p "$w" -o $t/lm lib/math.ore lib/linalg.ore lm/model.ore lm/infer.ore bench/lm.ore
for c in gcc clang; do
  $c -O3 -march=native -ffast-math -DNAIVE -o $t/mm_plain_$c bench/matmul.c
  $c -O3 -march=native -ffast-math -mprefer-vector-width=512 -o $t/mm_expert_$c bench/matmul.c
  $c -O3 -march=native -DNAIVE -o $t/mi_plain_$c bench/matmul_i8.c 2>/dev/null
  $c -O3 -march=native -o $t/mi_expert_$c bench/matmul_i8.c 2>/dev/null
  $c -O3 -march=native -ffast-math -o $t/lm_$c bench/lm.c -lm
done
row() { printf '%-22s' "$1"; shift; "$@" | awk '{ printf "%9s", $2 } END { print "" }'; }
for k in mm mi; do
  [ $k = mm ] && echo "f32 matrix multiply, billion operations per second (one core)" || echo "8-bit integer matrix multiply with AMX, billion operations per second (one core)"
  printf '%-22s%9s%9s%9s%9s%9s%9s\n' size 64 100 256 512 1000 2000
  row Ore $t/$k
  for v in expert plain; do for c in gcc clang; do row "C $v, $c" $t/${k}_${v}_$c; done; done
done
echo "language model, tokens per second, three runs"
for i in 1 2 3; do echo "Ore $($t/lm | cut -d' ' -f1)   gcc $($t/lm_gcc "$w" | cut -d' ' -f1)   clang $($t/lm_clang "$w" | cut -d' ' -f1)"; done
rm -r "$t"
