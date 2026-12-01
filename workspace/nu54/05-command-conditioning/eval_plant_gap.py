"""
NU54 (session 28): which missing plant effect reproduces the real ~10 Hz oscillation (real: rate sd 0.82 rad/s,
actor-output sd 0.37, peak 9.5 Hz)?  Applies to the policy's action before env.step:
  lag  : first-order lag with time constant tau ms  (a_f += (a - a_f) * dt/tau)
  dead : motor deadband, |a| < d -> 0 (d in ctrl units; duty = d * 60 %)
  both with fixed extra delay `k` steps.   Command 0, offset 0, 12 s, mean action.
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics /opt/rl-env/bin/python eval_plant_gap.py <model>
"""
import sys
import numpy as np, torch
sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import eval_cmd_tracking as E

SECS = 12.0


def run(actor, env, tau_ms=0.0, dead=0.0, k=1, seed=0):
    env.reset(seed=seed)
    env._cmd_vel, env._cmd_yaw = 0.0, 0.0
    env._action_delay = k
    env._action_buffer = [np.zeros(2) for _ in range(k)]
    obs = env._get_obs()
    dt = env.model.opt.timestep
    af = np.zeros(2)
    acts, rates, fall = [], [], None
    for i in range(int(SECS / dt)):
        with torch.no_grad():
            a = actor(torch.as_tensor(obs[None], dtype=torch.float32))[0].numpy()
        a = np.clip(a, -1, 1)
        acts.append(float((a[0] + a[1]) / 2))
        u = a.copy()
        if tau_ms > 0:
            af = af + (a - af) * (dt * 1000.0 / tau_ms)
            u = af.copy()
        if dead > 0:
            u = np.where(np.abs(u) < dead, 0.0, np.sign(u) * (np.abs(u) - dead) / (1 - dead) * 1.0 + 0.0 * u)
            u = np.where(np.abs(u) < 1e-9, 0.0, u)
        obs, _, term, _, _ = env.step(u)
        rates.append(float(obs[1]))
        if term:
            fall = (i + 1) * dt
            break
    h = len(acts) // 2
    x = np.array(acts[h:]); r = np.array(rates[h:])
    if len(x) < 100:
        return fall, float("nan"), float("nan"), float("nan")
    f = np.fft.rfftfreq(len(x), dt); P = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(len(x)))) ** 2
    return fall, float(r.std()), float(x.std()), float(f[1:][np.argmax(P[1:])])


def main():
    env = E.make_env()
    actor = E.load_actor(sys.argv[1])
    print("real: rate sd 0.82, act sd 0.37, peak 9.5 Hz\n case                     | rate sd | act sd | peak Hz | result")
    cases = [("tau 0", dict())]
    cases += [(f"lag tau {t} ms", dict(tau_ms=t)) for t in (10, 20, 30, 50, 80)]
    cases += [(f"deadband {d} (duty {d*60:.0f}%)", dict(dead=d)) for d in (0.05, 0.1, 0.15, 0.2, 0.3)]
    cases += [(f"lag 30 + dead {d}", dict(tau_ms=30, dead=d)) for d in (0.1, 0.2)]
    cases += [(f"delay 4 + lag 30 + dead 0.15", dict(k=4, tau_ms=30, dead=0.15))]
    for name, kw in cases:
        fall, rs, asd, hz = run(actor, env, **kw)
        print(f" {name:24} | {rs:6.2f}  | {asd:5.2f}  | {hz:5.1f}   | {'OK' if fall is None else f'fell {fall:.1f} s'}")
    env.close()


if __name__ == "__main__":
    main()
