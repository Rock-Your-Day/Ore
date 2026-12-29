import sys
def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000; a = []; x = 2463534242
    for _ in range(n): x ^= x << 13 & 0xffffffff; x ^= x >> 17; x ^= x << 5 & 0xffffffff; a.append(x)
    a.sort(); s = 0
    for v in a: s = (s * 31 + v) & 0xffffff
    print(a[0], a[n // 2], a[-1], s)
main()
