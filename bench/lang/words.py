import sys
from collections import Counter
m = Counter(sys.stdin.buffer.read().split())
for w, n in sorted(m.items(), key=lambda e: (-e[1], e[0]))[:20]: print(w.decode(), n)
