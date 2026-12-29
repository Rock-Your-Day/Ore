import sys, multiprocessing, os
from itertools import repeat
def steps(cx, cy):
    x = y = 0.0
    for k in range(100):
        a = x * x; b = y * y
        if a + b > 4.0: return k
        y = 2.0 * x * y + cy; x = a - b + cx
    return 100
def line(i, n): return sum([steps(j * 3 / n - 2, i * 2 / n - 1) for j in range(n)])
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    with multiprocessing.Pool(os.cpu_count()) as p: print(sum(p.starmap(line, zip(range(n), repeat(n)), chunksize=4)))
