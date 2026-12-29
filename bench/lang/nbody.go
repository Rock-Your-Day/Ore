package main

import ("fmt"; "math"; "os"; "strconv")

type Body struct { x, y, z, vx, vy, vz, mass float64 }
const SUN = 39.47841760435743
const DAYS = 365.24
func argument(other int) int { if len(os.Args) > 1 { if n, err := strconv.Atoi(os.Args[1]); err == nil { return n } }; return other }

func body(x, y, z, vx, vy, vz, mass float64) Body { return Body{x, y, z, vx * DAYS, vy * DAYS, vz * DAYS, mass * SUN} }
func energy(b []Body) float64 {
	e := 0.0
	for i := range b {
		e += 0.5 * b[i].mass * (b[i].vx*b[i].vx + b[i].vy*b[i].vy + b[i].vz*b[i].vz)
		for j := i + 1; j < len(b); j++ {
			dx, dy, dz := b[i].x-b[j].x, b[i].y-b[j].y, b[i].z-b[j].z
			e -= b[i].mass * b[j].mass / math.Sqrt(dx*dx+dy*dy+dz*dz)
		}
	}
	return e
}
func advance(b []Body, dt float64) {
	for i := range b {
		p := &b[i]
		for j := i + 1; j < len(b); j++ {
			q := &b[j]
			dx, dy, dz := p.x-q.x, p.y-q.y, p.z-q.z
			d := dx*dx + dy*dy + dz*dz
			mag := dt / (d * math.Sqrt(d))
			mi, mj := p.mass*mag, q.mass*mag
			p.vx -= dx * mj; p.vy -= dy * mj; p.vz -= dz * mj
			q.vx += dx * mi; q.vy += dy * mi; q.vz += dz * mi
		}
	}
	for i := range b { p := &b[i]; p.x += dt * p.vx; p.y += dt * p.vy; p.z += dt * p.vz }
}
func main() {
	b := []Body{
		body(0, 0, 0, 0, 0, 0, 1),
		body(4.84143144246472090, -1.16032004402742839, -0.103622044471123109, 0.00166007664274403694, 0.00769901118419740425, -0.0000690460016972063023, 0.000954791938424326609),
		body(8.34336671824457987, 4.12479856412430479, -0.403523417114321381, -0.00276742510726411188, 0.00499852801234917238, 0.0000230417297573763929, 0.000285885980666130812),
		body(12.8943695621391310, -15.1111514016986312, -0.223307578892655734, 0.00296460137564761618, 0.00237847173959480950, -0.0000296589568540237556, 0.0000436624404335156298),
		body(15.3796971148509165, -25.9193146099879641, 0.179258772950371181, 0.00268067772490389322, 0.00162824170038242295, -0.0000951592254519715870, 0.0000515138902046611451),
	}
	px, py, pz := 0.0, 0.0, 0.0
	for _, p := range b { px += p.vx * p.mass; py += p.vy * p.mass; pz += p.vz * p.mass }
	b[0].vx = -px / SUN; b[0].vy = -py / SUN; b[0].vz = -pz / SUN
	fmt.Printf("%.9f\n", energy(b))
	for i := argument(1000); i > 0; i-- { advance(b, 0.01) }
	fmt.Printf("%.9f\n", energy(b))
}
