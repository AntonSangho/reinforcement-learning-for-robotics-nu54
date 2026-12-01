"""
NU54 (session 28): Phase 12 = phase 11 script + NU54_VEL_RAMP (reward target acceleration limit, m/s^2).
Original docstring: Phase 11 = continue from the phase 10 best model (policy sel 5) with one value changed.

Real robot runs with sel 5 drift forward 5-7 cm/s at command 0, and backward commands barely work
(cmd_vel -1.0 still +3.3 cm/s). Simulation with a -0.1 rad pitch offset shows the same drift
(+5.7 cm/s). Phase 11 keeps every phase 10 setting and only changes sigma_vel (velocity tracking
tolerance in exp(-err^2 / sigma_vel)); phase 2..10 use 0.1 * (VEL_MAX / 0.5)^2 = 0.025.

Environment:
  NU54_SIGMA_VEL     sigma_vel for this run (default 0.025 = phase 10)
  NU54_POS_PENALTY   position_penalty_coef, active only while cmd = 0 (default 0.05 = phase 10)
  NU54_CMD_RESAMPLE  cmd_resample_prob per 5 ms step (default 0.005 = phase 10, mean 1 s per command)
  NU54_EXP_NAME      experiment name (default: nu54-cmd-phase-11)
  NU54_START_MODEL   start checkpoint (default: phase 10 best)
  NU54_STEPS_PER_ENV steps per env (default 500_000, 4 envs)

Same PPO settings as train_with_ppo_cmd_nu54.ipynb at phase 10. Run headless inside the container:
  docker exec -u abc -w /workspace/nu54/05-command-conditioning -e OMP_NUM_THREADS=4 \
      -e NU54_SIGMA_VEL=0.005 -e NU54_EXP_NAME=nu54-cmd-phase-11-s005 rl-robotics \
      /opt/rl-env/bin/python train_phase11_cmd_nu54.py
"""

import os
import sys
from pathlib import Path

import gymnasium as gym
import torch

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
sys.path.append("/workspace/software")

from balance_bot_env_cmd import BalanceBotEnv, DomainRandomConfig  # noqa: E402
from rl.ppo_trainer import Agent, PPOConfig, train, export_tb_plots_as_csv, export_actor_onnx  # noqa: E402
from rl.onnx_actor_to_c import export_onnx_actor_to_c  # noqa: E402

# train() writes runs/ relative to the working directory; TensorBoard watches /workspace/software
os.chdir("/workspace/software")

MJCF_PATH = Path("/workspace/nu54/FreeCAD/nu54/nu54.xml")
START_MODEL = Path(os.environ.get("NU54_START_MODEL",
                                  "/workspace/nu54/05-command-conditioning/results/phase10/best_model.cleanrl_model"))
EXP_NAME = os.environ.get("NU54_EXP_NAME", "nu54-cmd-phase-12")
VEL_RAMP = float(os.environ.get("NU54_VEL_RAMP", 0.0))   # m/s^2, 0 = off
OFFSET_MAX = float(os.environ.get("NU54_PITCH_OFFSET_MAX", 0.15))   # rad, per-episode pitch bias range (phase 8..10: 0.15)
SEED = 42
NUM_ENVS = 4
STEPS_PER_ENV = int(os.environ.get("NU54_STEPS_PER_ENV", 500_000))

# Same as the notebook
VEL_MAX = 0.25                                   # m/s at cmd_vel = 1
YAW_MAX = 1.0                                    # rad/s at cmd_yaw = 1
SIGMA_VEL_PHASE10 = 0.1 * (VEL_MAX / 0.5) ** 2   # 0.025
SIGMA_YAW_TIGHT = 0.1 * (YAW_MAX / 1.5) ** 2     # 0.0444
POS_PENALTY_PHASE10 = 0.05

# The one value each run changes (session 26: sigma_vel runs, then position penalty runs)
SIGMA_VEL = float(os.environ.get("NU54_SIGMA_VEL", SIGMA_VEL_PHASE10))
POS_PENALTY = float(os.environ.get("NU54_POS_PENALTY", POS_PENALTY_PHASE10))   # only while cmd = 0
CMD_RESAMPLE = float(os.environ.get("NU54_CMD_RESAMPLE", 0.005))   # per 5 ms step (phase 5..10: 0.005)

# Phase 10 PPO settings (hidden 48; ent_coef / value_clip changed at phase 3)
ppo_config = PPOConfig(
    exp_name=EXP_NAME,
    env_id="BalanceBot-v0",
    seed=SEED,
    num_envs=NUM_ENVS,
    actor_hidden_layers=2,
    actor_hidden_size=48,
    critic_hidden_layers=2,
    critic_hidden_size=48,
    total_timesteps=NUM_ENVS * STEPS_PER_ENV,
    num_steps=2048,
    num_minibatches=32,
    update_epochs=10,
    anneal_lr=True,
    learning_rate=3e-4,
    gamma=0.99,
    gae_lambda=0.95,
    clip_coef=0.2,
    value_clip=10.0,
    ent_coef=0.01,
    vf_coef=0.5,
    max_grad_norm=0.5,
    checkpoint_interval=50,
    save_model=True,
    timestep=0.0,
)

# Phase 10 randomization (notebook phases 3-10)
dr = DomainRandomConfig(
    cmd_vel_range=(-1.0, 1.0),
    cmd_yaw_range=(-1.0, 1.0),
    cmd_zero_prob=0.5,
    cmd_resample_prob=CMD_RESAMPLE,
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
    pitch_offset_max_rad=OFFSET_MAX,
    motor_gain_range=(0.9, 1.3),
    ridge_prob=0.05,
    ridge_torque_max_nm=0.005,
)


def make_env():
    env = BalanceBotEnv(
        mjcf_path=MJCF_PATH,
        pitch_penalty_coef=0.5,
        pitch_rate_penalty_coef=0.02,
        action_penalty_coef=0.01,
        position_penalty_coef=POS_PENALTY,
        smoothness_penalty_coef=0.5,
        vel_reward_coef=1.0,
        yaw_reward_coef=1.0,
        sigma_vel=SIGMA_VEL,
        sigma_yaw=SIGMA_YAW_TIGHT,
        vel_max=VEL_MAX,
        yaw_max=YAW_MAX,
        domain_rand=dr,
        vel_target_ramp=VEL_RAMP,
    )
    return gym.wrappers.RecordEpisodeStatistics(env)


def main():
    envs = gym.vector.SyncVectorEnv([make_env for _ in range(NUM_ENVS)])

    agent = Agent(envs, ppo_config)
    agent.load_state_dict(torch.load(START_MODEL, map_location="cpu", weights_only=True))
    print(f"{EXP_NAME}: loaded {START_MODEL}, sigma_vel = {SIGMA_VEL} (phase 10: {SIGMA_VEL_PHASE10}), "
          f"position_penalty_coef = {POS_PENALTY} (phase 10: {POS_PENALTY_PHASE10}), "
          f"cmd_resample_prob = {CMD_RESAMPLE} (phase 10: 0.005)")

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
