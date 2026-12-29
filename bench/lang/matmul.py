import sys
def product(a, b, n):
    c = []
    for line in a:
        o = [0.0] * n
        for x, y in zip(line, b): o = [p + x * q for p, q in zip(o, y)]
        c.append(o)
    return c
def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    a = [[float(i * j % 7) for j in range(n)] for i in range(n)]; b = [[float((i + j) % 5) for j in range(n)] for i in range(n)]
    c = product(a, b, n); print(f"{sum(map(sum, c)):.1f} {c[-1][-1]:.1f}")
main()
