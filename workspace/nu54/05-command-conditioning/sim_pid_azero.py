"""
NU54 (session 32, Issue #13): firmware PID mode + auto zero (`policy pid`, `policy azero`) in simulation.

Same controller as firmware policy.c pidForward() + auto zero:
  az  += -rate * w * dt            [deg]  (w = mean wheel velocity obs, rad/s), clipped to +/- AZ_MAX
  th   = pitch_obs - az * pi/180
  u    = kp*th + ki*int(th) + kd*rate + kx*x + kv*w   (both wheels), clipped to [-1, 1]
Question: does a plain PD that falls with a pitch offset (IMU zero error) survive when auto zero is on,
and is the sign right (a wrong sign should make it worse)?

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python sim_pid_azero.py

Environment:
  NU54_EVAL_SECS  seconds per episode (default 30)
  NU54_SEEDS      seeds (default 3)
  NU54_SMALL      1 = small zero errors (+/-0.01~0.03 rad) and higher gains
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import compare_pd_rl as cmp  # noqa: E402

DT = 0.005
AZ_MAX = float(os.environ.get("NU54_AZ_MAX", 10.0))

CONDITIONS_WIDE = [
    ("none",          0.0,  1.0,  0.0),
    ("push 0.5 N",    0.5,  1.0,  0.0),
    ("offset -0.05",  0.0,  1.0, -0.05),
    ("offset +0.05",  0.0,  1.0, +0.05),
    ("offset -0.1",   0.0,  1.0, -0.1),
    ("offset +0.1",   0.0,  1.0, +0.1),
]
# small zero errors (0.6 / 1.1 / 1.7 deg): what `policy offset cal` should leave
CONDITIONS_SMALL = [
    ("offset -0.01",  0.0,  1.0, -0.01),
    ("offset +0.01",  0.0,  1.0, +0.01),
    ("offset -0.02",  0.0,  1.0, -0.02),
    ("offset +0.02",  0.0,  1.0, +0.02),
    ("offset -0.03",  0.0,  1.0, -0.03),
    ("offset +0.03",  0.0,  1.0, +0.03),
]
CONDITIONS = CONDITIONS_SMALL if os.environ.get("NU54_SMALL") == "1" else CONDITIONS_WIDE


def pid_azero(kp, kd, ki=0.0, kx=0.0, kv=0.0, rate=0.0, imax=0.5):
    """Stateful controller; compare_pd_rl.run() creates a new env per episode, so reset on step 0."""
    st = {"integ": 0.0, "az": 0.0, "x": 0.0, "n": 0}

    def act(obs):
        if st["n"] == 0:
            st.update(integ=0.0, az=0.0, x=0.0)
        w = 0.5 * (obs[2] + obs[3])
        st["x"] += w * DT
        if rate > 0.0 or rate < 0.0:
            st["az"] = float(np.clip(st["az"] - rate * w * DT, -AZ_MAX, AZ_MAX))
        th = obs[0] - math.radians(st["az"])
        lim = imax / ki if ki > 0 else 0.0
        st["integ"] = float(np.clip(st["integ"] + th * DT, -lim, lim))
        u = kp * th + ki * st["integ"] + kd * obs[1] + kx * st["x"] + kv * w
        st["n"] += 1
        u = float(np.clip(u, -1.0, 1.0))
        return np.array([u, u], dtype=np.float32)

    def reset():
        st["n"] = 0

    return act, reset


def main():
    secs = cmp.SECS
    ctrls = [
        ("PD 25/1",                 dict(kp=25, kd=1)),
        ("PD 25/1 az 0.05",         dict(kp=25, kd=1, rate=0.05)),
        ("PD 25/1 az 0.1",          dict(kp=25, kd=1, rate=0.1)),
        ("PD 25/1 az 0.2",          dict(kp=25, kd=1, rate=0.2)),
        ("PD 25/1 az 0.5",          dict(kp=25, kd=1, rate=0.5)),
        ("PD 25/1 az -0.1 (wrong)", dict(kp=25, kd=1, rate=-0.1)),
        ("PD 25/1 kx 0.044",        dict(kp=25, kd=1, kx=25 * 0.1 * math.pi / 180)),   # = az 0.1
        ("PD 25/1 az0.1 kv0.03",    dict(kp=25, kd=1, rate=0.1, kv=0.03)),
        ("PID 25/10/1",             dict(kp=25, kd=1, ki=10)),
    ]
    if os.environ.get("NU54_SMALL") == "1":
        ctrls = [
            ("PD 25/1",           dict(kp=25, kd=1)),
            ("PD 25/1 az 0.2",    dict(kp=25, kd=1, rate=0.2)),
            ("PD 25/1 az 0.5",    dict(kp=25, kd=1, rate=0.5)),
            ("PD 50/1",           dict(kp=50, kd=1)),
            ("PD 50/1 az 0.2",    dict(kp=50, kd=1, rate=0.2)),
            ("PD 50/1 az 0.5",    dict(kp=50, kd=1, rate=0.5)),
            ("PD 50/1 az 1",      dict(kp=50, kd=1, rate=1.0)),
        ]
    print(f"# {secs:g} s, {len(cmp.SEEDS)} seeds, AZ_MAX {AZ_MAX:g} deg. rate = deg per wheel rad. "
          f"pitch° = max true |pitch|, drift = max distance, v = last 5 s mean velocity")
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
