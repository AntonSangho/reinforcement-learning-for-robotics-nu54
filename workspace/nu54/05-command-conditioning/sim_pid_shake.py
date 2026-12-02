"""
NU54 (session 33, Issue #13): can the simulator reproduce the real ~10 Hz shaking of the PID mode?

Real (session 32, same firmware PID u = kp*th + ki*int(th) + kd*rate + kx*x + kv*w):
  kp 15, ki 15, kd 0.02 / 0.05 / 0.1 / 0.2  -> no shaking  (6~13 Hz band rate rms 0.01~0.09 rad/s)
  kp 15, ki 15, kd 0.3 / 0.5                -> 10~12 Hz    (0.84~1.19)
  kp 25, ki 15, kd 0.05                     -> no shaking  (0.04~0.14)
  + wheel 0.05 0.07, kd 0.2 (E3, P2comp)    -> 8~10 Hz     (0.23~0.60)
Session 28 found no 10 Hz with the RL policy in sim. Here we add, one at a time, the delays the real
robot has and the sim does not, and look for the kd 0.2 / 0.3 boundary.

  imu  k : pitch and pitch rate seen by the controller are k steps (5 ms each) old
  act  k : the motor command is applied k steps late (env action buffer)
The wheel velocity is already the firmware's 20 ms encoder average (compare_pd_rl.make_env).

Metric = the real one: 0.5 s windows (100 steps), rms of the 6~13 Hz part of pitch_rate
(FFT of the mean-removed window), median over the windows from 1 s on. Peak Hz = largest bin there.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python sim_pid_shake.py real       # the metric on the real fdump files
  ... sim_pid_shake.py sweep                             # kd x delay table (sim)

Environment:
  NU54_MJCF        model (default nu54.xml; nu54_motor.xml = motor fitted to the real mtest)
  NU54_EVAL_SECS   seconds per run (default 8)
  NU54_SEEDS       seeds (default 2)
"""

import glob
import math
import os
import sys

import numpy as np

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import compare_pd_rl as cmp  # noqa: E402

DT = 0.005
WIN = 100                       # 0.5 s
BAND = (6.0, 13.0)
SECS = float(os.environ.get("NU54_EVAL_SECS", 8))
SEEDS = list(range(int(os.environ.get("NU54_SEEDS", 2))))
MJCF = os.environ.get("NU54_MJCF", cmp.MJCF_PATH)
REAL_DIR = "/workspace/nu54/05-command-conditioning/results/real"
# plant changes applied after the env is built: wheel-dof armature (None = MJCF value),
# chassis inertia scale, motor gear (torque) scale
PLANT = {"arm": None, "inertia": 1.0, "gear": 1.0}


def new_env():
    env = cmp.make_env(0.0) if MJCF == cmp.MJCF_PATH else make_env_mjcf()
    m = env.model
    for dof in (env._left_wheel_dof_idx, env._right_wheel_dof_idx):
        if PLANT["arm"] is not None:
            m.dof_armature[dof] = PLANT["arm"]
    m.body_inertia[env._chassis_id] *= PLANT["inertia"]
    for aid in (env.left_motor_id, env.right_motor_id):
        m.actuator_gear[aid, 0] *= PLANT["gear"]
    return env


