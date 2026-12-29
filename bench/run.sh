#!/bin/sh
# Runs every benchmark next to its C baselines: on one core, then on all of them. Best of 3.
# Usage: bench/run.sh [WEIGHTS]
cd "$(dirname "$0")/.." || exit 1
t=$(mktemp -d); ore=tools/ore; w=${1:-lm/model.bin}; n=$(nproc)
$ore build -o $t/mm lib/linalg.ore bench/matmul.ore
$ore build -o $t/mi lib/amx.ore bench/matmul_i8.ore
$ore build -p "$w" -o $t/lm lib/math.ore lib/linalg.ore lm/model.ore lm/infer.ore bench/lm.ore
for c in gcc clang; do
  $c -O3 -march=native -ffast-math -DNAIVE -o $t/mm_plain_$c bench/matmul.c
  $c -O3 -march=native -ffast-math -mprefer-vector-width=512 -w -o $t/mm_expert_$c bench/matmul.c
  $c -O3 -march=native -DNAIVE -o $t/mi_plain_$c bench/matmul_i8.c 2>/dev/null
  $c -O3 -march=native -o $t/mi_expert_$c bench/matmul_i8.c 2>/dev/null
  $c -O3 -march=native -ffast-math -o $t/lm_$c bench/lm.c -lm
done
gcc -O3 -march=native -ffast-math -mprefer-vector-width=512 -fopenmp -DROWS=48 -o $t/mm_omp bench/matmul.c
head() { echo "$1"; printf '%-24s%9s%9s%9s%9s%9s%9s\n' size 64 100 256 512 1000 2000; }
row() { printf '%-24s' "$1"; shift; for i in 1 2 3; do "$@"; done | awk '{ if (!($1 in b)) o[++k] = $1; if ($2 > b[$1]) b[$1] = $2 } END { for (i = 1; i <= k; i++) printf "%9s", b[o[i]]; print "" }'; }
one="taskset -c 0"
head "f32 matrix multiply, billion operations per second, ONE core"
row Ore $one $t/mm
row "OpenBLAS" env OPENBLAS_NUM_THREADS=1 $one python3 bench/openblas.py
for v in expert plain; do for c in gcc clang; do row "C $v, $c" $one $t/mm_${v}_$c; done; done
head "f32 matrix multiply, billion operations per second, $n cores"
row Ore $t/mm
row "OpenBLAS" env OPENBLAS_NUM_THREADS=$n python3 bench/openblas.py
row "C expert, gcc, OpenMP" $t/mm_omp
head "8-bit integer matrix multiply with AMX, ONE core"
row Ore $one $t/mi
for v in expert plain; do for c in gcc clang; do row "C $v, $c" $one $t/mi_${v}_$c; done; done
head "8-bit integer matrix multiply with AMX, $n cores"
row Ore $t/mi
echo "language model, tokens per second, one core, three runs"
for i in 1 2 3; do echo "Ore $($one $t/lm | cut -d' ' -f1)   gcc $($one $t/lm_gcc "$w" | cut -d' ' -f1)   clang $($one $t/lm_clang "$w" | cut -d' ' -f1)"; done
rm -r "$t"
