"""
NU54 (session 21): robustness grid in simulation with the mean action (same as ONNX / real robot).

For each policy, motor gain and pitch offset, run a few 50 s episodes and report how long the
robot stays up, how far it drifts and how large the actions are. The wheel velocity observation is
computed like the firmware (encoder ticks, 20 ms average); no other noise, delay or pushes.

Run inside the container:
  docker exec -u abc -w /workspace/nu54/04-domain-randomization rl-robotics \
      /opt/rl-env/bin/python eval_robustness.py
"""

import os
import sys
from pathlib import Path

import gymnasium as gym
import numpy as np
import torch

sys.path.insert(0, "/workspace/nu54/04-domain-randomization")
sys.path.append("/workspace/software")

from balance_bot_env_dr import BalanceBotEnv, DomainRandomConfig  # noqa: E402
from rl.ppo_trainer import Agent, PPOConfig  # noqa: E402

MJCF_PATH = "/workspace/nu54/FreeCAD/nu54/nu54.xml"
HERE = Path("/workspace/nu54/04-domain-randomization")

POLICIES = {
    "s14-phase2 (16)": (Path("/workspace/nu54/02-balance-bot-with-ppo/results/phase2/best_model.cleanrl_model"), 16),
    "dr-phase6 (32)": (HERE / "results/phase6/best_model.cleanrl_model", 32),
    "dr-phase7 (32)": (HERE / "results/phase7/best_model.cleanrl_model", 32),
    "dr-phase8 (32)": (HERE / "results/phase8/best_model.cleanrl_model", 32),
    "dr-phase9a (32)": (HERE / "results/phase9a/best_model.cleanrl_model", 32),
    "dr-phase9b (32)": (HERE / "results/phase9b/best_model.cleanrl_model", 32),
    "dr-phase9c (32)": (HERE / "results/phase9c/best_model.cleanrl_model", 32),
    "dr-phase9b2 (32)": (HERE / "results/phase9b2/best_model.cleanrl_model", 32),
}
# NU54_EVAL_POLICIES="dr-phase7 (32),dr-phase8 (32)" to run only some of them
if os.environ.get("NU54_EVAL_POLICIES"):
    POLICIES = {k: POLICIES[k] for k in os.environ["NU54_EVAL_POLICIES"].split(",")}
GAINS = [0.9, 1.0, 1.1, 1.2, 1.3]          # real robot at policy scale 60 is about 1.2
# rad, constant bias on the pitch observation (NU54_EVAL_OFFSETS="-0.15,-0.1,0,0.1,0.15")
OFFSETS = [float(x) for x in os.environ.get("NU54_EVAL_OFFSETS", "-0.1,0,0.1").split(",")]
SEEDS = [0, 1, 2]
MAX_STEPS = 10_000                         # 50 s at 5 ms


def make_env(gain):
    dr = DomainRandomConfig(
        wheel_vel_encoder=True,
        wheel_vel_avg_steps=4,
        motor_gain_range=(gain, gain),
        pitch_offset_max_rad=1e-9,         # enable the offset path; value is set per episode below
    )
    return BalanceBotEnv(mjcf_path=MJCF_PATH, max_steps=MAX_STEPS, domain_rand=dr)


def load_actor(path, hidden):
    cfg = PPOConfig(actor_hidden_layers=2, actor_hidden_size=hidden,
                    critic_hidden_layers=2, critic_hidden_size=hidden)
    dummy = gym.vector.SyncVectorEnv([lambda: make_env(1.0)])
    agent = Agent(dummy, cfg)
    agent.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    agent.eval()
    dummy.close()
    return agent.actor_mean


def run_episode(actor, env, offset, seed):
    obs, _ = env.reset(seed=seed)
    env._pitch_offset = offset
    obs[0] += offset
    abs_act = []
    for t in range(MAX_STEPS):
        with torch.no_grad():
            act = actor(torch.as_tensor(obs, dtype=torch.float32)).numpy()
        act = np.clip(act, -1.0, 1.0)
        abs_act.append(np.abs(act).mean())
        obs, _, term, trunc, _ = env.step(act)
        if term or trunc:
            break
    secs = (t + 1) * env.model.opt.timestep
    drift = float(np.hypot(env.data.qpos[0], env.data.qpos[1]))
    return secs, drift, float(np.median(abs_act)), bool(term)


def main():
    print(f"{'policy':16s} {'gain':>4s} {'offset':>6s} | {'up s (min/mean)':>15s} {'falls':>5s} "
          f"{'drift m':>7s} {'|act| med':>9s}")
    for name, (path, hidden) in POLICIES.items():
        actor = load_actor(path, hidden)
        for gain in GAINS:
            env = make_env(gain)
            for off in OFFSETS:
                res = [run_episode(actor, env, off, s) for s in SEEDS]
                secs = [r[0] for r in res]
                print(f"{name:16s} {gain:4.1f} {off:+6.2f} | {min(secs):6.1f} / {np.mean(secs):6.1f} "
                      f"{sum(r[3] for r in res):5d} {np.mean([r[1] for r in res]):7.2f} "
                      f"{np.mean([r[2] for r in res]):9.3f}", flush=True)
            env.close()


if __name__ == "__main__":
    main()
