import sys
K = [0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]
M = 0xffffffff
def block(h, p):
    w = [int.from_bytes(p[i:i + 4]) for i in range(0, 64, 4)]
    for i in range(16, 64):
        a = w[i - 15]; b = w[i - 2]
        a = (a >> 7 | a << 25) ^ (a >> 18 | a << 14) ^ a >> 3; b = (b >> 17 | b << 15) ^ (b >> 19 | b << 13) ^ b >> 10
        w.append(w[i - 16] + (a & M) + w[i - 7] + (b & M) & M)
    a, b, c, d, e, f, g, k = h
    for x, y in zip(K, w):
        t = k + (((e >> 6 | e << 26) ^ (e >> 11 | e << 21) ^ (e >> 25 | e << 7)) & M) + (e & f ^ ~e & g) + x + y
        u = (((a >> 2 | a << 30) ^ (a >> 13 | a << 19) ^ (a >> 22 | a << 10)) & M) + (a & b ^ a & c ^ b & c)
        k = g; g = f; f = e; e = d + t & M; d = c; c = b; b = a; a = t + u & M
    return [x + y & M for x, y in zip(h, (a, b, c, d, e, f, g, k))]
def main():
    h = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000; d = bytes([(i * 7 + (i >> 8)) & 255 for i in range(n)]) + b"\x80"
    d += bytes(-(n + 9) % 64) + (n * 8).to_bytes(8)
    for at in range(0, len(d), 64): h = block(h, d[at:at + 64])
    print("".join(f"{x:08x}" for x in h))
main()
