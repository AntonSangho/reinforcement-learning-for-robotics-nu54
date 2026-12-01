"""
NU54 (session 24): side-by-side video of PD vs RL in simulation (demo, Issue #12).

Same setup as compare_pd_rl.py (same observation, disturbances and seed). Each scene shows four
controllers in a 2x2 grid with a side camera that follows the robot. After a fall the episode keeps
running with zero action so the robot lies down; the label shows when it fell.

Run inside the container (offscreen OSMesa; the image sets PYOPENGL_PLATFORM=glx, so override it):
  docker exec -u abc -e MUJOCO_GL=osmesa -e PYOPENGL_PLATFORM=osmesa \
      -w /workspace/nu54/05-command-conditioning rl-robotics \
      /opt/rl-env/bin/python make_compare_video.py [scene ...]
Scenes: none, offset, push (default: all). Output: results/video/pd_vs_rl_<scene>.mp4
"""

import math
import subprocess
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/workspace/nu54/05-command-conditioning")
import compare_pd_rl as c  # noqa: E402

OUT = Path("/workspace/nu54/05-command-conditioning/results/video")
W, H = 640, 400                 # one panel
TITLE_H = 56
FPS = 25
STEPS_PER_FRAME = 8             # 8 x 5 ms = 40 ms = 25 fps
SEED = 0
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

PD_BALA2 = ("PD 7 / 0.5  (Bala2 게인 그대로)", lambda: c.pd_controller(7, 0.5))
PD_TUNED = ("PD 70 / 1  (nu54에 맞춘 게인)", lambda: c.pd_controller(70, 1))
RL3 = ("RL sel 3  (DR 7단계)", lambda: c.load_actor(*c.POLICIES["RL sel3 (DR 7)"]))
RL4 = ("RL sel 4  (DR 9b2, 실물 보정 없이 6/6)", lambda: c.load_actor(*c.POLICIES["RL sel4 (DR 9b2)"]))
RL5 = ("RL sel 5  (명령 조건, 시연 정책)", lambda: c.load_actor(*c.POLICIES["RL sel5 (cmd 10)"]))

# name: (title, seconds, push N, push at s, offset rad, controllers)
SCENES = {
    "none": ("외란 없음 — 같은 게인을 다른 로봇에 쓰면?", 8.0, 0.0, 0.0, 0.0,
             [PD_BALA2, PD_TUNED, RL4, RL5]),
    "offset": ("IMU 오프셋 −0.1 rad (−5.7°) — 센서가 조금 기울게 붙었다면?", 10.0, 0.0, 0.0, -0.1,
               [PD_TUNED, RL3, RL4, RL5]),
    "push": ("2 s에 앞으로 2 N × 0.1 s 밀기", 10.0, 2.0, 2.0, 0.0,
             [PD_TUNED, RL3, RL4, RL5]),
}


