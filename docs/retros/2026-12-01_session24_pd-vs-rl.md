# 세션 24 회고 — 시뮬레이션 PD vs RL 비교와 시연 영상 (2026-12-01)

- 범위: Issue [#12](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/12) 준비 순서 1 + [#7](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/7) `pid_command_test` 비교. 세션 시작 때 "다음 할 일"을 묻고 후보 A(시뮬레이션 비교)를 고름
- 하드웨어: 쓰지 않음. 커밋: 하지 않음 (사용자 요청 시)

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| 비교 스크립트 | `workspace/nu54/05-command-conditioning/compare_pd_rl.py`: PD와 RL sel 3·4·5가 같은 관측·같은 외란, 30초 × 시드 3개. `grid`(PD 게인 30가지), `NU54_PD`·`NU54_RL=0` |
| 예측 | 사용자 4개 (PD 7/0.5 섬, 2 N은 PD만, 오프셋에서 PD 제자리, 0.5 N 버티는 게인 있음) → 하나만 맞음 |
| 결과 | `results/compare_pd_rl_*.txt`, `compare_pd_grid_*.txt`, `compare_pd_high_kp_*.txt`, `compare_pd_offset_*.txt` |
| 영상 | `make_compare_video.py` → `results/video/pd_vs_rl_{none,offset,push,all}.mp4` (2×2, 한글 라벨, 옆 카메라, 28초) |
| 기록 | `experiments.md` Part 5 끝 (표·영상, 해석 칸 3개), Issue #12·#7 체크리스트·코멘트, `00_progress.md` 지금 상태 갱신 |

## 2. 잘된 점

- **원본 노트북을 먼저 읽고 조건을 정했다.** `pid_command_test.ipynb`가 PID가 아니라 "PD + `PITCH_OFFSET`"이라는 것을 확인했고, 이것이 pitch 오프셋 조건과 같은 식이어서 #7 체크리스트와 #12 비교를 한 번에 끝냈다.
- **공정한 비교를 위해 PD 게인도 맞췄다.** Bala2 게인이 서지도 못하자 그것만으로 "RL이 낫다"고 하지 않고, 게인 그리드(KP 2~70)로 nu54에 맞는 PD를 찾았다. 그 결과 "튜닝한 PD는 밀기에 강하다"는 PD 쪽 장점도 표에 들어갔다.
- **차이가 갈리는 경계를 한 번 더 쟀다.** 오프셋 ±0.1에서 PD가 다 넘어지자 ±0.01~0.05로 다시 돌려, PD가 버티는 범위가 ±0.01 rad(0.6°)라는 숫자를 얻었다. 시연 멘트("1°만 틀어져도")가 여기서 나왔다.
- **영상은 프레임을 뽑아 직접 보고 고쳤다.** 첫 렌더는 바닥이 어둡고 글자가 안 보였는데, 조명·카메라 거리·글자 배경을 고친 뒤 다시 확인했다.

## 3. 시간이 걸린 점과 원인

| 문제 | 원인 | 다음에는 |
|---|---|---|
| `mujoco.Renderer`가 없다는 오류 | 이미지가 `PYOPENGL_PLATFORM=glx`로 설정돼 있어 EGL·OSMesa 렌더러 import가 조용히 실패 | `-e MUJOCO_GL=osmesa -e PYOPENGL_PLATFORM=osmesa` (CLAUDE.md에 추가) |
| 비교 결과 파일이 중간까지만 보임 | 첫 비교를 `( ... &)`로 떼어 띄워 harness가 끝을 알리지 못함, 그리드 끝 알림 때 아직 실행 중 | 백그라운드 작업은 하나씩 `run_in_background`로 띄움 |
| ffmpeg concat이 목록 파일 옆에서 영상을 찾음 | concat 목록의 상대 경로는 목록 파일 위치 기준 | 목록에 절대 경로 |

## 4. 알게 된 것 (해석은 사용자 몫, 질문으로 남김)

- Bala2에서 섰던 PD 7/0.5가 nu54에서는 외란 없이 1.4초에 넘어진다. nu54 PD는 KP 25부터 서고, 50 이상이면 앞뒤 2 N도 버틴다
- 서 있는 동안 PD 50~70의 |행동|은 0.15 안팎으로 작다. 오프셋이 있으면 0.8~1.0으로 거의 끝까지 간다
- PD는 오프셋 ±0.01 rad에서 3~4 cm/s로 흐르며 버티고, ±0.02부터 넘어진다. RL은 ±0.1에서 2~7 cm/s로 흐르며 버틴다
- 2 N 밀기는 RL 중 sel 3(DR 7단계)만 버틴다. 위치 벌점이 있는 sel 4·5는 넘어진다 (세션 21 sel 4 결과와 같음)

## 5. 다음 세션 체크리스트

- [ ] (사용자) `experiments.md` Part 5 "PD vs RL" 해석 칸 3개. 힌트:
  - KP 7이 Bala2에서는 서고 nu54에서는 왜 못 설까? 두 MJCF의 모터 `gear`, 바퀴 지름, 무게중심 높이를 비교해 보자. ctrl 1이 만드는 바퀴 토크와 넘어지려는 토크(질량 × g × 무게중심 높이)의 비는?
  - PD 식 `KP·(pitch + 0.1) + KD·rate`가 0이 되는 자세는? 그 자세로 로봇이 가만히 있을 수 있나? Part 1 실험 E(바퀴 속도 항 없음, 일정 속도로 굴러감)와 연결
  - RL은 관측 4개 중 PD가 쓰지 않는 무엇을 쓰나? 오프셋이 있어도 넘어지지 않으려면 그 값을 어떻게 써야 할까?
  - sel 3은 2 N을 버티고 sel 4·5는 넘어진다. 셋의 학습에서 달랐던 것은? (위치 벌점)
- [ ] #12 준비 순서 2: 실물 물건 올리기(100~200 g)·바닥 바꾸기 사전 시험, 예측 먼저. RUN 전 점검(`motor a/b 30`, `policy sel`, J2)
- [ ] (선택) PD를 실물에 올려 보기: 펌웨어에 PD 모드가 없으므로 시연에 필요할 때만. 시뮬레이션 결과로는 IMU 오프셋 보정(약 9.5°)이 먼저 필요
- [ ] #7 속도 추종 재학습 (값 하나만, `eval_cmd_tracking.py`로 비교) 또는 #8 휴대폰 20 Hz 명령 RUN
- [ ] 커밋 (사용자 요청 시): 세션 23 이후 미추적 파일 정리 (`phase*_laptop.log`, `train_laptop.log`, `screenshot.png`, 블로그 도식 이미지), 세션 24 스크립트 2개·결과 txt·영상(약 2.7 MB, git에 넣을지 결정)
- [ ] (이월) 원문·영상 Part 4·5 정독, Part 3·4·5 해석 칸, `rl-notes.md` 남은 답, LED 저항, 배선도 갱신, `sudo rm -r ~/workspace`
