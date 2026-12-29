import sys
from math import sqrt
def times(v):
    r = range(len(v)); return [sum([x / ((i + j) * (i + j + 1) // 2 + i + 1) for j, x in enumerate(v)]) for i in r]
def turned(v):
    r = range(len(v)); return [sum([x / ((i + j) * (i + j + 1) // 2 + j + 1) for j, x in enumerate(v)]) for i in r]
def main():
    u = [1.0] * (int(sys.argv[1]) if len(sys.argv) > 1 else 100)
    for _ in range(10): v = turned(times(u)); u = turned(times(v))
    print(f"{sqrt(sum(x * y for x, y in zip(u, v)) / sum(y * y for y in v)):.9f}")
main()
