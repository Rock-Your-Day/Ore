import sys
def run(n):
    p = list(range(n)); count = [0] * n; most = check = turn = 0; r = n
    while True:
        while r != 1: count[r - 1] = r; r -= 1
        q = p[:]; flips = 0; k = q[0]
        while k: q[:k + 1] = q[k::-1]; flips += 1; k = q[0]
        if flips > most: most = flips
        check += -flips if turn & 1 else flips
        while True:
            if r == n: return check, most
            p.insert(r, p.pop(0)); count[r] -= 1
            if count[r] > 0: break
            r += 1
        turn += 1
print(*run(int(sys.argv[1]) if len(sys.argv) > 1 else 7))
