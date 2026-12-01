"""모터 계단·램프 응답 분석 (policy mtest 출력). 사용: python3 analyze_mtest.py <file> ...  (순수 파이썬)"""
import sys, math
TICK_RAD = 2 * math.pi / 1496.0
for f in sys.argv[1:]:
    rows = []
    for l in open(f):
        p = l.split()
        if len(p) == 5 and p[0].isdigit():
            rows.append([int(x) for x in p])
    hdr = [l.strip() for l in open(f) if l.startswith('mtest')]
    print('\n==', f.split('/')[-1], hdr[0] if hdr else '', len(rows), 'rows')
    t = [r[1] / 1000.0 for r in rows]          # ms
    t0 = t[50]
    d = [r[4] / 10.0 for r in rows]            # duty %
    for name, ci in (('A(left)', 2), ('B(right)', 3)):
        c = [r[ci] for r in rows]
        base = c[0]
        n = [x - base for x in c]
        def vel(i, w=10):                      # rad/s over w samples (~20 ms)
            j = max(0, i - w)
            return (n[i] - n[j]) * TICK_RAD / ((t[i] - t[j]) / 1000.0) if t[i] > t[j] else 0.0
        end = len(rows) - 1
        sign = 1 if d[-1] >= 0 else -1
        # first motion after action start
        first = next((i for i in range(50, len(rows)) if abs(n[i] - n[50]) >= 1), None)
        v_end = vel(end, 150)
        print(f' {name}: ticks total {n[end]-n[50]:+d}, first tick after start: ' + (f'{t[first]-t0:.0f} ms (duty then {d[first]:+.1f} %)' if first else 'none'))
        if 'ramp' in hdr[0]:
            # duty at which speed first exceeds 0.4 rad/s sustained (5 consecutive 20 ms windows)
            k = next((i for i in range(60, len(rows) - 5) if all(abs(vel(i + m)) >= 0.4 and (vel(i + m) * sign > 0) for m in range(5))), None)
            print(f'   sustained rotation (>=0.4 rad/s) from {t[k]-t0:.0f} ms, duty {d[k]:+.1f} %' if k else '   no sustained rotation')
        else:
            tail = [vel(i, 20) for i in range(end - 100, end)]
            v_ss = sum(tail) / len(tail)
            tgt = [i for i in range(50, len(rows)) if abs(vel(i, 20)) >= 0.632 * abs(v_ss)]
            t10 = next((i for i in range(50, len(rows)) if abs(vel(i, 20)) >= 0.1 * abs(v_ss)), None)
            print(f'   steady speed {v_ss:+.2f} rad/s ({v_ss*0.0375*100:+.1f} cm/s), ' +
                  (f'10 % at {t[t10]-t0:.0f} ms, ' if t10 else '') + (f'63 % at {t[tgt[0]]-t0:.0f} ms' if tgt else '63 % not reached'))
