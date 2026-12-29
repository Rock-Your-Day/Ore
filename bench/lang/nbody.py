import sys
from math import sqrt
SUN = 39.47841760435743; DAYS = 365.24
class Body:
    __slots__ = ("x", "y", "z", "vx", "vy", "vz", "mass")
    def __init__(self, x, y, z, vx, vy, vz, mass):
        self.x, self.y, self.z = x, y, z
        self.vx, self.vy, self.vz, self.mass = vx * DAYS, vy * DAYS, vz * DAYS, mass * SUN
def energy(b):
    e = 0.0
    for i, p in enumerate(b):
        e += 0.5 * p.mass * (p.vx * p.vx + p.vy * p.vy + p.vz * p.vz)
        for q in b[i + 1:]:
            dx = p.x - q.x; dy = p.y - q.y; dz = p.z - q.z
            e -= p.mass * q.mass / sqrt(dx * dx + dy * dy + dz * dz)
    return e
def advance(b, pairs, dt, steps):
    for _ in range(steps):
        for p, q in pairs:
            dx = p.x - q.x; dy = p.y - q.y; dz = p.z - q.z
            d = dx * dx + dy * dy + dz * dz; mag = dt / (d * sqrt(d))
            mi = p.mass * mag; mj = q.mass * mag
            p.vx -= dx * mj; p.vy -= dy * mj; p.vz -= dz * mj
            q.vx += dx * mi; q.vy += dy * mi; q.vz += dz * mi
        for p in b: p.x += dt * p.vx; p.y += dt * p.vy; p.z += dt * p.vz
def main():
    b = [
        Body(0, 0, 0, 0, 0, 0, 1),
        Body(4.84143144246472090, -1.16032004402742839, -0.103622044471123109, 0.00166007664274403694, 0.00769901118419740425, -0.0000690460016972063023, 0.000954791938424326609),
        Body(8.34336671824457987, 4.12479856412430479, -0.403523417114321381, -0.00276742510726411188, 0.00499852801234917238, 0.0000230417297573763929, 0.000285885980666130812),
        Body(12.8943695621391310, -15.1111514016986312, -0.223307578892655734, 0.00296460137564761618, 0.00237847173959480950, -0.0000296589568540237556, 0.0000436624404335156298),
        Body(15.3796971148509165, -25.9193146099879641, 0.179258772950371181, 0.00268067772490389322, 0.00162824170038242295, -0.0000951592254519715870, 0.0000515138902046611451),
    ]
    px = sum(p.vx * p.mass for p in b); py = sum(p.vy * p.mass for p in b); pz = sum(p.vz * p.mass for p in b)
    b[0].vx = -px / SUN; b[0].vy = -py / SUN; b[0].vz = -pz / SUN
    print(f"{energy(b):.9f}")
    advance(b, [(b[i], b[j]) for i in range(5) for j in range(i + 1, 5)], 0.01, int(sys.argv[1]) if len(sys.argv) > 1 else 1000)
    print(f"{energy(b):.9f}")
main()
