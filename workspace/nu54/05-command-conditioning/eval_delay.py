"""
NU54 (session 28): does a longer action delay reproduce the real ~10 Hz oscillation in simulation?
Fixed action delay k steps (5 ms each), command 0, mean action, encoder wheel velocity, no other noise.
Reports fall time, rate sd, actor-output sd and the dominant frequency of the actor output (every step).
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics /opt/rl-env/bin/python eval_delay.py <model> [...]
Env: NU54_DELAYS ("0,1,2,3,4,6,8"), NU54_EVAL_SECS (default 12), NU54_EVAL_OFFSET (rad)
"""
import os, sys
import numpy as np, torch
sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import eval_cmd_tracking as E

DELAYS = [int(x) for x in os.environ.get("NU54_DELAYS", "0,1,2,3,4,6,8").split(",")]
SECS = float(os.environ.get("NU54_EVAL_SECS", 12))
OFF = float(os.environ.get("NU54_EVAL_OFFSET", 0.0))


def run(actor, env, k, seed=0):
    env.reset(seed=seed)
    env._cmd_vel, env._cmd_yaw = 0.0, 0.0
    env._pitch_offset = OFF
    env.dr.pitch_offset_max_rad = 1e-9 if OFF != 0.0 else 0.0
    env._action_delay = k
    env._action_buffer = [np.zeros(2) for _ in range(k)]
    obs = env._get_obs()
    dt = env.model.opt.timestep
    acts, rates, fall = [], [], None
    for i in range(int(SECS / dt)):
        with torch.no_grad():
            a = actor(torch.as_tensor(obs[None], dtype=torch.float32))[0].numpy()
        obs, _, term, _, _ = env.step(np.clip(a, -1, 1))
        acts.append(float((a[0] + a[1]) / 2)); rates.append(float(obs[1]))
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
    for path in sys.argv[1:]:
        actor = E.load_actor(path)
        print(f"\n== {path}  offset {OFF:+.2f}")
        print(" delay steps (ms) | rate sd | act sd | peak Hz | result")
        for k in DELAYS:
            fall, rs, asd, hz = run(actor, env, k)
            print(f"   {k:2d} ({k*5:3d} ms)   | {rs:6.2f}  | {asd:5.2f}  | {hz:5.1f}   | {'OK' if fall is None else f'fell {fall:.1f} s'}")
    env.close()


if __name__ == "__main__":
    main()
