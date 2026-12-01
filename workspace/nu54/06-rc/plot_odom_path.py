"""Plot the wheel-odometry path of a policy dump (Part 6 RC runs, session 26).

usage: plot_odom_path.py <dump.txt> [out.png]
Integrates (vel_l, vel_r) at 50 ms with the robot's wheel radius and track width.
Slip and lifting the robot are not detected, so the path is an estimate.
"""
import math
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R, W, DT = 0.0375, 0.245, 0.05   # wheel radius (75 mm wheel), track width, dump interval

src = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else re.sub(r"\.txt$", "", src) + "_path.png"
rows = [list(map(float, p)) for p in (l.split() for l in open(src))
        if len(p) == 11 and re.match(r"^\d+$", p[0])]

x = y = th = 0.0
X, Y, C = [0.0], [0.0], [0.0]
for t, pitch, rate, vl, vr, rl, rr, dl, dr, cv, cy in rows:
    v, w = (vl + vr) / 2 * R, (vr - vl) * R / W
    x += v * math.cos(th) * DT
    y += v * math.sin(th) * DT
    th += w * DT
    X.append(x); Y.append(y); C.append(cy)

fig, ax = plt.subplots(figsize=(6, 4.2))
for i in range(1, len(X)):
    ax.plot(X[i - 1:i + 1], Y[i - 1:i + 1], lw=2,
            color="#d9822b" if abs(C[i]) > 0.05 else "#2b6cb0")
ax.plot(0, 0, "ko")
ax.annotate("start", (0, 0), textcoords="offset points", xytext=(6, -14))
for t in range(10, int(len(rows) * DT) + 1, 10):
    i = int(t / DT)
    ax.plot(X[i], Y[i], "k.", ms=5)
    ax.annotate(f"{t}s", (X[i], Y[i]), textcoords="offset points", xytext=(4, 4), fontsize=8)
ax.set_aspect("equal")
ax.grid(alpha=0.3)
ax.set_xlabel("x (m)")
ax.set_ylabel("y (m)")
ax.set_title(f"{src.split('/')[-1]}: wheel-odometry path, {len(rows) * DT:.1f} s\n"
             "blue = yaw cmd 0, orange = yaw cmd != 0")
fig.tight_layout()
fig.savefig(out, dpi=120)
print(f"saved {out}, end ({x:+.2f}, {y:+.2f}) m, {math.hypot(x, y):.2f} m from start")
