"""
NU54 (session 28): outer wheel-speed PI loop around the command-conditioned policy (sel 5), in simulation.

The loop only uses what the firmware has: the encoder wheel velocity observation (20 ms average).
  v_meas = R_WHEEL * mean(wheel_vel_l, wheel_vel_r)   (low-passed)
  cmd    = clip(Kff * v_target + Kp * err + I, -1, 1),  I += Ki * err * dt  (clamped, anti-windup)
It runs every 20 ms and writes env._cmd_vel. Mode "open" sends cmd = v_target / VEL_AUTH instead (no loop).

Per (offset, target) it reports mean speed over the second half, fall time, and vibration metrics
sampled every 10 steps (50 ms, like policy dump): act_sd, flips, pitch_sd.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python eval_cmd_pi.py <model.cleanrl_model>
Environment: NU54_KP, NU54_KI, NU54_KFF (defaults 3, 3, 0), NU54_EVAL_SECS (default 20),
             NU54_OFFSETS ("-0.1,0,0.1"), NU54_TARGETS (cm/s, "0,2,4,6,-2,-4,-6"), NU54_MODE (pi|open)
"""
import math
import os
import sys

import numpy as np
import torch

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import eval_cmd_tracking as E  # noqa: E402

R_WHEEL = 0.0375
KP = float(os.environ.get("NU54_KP", 3.0))
KI = float(os.environ.get("NU54_KI", 3.0))
KFF = float(os.environ.get("NU54_KFF", 0.0))
SECS = float(os.environ.get("NU54_EVAL_SECS", 20))
OFFSETS = [float(x) for x in os.environ.get("NU54_OFFSETS", "-0.1,0,0.1").split(",")]
TARGETS = [float(x) / 100 for x in os.environ.get("NU54_TARGETS", "0,2,4,6,-2,-4,-6").split(",")]
MODE = os.environ.get("NU54_MODE", "pi")
VEL_AUTH = 0.08          # m/s per unit cmd (open loop mapping), real robot about 0.07
DT_CTRL = 0.02


def run(actor, env, v_t, offset, seed=0):
    env.reset(seed=seed)
    env._cmd_vel, env._cmd_yaw = 0.0, 0.0
    env._pitch_offset = offset
    env.dr.pitch_offset_max_rad = 1e-9 if offset != 0.0 else 0.0
    obs = env._get_obs()
    dt = env.model.opt.timestep
    n = int(SECS / dt)
    every = int(DT_CTRL / dt)
    integ, vf, cmd = 0.0, 0.0, 0.0
    vels, acts, pits, cmds = [], [], [], []
    fall = None
    for k in range(n):
        if k % every == 0:
            vm = R_WHEEL * 0.5 * (obs[2] + obs[3])
            vf += 0.3 * (vm - vf)
            if MODE == "pi":
                err = v_t - vf
                integ = float(np.clip(integ + KI * err * DT_CTRL, -1.0, 1.0))
                cmd = float(np.clip(KFF * v_t / VEL_AUTH + KP * err + integ, -1.0, 1.0))
            else:
                cmd = float(np.clip(v_t / VEL_AUTH, -1.0, 1.0))
            env._cmd_vel = cmd
        with torch.no_grad():
            a = actor(torch.as_tensor(obs[None], dtype=torch.float32))[0].numpy()
        obs, _, term, _, _ = env.step(np.clip(a, -1, 1))
        if k % 10 == 0:
            xm = env.data.xmat[env._chassis_id].reshape(3, 3)
            vels.append(float(np.dot(env.data.cvel[env._chassis_id][3:6], xm[:, 0])))
            acts.append(float((a[0] + a[1]) / 2))
            pits.append(float(obs[0]))
            cmds.append(cmd)
        if term:
            fall = (k + 1) * dt
            break
    h = len(vels) // 2
    ac = np.array(acts[h:]) * 60.0   # duty percent at scale 60
    d = np.diff(ac)
    flips = float(np.mean(d[1:] * d[:-1] < 0)) if len(d) > 2 else float("nan")
    return dict(fall=fall, v=float(np.mean(vels[h:])), cmd=float(np.mean(cmds[h:])),
                act_sd=float(np.std(ac)), flips=flips, pit_sd=float(np.std(pits[h:])),
                v_sd=float(np.std(vels[h:])))


def main():
    env = E.make_env()
    for path in sys.argv[1:]:
        actor = E.load_actor(path)
        print(f"\n== {path}  mode {MODE}  Kp {KP} Ki {KI} Kff {KFF}  {SECS:.0f} s")
        print(" offset | target cm/s | speed cm/s  (sd)  | cmd mean | act_sd % | flips % | pitch_sd | result")
        for off in OFFSETS:
            for vt in TARGETS:
                r = run(actor, env, vt, off)
                res = "OK" if r["fall"] is None else f"fell {r['fall']:.1f} s"
                print(f" {off:+.2f}  |   {vt*100:+5.1f}     | {r['v']*100:+6.1f}  ({r['v_sd']*100:4.1f})  |  {r['cmd']:+.2f}   |  {r['act_sd']:5.1f}   |  {r['flips']*100:4.0f}   |  {r['pit_sd']:.3f}  | {res}")
    env.close()


if __name__ == "__main__":
    main()
