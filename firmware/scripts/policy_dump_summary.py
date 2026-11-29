"""policy dump 기록을 2초 구간으로 요약 (pitch, 바퀴 속도, duty, 상한 도달 %, 누적 이동).

사용: python3 policy_dump_summary.py <dump.txt> [scale%, 기본 50]
바퀴 반지름 37.5 mm(실측 지름 75 mm), dump 간격 50 ms.
세션 23부터 dump 끝에 cmd_v·cmd_y 두 열이 붙는다 (11열). 있으면 구간 평균 cmd 도 찍는다.
"""
import sys, math
rows = []
for line in open(sys.argv[1]):
    p = line.split()
    if len(p) in (9, 11):
        try:
            rows.append([float(x) for x in p])
        except ValueError:
            pass
scale = float(sys.argv[2]) if len(sys.argv) > 2 else 50.0
R = 0.0375  # wheel radius m
dt = 0.05
print(f"rows {len(rows)}, {rows[0][0]/1000:.2f} ~ {rows[-1][0]/1000:.2f} s")
seg = 2.0
t0 = rows[0][0]
pos = 0.0
has_cmd = len(rows[0]) == 11
print("   t(s)  pitch_avg  |pitch|max  vel_avg   |duty|avg  duty_avg  sat%   pos(m)" + ("  cmd_v  cmd_y  dvel" if has_cmd else ""))
i = 0
while i < len(rows):
    j = i
    while j < len(rows) and rows[j][0] < rows[i][0] + seg * 1000:
        j += 1
    s = rows[i:j]
    n = len(s)
    pa = sum(r[1] for r in s) / n
    pm = max(abs(r[1]) for r in s)
    va = sum((r[3] + r[4]) / 2 for r in s) / n
    da = sum((abs(r[7]) + abs(r[8])) / 2 for r in s) / n
    ds = sum((r[7] + r[8]) / 2 for r in s) / n
    sat = sum(1 for r in s if abs(r[7]) >= scale - 0.5 or abs(r[8]) >= scale - 0.5) / n * 100
    pos += sum((r[3] + r[4]) / 2 for r in s) * dt * R
    extra = ""
    if has_cmd:
        # dvel = (오른쪽 - 왼쪽) 바퀴 속도 평균 [rad/s] : 회전 방향 (+ = 왼쪽으로 돎)
        cv = sum(r[9] for r in s) / n
        cy = sum(r[10] for r in s) / n
        dv = sum(r[4] - r[3] for r in s) / n
        extra = f"  {cv:+5.2f}  {cy:+5.2f}  {dv:+5.2f}"
    print(f"{s[0][0]/1000:7.2f}  {pa:+8.3f}  {pm:8.3f}  {va:+7.2f}  {da:8.1f}  {ds:+8.1f}  {sat:5.0f}  {pos:+6.2f}" + extra)
    i = j
print("last 10 rows:")
for r in rows[-10:]:
    print("  ", " ".join(f"{x:8.3f}" if k else f"{x:7.0f}" for k, x in enumerate(r)))
