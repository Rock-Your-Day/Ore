import sys
def grow(depth): return (grow(depth - 1), grow(depth - 1)) if depth else None
def count(t): return 1 + count(t[0]) + count(t[1]) if t else 1
def main():
    deep = int(sys.argv[1]) if len(sys.argv) > 1 else 10; lasting = grow(deep)
    for d in range(4, deep + 1, 4):
        times = 1 << (deep - d + 4); print(times, d, sum(count(grow(d)) for _ in range(times)))
    print(count(lasting))
main()
