"""
NU54 (session 24): PD vs RL side by side in simulation, under the same disturbances.

Every controller sees the same observation as the firmware (complementary-filter pitch, gyro,
encoder wheel velocity with 20 ms average). The PD controller is Part 1's
`clamp(KP * pitch + KD * pitch_rate)` on both wheels; the RL policies use the mean action
(same as ONNX / real robot). Each episode lasts SECS seconds; a push (if any) is applied
horizontally at the chassis center of mass at PUSH_AT for PUSH_DUR.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python compare_pd_rl.py            # PD vs RL table
  ... compare_pd_rl.py grid                              # PD gain sweep on the NU54 model

Environment:
  NU54_EVAL_SECS   seconds per episode (default 30)
  NU54_PD          "KP,KD" pairs for the table, separated by ";" (default "7,0.5")
  NU54_SEEDS       number of seeds (initial pitch rate in +/-0.5 rad/s, default 3)
  NU54_RL          0 = PD rows only
"""

import math
import os
import sys
from pathlib import Path

import mujoco
import numpy as np
import torch

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
sys.path.append("/workspace/software")

from balance_bot_env_cmd import BalanceBotEnv, DomainRandomConfig  # noqa: E402
from rl.ppo_trainer import build_mlp  # noqa: E402

MJCF_PATH = "/workspace/nu54/FreeCAD/nu54/nu54.xml"
HERE = Path("/workspace/nu54/05-command-conditioning")
DR_DIR = Path("/workspace/nu54/04-domain-randomization/results")

SECS = float(os.environ.get("NU54_EVAL_SECS", 30))
SEEDS = list(range(int(os.environ.get("NU54_SEEDS", 3))))
PUSH_AT = 5.0       # s
PUSH_DUR = 0.1      # s (same as the Part 1 keyboard push)

# (name, push N forward, chassis mass scale, pitch offset rad)
CONDITIONS = [
    ("none",          0.0,  1.0,  0.0),
    ("push 0.05 N",   0.05, 1.0,  0.0),
    ("push 0.5 N",    0.5,  1.0,  0.0),
    ("push 2 N",      2.0,  1.0,  0.0),
    ("push -2 N",    -2.0,  1.0,  0.0),
    ("mass x1.2",     0.0,  1.2,  0.0),
    ("offset -0.1",   0.0,  1.0, -0.1),
    ("offset +0.1",   0.0,  1.0, +0.1),
]

# firmware `policy sel` number -> (model, hidden size, number of inputs)
POLICIES = {
    "RL sel3 (DR 7)":   (DR_DIR / "phase7/best_model.cleanrl_model", 32, 4),
    "RL sel4 (DR 9b2)": (DR_DIR / "phase9b2/best_model.cleanrl_model", 32, 4),
    "RL sel5 (cmd 10)": (HERE / "results/phase10/best_model.cleanrl_model", 48, 6),
}


def make_env(offset):
    dr = DomainRandomConfig(
        wheel_vel_encoder=True,
        wheel_vel_avg_steps=4,
        pitch_offset_max_rad=1e-9 if offset != 0.0 else 0.0,   # enables the offset in _get_obs
    )
    return BalanceBotEnv(mjcf_path=MJCF_PATH, domain_rand=dr, vel_max=0.25, yaw_max=1.0,
                         max_steps=10**9)


def load_actor(path, hidden, n_in):
    actor = build_mlp(input_size=n_in, output_size=2, num_hidden_layers=2,
                      hidden_layer_size=hidden, output_std=0.01)
    state = torch.load(path, map_location="cpu", weights_only=True)
    actor.load_state_dict({k[len("actor_mean."):]: v for k, v in state.items()
                           if k.startswith("actor_mean.")})
    actor.eval()

    def act(obs):
        with torch.no_grad():
            a = actor(torch.as_tensor(obs[None, :n_in], dtype=torch.float32))[0].numpy()
        return np.clip(a, -1.0, 1.0)
    return act


def pd_controller(kp, kd):
    def act(obs):
        u = float(np.clip(kp * obs[0] + kd * obs[1], -1.0, 1.0))
        return np.array([u, u], dtype=np.float32)
    return act


def true_pitch(data):
    w, x, y, z = data.qpos[3:7]
    return math.asin(max(-1.0, min(1.0, 2.0 * (w * y - z * x))))


