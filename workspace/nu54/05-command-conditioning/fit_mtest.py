"""실물 계단 응답을 1차 지연(지연 + 시간상수)으로 맞춤: 위치(틱) 곡선 pos(t)=v*(t-d-tau*(1-exp(-(t-d)/tau))). 순수 파이썬."""
import sys, math
TICK = 2 * math.pi / 1496.0
for f in sys.argv[1:]:
    rows = [[int(x) for x in l.split()] for l in open(f) if len(l.split()) == 5 and l.split()[0].isdigit()]
    for name, ci in (('A', 2), ('B', 3)):
        t = [(r[1] - rows[50][1]) / 1e6 for r in rows[50:]]
        c = [(r[ci] - rows[50][ci]) * TICK for r in rows[50:]]
        sgn = 1 if c[-1] >= 0 else -1
        c = [x * sgn for x in c]
        best = None
        for d_ms in range(0, 31, 2):
            for tau_ms in range(2, 80, 2):
                d = d_ms / 1000.0; tau = tau_ms / 1000.0
                # v from last 0.3 s slope
                n = len(t); j = next(i for i in range(n) if t[i] >= t[-1] - 0.3)
                v = (c[-1] - c[j]) / (t[-1] - t[j])
                err = 0.0
                for ti, ci_ in zip(t, c):
                    x = ti - d
                    p = v * (x - tau * (1 - math.exp(-x / tau))) if x > 0 else 0.0
                    err += (ci_ - p) ** 2
                if best is None or err < best[0]:
                    best = (err, d_ms, tau_ms, v)
        print(f'{f.split("/")[-1][:28]:28} {name}: steady {best[3]:.2f} rad/s, delay {best[1]} ms, tau {best[2]} ms, rms {math.sqrt(best[0]/len(t))*1000:.1f} mrad')
