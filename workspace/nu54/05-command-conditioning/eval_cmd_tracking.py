"""
NU54 (session 23): command tracking in simulation with the mean action (same as ONNX / real robot).

For each policy and fixed command (cmd_vel, cmd_yaw), run one episode and report whether the robot
stays up, the actual forward velocity and yaw rate over the second half, and how far it drifts.
The wheel velocity observation is computed like the firmware (encoder ticks, 20 ms average); no
other noise, delay or pushes. Optional constant pitch offset on the observation.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python eval_cmd_tracking.py <model.cleanrl_model> [<model2> ...]

Environment:
  NU54_HIDDEN      hidden layer size of the policies (default 48)
  NU54_VEL_MAX     m/s at cmd_vel = 1 (default 0.25, same as the notebook)
  NU54_YAW_MAX     rad/s at cmd_yaw = 1 (default 1.0)
  NU54_EVAL_SECS   seconds per command (default 10)
  NU54_EVAL_OFFSET rad, constant pitch bias on the observation (default 0)
"""

import os
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
sys.path.append("/workspace/software")

from balance_bot_env_cmd import BalanceBotEnv, DomainRandomConfig  # noqa: E402
from rl.ppo_trainer import Agent, PPOConfig  # noqa: E402

MJCF_PATH = os.environ.get("NU54_MJCF", "/workspace/nu54/FreeCAD/nu54/nu54.xml")
HIDDEN = int(os.environ.get("NU54_HIDDEN", 48))
VEL_MAX = float(os.environ.get("NU54_VEL_MAX", 0.25))
YAW_MAX = float(os.environ.get("NU54_YAW_MAX", 1.0))
SECS = float(os.environ.get("NU54_EVAL_SECS", 10))
OFFSET = float(os.environ.get("NU54_EVAL_OFFSET", 0.0))

COMMANDS = [
    (0.0, 0.0),
    (0.5, 0.0), (1.0, 0.0), (-0.5, 0.0), (-1.0, 0.0),
    (0.0, 0.5), (0.0, 1.0), (0.0, -1.0),
    (1.0, 1.0),
]


def make_env():
    dr = DomainRandomConfig(wheel_vel_encoder=True, wheel_vel_avg_steps=4)
    env = BalanceBotEnv(mjcf_path=MJCF_PATH, domain_rand=dr, vel_max=VEL_MAX, yaw_max=YAW_MAX)
    return env


def load_actor(path):
    cfg = PPOConfig(actor_hidden_layers=2, actor_hidden_size=HIDDEN,
                    critic_hidden_layers=2, critic_hidden_size=HIDDEN)
    envs = gym.vector.SyncVectorEnv([make_env])
    agent = Agent(envs, cfg)
    agent.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    agent.eval()
    envs.close()
    return agent.actor_mean


def run(actor, env, cmd_vel, cmd_yaw, seed=0):
    env.reset(seed=seed)
    env._cmd_vel, env._cmd_yaw = cmd_vel, cmd_yaw     # fixed command for the whole episode
    env._pitch_offset = OFFSET
    env.dr.pitch_offset_max_rad = 1e-9 if OFFSET != 0.0 else 0.0   # enables the offset in _get_obs
    obs = env._get_obs()
    dt = env.model.opt.timestep
    n = int(SECS / dt)
    xmat_vel, yaw, acts = [], [], []
    t_fall = None
    for k in range(n):
        with torch.no_grad():
            a = actor(torch.as_tensor(obs[None], dtype=torch.float32))[0].numpy()
        obs, _, terminated, _, _ = env.step(np.clip(a, -1, 1))
        acts.append(np.abs(a).max())
        xm = env.data.xmat[env._chassis_id].reshape(3, 3)
        xmat_vel.append(float(np.dot(env.data.cvel[env._chassis_id][3:6], xm[:, 0])))
        yaw.append(float(env.data.qvel[5]))
        if terminated:
            t_fall = (k + 1) * dt
            break
    half = len(xmat_vel) // 2
    dist = float(np.hypot(env.data.qpos[0], env.data.qpos[1]))
    return dict(fall=t_fall, vel=np.mean(xmat_vel[half:]), yaw=np.mean(yaw[half:]),
                dist=dist, act=float(np.percentile(acts, 95)))


def main():
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        print(__doc__)
        sys.exit(1)
    env = make_env()
    print(f"hidden {HIDDEN}, vel_max {VEL_MAX} m/s, yaw_max {YAW_MAX} rad/s, {SECS:.0f} s, "
          f"pitch offset {OFFSET:+.3f} rad, mean action, encoder wheel velocity")
    for p in paths:
        actor = load_actor(p)
        print(f"\n== {p}")
        print(" cmd_vel cmd_yaw | target m/s  actual m/s | target rad/s actual rad/s | dist m | |act| p95 | result")
        for cv, cy in COMMANDS:
            r = run(actor, env, cv, cy)
            res = "OK" if r["fall"] is None else f"fell {r['fall']:.1f} s"
            print(f"  {cv:+.1f}    {cy:+.1f}   |   {cv*VEL_MAX:+.3f}     {r['vel']:+.3f}   |"
                  f"    {cy*YAW_MAX:+.2f}        {r['yaw']:+.2f}     | {r['dist']:5.2f}  |   {r['act']:.2f}    | {res}")
    env.close()


if __name__ == "__main__":
    main()
