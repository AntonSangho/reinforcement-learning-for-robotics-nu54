"""
NU54 (session 28): simulate the real `policy mtest` (wheels in the air) so the MJCF motor can be matched to it.
Chassis pinned every step. Step duty 20 / 40 % (ctrl = duty / 60) and a 1.4 s ramp to 30 %.
Prints steady speed, 1st-order time constant (fit like fit_mtest.py), and the duty where rotation starts.
Real (session 28): steady 3.6 / 7.65 rad/s, tau 16~30 ms, start about 5 % duty.
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics /opt/rl-env/bin/python sim_mtest.py [mjcf] [damping armature frictionloss]
"""
import math, sys
import mujoco
import numpy as np

path = sys.argv[1] if len(sys.argv) > 1 else "/workspace/nu54/FreeCAD/nu54/nu54.xml"
m = mujoco.MjModel.from_xml_path(path)
if len(sys.argv) >= 5:
    for jn in ("left_wheel_joint", "right_wheel_joint"):
        j = m.joint(jn); a = j.dofadr[0]
        m.dof_damping[a], m.dof_armature[a], m.dof_frictionloss[a] = [float(x) for x in sys.argv[2:5]]
d = mujoco.MjData(m)
wl = m.joint("left_wheel_joint"); a_l = wl.dofadr[0]; q_l = wl.qposadr[0]
dt = m.opt.timestep


def run(duty_fn, T=1.5, pre=0.1):
    mujoco.mj_resetData(m, d)
    q0 = d.qpos[:7].copy()
    ts, ps = [], []
    n = int((T + pre) / dt)
    for i in range(n):
        t = i * dt - pre
        c = duty_fn(t) / 60.0 if t >= 0 else 0.0
        d.ctrl[:] = c
        mujoco.mj_step(m, d)
        d.qpos[:7] = q0; d.qvel[:6] = 0
        ts.append(t); ps.append(d.qpos[q_l])
    ts = np.array(ts); ps = np.array(ps)
    k = ts >= 0
    return ts[k], ps[k] - ps[k][0]


def fit(t, p):
    sgn = 1 if p[-1] >= 0 else -1
    p = p * sgn
    j = np.searchsorted(t, t[-1] - 0.3)
    v = (p[-1] - p[j]) / (t[-1] - t[j]); best = None
    for tau_ms in range(2, 120, 1):
        tau = tau_ms / 1000.0
        pred = v * (t - tau * (1 - np.exp(-t / tau)))
        e = float(np.sum((p - pred) ** 2))
        if best is None or e < best[0]: best = (e, tau_ms)
    return v * sgn, best[1]


for duty in (20, 40):
    t, p = run(lambda x, du=duty: du)
    v, tau = fit(t, p)
    print(f"step {duty} %: steady {v:.2f} rad/s, tau {tau} ms")
t, p = run(lambda x: 30.0 * x / 1.4, T=1.4)
vel = np.gradient(p, t)
k = next((i for i in range(len(t) - 5) if all(vel[i:i + 5] > 0.4)), None)
print("ramp: sustained rotation from duty", round(30.0 * t[k] / 1.4, 1) if k is not None else "none", "%")
