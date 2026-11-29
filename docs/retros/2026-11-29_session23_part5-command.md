# 세션 23 회고 — Part 5 명령 조건 학습, 실물에서 회전·속도 명령 (2026-11-29)

- 범위: Issue [#7](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/7) (Part 5). 세션 시작 때 "다음 단계"를 묻고 사용자가 Part 5를 고름
- 커밋: 하지 않음 (사용자 요청 시). `firmware/projects/policy`는 세션 시작 때 깨끗했음 (다른 세션 변경 없음)

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| env·노트북 | `workspace/nu54/05-command-conditioning/`: 원본 cmd env + Part 4 NU54 변경, 노트북 10단계(은닉 48, env 4개), 명령 1 = 0.25 m/s · 1.0 rad/s (사용자 결정), sigma (최대값 비)² 배 |
| 스모크 시험 | `NU54_STEPS_PER_ENV=2048`로 10단계 + ONNX·`actor.h`까지 52초 |
| 학습 | 노트북 헤드리스 1시간 7분, `results/phase01~10/` (10단계만 `actor.onnx`·`actor.h`) |
| 평가 | `eval_cmd_tracking.py`: 명령 9개 고정 10초, 평균 행동, 오프셋 옵션 → 단계별 추종 표 |
| 펌웨어 | `policy sel 5` (관측 6개, 추론 약 680 µs), `policy cmd <vel> <yaw>`·`cmd timeout`, 멈추면 cmd 0, dump·watch에 cmd 열 |
| 스크립트 | `firmware/scripts/policy_run_cmd_seq.sh` (시각별 cmd → CLI 정지 → dump), `policy_dump_summary.py` 11열 (cmd·바퀴 차) |
| 실물 | RUN 6번 모두 넘어지지 않음. 명령 0 → 5.5·7.1 cm/s, −0.3 → 6.8, −1.0 → 3.3 cm/s, 회전 ±0.5 → 엔코더 yaw 0.54~0.60 rad/s |
| 기록 | `experiments.md` Part 5, `rl-notes.md` Part 5 질문 5개, Issue #7 체크리스트·코멘트 |

## 2. 잘된 점

- **명령 크기를 내 로봇에 맞춰 먼저 정했다.** 원본 0.5 m/s는 내 로봇의 ctrl 1 최대 속도(약 0.46 m/s)와 거의 같아 균형 여유가 없다는 계산을 근거로 보여 주고, 사용자가 0.25 m/s를 골랐다. sigma도 같은 비율로 줄여 "명령 단위 보상 모양"을 원본과 맞췄다.
- **단계별로 행동을 숫자로 확인했다.** return만 보면 3·4단계도 괜찮아 보였지만, 명령 추종 평가로 3·4단계 best는 속도 명령에 1초 안에 넘어지고, yaw는 7단계에서야 따라가기 시작한다는 것이 드러났다. 원본 노트북의 "단계마다 확인하고 넘어가기"를 숫자로 할 수 있게 됐다.
- **플래시 전에 호스트에서 추론을 맞췄다.** `actor_cmd.c`를 호스트 gcc로 돌려 ONNX와 소수 5자리까지 같음을 본 뒤 빌드했고, 보드 `policy test`도 다섯 정책 모두 한 번에 통과했다.
- **명령을 버튼 전에 넣었다.** `policy cmd`를 RUN 전에 넣으면 시작 step부터 명령이 들어가, 감시 스크립트의 시작 감지 지연(0.7~3 s)과 상관없이 기록이 깨끗했다.
- **재부팅을 RUN 전에 잡았다.** `policy cmd`의 "ignored by this model" 한 줄로 보드가 sel 2로 돌아간 것을 알아채고, 부팅 로그에서 power-on 리셋과 그 직전 버튼 시작을 찾았다.

## 3. 시간이 걸린 점과 원인

| 문제 | 원인 | 다음에는 |
|---|---|---|
| C1_02 기록이 사라질 뻔함 | 감시 스크립트는 RUN 하나만 기다리는데 사용자가 두 번 실행. `policy info` step 수가 달라 알아채고 dump | RUN 안내에 "다시 하려면 먼저 말해 주세요"를 넣거나, cmd 순서도 multi처럼 여러 RUN을 받게 |
| RUN 5 준비 중 sel 2로 돌아가 있음 | RUN 4 뒤 추가 버튼 시작 직후 power-on 재부팅 (USB 연결 중, 원인 미확인) | 감시 스크립트가 시작 전에 `model phase5`인지 확인하고 아니면 멈추기. RUN 뒤 부팅 횟수 비교 |
| 방향 확인 질문에 답이 없었음 | 질문 두 개를 한 창에 묶었고 하나만 답이 옴 | 모터 방향은 따로 묻거나 RUN 준비 질문 앞에 둠 |
| RUN이 15~23 s에서 끝남 | 공간 약 1.2 m, 흐름 5~10 cm/s (회전 중에는 더 큼) | 넓은 곳이나 흐름을 줄인 정책으로 60초 비교 |
| `pkill -f`가 제 셸을 죽임 (exit 144) | 패턴이 명령줄 자체와 겹침 | 백그라운드 작업은 TaskStop이나 PID로 멈춤 |
| 노트북 eval 셀의 return만으로는 단계 상태를 모름 | 명령 분포가 단계마다 달라 return끼리 비교가 안 됨 | 단계마다 `eval_cmd_tracking.py`를 바로 돌림 |

## 4. 알게 된 것 (해석은 사용자 몫, 질문으로 남김)

- 회전 명령은 시뮬레이션(92~97 %)과 실물(엔코더로 108~120 %) 모두 잘 따른다. 앞뒤 속도 명령은 시뮬레이션 24~29 %, 실물도 약하다
- 실물 흐름: 명령 0 → 5.5·7.1, −0.3 → 6.8, −1.0 → 3.3 cm/s. 시뮬레이션(오프셋 −0.1)은 0 → 5.7, −1.0 → −1.5 cm/s
- −0.3일 때 정책 pitch 평균이 명령 0보다 더 음수였다 (−0.07~−0.19 rad)
- 도는 동안 앞으로 가는 속도가 직진 때보다 크다 (8.6~11.5 cm/s)
- 학습 곡선이 가장 크게 떨어진 곳은 3단계(속도 명령 처음)가 아니라 5단계(에피소드 중 명령 바꿈, yaw 전체 범위)
- sel 5 흐름(5~7 cm/s)은 sel 4(약 2 cm/s)보다 크다. 위치 벌점은 명령 0일 때만 켜지고, 명령 0은 에피소드의 약 절반

## 5. 다음 세션 체크리스트

- [ ] RUN 전 점검 (매번): 바퀴 든 채 `motor a 30` / `motor b 30` 2초, 두 바퀴 앞으로 (눈으로). **리셋하면 sel 2** → `policy sel 5`, `policy info`에 `model phase5` 확인
- [ ] RUN 방식: `safety reset` → pitch 여러 번 읽기 → `policy cmd` 미리 넣기 → `policy_run_cmd_seq.sh <파일> <초> "<초>:<vel>:<yaw>" ...` → "지금 버튼, N초에 모터 꺼짐" → 끝나면 Boot count 확인
- [ ] (사용자) `experiments.md` Part 5 해석 칸, `rl-notes.md` Part 5 질문. 힌트:
  - sigma 질문: exp(−0.25²/0.1)와 exp(−0.25²/0.025)를 계산해 보자. 그리고 10단계 실제 0.073 m/s일 때 두 sigma에서 보상은?
  - 정책은 자기 몸 속도를 무엇으로 아나? 관측 6개 중 속도와 관련된 것은? 그 값은 바퀴가 미끄러지거나 몸이 기울며 가속할 때 몸 속도와 같은가?
  - 위치 벌점이 명령 0일 때만 켜지는 이유와, sel 5가 sel 4보다 더 흐르는 것을 같이 생각해 보자
  - 명령 −0.3에서 흐름이 그대로이고 정책 pitch가 더 음수가 된 것은? (Part 4 질문 "pitch가 −0.1 rad로 보일 때 행동이 버티는 값에 머물려면"과 연결)
  - 원본 커리큘럼에서 return이 가장 크게 떨어진 단계는 5단계였다. 그 단계에서 처음 생긴 것은 무엇인가?
- [ ] 다음 실험 고르기 (예측 먼저): ① 속도 추종 재학습 — 바꿀 값 후보: `sigma_vel`, `vel_reward_coef`, 명령 바뀌는 확률(`cmd_resample_prob`), 위치 벌점 범위. 하나만 바꾸고 `eval_cmd_tracking.py`로 비교 ② `pid_command_test.ipynb` 비교 (Issue #7 체크리스트) ③ Part 6: `policy cmd timeout 300` + 휴대폰 20 Hz 명령으로 RUN (세션 22 체크리스트)
- [ ] 시연 준비: Issue [#12](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/12) (스스로 서기 + 회전 명령 중심, 시뮬레이션에서 PD·RL 나란히 비교, 실물 물건 올리기·바닥 바꾸기 사전 시험)
- [ ] 재부팅 원인: RUN 4 뒤 버튼 시작 직후 power-on (USB 연결 중). 다시 나오면 그때 케이블·J2·넘어짐 여부를 바로 묻기
- [ ] 커밋 (사용자 요청 시): Part 5 학습 폴더(로그·`_run.ipynb` 포함 여부 결정), 펌웨어 sel 5, 스크립트 2개, 문서. 세션 21 학습 로그(`phase*_laptop.log`)·`screenshot.png`도 정리
- [ ] (이월) 원문·영상 Part 4·5 정독, Part 3·4 해석 칸, `rl-notes.md` 남은 답, LED 저항, 배선도 갱신, `sudo rm -r ~/workspace`
