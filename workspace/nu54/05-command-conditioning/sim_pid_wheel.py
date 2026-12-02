"""
NU54 (session 32, Issue #13): which `policy pid wheel <kx> <kv>` keeps the real-robot PID gains
(kp 15, ki 15, kd 0.1~0.3, no 10 Hz shaking below kd ~0.25) from running away?

Same controller as firmware pidForward(): u = kp*th + ki*int(th) + kd*rate + kx*x + kv*w,
x = mean wheel angle since RUN start [rad], w = mean wheel velocity obs [rad/s]. Positive kx/kv
(lean back by speeding up further) is the stabilizing sign for this non-minimum-phase plant.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python sim_pid_wheel.py
"""

import compare_pd_rl as cmp
from sim_pid_azero import pid_azero

CONDITIONS = [
    ("none",          0.0, 1.0,  0.0),
    ("offset -0.03",  0.0, 1.0, -0.03),
    ("offset +0.03",  0.0, 1.0, +0.03),
    ("push 0.5 N",    0.5, 1.0,  0.0),
]


def main():
    ctrls = []
    for kd in (0.1, 0.2):
        for kv in (0.0, 0.1, 0.2, 0.4):
            for kx in (0.0, 0.02, 0.05):
                ctrls.append((f"15/15/{kd} x{kx} v{kv}", dict(kp=15, ki=15, kd=kd, kx=kx, kv=kv)))
    print(f"# {cmp.SECS:g} s, {len(cmp.SEEDS)} seeds")
    print(cmp.HEADER)
    for name, kw in ctrls:
        for cond, push_n, mass, off in CONDITIONS:
            res = []
            for s in cmp.SEEDS:
                act, reset = pid_azero(**kw)
                reset()
                res.append(cmp.run(act, push_n, mass, off, s))
            print(cmp.summarize(name, cond, res), flush=True)
        print()


if __name__ == "__main__":
    main()
