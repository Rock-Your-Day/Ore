"""The same products through OpenBLAS, as shipped with NumPy. Prints size and billion operations per second."""
import time, numpy as np
for n, r in ((64, 200), (100, 100), (256, 40), (512, 12), (1000, 4), (2000, 2)):
    i = np.arange(n * n); a = ((i * 7) % 13 - 6).astype("f4").reshape(n, n); b = ((i * 5) % 11 - 5).astype("f4").reshape(n, n); c = np.zeros((n, n), "f4"); best = 9e9
    for _ in range(r): t = time.perf_counter_ns(); np.matmul(a, b, out=c); best = min(best, time.perf_counter_ns() - t)
    print(n, round(2 * n**3 / best, 1))