def band_rms(x, dt=DT):
    """rms of the BAND part of one window (Parseval on the one-sided FFT), and the peak frequency."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, dt)
    k = (f >= BAND[0]) & (f <= BAND[1])
    p = 2.0 * np.abs(X[k]) ** 2 / n ** 2
    peak = float(f[k][np.argmax(p)]) if p.size else float("nan")
    return math.sqrt(float(p.sum())), peak


def windows(rate, start=0):
    out = []
    for i in range(start, len(rate) - WIN + 1, WIN):
        out.append(band_rms(rate[i:i + WIN]))
    return out


# ---------------------------------------------------------------- real

def read_fast(path):
    rows = []
    with open(path) as fh:
        for line in fh:
            p = line.split()
            if len(p) == 9 and p[0].isdigit():
                rows.append([float(v) for v in p])
    a = np.array(rows)
    return a[:, 1] / 1000.0, a[:, 2] / 1000.0, a[:, 3] / 1000.0     # pitch rad, rate rad/s, act


def real():
    print("# real fdump (last 2 s of each RUN): 6~13 Hz band rate rms per 0.5 s window @ peak Hz")
    for path in sorted(glob.glob(f"{REAL_DIR}/2026-12-02_run*_fast*.txt")):
        try:
            pitch, rate, act = read_fast(path)
        except Exception as e:      # noqa: BLE001
            print(os.path.basename(path), "skip", e)
            continue
        w = windows(rate)
        txt = "  ".join(f"{r:.2f}@{hz:.0f}" for r, hz in w)
        print(f"{os.path.basename(path)[11:-4]:34s} rate sd {rate.std():5.2f} | {txt}")


# ---------------------------------------------------------------- sim

def pid(kp, ki, kd, kx=0.0, kv=0.0, imax=0.5):
    """firmware pidForward(): integrator clipped so |ki*int| <= imax, output clipped to [-1, 1]."""
    st = {"integ": 0.0, "x": 0.0}

    def act(obs):
        w = 0.5 * (obs[2] + obs[3])
        st["x"] += w * DT
        lim = imax / ki if ki > 0 else 0.0
        st["integ"] = float(np.clip(st["integ"] + obs[0] * DT, -lim, lim))
        u = kp * obs[0] + ki * st["integ"] + kd * obs[1] + kx * st["x"] + kv * w
        u = float(np.clip(u, -1.0, 1.0))
        return np.array([u, u], dtype=np.float32)
    return act


def run(ctrl, imu_k=0, act_k=0, seed=0):
    env = new_env()
    env.reset(seed=seed)
    if act_k > 0:
        env._action_delay = act_k
        env._action_buffer = [np.zeros(2) for _ in range(act_k)]
    obs = env._get_obs()
    hist = [obs.copy() for _ in range(imu_k + 1)]
    rates, sat, fall = [], 0, None
    n = int(SECS / DT)
    for i in range(n):
        seen = obs.copy()
        seen[0:2] = hist[0][0:2]                 # IMU k steps old, wheels current
        a = ctrl(seen)
        sat += abs(a[0]) >= 0.999
        obs, _, term, _, _ = env.step(a)
        hist.append(obs.copy())
        del hist[:-(imu_k + 1)]
        rates.append(float(obs[1]))
        if term:
            fall = (i + 1) * DT
            break
    env.close()
    w = windows(np.array(rates), start=int(1.0 / DT))
    if not w:
        return fall, float("nan"), float("nan"), sat / max(1, len(rates))
    r = np.array([x[0] for x in w]); hz = np.array([x[1] for x in w])
    return fall, float(np.median(r)), float(np.median(hz)), sat / len(rates)


def make_env_mjcf():
    from balance_bot_env_cmd import BalanceBotEnv, DomainRandomConfig
    dr = DomainRandomConfig(wheel_vel_encoder=True, wheel_vel_avg_steps=4)
    return BalanceBotEnv(mjcf_path=MJCF, domain_rand=dr, vel_max=0.25, yaw_max=1.0, max_steps=10**9)


def sweep():
    ctrls = []
    for kd in (0.02, 0.1, 0.2, 0.25, 0.3, 0.5):
        ctrls.append((f"15 15 {kd:g}", dict(kp=15, ki=15, kd=kd)))
    ctrls.append(("25 15 0.05", dict(kp=25, ki=15, kd=0.05)))
    ctrls.append(("15 15 0.2 +w", dict(kp=15, ki=15, kd=0.2, kx=0.05, kv=0.07)))
    delays = [("none", 0, 0), ("imu 1", 1, 0), ("imu 2", 2, 0), ("imu 4", 4, 0), ("imu 6", 6, 0),
              ("imu 8", 8, 0), ("act 2", 0, 2), ("act 4", 0, 4), ("imu 2 act 2", 2, 2)]
    if os.environ.get("NU54_DELAYS"):          # "imu:act,imu:act,..."
        delays = []
        for d in os.environ["NU54_DELAYS"].split(","):
            ik, ak = (int(v) for v in d.split(":"))
            delays.append((f"imu {ik} act {ak}", ik, ak))
    if os.environ.get("NU54_PLANT"):           # "armature,inertia_scale,gear_scale"
        arm, inertia, gear = (float(v) for v in os.environ["NU54_PLANT"].split(","))
        PLANT.update(arm=arm, inertia=inertia, gear=gear)
    print(f"# {os.path.basename(MJCF)}, plant {PLANT}, {SECS:g} s, seeds {SEEDS}. 1 step = 5 ms. "
          f"cell = band rms (rad/s) @ peak Hz, F = fell (time), * = saturated > 20 % of steps")
    print(f"{'gains':14s} | " + " | ".join(f"{d[0]:>12s}" for d in delays))
    for name, kw in ctrls:
        cells = []
        for _, ik, ak in delays:
            res = [run(pid(**kw), ik, ak, s) for s in SEEDS]
            rms = np.nanmedian([r[1] for r in res])
            hz = np.nanmedian([r[2] for r in res])
            falls = [r[0] for r in res if r[0] is not None]
            satf = max(r[3] for r in res)
            if falls and len(falls) == len(res) and min(falls) < 1.5:
                cell = f"F{min(falls):.1f}s"
            else:
                cell = f"{rms:.2f}@{hz:.0f}" + ("*" if satf > 0.2 else "") + (f" F{min(falls):.0f}" if falls else "")
            cells.append(f"{cell:>12s}")
        print(f"{name:14s} | " + " | ".join(cells), flush=True)


# ---------------------------------------------------------------- gear backlash

def make_backlash_xml(play_deg, base=cmp.MJCF_PATH, solref=None):
    """
    MJCF variant with gearbox backlash: chassis -> hub (motor side: actuator, encoder, back-EMF damping,
    friction, reflected rotor inertia = the original wheel joint) -> wheel (free within +/- play/2).
    The encoder (jointpos/jointvel on the hub joint) does not see the play, like the motor-shaft encoder.
    The joint limit is soft (MuJoCo default solref 0.02 s unless given) = gear teeth compliance.
    """
    import re
    with open(base) as fh:
        xml = fh.read()
    xml = xml.replace('meshdir="meshes"', f'meshdir="{os.path.dirname(base)}/meshes"')
    h = math.radians(play_deg) / 2.0
    sr = f' solreflimit="{solref[0]} {solref[1]}"' if solref else ""
    for side in ("left", "right"):
        pat = re.compile(r'(<body name="wheel_%s" pos="([^"]+)">)(.*?)(<joint name="%s_wheel_joint".*?/>)(.*?</body>)'
                         % (side, side), re.S)
        m = pat.search(xml)
        assert m, side
        hub = (f'<body name="hub_{side}" pos="{m.group(2)}">\n'
               f'        {m.group(4)}\n'
               f'        <inertial pos="0 0 0" mass="0.005" diaginertia="1e-6 1e-6 1e-6"/>\n'
               f'        <body name="wheel_{side}" pos="0 0 0">\n'
               f'        <joint name="{side}_gear_joint" type="hinge" axis="0 1 0" limited="true" '
               f'range="{-h:.6f} {h:.6f}" damping="1e-4"{sr}/>'
               f'{m.group(5)}\n      </body>')
        xml = xml[:m.start()] + hub + xml[m.end():]
    tag = f"{play_deg:g}" + (f"_{solref[0]:g}" if solref else "")
    path = f"/tmp/nu54_backlash_{tag}.xml"
    with open(path, "w") as fh:
        fh.write(xml)
    return path


def backlash():
    """kd x gear play, no extra delay and imu 1 step (about what the real IMU has)."""
    global MJCF
    plays = [float(v) for v in os.environ.get("NU54_PLAY_DEG", "0,0.5,1,2,3").split(",")]
    ctrls = [(f"15 15 {kd:g}", dict(kp=15, ki=15, kd=kd)) for kd in (0.02, 0.1, 0.2, 0.25, 0.3, 0.5)]
    ctrls.append(("25 15 0.05", dict(kp=25, ki=15, kd=0.05)))
    ctrls.append(("15 15 0.2 +w", dict(kp=15, ki=15, kd=0.2, kx=0.05, kv=0.07)))
    cols = [(p, ik) for p in plays for ik in (0, 1)]
    print(f"# gear backlash (total play, output side), {SECS:g} s, seeds {SEEDS}. "
          f"cell = band rms (rad/s) @ peak Hz, F = fell, * = saturated > 20 %")
    print(f"{'gains':14s} | " + " | ".join(f"{f'play {p:g} imu {ik}':>15s}" for p, ik in cols))
    paths = {p: (cmp.MJCF_PATH if p == 0 else make_backlash_xml(p)) for p in plays}
    for name, kw in ctrls:
        cells = []
        for p, ik in cols:
            MJCF = paths[p]
            res = [run(pid(**kw), ik, 0, s) for s in SEEDS]
            rms = np.nanmedian([r[1] for r in res]); hz = np.nanmedian([r[2] for r in res])
            falls = [r[0] for r in res if r[0] is not None]
            satf = max(r[3] for r in res)
            if falls and len(falls) == len(res) and min(falls) < 1.5:
                cell = f"F{min(falls):.1f}s"
            else:
                cell = f"{rms:.2f}@{hz:.0f}" + ("*" if satf > 0.2 else "") + (f" F{min(falls):.0f}" if falls else "")
            cells.append(f"{cell:>15s}")
        print(f"{name:14s} | " + " | ".join(cells), flush=True)


# ---------------------------------------------------------------- plant at 6~13 Hz

def ratio_at(u, y, f, dt=DT):
    """complex y/u at frequency f (single-bin DFT over the whole record, Hann window)."""
    n = len(u)
    t = np.arange(n) * dt
    w = np.hanning(n)
    e = np.exp(-2j * math.pi * f * t)
    U = np.sum(w * (u - np.mean(u)) * e)
    Y = np.sum(w * (y - np.mean(y)) * e)
    return Y / U, abs(U) * 2 / np.sum(w)


def plant_real():
    """act -> pitch_rate at the act peak (6~13 Hz). Closed-loop records, so this is G only if the
    oscillation is driven by the loop itself (limit cycle), which is the case we care about."""
    print("# real: G = rate/act at the act peak in 6~13 Hz (whole 2 s fdump). |G| rad/s per ctrl, phase deg")
    for path in sorted(glob.glob(f"{REAL_DIR}/2026-12-02_run*_fast*.txt")):
        pitch, rate, act = read_fast(path)
        f = np.fft.rfftfreq(len(act), DT)
        A = np.abs(np.fft.rfft((act - act.mean()) * np.hanning(len(act))))
        k = (f >= BAND[0]) & (f <= BAND[1])
        fp = float(f[k][np.argmax(A[k])])
        g, ua = ratio_at(act, rate, fp)
        print(f"{os.path.basename(path)[11:-4]:34s} f {fp:5.1f} Hz  act amp {ua:4.2f}  "
              f"|G| {abs(g):5.2f}  phase {math.degrees(np.angle(g)):+6.0f}")


def plant_sim():
    """Stable PID (15 15 0.1 + wheel) holding the robot, plus a sine on the motor command.
    G = rate/u at the sine frequency, u = the command actually applied."""
    global MJCF
    amp = float(os.environ.get("NU54_SINE_AMP", 0.3))
    models = [("nu54.xml", cmp.MJCF_PATH),
              ("nu54_motor.xml", "/workspace/nu54/FreeCAD/nu54/nu54_motor.xml"),
              ("play 2 deg", make_backlash_xml(2))]
    print(f"# sim: sine amp {amp} on top of PID 15 15 0.1 + wheel 0.05 0.07, 2~8 s. |G| rad/s per ctrl, phase deg")
    for mname, path in models:
        MJCF = path
        for fz in (6, 8, 10, 11, 12):
            base = pid(15, 15, 0.1, 0.05, 0.07)
            us, ys = [], []
            env = new_env()
            obs, _ = env.reset(seed=0)
            fell = None
            for i in range(int(8.0 / DT)):
                a = base(obs)
                u = float(np.clip(a[0] + amp * math.sin(2 * math.pi * fz * i * DT), -1, 1))
                obs, _, term, _, _ = env.step(np.array([u, u], dtype=np.float32))
                if i * DT >= 2.0:
                    us.append(u); ys.append(float(obs[1]))
                if term:
                    fell = i * DT
                    break
            env.close()
            if len(us) < 200:
                print(f"{mname:15s} {fz:3d} Hz  fell {fell}")
                continue
            g, ua = ratio_at(np.array(us), np.array(ys), fz)
            print(f"{mname:15s} {fz:3d} Hz  |G| {abs(g):5.2f}  phase {math.degrees(np.angle(g)):+6.0f}"
                  + (f"  fell {fell:.1f}" if fell else ""), flush=True)


def sine_g(fz, amp=0.3, secs=8.0):
    """G = rate/u at fz on the current MJCF + PLANT (stable PID 15 15 0.1 + wheel holds the robot)."""
    base = pid(15, 15, 0.1, 0.05, 0.07)
    us, ys = [], []
    env = new_env()
    obs, _ = env.reset(seed=0)
    for i in range(int(secs / DT)):
        a = base(obs)
        u = float(np.clip(a[0] + amp * math.sin(2 * math.pi * fz * i * DT), -1, 1))
        obs, _, term, _, _ = env.step(np.array([u, u], dtype=np.float32))
        if i * DT >= 2.0:
            us.append(u); ys.append(float(obs[1]))
        if term:
            break
    env.close()
    if len(us) < 200:
        return None
    return ratio_at(np.array(us), np.array(ys), fz)[0]


def fit():
    """Which plant change gives the real G at 10~11 Hz (|G| 2.0~2.4, phase +14~+50 deg)?
    Base nu54_motor.xml (motor fitted to the real mtest). Delay is added later (phase only)."""
    global MJCF
    MJCF = "/workspace/nu54/FreeCAD/nu54/nu54_motor.xml"
    print("# base nu54_motor.xml (armature 3.2e-4). G at 10 / 11 Hz: |G| phase. "
          "Real: |G| 2.0~2.4, phase +14~+50 (needs ~60~90 deg of extra lag = 15~20 ms at 11 Hz)")
    for arm in (3.2e-4, 1.6e-4, 0.8e-4):
        for inertia in (1.0, 0.7, 0.5):
            for gear in (1.0, 1.3):
                PLANT.update(arm=arm, inertia=inertia, gear=gear)
                cells = []
                for fz in (10, 11):
                    g = sine_g(fz)
                    cells.append("fell" if g is None else f"{abs(g):4.2f} {math.degrees(np.angle(g)):+4.0f}")
                print(f"arm {arm:.1e} inertia x{inertia:<3g} gear x{gear:<3g} | " + " | ".join(cells), flush=True)
    PLANT.update(arm=None, inertia=1.0, gear=1.0)


if __name__ == "__main__":
    {"real": real, "sweep": sweep, "backlash": backlash,
     "plant_real": plant_real, "plant_sim": plant_sim, "fit": fit}[sys.argv[1] if len(sys.argv) > 1 else "sweep"]()