def run(ctrl, push_n, mass_scale, offset, seed):
    env = make_env(offset)
    cid = env._chassis_id
    env.model.body_mass[cid] = env._chassis_mass_orig * mass_scale
    obs, _ = env.reset(seed=seed)
    env._pitch_offset = offset
    obs = env._get_obs()
    m, d = env.model, env.data
    dt = m.opt.timestep
    n = int(SECS / dt)
    k0, k1 = int(PUSH_AT / dt), int((PUSH_AT + PUSH_DUR) / dt)
    x0 = d.qpos[0:2].copy()
    max_pitch, max_drift, acts, vels = 0.0, 0.0, [], []
    t_fall = None
    for k in range(n):
        d.qfrc_applied[:] = 0.0
        if push_n != 0.0 and k0 <= k < k1:
            mujoco.mj_applyFT(m, d, np.array([push_n, 0.0, 0.0]), np.zeros(3),
                              d.xipos[cid].copy(), cid, d.qfrc_applied)
        a = ctrl(obs)
        acts.append(float(np.abs(a).mean()))
        obs, _, terminated, _, _ = env.step(a)
        max_pitch = max(max_pitch, abs(true_pitch(d)))
        max_drift = max(max_drift, float(np.hypot(*(d.qpos[0:2] - x0))))
        if k * dt >= SECS - 5.0:
            vels.append(float(d.qvel[0]))
        if terminated:
            t_fall = (k + 1) * dt
            break
    env.close()
    return {
        "fall": t_fall,
        "pitch_deg": math.degrees(max_pitch),
        "drift": max_drift,
        "vel_end": float(np.mean(vels)) if vels and t_fall is None else float("nan"),
        "act": float(np.median(acts)),
    }


def summarize(name, cond, res):
    falls = [r["fall"] for r in res if r["fall"] is not None]
    up = "all up" if not falls else f"{len(falls)}/{len(res)} fall @{min(falls):.1f}s"
    vel = np.nanmean([r["vel_end"] for r in res]) if len(falls) < len(res) else float("nan")
    return (f"{name:18s} {cond:13s} | {up:18s} {max(r['pitch_deg'] for r in res):6.1f} "
            f"{np.mean([r['drift'] for r in res]):7.2f} {vel * 100:+7.1f} "
            f"{np.mean([r['act'] for r in res]):6.2f}")


HEADER = (f"{'controller':18s} {'condition':13s} | {'result':18s} {'pitch°':>6s} "
          f"{'drift m':>7s} {'v cm/s':>7s} {'|act|':>6s}")


def compare():
    pds = [tuple(float(v) for v in p.split(","))
           for p in os.environ.get("NU54_PD", "7,0.5").split(";")]
    ctrls = [(f"PD {kp:g}/{kd:g}", pd_controller(kp, kd)) for kp, kd in pds]
    if os.environ.get("NU54_RL", "1") != "0":
        ctrls += [(name, load_actor(*spec)) for name, spec in POLICIES.items()]
    print(f"# {SECS:g} s episodes, {len(SEEDS)} seeds, push at {PUSH_AT:g} s for {PUSH_DUR:g} s "
          f"(+ = forward). pitch° = max true |pitch|, drift = mean of max distance from start, "
          f"v = mean forward velocity over the last 5 s (runs that stayed up), |act| = median")
    print(HEADER)
    for name, ctrl in ctrls:
        for cond, push_n, mass, off in CONDITIONS:
            res = [run(ctrl, push_n, mass, off, s) for s in SEEDS]
            print(summarize(name, cond, res), flush=True)
        print()


def grid():
    """PD gain sweep on the NU54 model: which (KP, KD) survive 'none' and 'push 0.05 N'?"""
    print(f"# PD grid, {SECS:g} s, {len(SEEDS)} seeds, conditions: none / push 0.05 N / push 0.5 N")
    print(HEADER)
    for kp in [2, 4, 7, 10, 15, 25]:
        for kd in [0.0, 0.2, 0.5, 1.0, 2.0]:
            ctrl = pd_controller(kp, kd)
            for cond, push_n, mass, off in CONDITIONS[:3]:
                res = [run(ctrl, push_n, mass, off, s) for s in SEEDS]
                print(summarize(f"PD {kp:g}/{kd:g}", cond, res), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "grid":
        grid()
    else:
        compare()
