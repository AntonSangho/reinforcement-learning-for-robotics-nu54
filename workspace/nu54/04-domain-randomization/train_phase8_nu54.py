"""
NU54 (session 21): Phase 8 = continue from the phase 7 best model with a wider pitch offset range.

Real robot runs with the phase 7 policy (offset 0, scale 60) all drifted forward with the policy
pitch staying at -0.04..-0.13 rad, at or past the trained range (+/-0.1 rad). Phase 8 keeps every
phase 7 randomization and only widens pitch_offset_max_rad to PITCH_OFFSET_MAX.

Environment overrides (session 21, for follow-up variants while the user was away):
  NU54_START_MODEL   start checkpoint (default: phase 7 best)
  NU54_EXP_NAME      experiment name (default: nu54-dr-phase-8)
  NU54_POS_PENALTY   position_penalty_coef (default 0.001, same as phase 2..7)
  NU54_PITCH_OFFSET_MAX, NU54_STEPS_PER_ENV

Same PPO settings as train_with_ppo_dr_nu54.ipynb. Run headless inside the container:
  docker exec -u abc -w /workspace/nu54/04-domain-randomization rl-robotics \
      /opt/rl-env/bin/python train_phase8_nu54.py
"""

import os
import sys
from pathlib import Path

import gymnasium as gym
import torch

sys.path.insert(0, "/workspace/nu54/04-domain-randomization")
sys.path.append("/workspace/software")

from balance_bot_env_dr import BalanceBotEnv, DomainRandomConfig  # noqa: E402
from rl.ppo_trainer import Agent, PPOConfig, train, export_tb_plots_as_csv, export_actor_onnx  # noqa: E402
from rl.onnx_actor_to_c import export_onnx_actor_to_c  # noqa: E402

# train() writes runs/ relative to the working directory; TensorBoard watches /workspace/software
os.chdir("/workspace/software")

MJCF_PATH = Path("/workspace/nu54/FreeCAD/nu54/nu54.xml")
START_MODEL = Path(os.environ.get("NU54_START_MODEL",
                                  "/workspace/nu54/04-domain-randomization/results/phase7/best_model.cleanrl_model"))
EXP_NAME = os.environ.get("NU54_EXP_NAME", "nu54-dr-phase-8")
POS_PENALTY = float(os.environ.get("NU54_POS_PENALTY", 0.001))
SEED = 42
NUM_ENVS = 4
STEPS_PER_ENV = int(os.environ.get("NU54_STEPS_PER_ENV", 500_000))
PITCH_OFFSET_MAX = float(os.environ.get("NU54_PITCH_OFFSET_MAX", 0.15))   # rad (phase 7: 0.1)

# Same as the notebook (hidden 32)
ppo_config = PPOConfig(
    exp_name=EXP_NAME,
    env_id="BalanceBot-v0",
    seed=SEED,
    num_envs=NUM_ENVS,
    actor_hidden_layers=2,
    actor_hidden_size=32,
    critic_hidden_layers=2,
    critic_hidden_size=32,
    total_timesteps=NUM_ENVS * STEPS_PER_ENV,
    num_steps=2048,
    num_minibatches=32,
    update_epochs=10,
    anneal_lr=True,
    learning_rate=3e-4,
    gamma=0.99,
    gae_lambda=0.95,
    clip_coef=0.2,
    value_clip=1.0,
    ent_coef=0.0,
    vf_coef=0.5,
    max_grad_norm=0.5,
    checkpoint_interval=50,
    save_model=True,
    timestep=0.0,
)

# Phase 7 randomization (notebook phases 3-7) with the wider pitch offset
dr = DomainRandomConfig(
    pitch_noise_std_dev=0.01,
    pitch_rate_noise_std_dev=0.01,
    wheel_vel_noise_std_dev=0.1,
    action_delay_steps=1,
    action_delay_random=True,
    wheel_vel_encoder=True,
    wheel_vel_avg_steps=4,
    motor_noise_scale=0.02,
    push_prob=0.005,
    push_force_max_n=0.3,
    mass_scale_range=(0.8, 1.2),
    friction_scale_range=(0.5, 1.5),
    pitch_offset_max_rad=PITCH_OFFSET_MAX,
    motor_gain_range=(0.9, 1.3),
    ridge_prob=0.05,
    ridge_torque_max_nm=0.005,
)


def make_env():
    env = BalanceBotEnv(
        mjcf_path=MJCF_PATH,
        pitch_penalty_coef=0.5,
        action_penalty_coef=0.01,
        position_penalty_coef=POS_PENALTY,   # phase 2..7: 0.001
        yaw_penalty_coef=0.1,
        domain_rand=dr,
    )
    return gym.wrappers.RecordEpisodeStatistics(env)


def main():
    envs = gym.vector.SyncVectorEnv([make_env for _ in range(NUM_ENVS)])

    agent = Agent(envs, ppo_config)
    agent.load_state_dict(torch.load(START_MODEL, map_location="cpu", weights_only=True))
    print(f"{EXP_NAME}: loaded {START_MODEL}, pitch_offset_max_rad = {PITCH_OFFSET_MAX}, "
          f"position_penalty_coef = {POS_PENALTY}")

    result = train(ppo_config, envs=envs, agent=agent)
    print(f"Best model: {result.best_model_path}")
    print(f"Final model: {result.final_model_path}")
    print(f"Best mean return: {result.best_mean_return:.2f}")

    export_tb_plots_as_csv(result.checkpoint_dir)
    export_actor_onnx(
        model_path=result.best_model_path or result.final_model_path,
        output_path=result.checkpoint_dir / "actor.onnx",
        obs_size=envs.single_observation_space.shape[0],
        action_size=envs.single_action_space.shape[0],
        num_hidden_layers=ppo_config.actor_hidden_layers,
        hidden_layer_size=ppo_config.actor_hidden_size,
    )
    export_onnx_actor_to_c(
        onnx_path=result.checkpoint_dir / "actor.onnx",
        output_path=result.checkpoint_dir / "actor.h",
    )
    print(f"Exported actor to {result.checkpoint_dir}")
    envs.close()


if __name__ == "__main__":
    main()