class Panel:
    def __init__(self, label, make_ctrl, push_n, push_at, offset):
        self.label = label
        self.ctrl = make_ctrl()
        self.env = c.make_env(offset)
        self.env.reset(seed=SEED)
        self.env._pitch_offset = offset
        self.obs = self.env._get_obs()
        self.m, self.d = self.env.model, self.env.data
        self.cid = self.env._chassis_id
        self.push_n = push_n
        dt = self.m.opt.timestep
        self.k0, self.k1 = int(push_at / dt), int((push_at + c.PUSH_DUR) / dt)
        self.k = 0
        self.t_fall = None
        self.x0 = self.d.qpos[0]
        self.m.vis.headlight.ambient[:] = 0.45    # brighter scene for video (render only)
        self.m.vis.headlight.diffuse[:] = 0.6
        self.renderer = mujoco.Renderer(self.m, H, W)
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.distance = 0.75
        self.cam.azimuth = 90           # look along +y: forward (+x) is to the right on screen
        self.cam.elevation = -10
        self.cam.lookat[:] = [self.d.qpos[0], self.d.qpos[1], 0.11]

    def step(self):
        d = self.d
        d.qfrc_applied[:] = 0.0
        if self.push_n != 0.0 and self.k0 <= self.k < self.k1:
            mujoco.mj_applyFT(self.m, d, np.array([self.push_n, 0.0, 0.0]), np.zeros(3),
                              d.xipos[self.cid].copy(), self.cid, d.qfrc_applied)
        a = self.ctrl(self.obs) if self.t_fall is None else np.zeros(2, dtype=np.float32)
        self.obs, _, terminated, _, _ = self.env.step(a)
        self.k += 1
        if terminated and self.t_fall is None:
            self.t_fall = self.k * self.m.opt.timestep

    def frame(self, t):
        # follow the robot smoothly in x/y
        self.cam.lookat[0] += 0.15 * (self.d.qpos[0] - self.cam.lookat[0])
        self.cam.lookat[1] += 0.15 * (self.d.qpos[1] - self.cam.lookat[1])
        self.renderer.update_scene(self.d, camera=self.cam)
        img = Image.fromarray(self.renderer.render())
        draw = ImageDraw.Draw(img)
        f = ImageFont.truetype(FONT_BOLD, 22, index=1)
        fs = ImageFont.truetype(FONT, 18, index=1)
        draw.rectangle([0, 0, W, 34], fill=(0, 0, 0))
        draw.text((10, 3), self.label, font=f, fill=(255, 255, 255))
        pitch = math.degrees(c.true_pitch(self.d))
        moved = self.d.qpos[0] - self.x0
        draw.rectangle([0, H - 32, W, H], fill=(0, 0, 0))
        draw.text((10, H - 29), f"t {t:4.1f} s     pitch {pitch:+5.1f}°     이동 {moved:+.2f} m",
                  font=fs, fill=(255, 255, 255))
        if self.t_fall is not None:
            draw.rectangle([W - 210, 44, W - 10, 84], fill=(200, 30, 30))
            draw.text((W - 200, 48), f"넘어짐 {self.t_fall:.1f} s", font=f, fill=(255, 255, 255))
        elif self.push_n != 0.0 and self.k0 <= self.k < self.k0 + int(0.6 / self.m.opt.timestep):
            draw.rectangle([10, 44, 190, 84], fill=(230, 140, 0))
            draw.text((20, 48), f"밀기 {self.push_n:g} N →", font=f, fill=(255, 255, 255))
        return np.asarray(img)


def make(scene):
    title, secs, push_n, push_at, offset, ctrls = SCENES[scene]
    panels = [Panel(label, mk, push_n, push_at, offset) for label, mk in ctrls]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"pd_vs_rl_{scene}.mp4"
    out_w, out_h = 2 * W, 2 * H + TITLE_H
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{out_w}x{out_h}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", str(path)],
        stdin=subprocess.PIPE)
    title_img = Image.new("RGB", (out_w, TITLE_H), (30, 30, 30))
    ImageDraw.Draw(title_img).text((16, 8), title, fill=(255, 255, 255),
                                   font=ImageFont.truetype(FONT_BOLD, 30, index=1))
    title_arr = np.asarray(title_img)
    n_frames = int(secs * FPS)
    for fi in range(n_frames + 1):
        if fi > 0:
            for p in panels:
                for _ in range(STEPS_PER_FRAME):
                    p.step()
        t = fi * STEPS_PER_FRAME * panels[0].m.opt.timestep
        imgs = [p.frame(t) for p in panels]
        grid = np.vstack([title_arr,
                          np.hstack(imgs[0:2]),
                          np.hstack(imgs[2:4])])
        ff.stdin.write(grid.tobytes())
    ff.stdin.close()
    ff.wait()
    for p in panels:
        res = f"fell {p.t_fall:.1f} s" if p.t_fall else "up"
        print(f"{scene:7s} {p.label:40s} {res:12s} moved {p.d.qpos[0] - p.x0:+.2f} m")
    print("wrote", path, flush=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or list(SCENES)):
        make(s)
