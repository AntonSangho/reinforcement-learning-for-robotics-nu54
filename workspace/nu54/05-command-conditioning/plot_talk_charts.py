"""
NU54 (session 37): two charts for the 5-minute team talk (2026-12-04).

  1. learning curve  - Part 2.5 phase 1 PPO: seconds survived per episode vs training step
  2. sim vs real     - the same sel 5 RL policy: observed pitch over 2 s in MuJoCo and on the
                       real robot (fdump runP3, session 32). The real robot shows the ~10 Hz shake.

Run inside the container (Korean font copied to /tmp/fonts first):
  docker cp /usr/share/fonts/truetype/nanum/NanumSquare_acR.ttf rl-robotics:/tmp/fonts/
  docker exec -u abc -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python plot_talk_charts.py [out_dir]
"""

import csv
import glob
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

import compare_pd_rl as cmp  # noqa: E402
from sim_pid_shake import read_fast  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/workspace/nu54/05-command-conditioning/results/talk"
CSV = "/workspace/nu54/02-balance-bot-with-ppo/results/phase1/charts_metrics.csv"
REAL = "/workspace/nu54/05-command-conditioning/results/real/2026-12-02_runP3_sel5_fast.txt"
DT = 0.005

BLUE, ORANGE = "#257de0", "#f47230"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

for f in glob.glob("/tmp/fonts/*.ttf"):
    font_manager.fontManager.addfont(f)
names = {font_manager.FontProperties(fname=f).get_name() for f in glob.glob("/tmp/fonts/*.ttf")}
plt.rcParams.update({
    "font.family": sorted(names) or ["DejaVu Sans"],
    "font.size": 15, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.unicode_minus": False,
})


def learning_curve():
    steps, secs = [], []
    with open(CSV) as fh:
        for r in csv.DictReader(fh):
            if r["episodic_length"]:
                steps.append(int(r["step"]))
                secs.append(float(r["episodic_length"]) * DT)
    steps, secs = np.array(steps), np.array(secs)
    edges = np.arange(0, steps.max() + 25_000, 25_000)
    mid, mean = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        k = (steps >= a) & (steps < b)
        if k.any():
            mid.append((a + b) / 2)
            mean.append(secs[k].mean())

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=150)
    ax.scatter(steps / 1e6, secs, s=6, color=BLUE, alpha=0.18, linewidths=0)
    ax.plot(np.array(mid) / 1e6, mean, color=BLUE, lw=2.5)
    ax.axhline(50, color=TEXT2, lw=1, ls="--")
    ax.text(0.02, 51.2, "에피소드 끝 (50초)", color=TEXT2, fontsize=13)
    ax.set_xlim(0, steps.max() / 1e6)
    ax.set_ylim(0, 56)
    ax.set_xlabel("학습한 step 수 (백만)")
    ax.set_ylabel("넘어지기 전까지 버틴 시간 (초)")
    ax.set_title("시뮬레이션에서 PPO 학습 — 약 19분, 200만 step", loc="left",
                 color=TEXT, fontsize=18, pad=12)
    ax.text(0.19, 22, "30만~50만 step에\n급상승", color=TEXT, fontsize=13, ha="left")
    ax.annotate("처음엔 0.5초 만에 넘어짐", xy=(0.03, 1), xytext=(0.15, 14),
                color=TEXT, fontsize=13, arrowprops=dict(arrowstyle="-", color=TEXT2, lw=1))
    ax.annotate("85만 step 이후 50초 내내 섬", xy=(0.9, 50), xytext=(1.05, 38),
                color=TEXT, fontsize=13, arrowprops=dict(arrowstyle="-", color=TEXT2, lw=1))
    fig.tight_layout()
    path = os.path.join(OUT, "talk-learning-curve.png")
    fig.savefig(path)
    print(path, "episodes", len(steps), "first-bin mean s", round(mean[0], 2))


def sim_pitch(secs=8.0, keep=2.0, seed=0):
    model, hidden, n_in = cmp.POLICIES["RL sel5 (cmd 10)"]
    act = cmp.load_actor(model, hidden, n_in)
    env = cmp.make_env(0.0)
    obs, _ = env.reset(seed=seed)
    pitch = []
    for _ in range(int(secs / DT)):
        obs, _, term, _, _ = env.step(act(obs))
        pitch.append(float(obs[0]))
        if term:
            raise RuntimeError("sim fell")
    env.close()
    return np.array(pitch[-int(keep / DT):])


def peak_hz(x):
    x = x - x.mean()
    f = np.fft.rfftfreq(len(x), DT)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    k = f > 2
    return float(f[k][np.argmax(p[k])])


def shake():
    real = read_fast(REAL)[0][:400]
    sim = sim_pitch()
    t = np.arange(len(real)) * DT
    r_deg = np.degrees(real - real.mean())
    s_deg = np.degrees(sim - sim.mean())
    print("real pitch sd deg", round(r_deg.std(), 2), "p2p", round(np.ptp(r_deg), 2),
          "peak Hz", round(peak_hz(r_deg), 1))
    print("sim  pitch sd deg", round(s_deg.std(), 3), "p2p", round(np.ptp(s_deg), 3))

    lim = math.ceil(np.abs(r_deg).max() + 1.0)
    fig, axs = plt.subplots(2, 1, figsize=(10, 5.6), dpi=150, sharex=True, sharey=True)
    for ax, y, c, name in [(axs[0], s_deg, BLUE, "시뮬레이션 (MuJoCo)"),
                           (axs[1], r_deg, ORANGE, "실물 로봇")]:
        ax.plot(t[:len(y)], y, color=c, lw=2)
        ax.set_ylim(-lim, lim)
        ax.text(0.01, 0.86, name, transform=ax.transAxes, color=TEXT, fontsize=15,
                fontweight="bold")
        ax.set_ylabel("기울기 (°)")
    axs[1].set_xlabel("시간 (초)")
    axs[1].text(0.99, 0.86, f"약 {peak_hz(r_deg):.0f} Hz로 떨림 (0.1초에 한 번)",
                transform=axs[1].transAxes, ha="right", color=TEXT, fontsize=13)
    axs[0].text(0.99, 0.86, "같은 정책, 떨림 없음", transform=axs[0].transAxes, ha="right",
                color=TEXT, fontsize=13)
    axs[0].set_title("같은 정책인데 실물에서만 떨린다", loc="left", color=TEXT, fontsize=18,
                     pad=12)
    axs[1].set_xlim(0, 2)
    fig.tight_layout()
    path = os.path.join(OUT, "talk-sim-vs-real-shake.png")
    fig.savefig(path)
    print(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    learning_curve()
    shake()
