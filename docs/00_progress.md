# 진행 기록

이 문서는 팀원과 공유하는 핸드오프 문서입니다. **새 작업을 시작하기 전에 이 문서부터 읽고**, 작업이 끝나면 맨 아래에 기록을 추가합니다.
Part별 상태 요약은 [README 진행표](../README.md#진행-상황)에, 세부 체크리스트는 각 Part의 GitHub Issue에 있습니다.

## 지금 상태

- 현재 Part: **5 (명령 조건, #7)·6 (휴대폰 조종, #8)과 시연 준비(#12)**. 실물 펌웨어 `firmware/projects/policy`에 정책 5개 (`policy sel 1~5`). **sel 4**(Part 4 DR 9b2)는 보정 없이 6/6 자립, **sel 5**(Part 5 명령 조건)는 실물 6/6 넘어지지 않고 회전 명령은 목표 가까이, 앞뒤 속도 명령은 약 30 %, 명령 0에서 5~7 cm/s 앞으로 흐름 (세션 23)
- **세션 24 시뮬레이션 PD vs RL**: Bala2 PD 게인(7/0.5)은 nu54에서 1.4초에 넘어짐. KP 50~70으로 맞춘 PD는 2 N 밀기도 버티지만 IMU 오프셋 ±0.02 rad(1.1°)부터 넘어짐. RL sel 3~5는 오프셋 ±0.1에서 모두 버팀. 시연 영상 `workspace/nu54/05-command-conditioning/results/video/pd_vs_rl_all.mp4`
- **세션 25 휴대폰 조종**: 휴대폰 Chrome 썸스틱 페이지(`workspace/nu54/06-rc/phone_stick/`, Web Bluetooth)로 20 Hz 명령 중 RUN → overrun 0, 회전은 CLI 때와 같음 (±0.5 → ±0.57~0.58 rad/s). 시리얼 CLI가 BLE와 섞이던 문제를 `cli_mgr.c`에서 고침
- **세션 27 시연 리허설**: 로봇 USB·휴대폰 케이블 없이 휴대폰만으로 RUN (끝나고 USB로 dump). sel 5가 18~53 s 넘어지지 않고, 앞으로 흐름(약 11 cm/s) + 180° 회전을 반복해 **출발점 3 cm 안으로 돌아옴**. 후진은 sel 5로 안 됨. BLE로 `policy dump`를 받으면 보드가 멈춤 (`ble_nus.c`, 미수정)
- **세션 26 명령 0 흐름 재학습** (#7): sel 5에서 이어 학습으로 `sigma_vel`·위치 벌점(최대 100배)·명령 교체 확률(명령 평균 25 s까지)을 하나씩 바꿨지만 시뮬레이션 오프셋 −0.1 rad 흐름은 모두 +4~5 cm/s 그대로 (대조군 +4.5~5.4). 실물에 넣을 정책 없음
- 다음 할 일: #12 톡 시험·시연 멘트, #8 Flutter 앱(팀, QR 선택은 하지 않기로 함, 송신 멈춤은 세션 29에 수정), #7 흐름 원인 해석(사용자) 뒤 관측·펌웨어 중 무엇을 바꿀지 설계. 모터 A가 B보다 약 4.7 % 약함 (세션 25 8 %). 사용자 몫: `experiments.md` Part 3~6 해석 칸, `rl-notes.md` 답
- 남은 정리: Part 3(#5) 재현성 해석·영상·§4 체크, Part 2.5(#4) 해석, Part 1(#2) `rl-notes.md` 답, HW #9 (LED 저항, 배선도)
- 팀 일정: 10/14 오프라인 모임 · 11/25 최종 발표 (지남)

## 결정 사항

| 날짜 | 결정 | 이유 |
|---|---|---|
| 2026-10-04 | 하드웨어는 NU54-DK + 직접 만든 섀시 | 원본 Bala2 Fire 대신 보유한 보드·부품 사용 |
| 2026-10-04 | 펌웨어는 Zephyr (NCS v3.4.1), [nu54v-dk](https://github.com/AntonSangho/nu54v-dk) 구조를 따름 | 같은 보드의 브링업 코드(uart/cli/i2c/nvs/ble_nus)를 재사용 |
| 2026-10-04 | Part 1\~2는 원본 Bala2 모델로 먼저 진행, Part 2.5에서 내 섀시 모델 | 개념을 먼저 익히고, 모델링 오차와 학습 문제를 분리 |
| 2026-10-04 | 원본 폴더(`workspace/software`, `workspace/mechanical`, `Dockerfile.*`)는 수정하지 않음 | `upstream` 업데이트를 merge하기 쉽게 |
| 2026-10-04 | 블로그는 외부 블로그에 게시, 저장소에는 `blog/drafts/` 초안 | 팀원은 저장소에서 바로 읽고, 게시본 URL은 README에 링크 |
| 2026-10-04 | ~~Part 6 원격 조종은 BLE + Web Bluetooth~~ → 2026-10-06 Flutter 앱으로 변경 | nRF54L15에는 WiFi가 없음 |
| 2026-10-04 | 하드웨어 브링업을 Issue #9로 분리, Part 1\~2와 나란히 진행 | 강화학습 결과와 무관해서 병렬 가능, Part 2.5 측정값도 여기서 나옴 (회고 1 §4-1) |
| 2026-10-04 | 커밋 메시지에 `Co-Authored-By: Claude` 서명을 넣음 | nu54v-dk와 달리 이 저장소는 서명 유지 |
| 2026-10-05 | 컨테이너는 `-d --rm --name rl-robotics -e PUID/PGID`로 실행 | 터미널을 차지하지 않고, Jupyter에서 `workspace/` 저장이 됨 |
| 2026-10-05 | 값을 바꾸는 실험은 `docs/experiments.md`에 예측 → 결과 → 해석으로 기록 | 개념 답(`rl-notes.md`)과 실험 기록을 분리 |
| 2026-10-06 | 팀 3명이 담당을 나눔: 나는 시뮬레이션·학습, HW 담당은 기구(Blender, 3D 출력)·회로, 펌웨어는 다 같이 | 4주차 멘토 회의. 각자 저장소를 만들고 서로 collaborator로 참여 → 이 저장소는 내 학습 트랙 |
| 2026-10-06 | Part 6 조종 앱은 Flutter (BLE) | 팀 계획. Web Bluetooth는 튜토리얼을 따른 것이었음 |
| 2026-10-06 | 여러 대 중 로봇 선택은 QR 코드 먼저, NFC는 보류 | 멘토 추천. NFC 핀 P1.02/P1.03이 IMU의 I2C(Qwiic)와 겹침 |
| 2026-10-06 | 전용 PCB 보류 | PCB 제작 지원은 1등 팀만 |
| 2026-10-12 | 엔코더는 P2 폴링(100 µs 타이머, ×4)으로 시작, 최종 핀은 2번째 엔코더 때 | P2는 GPIO 인터럽트 불가 (`gpio2`에 `gpiote-instance` 없음 → -ENOTSUP). P1에는 자유 핀이 거의 없음 |
| 2026-10-12 | 펌웨어 플래시는 J-Link(`DISABLE_SWD` ON)로 | 온보드 DAP(pyOCD)는 이 보드에서 `No ACK`로 안 붙었음 (원인 미확정) |
| 2026-11-22 | Docker 이미지는 BuildKit(`docker buildx build --load`)으로 빌드 | 레거시 빌더는 `TARGETARCH`가 비고, webtop의 VOLUME `/config`에 RUN으로 쓴 파일을 버려서 62/80단계에서 실패 (회고 12) |
| 2026-11-23 | Part 2(Bala2로 PPO 학습)는 건너뛰고 Part 2.5 내 섀시 모델링부터 | Bala2 학습은 영상으로 확인했고, 11/25 발표 전에 내 로봇 모델이 더 중요. 학습은 내 MJCF로 처음 돌린다 |
| 2026-11-23 | 섀시 모델링은 내가 FreeCAD로 함 (HW 담당의 Blender 파일은 쓰지 않음) | 튜토리얼의 `mesh_export.py`·`inertia_utils.py` 흐름을 그대로 따라 익히기 위해 |
| 2026-10-06 | 블로그 초안(`blog/`)은 git에 넣지 않음 (`.gitignore`, 기존 Part 초안도 추적 해제) | 블로그 내용은 외부 블로그에만 둠. README에는 게시 URL만 링크 |
| 2026-11-24 | USB 없이 시험할 때 시작·정지는 외부 버튼 P1.09(P4-7), 상태는 파란 LED P2.09(P2-23, RUN이면 켜짐) | P1.09는 SW2 핀이라 풀업·인터럽트가 이미 있고, P2.09는 남은 마지막 LED 핀 |
| 2026-11-23 | 실물 정책의 바퀴 속도 관측은 최근 20 ms(4주기) 틱 합으로 (`policy vel avg 4`, 기본값) | 5 ms 틱 차이는 틱 1개 = 0.84 rad/s 계단이라 정책 출력이 튀어 떨림 (세션 15 시험 A·B·C2) |
| 2026-11-29 | Part 3의 남은 돌진은 펌웨어 보정 대신 **Part 4(#6) 도메인 랜덤화 재학습**으로 푼다 | 펌웨어 값은 이 로봇·배터리 상태에만 맞고, 모터 세기 차이(약 20 %)·pitch 오프셋 등을 정책이 견디게 하는 것이 튜토리얼 흐름이자 익힐 개념 (세션 21, 사용자 결정) |
| 2026-11-29 | Part 4 정책은 은닉 **32**, 실물 시험은 **보정 끔**(offset 0, scale 60) | 튜토리얼이 16을 DR에 작다고 했고, DR이 보정을 대신하는지 보려고 (세션 21, 사용자 결정) |
| 2026-11-29 | 실물 RUN은 버튼 전에 safety pitch를 여러 번 읽어 **±3° 안에 가만히** 있을 때 시작, 여러 RUN은 `policy_run_watch_multi.sh`로 매번 dump | 시작 직후 앞으로 돌던 RUN이 1.7 s 안에 넘어졌고, 버튼을 여러 번 누르면 dump가 덮어써짐 (세션 21) |
| 2026-11-29 | Part 6 조종 경로는 policy 펌웨어에 **BLE NUS**를 붙여 CLI부터 시험, 휴대폰은 OnePlus 3T(Android 9) | nu54v-dk `ble_nus`를 그대로 재사용, 앱 없이 nRF Toolbox로 경로·루프 영향을 먼저 확인 (세션 22) |
| 2026-11-29 | CLI는 CR과 **LF 둘 다 Enter**로 받음 (CR+LF는 한 번) | nRF Toolbox 등 BLE 터미널은 LF를 보냄 (세션 22) |
| 2026-12-01 | 휴대폰 조종 시험은 **Chrome Web Bluetooth 썸스틱 페이지**로 (Flutter 앱 전 시제품) | 원문 Part 6과 같은 브라우저 썸스틱 방식, 앱 없이 20 Hz 명령을 만들 수 있음. nRF Toolbox는 손으로 눌러야 함 (세션 25, 사용자 결정) |
| 2026-12-01 | **QR 코드로 로봇 선택은 하지 않음** (10-06 결정을 되돌림) | 사용자 결정 (세션 29). 앱은 광고 이름 `NU54-BAL`로 스캔해 연결 |
| 2026-12-01 | CLI는 로컬 UART 입력 뒤 **1초 동안 UART에 머묾**, 채널을 바꿀 때 줄 버퍼를 비우고 BLE의 묵은 입력은 버림 | 휴대폰 20 Hz 중 시리얼 `policy stop`이 5번 모두 묻힘 (한 글자씩 처리 + 줄 버퍼 공유). 고친 뒤 모두 첫 시도에 실행 (세션 25, 사용자 결정) |
| 2026-12-01 | 시연 RUN은 **케이블 없이 휴대폰만으로**, 기록은 RUN 뒤 로봇 USB를 꽂아 시리얼 `policy dump` (BLE dump는 쓰지 않음) | 케이블을 끌고는 시연이 어렵고, BLE dump는 보드를 멈추게 함. USB를 꽂아도 리셋되지 않아 RAM 기록이 남음 (세션 27, 사용자 결정) |
| 2026-12-01 | 시연에서 후진 대신 **흐름 + 180° 회전으로 돌아오기** | sel 5는 속도 명령을 약 27 %만 따라 vel −0.2에도 앞으로 감. 회전 귀환은 출발점 3 cm 안으로 돌아옴 (세션 27) |
| 2026-12-01 | 후진은 **펌웨어 `policy offset` −14°**(명령 0 흐름 −1.6 cm/s)로 한다. 11-29 "offset 보정 안 함"의 예외, 이어 학습 세 계열이 효과 없었기 때문 | 세션 28: 오프셋 DR 축소·램프·보상 값 재학습 모두 추종 불변. 실물에서 offset −14° + vel −1.0으로 뒤로 8.6 cm/s |

## 기록

### 2026-10-04 — Part 0 세팅

- `upstream` remote 추가 (`ShawnHymel/reinforcement-learning-for-robotics`)
- README 한국어 섹션·진행표, `docs/`, `blog/drafts/`, Issue 템플릿 추가
- 원본 하드웨어 분석: Bala2 Fire는 IMU가 Fire 코어(MPU6886)에, 모터·엔코더는 베이스의 STM32(I2C 0x3A)에 있음 → NU54-DK에서는 IMU, 모터 드라이버, 엔코더 입력을 모두 새로 구성해야 함
- `rl/onnx_actor_to_c.py`가 만드는 `actor.h`는 순수 C(`tanhf`만 사용)라서 Zephyr에서 그대로 쓸 수 있음

- README를 프로젝트 중심의 한국어 README로 다시 씀 (원본 튜토리얼 내용 제거, 출처·라이선스만 남김)
- BOM 기록: MPU-6050, TB6612FNG(칩 확인), JGA25-370 + 홀 엔코더 11 PPR, 바퀴 80 mm, 3S 18650, 5 V 벅 → [hardware.md](hardware.md)
- 남은 것: Docker 데몬이 꺼져 있어 이미지 빌드·스모크 테스트 못 함 (sudo 필요)
- 하드웨어 브링업을 Issue #9로 분리하고 Part 3(#5)에서 해당 항목을 뺌
- 회고: [retros/2026-10-04_session01_setup.md](retros/2026-10-04_session01_setup.md), 프로젝트 `CLAUDE.md` 추가

### 2026-10-04 — Docker 빌드, FreeCAD 교체, Part 1 요약 (기록 누락분)

- Docker 이미지 빌드 약 21분, 19.4 GB. 스모크 테스트 통과 (mujoco 3.7.0, torch 2.11.0+cpu, gymnasium 1.2.3, onnx 1.21.0)
- 원본 FCStd가 FreeCAD 1.1로 저장되어 있어 apt의 0.19 대신 1.1.4 AppImage 사용 → [setup.md](setup.md) §2
- `workspace/nu54/FreeCAD/scripts/mesh_export.py`: 원본 복사본, 출력 기본 위치를 `workspace/nu54/`로 바꾸고 원본 폴더에 쓰기를 막음
- Part 1 원문 요약 [summaries/part1-cad-to-mujoco.md](summaries/part1-cad-to-mujoco.md)

### 2026-10-05 — Part 0 완료, Part 1 시작

- 컨테이너를 백그라운드로 실행 (`docker run -d --name rl-robotics ...`), WebTop·TensorBoard 접속 확인 → Issue #1 닫음
- 컨테이너 권한 문제 해결: PUID 없이 띄우면 uid 911이라 `workspace/`에 저장 불가 → `-e PUID=$(id -u) -e PGID=$(id -g)`. `software/runs`(root 소유)는 chown. 실행 명령을 README·CLAUDE.md·setup.md에 반영
- Part 1: `test_motion.ipynb` 수동 조종, `rl-notes.md` Part 1 질문에 첫 답 작성
- PID 노트북을 `workspace/nu54/01-test-model-in-mujoco/`에 복사해 실행, 기본 게인(KP 7, KD 0.5)으로 서 있음 확인
- 실험 기록 문서 [experiments.md](experiments.md) 추가 (예측 → 결과 → 해석)
- 회고: [retros/2026-10-05_session02_part1-mujoco.md](retros/2026-10-05_session02_part1-mujoco.md)

### 2026-10-06 — 4주차 블로그, 팀 계획 반영

- 4주차 블로그 글 초안 작성 (`blog/drafts/week4-feedback-and-plan.md`, 붙여 넣기용 `.txt`). 멘토 회의 내용, 고친 계획, 시뮬레이션·학습 마일스톤(11/25 기준), 지금까지 한 일
- NFC 보류 이유 확인: nRF54L15는 NFC를 지원하지만 NFC 핀(P1.02/P1.03)을 IMU용 I2C로 씀 (`nu54v-dk/docs/06_i2c.md`)
- 블로그 초안은 git에서 뺌: `.gitignore`에 `blog/`, 기존 Part 초안 추적 해제, README·CLAUDE.md·Issue 템플릿과 Issue #2·#3·#5\~#8 문구 수정
- Part 6을 Flutter 앱 + QR 선택으로 변경: README 진행표·흐름, Issue #8 제목·체크리스트
- 모터(JGA25-370 엔코더 모터) 4개 선주문, 10/14 전 도착 예정
- 게시: https://blog.naver.com/atonrq/224433383333 → README "주간 블로그" 표

<!-- 새 기록은 이 아래에 추가 -->

### 2026-10-12 — HW 브링업: 모터 구동 증명 (Issue #9)

- 모터 도착. DP30-03C(6 V, 전류 제한 0.5 A)로 TB6612 단독 시험 → 회전, 0.04 A. 사진 `docs/images/hw-motor-test-6v.jpg`
- `firmware/` 새로 만듦: nu54v-dk(`b794911`)의 boards·scripts·ncs_config 복사, `projects/motor` = `module` 예제에서 led·shtc3를 빼고 `motor`(PWM20 20 kHz, P1.10, 방향 P2.00/P2.01), `enc`(P2.04/P2.05, 타이머 폴링 ×4) 모듈 추가. CLI: `motor a|b duty [ms]`, `motor stop|brake|info`, `enc info|clear|watch`
- 시험: 6 V 무부하, duty 20\~100 % 정회전, −40 % 역회전, 전류 0.04\~0.05 A. 엔코더 부호가 모터 방향과 일치(+7078 / −7175 틱, 3 s, 40 %, 약 9.9 rad/s)
- **`ENC_TICKS_PER_REV` = 1496 (기어비 1:34) 잠정**: 10바퀴 실측 14701 / 14955, 2차가 이론값과 0.03 % 일치 (1차는 손으로 덜 돌린 것으로 추정)
- 알아낸 것: ① 헤더 P2는 두 열(왼쪽 P2.xx, 오른쪽 P1.xx), `P1.0`(=P1.00)은 크리스털 핀 ② P2는 GPIO 인터럽트 불가 ③ `DISABLE_SWD` ON + J-Link일 때는 `JLinkExe`로 플래시하고, 이때 VCOM1(CLI)은 `if03` 포트 (J-Link를 꽂으면 `/dev/ttyACM*` 번호가 바뀜)
- Issue #9에 단계마다 코멘트, 체크리스트 갱신. README 진행표 HW 🟡
- 회고: [retros/2026-10-12_session03_hw-motor.md](retros/2026-10-12_session03_hw-motor.md)

### 2026-10-13 — 5주차 블로그

- 5주차 블로그 글 초안 작성 (`blog/drafts/week5-motor-bringup.txt`, 붙여 넣기용). 모터 구동과 엔코더 읽기 과정, 사용한 부품, 연결 정보(핀·커넥터 선 색), 테스트 코드 GitHub 링크(커밋 `06b6685` 기준), 막힌 것과 다음 계획, 멘토 질문
- 비어 있는 것: 모터 구동 영상, 엔코더 사진, 다른 팀원의 진행, 10/14 모임 논의
- 게시: https://blog.naver.com/atonrq/224440807065 → README 진행표 HW 줄에 링크

### 2026-10-15 — 전원부 검증 (Issue #10)

- Issue [#10](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/10) 생성: STELA POWER BOARD V2.1(TPS54560) + 3S2P 4400 mAh 배터리. 회로도가 없어 측정으로 구조를 읽음. TPS54560은 데이터시트 확인 (8핀 SO PowerPAD, EN 1.2 V 문턱·플로팅이면 켜짐, EN 절대 최대 8.4 V)
- 알아낸 것: ① 배터리 전압은 정상, 출력이 안 나온 이유는 **스위치 커넥터 J2가 열려 있어서** (`OL`). 두 핀을 단락하면 `라즈베리파이` 단자에 5 V대가 유지됨 ② 단락을 풀 때 출력이 서서히 내려가는 것은 출력 커패시터 방전이라 정상 ③ `인디게이터` 단자는 스위치 ON일 때 12 V (켜짐 표시용으로 추정, 충전 표시 아님) ④ 충전 IC는 안 보임. `충전`은 외부 충전기용 통로로 추정
- 충전 시험(12 V / 0.5 A, DP30-03C): 11.8 → 11.9 V로 미세 상승, 확정 못 함 (전압 차이가 작은 시험). 방전 후 재시험 예정
- 배터리 라벨의 440 mAh는 4400 mAh의 오기였음 (48.84 Wh와 일치)
- `hardware.md` §1·§5-4 갱신 (커밋 `b40a982`), #9에 #10 링크
- 회고: [retros/2026-10-15_session04_hw-power.md](retros/2026-10-15_session04_hw-power.md)

### 2026-10-17 — IMU 모듈과 pitch 부호 (Issue #11)

- I2C 인식(0x68)까지 확인한 뒤 Issue [#11](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/11)로 분리. 헤더 점퍼는 보드 표기 `P1.2`에 SCL, `P1.3`에 SDA (문서와 반대, 원인 미확정)
- `firmware/projects/motor`에 `imu` 모듈 추가: MPU-6050, DLPF 3 / 200 Hz / 자이로 ±500 dps / 가속도 ±2 g, 14바이트 한 번에 읽기, 자이로 바이어스 보정(RAM). CLI `imu info|read|watch|cal|clear`
- 시험: 칩 면을 위로 놓으면 정지 가속도 Z ≈ +1083 mg. 앞(핀 쪽)이 아래면 ax +, 자이로 Y −. 가속도 각도 38\~41°와 자이로 적분 42° 일치
- **결론: `pitch = +atan2(ax, az)`, `pitch_rate = −gy`** (시뮬레이션의 "앞으로 기울면 +"에 맞춤, 원본 펌웨어의 `−atan2`, `−gyro.x`와 다름). `hardware.md` §4·§5-6 반영, #11·#9 코멘트
- 남은 것: 자이로 바이어스가 보정할 때마다 달라짐(예열·반복 보정으로 안정성 확인 후 nvs 저장), 가속도 크기 1.02\~1.09 g (둘 다 #9에서 이어감). SDA/SCL 원인 확인은 생략하기로 하고 #11 닫음
- baram-term은 Claude가 직접 실행 (`.venv/bin/baram-term <if03 포트>`, 외부 제어는 이미 켜져 있었음)

### 2026-10-17 — 자이로 바이어스·가속도 오프셋 (Issue #9, 세션 6)

- 자이로 바이어스 3회 보정(30초 간격, 정지 고정, 칩 27.5 °C): 모두 −26 172 26 raw → 이전의 들쭉날쭉한 값은 자세를 옮긴 직후 보정한 탓
- 가속도 6면 평균: 오프셋 X +5 / Y +14 / Z +78 mg, 스케일 1.000 / 0.997 / 1.005 g → 1.02\~1.09 g의 원인은 Z 오프셋. 손으로 세운 면은 5\~12° 기울어 몇 mg 오차가 있음
- `motor` 프로젝트에 `nvs` 모듈(nu54v-dk에서 복사, Settings+ZMS) 추가. `imu`: 가속도 오프셋 상수 적용(`IMU_ACCEL_OFFSET_MG`), `imu cal`이 바이어스를 nvs에 저장하고 부팅 때 불러옴, `imu clear`는 저장값도 삭제. J-Link로 플래시, Z+ 면 |g| 1081 → 1000.4 mg, 리셋 후 바이어스 복원 확인
- 알아낸 것: `imu watch <ms>`의 인자는 기간이 아니라 출력 간격이고 키 입력이 올 때까지 돈다 (`baram-ctl send "imu watch 20" --timeout 2` 후 `send q`로 끊음)
- SDA/SCL 원인 확인은 하지 않기로 함 (사용자 결정). 회고: [retros/2026-10-17_session06_hw-imu-calibration.md](retros/2026-10-17_session06_hw-imu-calibration.md)

### 2026-10-18 — 모터 B 연결, PWM 핀 변경 (Issue #9, 세션 7)

- 핀 예산: STBY는 이미 3.3 V 고정이라 P2.04를 못 풀고 자유 핀은 P2.06 하나 → **모터 B 엔코더는 A상만(P2.06, ×2)**, 방향은 `motorGet()` 부호. `enc` 모듈에 single 채널 추가 (`ENC_B_DIR`), `enc watch <ms> [b]`
- 배선 사고: PWMA가 `1.0`(크리스털) → `1.1` → … 로 옮겨 다니며 못 찾음. 원인: **P1.10(LED2)이 헤더에 나와 있지 않다** (핀맵 이미지). 어제 어디에 꽂았는지 기록이 없었음. LED2 밝기 변화로 펌웨어는 정상임을 가른 뒤, 헤더를 멀티미터로 재다가 `1.11`·`1.13`이 3.3 V → 풀업(PMIC_INT, SW1)이지 PWM이 아님
- PWMB를 `1.13`(SW1 핀)에 꽂아 duty 고정 100 %로 돌았음 (duty 40 %와 100 %의 속도가 비슷해서 이상했음). `1.14`로 옮겨야 함
- **PWMA를 P1.10 → P1.12(헤더 `1.12`)로 변경**. 이후 duty에 따라 속도가 바뀜. 6 V, 70 %에서 A 5.92 V / 0.05 A
- 모터 A 엔코더 부호가 −로 나옴(배선을 다시 한 뒤) → `ENC_A_DIR = −1`. 두 바퀴는 같은 방향으로 돎
- 모터 B 10바퀴 실측 7546틱 (이론 748×10 = 7480, +0.9 %) → 기어비 1:34 확정에 가까움
- 3초, 6 V: 40 % → A +3063 (약 41 rpm), B +1103 (약 30 rpm). B가 약 70 % 속도
- 두 모터 동시 구동 (6 V, 40 %): 5.93 V / 0.03 A, 간섭 없음, 같은 방향
- **데드존 (6 V, 정지 시작 2초)**: A 30\~35 %, B 10\~15 %. B는 5 %마다 약 +110틱으로 선형. 같은 duty에서 두 바퀴가 다르게 움직이는 구간이 있음 → 실제 로봇에서는 duty 보정 필요
- **12 V 무부하 (5초 평균, duty 100 %)**: A 18.4 rad/s (176 rpm), B 18.8 rad/s (180 rpm), 전류 0.11 A. 정격 170 rpm과 일치
- 남은 것: 데드존 1 % 단위·역회전, 모터 A/B 바꿔 꽂아 A의 큰 데드존 원인(모터/배선) 구분, 스톨 전류, 배터리 전압에서 속도, 바퀴·섀시 질량

### 2026-10-18 — 핀 예산 재검토, 핀맵 확정 (Issue #9, 세션 8)

- 사용자가 회로도 PDF(`docs/NU54_DK_2026-07-13T15_16_09_UTC_SCH.pdf`)와 핀맵 이미지(`docs/images/NU54V-DK_pinoutfrom_baram.png`)를 추가. 헤더는 **P4(왼쪽)와 P2(오른쪽) 두 개**. **P1.10(LED2)은 P4-8번**에 있었고, 옛 이미지가 P4의 `1.10`을 빠뜨린 것이 세션 7 혼란의 원인
- 핀 예산: 자유 핀 7개(P2.00\~P2.06) 외에 LED 핀(P1.10, P1.14, P2.09, P2.07)과 버튼 핀(P1.13, P1.09, P1.08, P0.04, 입력 전용)을 쓸 수 있음. 피할 핀: P1.11·P2.08·P2.10(PMIC), P1.12(VBAT_MON + 100 nF), I2C, 시리얼 선. 그래서 "모터 B 엔코더는 A상만"은 핀이 모자라서가 아니었음
- 변경: **PWMA P1.12 → P1.10(P4-8)**, **모터 B B상(초록) P2.07(P2-21) 추가**. `enc.c`의 single 경로 삭제, 두 모터 모두 2상 ×4. 부호 `dir`: A +1, B −1 (+ 명령에서 count가 늘도록)
- 배선 시험: 처음에는 `motor b`로 두 바퀴가 같이 돎(선이 섞임) → 사용자가 TB6612 선을 표대로 다시 꽂아 해소. 이후 안 돈 것은 3번 모두 **파워서플라이가 꺼져 있었거나 선이 빠진 탓**이었음. 파란 선은 엔코더 전원 +(3.3 V)이고 모터 구동과 무관
- **데드존 재측정 (6 V, 정지 시작 2초)**: A·B 모두 5\~10 %(이전 A 30\~35 %, B 10\~15 %). 10 %에서 A 236 / B 272틱, 이후 5 %마다 약 +240틱 선형, 50 %에서 A 2195 / B 2237틱으로 속도도 거의 같음. A의 큰 데드존은 P1.12의 100 nF 부하 때문일 가능성이 큼 (모터·배선 교체는 하지 않아 단정은 못 함)
- `hardware.md` §3에 **확정 핀맵 표**(MCU 핀·헤더 핀 번호) 추가, 핀 예산·체크리스트 갱신
- 남은 것: 모터 B 10바퀴 ×4 틱(이론 1496/회전), 데드존 1 % 단위·역회전, 스톨 전류, 배터리 전압에서 속도, 바퀴·섀시 질량

### 2026-10-18 — 실측: 10바퀴, 데드존, 스톨 전류, 배터리 속도 (Issue #9, 세션 9)

- **모터 B 10바퀴(손, ×4)**: −15121틱 = 1512틱/회전, 이론(1496) 대비 +1.08 % (`err` 0). 어제 ×2도 +0.9 %라 `ENC_TICKS_PER_REV` = 1496 유지, 속도 환산 오차 약 1 %
- **데드존 1 % 단위·역회전 (6 V, 정지 시작 2초)**: 정회전 A 16 % / B 17 %, 역회전 A·B 14 %. 12\~18 %는 정지마찰 탓에 같은 duty에서도 움직였다 멈추는 불규칙 구간. 20 %는 정·역 대칭(A +734/−724, B +743/−745). 모델에는 데드존 ≈15 % 사용. **같은 날 오전의 5\~10 %와 모순, 원인 미확정** (파워서플라이는 6 V). P1.12의 100 nF 가설은 약해짐
- **스톨 전류 (6 V, 제한 1 A, 손으로 잡음)**: 50 % 0.2 A, 70 % 0.4 A(43틱), 100 % 0.8 A(987틱, 미끄러짐). 완전 스톨이 아니어서 6 V ≥0.8 A (하한), 12 V 환산 ≥1.6 A로 TB6612 지속 1.2 A 초과. PWM 평균 전류를 duty로 나눈 첫 추정은 틀려서 정정함. 펌웨어에서 duty 상한·넘어짐 시 모터 정지 필요(Part 3)
- **배터리(11.77 → 11.68 V) 무부하 100 %, 5초**: A 18.2 / B 18.4 rad/s (12 V 파워서플라이 대비 −1\~2 %)
- 한 모터 구동 중 다른 모터 엔코더가 수십\~수천 틱 움직임(진동으로 축이 돎, 무부하 값에는 영향 없음)
- 미완: 질량·무게중심·트랙 폭(저울이 없어 보류), 완전 스톨 값·스톨 토크, USB+VBAT 5 V 동시 연결 역류 확인
- 회고: [retros/2026-10-18_session09_hw-measurements.md](retros/2026-10-18_session09_hw-measurements.md)

### 2026-11-17 — 배선도대로 회로 검증: 모터 구동 시험 (Issue #9, 세션 10)

- 사용자가 Fritzing 배선도(`fritzing/nucode_selfbalancing_wired.fzz`, `wire_sketch.py`)를 만듦. 내용은 `hardware.md` §3 확정 핀맵과 같음. 펌웨어는 세션 9 그대로 (다시 플래시하지 않음), J-Link 연결, CLI는 VCOM1
- 시험 순서(각 2초): A ±30 % → B ±30 % → A·B 동시 +50 %. 판정: 틱 크기·부호, 다른 채널 0, 두 바퀴 방향(눈)
- **6 V → DC-DC → VM**: A ±1190 / B ±1230틱. **배터리 → DC-DC → VM**: A ±2610 / B ±2645, 50 % 동시 A 5546 / B 4596(약 92 rpm). 6 V 대비 ×2.2라서 VM 약 11\~12 V로 추정 (재지 않음). A·B 차 2 % 이내
- 빵판을 옮긴 뒤 다시 시험: 옮기기 전과 1 % 이내. 한 번 더 다시 연결한 뒤에도 한 번에 정상 (30 %에서 1\~2 % 낮음, 배터리 전압 저하로 추정)
- 겪은 문제: ① **DC-DC 스위치 J2 OFF 3번** (두 모터 모두 ±10틱 이하, 100 %에서 0틱) ② 파워서플라이를 VM에 직결했을 때 VM 3.7 V(접촉 불량), 이때 B가 A의 1/3로 느렸으나 다시 연결하자 사라짐 ③ 빵판 이동 뒤 **AIN1–AIN2 단락** → A만 0틱. `motor a 50`을 켜 두고 잰 TB6612 전압이 PWMA 1.6 V(정상), AIN1·AIN2 둘 다 1.6 V → 도통 시험으로 확인 ④ 고치면서 **AIN1 ↔ AIN2 뒤바뀜** → A 부호 반대, 두 바퀴 반대 방향 → 배선을 표대로 되돌림
- **최종 배선도** [images/wire_261117.png](images/wire_261117.png) (사용자 작성): DC-DC 12 V → TB6612 VM, 5 V → NU54-DK VBAT, 모터 A·B 엔코더 선 포함. `hardware.md` §3에 링크
- `hardware.md` §3 모터 전원 줄(배터리 → STELA J2 → VM)과 배선 점검 순서 추가. Issue #9 배선 항목 체크, 단계마다 코멘트 4개
- 부품 재배치하며 IMU 재배선: 처음엔 `i2c scan`에 0x68 없음(PMIC 0x6A만) → 다시 꽂자 WHO_AM_I 0x68. `imu` 모듈은 부팅 때만 초기화하므로 리셋 후 `init 1` (자이로 보정값 nvs에서 불러옴)
- **pitch 축·부호 재측정** (섀시 장착, 앞 = 배터리 커넥터 쪽, 손으로 기울임): 직립 (−45, −24, 949) mg, 앞으로 ax −990, 뒤로 ax +428(26.5°). 앞으로 기울이는 동안 자이로 Y +, 가속도 각 변화 27.3° ↔ 자이로 적분 27.0°. 10-17과 부호가 둘 다 반대 → **`pitch = −atan2(ax, az)`, `pitch_rate = +gy`로 시뮬레이션 식과 같음** (`hardware.md` §4, §5-6). 남음: 직립 −2.7° 원인(손 자세/장착 오프셋), 자이로 X 잔차 −0.9 dps → `imu cal` 다시
- 회고: [retros/2026-11-17_session10_hw-wiring-verify.md](retros/2026-11-17_session10_hw-wiring-verify.md)

### 2026-11-22 — 안전 펌웨어, VM·치수 실측, 보드 전원 VEXT로 이전 (Issue #9, 세션 11)

- Issue #9 본문의 pitch 식을 세션 10 결과(`−atan2(ax, az)`, `+gy`)로 고침
- **안전 펌웨어** (`firmware/projects/motor`): duty 상한 `HW_MOTOR_DUTY_MAX` 100 → **60 %** (12 V 스톨 ≥1.6 A, TB6612 지속 1.2 A → 1.2/1.6 ≈ 75 %인데 하한이라 여유), `motor max n`. 새 ap 모듈 `safety`(스레드 우선순위 4): 10 ms마다 `pitch = −atan2(ax, az)`, |pitch| > **45°** 3번 연속(30 ms) 또는 IMU 10번 연속 실패면 모터 정지·잠금, `safety info|reset|on|off`. `imu.c` raw 버퍼에 뮤텍스. 기준값은 사용자가 고름 (원본 펌웨어 0.79 rad와 같음, 시뮬레이션 종료는 30°)
- 시험: 부팅 때 누워 있으면 95°로 잠기고 `motor a 30` 거부. 두 모터 30 % 구동 중 앞으로 **+45.8°**, 뒤로 **−46.4°**에서 정지. 앞으로 기울면 + (시뮬레이션 부호와 같음)
- **VM**: 정지 배터리 11.733 V / VM 11.714 V, 60 % 두 모터 무부하 VM 11.674 V → STELA DC-DC가 배터리 전압을 거의 그대로 넘김, **VM ≈ 배터리**. 60 % 무부하 약 10.8 rad/s (A·B 차 0.3 %)
- **치수(자)**: 바퀴 바깥 끝 사이 285 mm, 바퀴 폭 40 mm → **트랙 폭 245 mm**, **바퀴 지름 75 mm** (사양 80 mm보다 6 % 작음, 반지름 0.0375 m). 사진 `images/*_261122.jpg`
- **보드 전원 입력 (회로도 시트 3)**: USB VBUS와 VEXT는 쇼트키(D2, D1) OR라 역류 없음. 그런데 그동안 5 V를 넣던 **VBAT는 BQ25186(1셀 충전 IC)의 배터리 핀** — USB·J-Link 연결 시 4.984 V (D4 ESD9B5.0 5.0 V 바로 아래). 사용자가 **STELA 5 V를 VEXT로 옮김** → 5 V만으로 부팅 OK, USB 연결 시 VBAT 4.097 V(충전 IC 출력), 모터 구동 중 리셋 없음
- `hardware.md` §1·§2·§3·§5-2·§5-4·§5-5 갱신, Issue #9 코멘트 2개 + 체크리스트. 배선도 `wire_261117.png`는 아직 VBAT로 그려져 있음
- 회고: [retros/2026-11-22_session11_hw-safety-power.md](retros/2026-11-22_session11_hw-safety-power.md)

### 2026-11-22 — Part 1 PID 외란 실험 A\~E (Issue #2, 세션 12)

- `rl-robotics` 이미지가 없어져 있었음, 루트 디스크 여유 11 GB. 캐시(약 9 GB)·Downloads 설치 파일(5.3 GB) 삭제, `build_qemu`·`linux-rpi`·`linux-stable`을 `/mnt/shared/projects`로 옮기고 심볼릭 링크 → 30 GB
- 빌드: 레거시 빌더(buildx 없음)로 두 번 실패 (`TARGETARCH` 빈 값, VOLUME `/config` 쓰기 소실) → 사용자가 `docker-buildx` 0.30.1 설치 → 성공(19.7 GB). 빌드 직후 BuildKit 캐시 15 GB로 루트 24 MB까지 떨어짐 → `docker builder prune -af`, 여유 9.4 GB
- 노트북 복사본에 키 반복 입력 무시(`KEY_DEBOUNCE` 0.3 s) 추가: WebTop에서 키 하나가 여러 번 들어가 힘이 저절로 바뀌었음
- **기준(ALPHA 0.99, KP 7, KD 0.5)은 0.05 N(0.1초)에도 굴러가다 넘어짐** (예측 1\~3 N). 굴러갈 때 `pitch (filtered)` ≈ 0인데 실제로는 기울어 있음
- A KD = 0: 0.05 N은 버팀, 30초 넘으면 넘어짐 · B KP = 20: 외란 없이 넘어짐 · C KP = 2: 서 있음, 0.05 N에 대개 넘어짐 · D ALPHA = 0.5: 바로 넘어짐 · **E 진짜 pitch: 넘어지지 않음, 세게 밀면 일정 속도로 계속 굴러감**
- 해석·정리는 사용자 요청으로 Claude가 초안을 씀 (표시해 둠, 사용자 검토 필요). `rl-notes.md`는 손대지 않음. 질문별 힌트(MJCF 줄 번호)는 회고 12 §4
- 사용자 질문 "왜 내 로봇이 아니라 Bala2로?" → 10/4 결정(개념 먼저, 모델링 오차와 분리) 설명. 숫자(0.05 N, 게인)는 내 로봇에 옮겨지지 않고 개념(추정 오차, 가속도계에 섞이는 바퀴 가속, PD에 위치·속도 없음)이 옮겨짐
- 회고: [retros/2026-11-22_session12_part1-pid-experiments.md](retros/2026-11-22_session12_part1-pid-experiments.md)

### 2026-11-23 — 내 섀시 모델링: 치수 → FreeCAD → MJCF → PPO 준비 (Issue #4, 세션 13)

- 결정: Part 2(Bala2 PPO)는 건너뛰고 Part 2.5부터, 모델링은 FreeCAD로 직접 (결정 사항 표). #3에 코멘트
- FreeCAD 1.1.4 AppImage를 이 데스크톱에 설치 (`~/Applications`, `freecad` 링크). `freecadcmd`로 Bala2 바퀴 관성이 MJCF 값과 같게 나오는지 확인
- 섀시 치수 실측 (자, 원점 = 바퀴 축 중심) → `hardware.md` §2-1. IMU 칩 (앞 45, 왼쪽 4.5, 위 37.5) mm, 보드 축 = 몸체 축
- `workspace/nu54/FreeCAD/scripts/build_nu54_model.py`로 상자·원기둥 모델 생성 → `nu54/nu54.FCStd`. 좌표는 Bala2와 같은 +X 왼쪽 / **−Y 앞**. 섀시는 고체 하나여야 함(Compound면 무게중심·관성 없음). 사용자가 GUI로 사진과 대조
- `mesh_export`로 STL 3개 (`rpy_degrees=(0,0,90)`)
- 질량(저울 없음): 모터 사양표(JGA25-370-1260, 105 g, 스톨 0.275 N·m) + 부피×밀도 → 섀시 917 g, 바퀴 45 g. 칼날 무게중심 30 mm(바퀴 포함) → 섀시 33 mm. **`inertia_utils`는 기하 중심(71.6 mm)에서 평행이동만 해서 pitch 관성을 1.8배 크게 잡음 → 부품별 합 사용** (사용자 결정). `hardware.md` §2-2
- `nu54/nu54.xml`: gear 0.165(ctrl 1 = duty 60 %), damping 0.0134(역기전력, 최고 속도 실측 10.8 rad/s에 맞춤), frictionloss 0.02(데드존), armature 5.8e-4(추정). MuJoCo에서 무게중심 30 mm, ctrl 1 → 10.82 rad/s 확인
- `test_motion_nu54` 손 조종: 사용자는 Bala2보다 어렵다고 느꼈지만 시뮬레이션으로는 3배 느리게 넘어짐(ctrl 0.2에서 0.45 s 대 0.15 s). 첫 키 0.1이 데드존 안이고 디바운스가 없어서로 추정
- PPO 준비: `workspace/nu54/02-balance-bot-with-ppo/` (env는 카메라만 바꿈, 노트북은 `/workspace/software`로 chdir해 TensorBoard에 보이게). 스모크 학습 정상, 약 1700 steps/s → 전체 약 40분
- 컨테이너가 홈 폴더에서 떠서 `~/workspace`(root 소유 빈 폴더)를 마운트하고 있었음 → 저장소에서 다시 띄움. `~/workspace` 삭제는 앱 터미널에서 sudo가 막혀 남아 있음
- 영상 스크립트 `docs/youtube/` 추가 (Part 1\~6). Part 3은 영상도 첫 배포가 실패하고 펌웨어 보정 4개로 섰음 → 우리는 그중 모터 부스트·데드밴드를 모델에 미리 넣음 (회고 13 §4)
- 회고: [retros/2026-11-23_session13_nu54-model.md](retros/2026-11-23_session13_nu54-model.md)

### 2026-11-23 — 내 섀시 모델로 PPO 커리큘럼 학습 (Issue #4, 세션 14)

- 컨테이너는 이미 저장소 루트에서 떠 있었음 (마운트·PUID 확인). 예측 3개(50초, ctrl 크기와 데드존, 2단계 초반 무너짐)는 모두 "모르겠음"으로 기록
- 첫 학습이 `PermissionError`: `workspace/software/runs/`와 `__pycache__`가 root 소유. 세션 13에서 `docker exec`(기본 root)로 스모크 학습을 돌린 탓 → `docker exec -u root ... chown 1000:1000`, CLAUDE.md 명령을 `docker exec -u abc`로
- **1단계**(균형만): 약 19분, 30만\~70만 step에서 에피소드 길이 급상승, 70만 이후 10000(50초) 고정, best mean return 9986. 학습 끝에 `explained_variance` NaN 경고 한 번 (return 분산 ≈ 0, 기록용 값이라 학습에 영향 없음)
- **2단계**(+ 위치 0.001, yaw 0.1): 약 19분, 처음부터 끝까지 길이 10000. return 9920 → 9950, entropy −0.31 → −3.73, 시작 때 clipfrac 0.14로 튐
- **물리 timestep은 학습·평가 모두 5 ms** (`nu54.xml`). 노트북의 `timestep=0.005`는 실시간 표시용 sleep. 세션 중 "학습 2 ms"라고 잘못 안내했다가 정정
- **원본 `evaluate()` 버그**: `RecordEpisodeStatistics`가 `max_steps`를 넘겨주지 않아 `num_steps` 2048(10.24초)에서 끊음 → 첫 평가 Mean return 2044. 노트북 복사본에 `num_steps=10_000` 50초 평가 셀 추가: 1단계 평균 9980, 2단계 9990
- 행동·이동 측정 셀 추가 (평균 행동 = ONNX, 샘플 행동 = 영상): 1단계 `|ctrl|` 중앙값 0.20, 반지름 약 0.8 m 원으로 천천히(50초에 1/3바퀴). 2단계 중앙값 0.010(0.12 미만 97 %), 평균 행동이면 6 cm만 움직이고 샘플 행동이면 거의 직선으로 1 m
- 사용자 관찰은 "1·2단계 모두 원을 그림" (처음 "직진"으로 골랐다가 정정). 숫자로는 1단계만 원
- `runs/`는 gitignore라 CSV·best model·`actor.onnx`(+`.data`)를 `workspace/nu54/02-balance-bot-with-ppo/results/phase1·phase2/`로 복사 (216 KB). TensorBoard 스크린샷 `images/part2-nu54-phase1*-{charts,losses}.png`
- `experiments.md` Part 2.5에 결과만 기록, 해석 칸은 비어 있음. Issue #4 재학습 항목 체크 + 코멘트
- 회고: [retros/2026-11-23_session14_nu54-ppo.md](retros/2026-11-23_session14_nu54-ppo.md)

### 2026-11-23 — Part 3 실물 배포: 정책 추론, 떨림 가설, 첫 자립 (Issue #5, 세션 15)

- 예측: 2단계 정책을 그대로 올리면 "흔들리다 넘어짐", 1단계보다 2단계가 더 잘 섬 (`experiments.md` Part 3)
- 관측 분석 질문 Q1\~Q4를 `rl-notes.md`에 추가. 사용자 답은 Q3(A = 왼쪽)만 확정, Q1 절반, Q2·Q4 모름
- **실물 확인: 모터 A = 왼쪽, B = 오른쪽, 둘 다 + duty = 앞으로, 엔코더도 +** (`hardware.md` §4). 도중에 엔코더 파란 선(3.3 V) 빠짐, IMU 선 흔들림 → safety `trip imu` (리셋으로 재초기화)
- 1단계 `actor.onnx`를 best model에서 다시 내보내고 두 단계 `actor.h` 생성 (MLP 4-16-16-2)
- 펌웨어 `firmware/projects/policy` (motor 복사): `policy` 모듈 5 ms 루프(우선순위 3), 상보필터 α 0.99, ctrl ±1 = duty ±60 % (0.1 % 단위 `motorSetX10`), `CONFIG_FPU` 켬. CLI `policy info|test|sel|dry|start|stop|watch|vel|dump`
- `policy test`: ONNX와 오차 5e-6, 추론 약 110 µs (`-Og`). DRY: overrun 0, 한 step 처리 최대 0.7 ms (대부분 I2C)
- DRY로 §4 체크 자료: 앞으로 기울이면 pitch·rate +, 바퀴를 앞으로 돌리면 vel +, 반 바퀴 약 800틱. 체크 표시는 사용자
- **RUN (손으로 잡음)**: 2단계·1단계 모두 덜덜 떨림, 1단계가 더 심하고 뒤로 3.4° 기운 채
- **떨림 가설 (사용자)**: 틱 1개 = 0.84 rad/s라 바퀴 속도 관측이 0과 0.84 사이를 튐 → 출력이 튀고 바퀴가 돌았다 멈췄다. 시험 A(20 ms 평균) \|Δduty\| 25.0 → 1.1 %p, B(0 고정) 0.3 %p, 둘 다 떨림 사라짐 (잡은 채라 duty가 데드존 아래)
- **손 떼기 (2단계 + avg 4)**: 뒤의 물체에 부딪힌 1회 뒤 넓은 곳에서 **10초, 20초 섬** (USB 선 연결). 손을 떼면 뒤로 약 −6 rad/s 달린 뒤 떨면서 섬, 좌우 duty가 자주 반대 부호
- 버튼(SW1) 시작·정지, 60초 RAM 기록 `policy dump`, 기본값 avg 4 펌웨어를 **빌드만 하고 플래시 못 함** (J-Link 케이블 분리). 사용자는 외부 버튼을 달아 다음에 시험
- 기록: `workspace/nu54/03-sim-to-real/results/` (RUN 1·2, A, B, C, C2, V)
- 회고: [retros/2026-11-23_session15_part3-sim-to-real.md](retros/2026-11-23_session15_part3-sim-to-real.md)

### 2026-11-24\~25 — 외부 버튼·상태 LED, USB 없이 손 떼기, 재부팅 원인 (Issue #5, 세션 16)

- 사용자가 외부 버튼(아케이드 마이크로스위치, COM → GND, NO → P1.09 = P4-7)과 파란 LED(P2.09 = P2-23, **저항 없음**, 공간 부족)를 연결. 펌웨어 `policy`: SW1 또는 외부 버튼으로 시작·정지, LED는 20 ms마다 `mode == RUN`으로 맞춤 (trip·넘어짐에도 꺼짐). 버튼 인식(누운 채 `tilted`)·LED·모터 확인
- 예측 D1: "60초 내내 섬, 떨림은 세션 15와 비슷"
- **D1**: 3초 뒤 넘어짐, 한쪽 바퀴만 움직이는 듯. USB를 꽂아 보니 보드가 재부팅돼 기록 없음 → 부팅 로그에 `Reset cause`(hwinfo, 읽고 지움)와 `Boot count`(nvs) 추가
- **D1-2**: 재부팅 없음. 왼쪽 \|duty\| 19.8 % / 오른쪽 9.8 %인데 바퀴 속도 0.10 / 0.65 rad/s → 바퀴 든 채 `motor a 30` 2초: 바퀴는 도는데 엔코더 0틱 → **모터 A 엔코더 노랑 선 오배선**. 고친 뒤 A +2494 / B +2558틱. RUN 전 손 회전 점검(+748)은 통과했었음
- **D1-3**: 스스로 서기는 나아졌으나 LED가 꺼짐 → 부팅 횟수 1 → 8, 리셋 원인 none(전원 끊김). 세션 15는 USB가 보드에 전원을 대서 드러나지 않았음
- 사용자가 빵판을 빼고 모두 선으로 재배선 → IMU·엔코더·버튼·LED·모터 A·B 정·역 점검 통과 (`hardware.md` §3). 재배선 중 버튼 NO 선 한 번 잘못 꽂음
- **D1-4** (배터리): 부팅 횟수 24 → 44 (재부팅 20번). 사용자 추정: **STELA J2 스위치가 납땜 없이 선을 꼬아 연결**되어 떨림에 끊김. 좌우 균형은 회복(24.6 / 23.0 %). 마지막 RUN 3.2초: 두 바퀴 −7 → −9.7 rad/s로 뒤로 가속, duty 상한 60 %에 닿은 뒤 뒤로 넘어짐
- **D1-5** (J2 고친 뒤): 부팅 횟수 44 그대로 → 재부팅 해결. 손을 댄 채 17초, duty 상한 도달 2 % 이하
- `rl-notes.md` Q6(엔코더 오배선과 정책 반응), Q7(pitch 0과 실제 균형 각도) 추가. Issue #5 코멘트
- 기록: `workspace/nu54/03-sim-to-real/results/2026-11-24_runD1_*`, `2026-11-25_runD1-4_*`, `2026-11-25_runD1-5_*`
- 회고: [retros/2026-11-25_session16_part3-no-usb.md](retros/2026-11-25_session16_part3-no-usb.md)

### 2026-11-26\~27 — 균형점 측정, `policy offset`, 납땜 재배선 점검 (Issue #5, 세션 17)

- 사용자가 회로를 납땜으로 고정. 버튼을 눌러도 LED가 안 켜지는 경우를 코드로 정리: 2초 뒤 \|pitch\| ≥ 10°(`button: tilted`), safety 재trip, 켜졌다 바로 꺼짐(tip·재부팅), 2초 대기 중·짧은 누름 무시, DRY 중이면 정지로 동작
- **균형점 측정** (모터 끔, `safety info` 10번씩): 손가락에 받친 자세·케이블이 당긴 측정은 빼고, 두 손가락 사이에서 닿지 않게 혼자 서는 자세 2회 +11.6° / +7.5° → **IMU pitch 약 +6\~+12°(가운데 +9.5°)**. "손끝에 힘이 안 느껴짐"은 설명이 필요했음 → 두 손가락 집게 방법 (`hardware.md` §5-6)
- **펌웨어** `policy offset [deg]` (기본 0, 리셋하면 0): 정책 입력 = pitch − offset, 상보필터 offset에서 시작, 버튼 시작 \|pitch − offset\| < 10°. J-Link 플래시, DRY로 −0.006 − 0.166 = −0.171 rad 확인
- **납땜 재배선 문제**: 엔코더 3.3 V 미연결(두 엔코더 0틱, 전원 LED 꺼짐, 모터 구동 중 IMU 읽기 실패 → safety trip `imu`) → 두 엔코더 초록 선(B상) 접촉 불량(모터를 켜 둔 채 `enc info` 반복 → B상만 1 고정). 고친 뒤 A +2541 / −2529, B +2618 / −2570틱 (2.3 %). 공통 GND 질문에 답함 (분리하지 않음, 한 점 연결) (`hardware.md` §3)
- 사용자 예측: O1 "기울었다고 보고 바퀴를 반대쪽으로", O4 "너무 많이 움직여 불안정"
- **O1 (offset 0)**: 손으로 받쳐야 섬, 16.8초, 앞으로 0.23 m · **O2 (6)**: 시작 자세 −4\~−8°라 처음엔 `tilted`. 3초 만에 앞으로 +9 rad/s · **O3 (9.5)**: O2보다 빨리, 2초에 +8.4 rad/s, 상한 도달 40\~62 % → **offset을 키울수록 앞으로 더 빨리**. O4는 하지 않음 (`experiments.md` Part 3)
- `policy dump`는 마지막 RUN만 남아 O2 첫 시도가 덮어써짐 → "정지 뒤 버튼 누르지 않기"
- **질량 실측**: 배터리 뺀 로봇 821.1 g + 배터리 274.8 g = 1095.9 g (모델 1007 g, +8.8 %, 배터리 외 +104 g). 바퀴는 못 뺌. `nu54.xml`은 Part 4 때 반영 (`hardware.md` §2-2)
- 사용자 질문 "전체 몇 %?" → 단계 기준 약 50 % (Part 3 진행 중, 4\~6 남음)
- Issue #5·#9 코멘트. 기록 `workspace/nu54/03-sim-to-real/results/2026-11-27_runO1_*`, `runO2_*`, `runO3_*`
- 회고: [retros/2026-11-27_session17_part3-pitch-offset.md](retros/2026-11-27_session17_part3-pitch-offset.md)

### 2026-11-27 — 배율 `policy scale`, 115초 자립 (Issue #5, 세션 18)

- RUN 전 점검: 모터 A +2531 / B +2586틱, 두 바퀴 + duty에 앞으로 (사용자 눈 확인). baram-term은 Claude가 VCOM1로 띄움
- 사용자 결정: Q7은 넘어가고 실물 RUN 먼저 ("로봇이 동작하는지 파악이 우선")
- **O5** (offset −6, 배율 60): 예측 "제자리에서 오래 섬" → 1초쯤 서다 앞으로 돌진 (앞 물건에 받침). offset 9.5 / 6 / −6 모두 앞으로 돌진. 1.1\~1.9 s 정책 pitch −0.03(뒤)인데 바퀴 +5 → +10 rad/s
- **정책 입력 확인**: 호스트에서 `actor_phase2.c` 컴파일. vel +5 → 행동 +0.62, pitch +0.05 → +0.17, O5 1.4 s 입력 → +0.9 (`experiments.md` 표). 질문 4개는 사용자가 넘어감
- **시뮬레이션 확인** (컨테이너, `actor.onnx`): 부호는 실물과 같음. 바퀴 +5·+8 rad/s로 굴러가며 시작해도 시뮬레이션은 바퀴가 느려지며 10초 섬. 바퀴 든 채 duty 30 % 2초: 시뮬레이션 2170틱 / 실물 약 2600틱 (+17\~25 %)
- **펌웨어** `policy scale <duty%>` (10\~60, 기본 60, 리셋하면 60). `info`·`dump` 첫 줄에 offset·scale·vel 표시. J-Link 플래시, DRY로 act 0.016 → duty 0.8 % 확인
- **S1** (50 %): 3초 제자리 → pitch 0 근처인데 바퀴가 천천히 빨라져 4.85초에 앞으로 넘어짐 · **S2** (40 %): 서지 못하고 2초에 넘어짐 (상한 40 %에서 버티지 못함) · **S3** (50 %, S1 반복): **115초 자립 후 버튼 정지**, 마지막 60초 \|pitch\| 최대 1.4°, duty 약 10 %, 상한 도달 0 %, 0.25 m 흐름, `imu fail 3`
- 넘어진 뒤에는 safety가 `tip`으로 잠겨 버튼 시작이 안 됨 → RUN 사이에 `safety reset`
- Issue #5 코멘트. 기록 `workspace/nu54/03-sim-to-real/results/2026-11-27_runO5_*`, `runS1_*`, `runS2_*`, `runS3_*`
- **S4** (영상 촬영, 같은 조건): 25초 제자리 → 앞으로 전진 시작, 27.4초에 버튼 정지. 성공 2/3회 (S1 3초, S3 115초, S4 25초)
- 회고: [retros/2026-11-27_session18_part3-ctrl-scale.md](retros/2026-11-27_session18_part3-ctrl-scale.md)

### 2026-11-29 — 작업 환경을 노트북(victus16)으로 이전 (Issue #5, 세션 19)

- 데스크톱(ubuntu22)에 SSH로 접속해 노트북과 비교. 노트북은 세션 15에서 멈춰 있어 `git pull`로 세션 18까지 맞춤
- 노트북에서 `rl-robotics` 이미지를 일반 `docker build`로 새로 빌드 (19.4 GB, buildx 불필요). 컨테이너 기동, WebTop 200, mujoco 3.7.0·torch 2.11.0 import 확인
- `fw build --project projects/policy` 성공 (FLASH 105724 B, RAM 52416 B). 데스크톱 빌드와 날짜 문자열 7바이트만 다름. 보드에 올라가 있던 펌웨어는 데스크톱 빌드와 0바이트 차이였음
- J-Link(SWD)로 노트북에서 플래시 후 읽어서 검증(0바이트 차이), baram-term을 VCOM1(`-if03`)에 띄워 `baram-ctl` 제어 확인
- 실물 RUN (`policy sel 2`, `scale 50`, `offset -6`, avg 4, USB 연결): 바닥에서 띄운 벤치 확인은 바퀴가 앞으로 약 8 rad/s로 돎. 바닥에서는 손을 떼도 20초 자립, 선은 당기지 않음 (사용자 관찰). \|pitch\| ±1° 이내, safety trip 0
- 노트북에서 추가로 필요한 것: 데스크톱에만 있는 `blog/`, `docs/youtube/`(git 제외). 메모리는 데스크톱 것을 병합함
- 기록 `workspace/nu54/03-sim-to-real/results/2026-11-29_laptop-check_*`, `laptop-floor_*`

### 2026-11-29 — 재현성 시험, I2C 0.5초 멈춤 수정 (Issue #5, 세션 20)

- 예측 (사용자): 같은 조건(phase2, scale 50, offset −6, avg 4) 5회 중 **2\~3회** 60초 이상. 조건은 **USB 꽂은 채** (S1\~S4는 USB 없음)
- RUN 전 점검: 모터 A +2609 / B +2665틱 (2.1 %), 두 바퀴 앞으로 (사용자 눈 확인)
- **R1**: 18초 제자리 뒤 갑자기 뒤로 넘어짐. 마지막 기록도 pitch 0.000 → `policy info` **period 최대 500276 µs, overrun 1**, `imu fail` +2. 원인: Zephyr nRF I2C 전송 타임아웃 기본 500 ms (`CONFIG_I2C_NRFX_TRANSFER_TIMEOUT`), 우리 `i2cReadBytes()`는 timeout 인자를 쓰지 않음 → IMU 읽기가 한 번 막히면 제어 루프가 0.5초 멈추고, 실패 처리로 duty 0
- **펌웨어**: `prj.conf`에 타임아웃 3 ms (타임아웃이면 드라이버가 버스 복구), `policy.c`는 IMU 실패 1\~2회면 직전 duty 유지, 3회 연속이면 0, 못 읽은 step만큼 자이로 dt 보정, `policy info`에 `run max`. 빌드(FLASH 105816 B) → J-Link 플래시·verify → DRY overrun 0
- **R2\~R7** (수정 뒤): R2 86초 뒤 기댐 ✅ · R3 무효(공간 부족) · R4 12초 앞으로 돌진 ❌ · R5 55.7초 장애물로 중단 · R6 60초 ✅ (0.00 m) · R7 67초 ✅ (0.00 m) → **5회 중 3회 성공, 예측과 같음**. 수정 뒤 `imu fail` 최대 8회(연속 최대 2)에도 overrun 0
- 운영: 안내가 모호해 R2는 버튼을 누르지 않고 기다림 → R3부터 **정지는 Claude가 감시 스크립트로 60초에 CLI 정지**. RUN 중 dump하면 링버퍼가 섞임 → 정지 뒤 dump. R3·R5는 공간 부족 → 앞을 1 m 이상 비움. J-Link 케이블은 R4부터 뺌
- 기록 `workspace/nu54/03-sim-to-real/results/2026-11-29_runR1\~R7_*`, `experiments.md` "재현성 (세션 20)" (해석 칸은 사용자). Issue #5 코멘트
- 회고: [retros/2026-11-29_session20_part3-repeatability.md](retros/2026-11-29_session20_part3-repeatability.md)

### 2026-11-29 — IMU 실패 원인, Part 4 도메인 랜덤화, 보정 없이 실물 자립 (Issue #5 → #6, 세션 21)

- **IMU 읽기 실패 원인** (#5): 바퀴를 띄우고 DRY + safety로 초당 약 300회 읽기. 모터 끔 3분 0회 · 30 % 일정 3분 0회 · ±40 % 방향 전환 2분 1회 → 일정하게 도는 모터 잡음은 원인 아님. 남은 후보: 바닥 하중 전류, 빠른 방향 전환, 선 흔들림 (`hardware.md` §5-6)
- 결정: Part 3의 남은 돌진은 펌웨어 보정 대신 Part 4 재학습으로 (예측 5/5)
- **DR env·노트북 복사** (`workspace/nu54/04-domain-randomization/`): 원본 + 에피소드마다 pitch 오프셋, 펌웨어와 같은 엔코더식 바퀴 속도(1496틱, 20 ms 평균). 은닉 32, 7단계, 모터 세기 0.9\~1.3, 오프셋 ±0.1 rad. 원문은 web-fetch로 일부만 읽힘 (숫자는 원본 노트북 코드)
- **학습은 데스크톱(ubuntu22, 192.168.124.106)에서 헤드리스** (`NU54_RENDER=0`, `jupyter nbconvert --execute`), 약 5100 step/s로 7단계 51분. 결과는 rsync로 노트북에. 데스크톱은 18:07부터 응답 없음 → 후속 학습은 노트북에서 3개 병렬(단계당 약 7분)
- 예측 "3단계 시작 직후 가장 크게 떨어짐" → 실제는 단계 중간\~끝, 6단계 끝에 크게 무너짐 (마지막 20 에피소드 1399)
- **시뮬레이션 견고성** (`eval_robustness.py`, 평균 행동): 넘어짐 세션 14 정책 26/45 → 7단계 2/45
- 펌웨어 `policy sel 3`(7단계)·`sel 4`(9b2) 추가, 추론 약 315\~330 µs, DRY overrun 0. **앱 세션(세션 22)이 같은 `firmware/projects/policy`에 BLE를 넣어** 빌드에 섞임 (FLASH 105 → 253 KB). 앱 세션이 올린 이미지에는 sel 3이 없어 다시 플래시
- **실물 sel 3** (offset 0, scale 60): 버틴 RUN 모두 정책 pitch −0.04\~−0.13 rad로 앞으로 흐름, 외란 없는 4번 중 2번은 시작 1.7 s 안에 앞으로 넘어짐 (손 뗀 직후 pitch rate가 계속 +). 밀친 DR2는 바퀴가 0.5 s 주기로 오가다 넘어짐. 시뮬레이션에서 오프셋 −0.12 rad를 넣으면 같은 흐름 (+1.95 rad/s)
- **후속 학습** (7단계 best에서, 오프셋 ±0.15): 위치 벌점 0.001(8)·0.01(9a)·0.05(9b)·0.2(9c)·9b에서 한 번 더(9b2). 범위만 넓힌 8은 넘어짐 30/75로 나빠짐 (예측 "흐름 비슷"), **9b2는 0/75, 흐름 약 27 %**
- **실물 sel 4 (9b2, 보정 없음)**: 예측 "덜 흐름", "5/5" → **60 s 1회 + 40초 기준 5/5, 6번 모두 넘어지지 않음**, 약 1.6\~2.8 cm/s. 공간(약 1.2 m) 때문에 40초 기준으로 바꿈
- **밀기 회복** (시뮬레이션): 0.1 s 동안 2 N에 7단계는 버팀, 9b2는 넘어짐. 학습 때 밀기는 0.3 N × 5 ms
- 운영: 버튼 전 safety pitch를 여러 번 읽어 ±3° 확인, `firmware/scripts/policy_run_watch_multi.sh`(RUN마다 자동 dump), RUN 전 점검에서 **J2가 두 번 꺼져 있었음**, J-Link `Target voltage too low` = 케이블이 보드에서 빠짐, CLI 정지 시점에 사용자가 잡아야 함
- `rl-notes.md` Part 4 질문 추가 (왜 앞으로 흐르나). `experiments.md` 해석 칸은 사용자
- 기록 `workspace/nu54/04-domain-randomization/results/` (phase1\~9b2, `real/`, `eval*.txt`), Issue #5·#6 코멘트
- 회고: [retros/2026-11-29_session21_part4-domain-randomization.md](retros/2026-11-29_session21_part4-domain-randomization.md)

### 2026-11-29 — Part 6 BLE NUS를 policy 펌웨어에 추가, 휴대폰에서 CLI 시험 (Issue #8, 세션 22)

- 휴대폰 검토: OnePlus 3T(A3003, OxygenOS 9.0.6 = Android 9, API 28), BT 4.2 LE → Flutter·BLE 가능, 1M PHY만. Android 9는 BLE 스캔에 위치 권한 + 위치 ON 필요
- 원문 Part 6 코드 확인: **WiFi AP + WebSocket + 브라우저 썸스틱**(Web Bluetooth 아님), `{vel, yaw}` −1\~1을 50 ms마다, 끊기면 0, 관측 6개(Part 5 명령 조건 정책). Issue #8 본문 수정
- **펌웨어**: nu54v-dk `ble_nus`의 BLE 드라이버·cli_mgr 채널 전환·`firmware/conf/ble*.conf`를 `projects/policy`에 복사, 광고 이름 `NU54-BAL`. `cli.c`가 LF도 Enter로 받게 수정. FLASH 242 KB, RAM 80 KB. J-Link 플래시 (세션 21의 `policy sel 3` 변경도 함께 올라감)
- **시험** (adb로 휴대폰 화면 캡처·조작, `~/Android/Sdk/platform-tools/adb`): nRF Connect 4.29는 쓰기 창이 텍스트만이라 CR을 못 붙이고, MTU 요청이 없으면 20 B 넘는 쓰기가 `GATT REQ NOT SUPPORTED` → **nRF Toolbox(UART)** 로 바꿔 `policy info`·`dry`·`stop` 실행 확인. 연결 30 ms / 감시 4 s, MTU 244(Toolbox 요청), 데이터 길이 123
- **루프 영향** (`policy dry`, 모터 꺼짐): 연결 없음 10.6 s 주기 4460\~5100 µs·작업 최대 788 µs → 휴대폰 연결 24.6 s 4143\~5155 µs·864 µs, 둘 다 overrun 0·imu fail 0. 20 Hz 명령·RUN 중은 아직
- 운영: 휴대폰 adb는 USB 모드를 "파일 전송(MTP)"으로 바꿔야 권한이 생김(udev 규칙 없음). 연결은 하나만이라 nRF Connect가 쥐고 있으면 광고가 멈춤 → 앱 강제 종료로 해제. 휴대폰 연결 중 시리얼로 보낸 첫 명령은 채널 전환에 묻힐 수 있음
- Issue #8 본문·코멘트 갱신
- 회고: [retros/2026-11-29_session22_part6-ble-nus.md](retros/2026-11-29_session22_part6-ble-nus.md)

### 2026-11-29 — 블로그 초안: 내 로봇 모델링부터 도메인 랜덤화까지 (Part 2.5\~4)

- 데스크톱에만 있던 `blog/tone.md`와 지난 초안 2편(HW 브링업, PID 외란 실험)을 노트북 `blog/`로 복사 (git 제외)
- 초안 `blog/drafts/sim-to-real-balance.md`(+ 붙여 넣기용 `.txt`, 약 7700자): 한 편으로 (사용자 결정). FreeCAD 모델·관성·모터 맞춤 → PPO 2단계 → 보드에서 정책 실행 → 20 ms 바퀴 속도 → 버튼·배선 → offset·scale 보정, 115초 → I2C 3 ms → DR 7단계 → 위치 벌점 9b2, 보정 없이 6/6. 링크는 커밋 `5debda4` 기준
- 영상 자리 2곳: 시뮬레이션 화면, 세션 18 S4 실물 (사용자 선택). 7단계 학습 곡선 캡처는 아직 없음
- 게시 후 URL을 README 진행표(2.5·3·4 줄)에 링크할 것
- 사용자 수정 반영: Part 2 건너뛴 문단 삭제, "튜토리얼"·Part 번호 언급 삭제(독자는 모름), 강조 인용구("…") 7개, 학습 곡선 읽기 절 추가(CSV 구간 통계: 30만 step까지 약 1초, 50만대 첫 50초, 90만 이후 전부 50초, 2단계 점수 9920 → 9950), 정책 루프 도식 `docs/images/policy_loop_5ms.svg·png` 추가, 흐름 줄이기 절 쉽게 다시 씀
- `/humanize-korean` standard 경로(진단 + 윤문 1회): 연결어미 쉼표 z +5.46 → −0.52, 문자 변경률 3.8 %, golden PASS. 서법 경고 2건은 문장 분할이라 직접 확인 후 통과, 두 문장은 손으로 다듬음. 윤문 전 초안은 `blog/drafts/_workspace/2026-11-29-001-db09/draft_before_humanize.md`

### 2026-11-29 — Part 5 명령 조건 학습, 실물에서 회전·속도 명령 (Issue #7, 세션 23)

- **복사·수정** (`workspace/nu54/05-command-conditioning/`): `balance_bot_env_cmd.py` = 원본 + Part 4 NU54 변경(엔코더식 바퀴 속도, pitch 오프셋, 카메라). 노트북 `train_with_ppo_cmd_nu54.ipynb` = 원본 10단계, 은닉 48, env 4개, `NU54_RENDER`·`NU54_DEBUG`·`NU54_VEL_MAX`·`NU54_YAW_MAX`·`NU54_POS_PENALTY`
- **명령 크기 (사용자 결정)**: vel 1 = 0.25 m/s, yaw 1 = 1.0 rad/s (원본 0.5·1.5). ctrl 1이면 바퀴 최대 약 12 rad/s = 0.46 m/s. sigma는 (내 최대 / 원본 최대)² 배 (0.025, 0.044)
- DR 추가 시점: 6단계 엔코더식 바퀴 속도, 8단계 오프셋 ±0.15 + 위치 벌점 0.05 (Part 4 9b2), 9단계 모터 세기 0.9\~1.3
- 예측: "+1이면 거의 목표 속도", "3단계 떨어졌다가 회복"
- **학습**: 노트북 헤드리스 1시간 7분 (약 4600 step/s). 3단계 29076 → 21013 → 23917, 가장 크게 떨어진 것은 5단계(에피소드 중 명령 바꿈) 2089 → 24319
- **명령 추종 (시뮬레이션, `eval_cmd_tracking.py`)**: 10단계 yaw 목표의 92\~97 %, 속도 24\~29 %, 9개 명령 모두 넘어지지 않음. 오프셋 −0.1이면 명령 0에서 +5.7 cm/s, +1이면 0.8 s에 넘어짐
- **펌웨어**: `policy sel 5` (`actor_cmd.h`, 관측 6개 — sel 1\~4는 앞 4개만 읽음), `policy cmd <vel> <yaw>`·`cmd timeout <ms>`, 멈추면 cmd 0, dump·watch에 cmd 열. FLASH 266 KB, RAM 85 KB, 추론 약 680 µs, DRY overrun 0·작업 최대 1.5 ms. `policy test` 5개 정책 ONNX 일치. J-Link 플래시·verify
- 스크립트: `firmware/scripts/policy_run_cmd_seq.sh` (시각별 cmd → CLI 정지 → dump), `policy_dump_summary.py` 11열 대응 (cmd·바퀴 차)
- **실물** (offset 0, scale 60, USB, 모두 넘어지지 않음): 명령 0 → 5.5·7.1 cm/s 앞으로 (예측 "sel 4보다 더 흐름") · vel −0.3 → 6.8 cm/s (예측 "거의 제자리") · vel −1.0 → 3.3 cm/s (예측 "여전히 앞으로") · yaw ±0.5 두 번 → 엔코더 yaw +0.58\~0.60 / −0.54 rad/s, 사용자 "왼쪽으로 돌다 오른쪽으로" (예측 "느리다")
- RUN 4 뒤 사용자가 버튼을 한 번 더 눌러 시작한 직후 **power-on 재부팅** (부팅 횟수 103, USB 연결 중) → sel 2로 돌아간 것을 `policy cmd`의 "ignored by this model"로 발견
- 공간 약 1.2 m라 RUN마다 15\~23 s에서 버튼·CLI 정지
- `rl-notes.md` Part 5 질문 5개, `experiments.md` Part 5 (해석 칸은 사용자), Issue #7 코멘트
- 시연 계획 Issue [#12](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/12): 스스로 서기 + 회전 명령 중심 (앞뒤 조이스틱은 뺌), RL vs PID는 시뮬레이션 나란히 비교
- 회고: [retros/2026-11-29_session23_part5-command.md](retros/2026-11-29_session23_part5-command.md)

### 2026-12-01 — 시뮬레이션 PD vs RL 비교와 시연 영상 (Issue #12, #7, 세션 24)

- 원본 `pid_command_test.ipynb`는 Part 1 PD에 `PITCH_OFFSET`만 더한 것 → pitch 관측 오프셋 조건과 같은 식
- **스크립트** `workspace/nu54/05-command-conditioning/compare_pd_rl.py`: PD(`clamp(KP·pitch + KD·rate)`)와 RL sel 3·4·5(평균 행동)가 같은 관측(상보 필터, 자이로, 엔코더식 바퀴 속도)을 받음. 30초, 시드 3개, 5초에 무게중심 0.1초 밀기(`mj_applyFT` → `qfrc_applied`, env가 지우지 않음), 질량 ×1.2, 오프셋 ±0.1. `grid`는 PD 게인 30가지
- 예측 (사용자): PD 7/0.5 30초 섬 · 2 N은 PD만 버팀 · 오프셋 −0.1에서 PD 제자리 · 0.5 N 버티는 PD 게인 있음 → **맞은 것은 마지막 하나**
- **결과**: PD 7/0.5는 외란 없이 1.4초에 넘어짐. KP 15 이하는 거의 다 넘어지고 KP 25부터 섬, KP 50 이상은 앞뒤 2 N도 버팀. 모든 PD가 오프셋 ±0.1에 약 1초, ±0.02 rad부터 넘어짐 (±0.01만 버팀). RL은 오프셋 ±0.1을 셋 다 버팀(2~7 cm/s 흐름), 2 N은 sel 3만 버팀 (sel 5는 앞 2/3 넘어짐)
- **영상** `make_compare_video.py` (OSMesa 오프스크린, 2×2, 한글 라벨): 외란 없음 / 오프셋 −0.1 / 앞 2 N, `results/video/pd_vs_rl_*.mp4`, 이어 붙인 `pd_vs_rl_all.mp4` 28초. 컨테이너는 `PYOPENGL_PLATFORM=glx`라 `-e MUJOCO_GL=osmesa -e PYOPENGL_PLATFORM=osmesa` 필요
- `experiments.md` Part 5 끝에 표·영상 기록 (해석 칸 3개는 사용자), Issue #12·#7 체크리스트·코멘트
- 회고: [retros/2026-12-01_session24_pd-vs-rl.md](retros/2026-12-01_session24_pd-vs-rl.md)

### 2026-12-01 — 휴대폰 20 Hz 명령 RUN, CLI 채널 섞임 수정 (Issue #8, 세션 25)

- 세션 시작에 #12 준비 순서 2(물건 올리기·바닥 바꾸기)를 고르고 예측을 묻던 중 사용자가 "지금은 필요 없다"고 결정 → 남은 작업 목록을 정리하고 **#8 휴대폰 20 Hz RUN**을 고름. 학습 때 질량 랜덤화는 섀시 질량 숫자만 바꾸고 무게중심·관성은 그대로라는 점은 확인해 둠 (`balance_bot_env_cmd.py:405`)
- 명령 도구: 사용자 결정으로 **휴대폰 Chrome 웹 페이지** (노트북 bleak 대신). `workspace/nu54/06-rc/phone_stick/index.html`: Web Bluetooth로 NUS 연결, 썸스틱, 50 ms마다 `policy cmd <vel> <yaw>`, vel 최대 기본 0·yaw 최대 0.5, STOP 버튼, Hz·쓰기 지연 표시. 노트북 `python3 -m http.server 8000` + `adb reverse tcp:8000 tcp:8000` → 휴대폰 `http://localhost:8000/` (보안 문맥). Chrome 101, 첫 실행 약관은 사용자가 동의
- 연결 직후 `policy cmd timeout 300`이 사라짐: 알림을 켠 직후 첫 채널 전환에서 `logOpen`이 BLE uart를 처음 열며 `bleNusDrvOpen`이 수신 큐를 비움 (세션 22 "첫 명령 묻힘"의 원인) → 페이지가 0.5 s 뒤에 보냄
- **DRY 측정** (sel 5): 연결만 주기 4075\~5057 µs·작업 최대 1254 µs → 20 Hz 전송 중 4346\~5432 µs·2130 µs, 모두 overrun 0. 휴대폰 19\~20 Hz, 쓰기 지연 평균 17\~23 ms·최대 58 ms
- **CLI 채널 섞임**: 20 Hz 전송 중 시리얼 `policy dry`·`policy stop`(5번)이 묻힘. 원인: `cliMain()`은 한 번에 한 글자만 처리하고 `cli_mgr`가 글자마다 채널을 다시 골라, UART·BLE 반쪽 줄이 같은 줄 버퍼에 섞임 (휴대폰 화면 `cli# p` / `olicy cmd ...`). **수정**: 로컬 입력 뒤 1 s 동안 UART에 머묾, 채널 바꿀 때 `cliLineReset()`, BLE로 돌아갈 때 `uartFlush(BLE)` (`cli_mgr.c`, `cli.c/h`). 빌드 FLASH 266076 B, J-Link 플래시·verify. 수정 뒤 20 Hz 중 시리얼 명령 모두 첫 시도에 실행, DRY 4184\~5381 µs·1897 µs, overrun 0
- 감시 스크립트 `firmware/scripts/policy_run_watch_phone.sh <파일> <초>`: RUN 중에는 CLI를 쓰지 않음 (로컬 명령 하나가 휴대폰 명령을 1 s 멈춤 → cmd timeout 300 ms면 0)
- RUN 전 점검: 모터 A 2107(첫 회)·2468·2458틱, B 2653·2687틱 → **A가 약 8 % 약함** (세션 20 2.1 %), 두 바퀴 앞으로
- **벤치 B1** (들고): 스틱 좌우에 바퀴 차 +3.5 / −4.2 rad/s, 사용자 "좌우 바퀴 속도 달라짐". **P1** (명령 0): 25.4 s 넘어지지 않음, 6.9 cm/s 앞으로, 공간 부족으로 버튼 (예측 "세션 23과 같음" 맞음). **P2** (스틱 회전): **+0.5 → +0.58, −0.5 → −0.57 rad/s** (예측 "더 느리거나 끊김"과 다름), 15.5 s 뒤 뒤로 기울고 18.4 s 버튼 정지(원인 미확인). 세 RUN 모두 overrun 0, `imu fail` 0, 작업 최대 2.3\~3.0 ms
- 기록 `workspace/nu54/06-rc/results/real/2026-12-01_*`, `experiments.md` Part 6 (해석 칸은 사용자), Issue #8 체크리스트·코멘트
- 회고: [retros/2026-12-01_session25_part6-phone-20hz.md](retros/2026-12-01_session25_part6-phone-20hz.md)

### 2026-12-01 — 명령 0 흐름 줄이기 재학습: 값 3개 (Issue #7, 세션 26)

- 질문 (사용자): "앞으로 계속 가는 것은 언제 해결하나" → #7 속도 추종 재학습을 이 세션에서 진행
- 시뮬레이션 기준: sel 5(10단계)는 오프셋 −0.1 rad·명령 0에 +5.7 cm/s, +0.1에 −4.2 cm/s → 실물 없이 `eval_cmd_tracking.py`로 비교
- `train_phase11_cmd_nu54.py` (새 파일): 10단계 best에서 이어서 200만 step, 10단계 설정 그대로에 환경변수 `NU54_SIGMA_VEL`·`NU54_POS_PENALTY`·`NU54_CMD_RESAMPLE` 중 하나만 바꿈. 노트북 컨테이너에서 3~4개 동시 약 9분 (데스크톱 ssh 연결 안 됨)
- **sigma_vel** 0.025 → 0.01 / 0.005 / 0.0025 (+ 대조군 0.025): 흐름 +4.0~5.4 cm/s (예측 "절반쯤" 다름), 넘어짐 2~5개 (예측 "줄어든다" 다름)
- **위치 벌점** 0.05 → 0.2 / 1.0 / 5.0: 흐름 +4.1~5.5 (예측 "거의 0" 다름), vel +1.0 0.07~0.09 m/s (예측 "좋아진다" 다름)
- **명령 교체 확률** 0.005 → 0.001 / 0.0005 / 0.0002 (명령 평균 1 → 5 / 10 / 25 s): 흐름 +3.9~4.5 (예측 "거의 0" 다름), vel +1.0이 목표 가까이 가지만 1초 안에 넘어짐, 넘어짐 8~9개
- 코드 확인: 보상 pitch 벌점·넘어짐 판정은 오프셋이 더해진 관측 `obs[0]`, 정책 입력은 지금 관측 6개뿐
- 결정 (사용자): 펌웨어 offset 보정이나 관측 바꾸기 대신 여기서 멈추고 해석 먼저
- 기록 `workspace/nu54/05-command-conditioning/results/phase11_{s,p,r}*/`·`eval_phase11_*.txt`, `experiments.md` Part 5 11단계 (해석 칸 6개는 사용자), Issue #7 체크리스트·코멘트
- 회고: [retros/2026-12-01_session26_part5-drift-retrain.md](retros/2026-12-01_session26_part5-drift-retrain.md)

### 2026-12-01 — 첫 시연 리허설: 케이블 없이 휴대폰으로 RUN (Issue #12, #8, 세션 27)

- 같은 날 다른 세션이 "세션 26"으로 #7 속도 추종 재학습(11단계)을 진행 → 이 세션은 27로 기록
- **모터 점검**: `motor a/b 30` 2초 두 번, A 2583·2611 / B 2716·2733틱 → A가 약 4.7 % 약함 (세션 25 8 %). 손으로 돌려 본 결과는 못 받음
- **D1** (USB + `policy_run_watch_phone.sh` 20초): 2.4 s에 safety trip (`tip, pitch 57 deg`). 정책 pitch는 −0.04 rad, duty가 50 ms마다 뒤집힘. safety는 가속도만 써서 충격으로도 trip 가능 → 원인 미확인
- 사용자: 케이블을 끌고 하는 시연은 어려움 → 휴대폰으로 dump를 받을 수 있나?
- **썸스틱 페이지 변경** (`workspace/nu54/06-rc/phone_stick/index.html`): `reset` 버튼, 연결하면 20 Hz 자동 전송, 탭이 가려지면 전송 끔, 한 번 쓰는 명령 재시도. BLE dump 버튼(`dump()`: 전송 멈춤 → stop → dump를 `end`까지 받아 다운로드 + localStorage)
- **BLE dump 시험 1**: "받는 중"에서 끝나지 않음. 휴대폰 Chrome 원격 디버깅(`adb forward tcp:9222 localabstract:chrome_devtools_remote` + CDP `Runtime.evaluate`)으로 보니 **처음 연 탭이 뒤에서 같은 연결로 20 Hz 전송 중** → 새 탭의 `policy dump` 쓰기가 `GATT operation already in progress`로 실패, 들어온 것은 옛 탭의 cmd 응답. 옛 탭 닫음
- **BLE dump 시험 2**: 730 B(7줄)에서 멈춘 뒤 보드 CLI(시리얼 포함)·BLE 광고 모두 멈춤, 휴대폰 연결을 끊어도 그대로 → J2로 다시 켬. 가설: `ble_nus.c`가 송신 버퍼를 기다리며 `tx_mutex`를 쥐고, flush 작업(system workqueue)·연결 콜백이 같은 mutex를 기다리는 교착. 미수정, Issue #8에 할 일 추가
- 결정 (사용자): RUN은 케이블 없이, dump는 RUN 뒤 USB로. 페이지에서 dump 버튼 뺌
- **D2**: 재부팅 직후 `sel 2`인 채로 RUN → 바로 앞으로 넘어짐 (5.95 s, 0.46 m)
- **D3** (케이블 없음, sel 5): 18.4 s, 명령 0에 약 11 cm/s 앞으로, 중간에 들어서 옮김. yaw −0.40 → −0.45 rad/s
- **D4** (vel 최대 0.3, 톡): 52.8 s 넘어지지 않음. vel −0.2에도 앞으로 (sel 5는 속도 명령을 약 27 %만 따름). 톡은 시각을 구분 못 함
- **D5** (흐름 + 왼쪽 6초 회전 반복): 42.8 s, 엔코더 경로 끝이 **출발점에서 3 cm** (예측 "출발점 근처"), 가장 먼 곳 1.2 m. 그림 `..._runD5_uturn_path.png`, 스크립트 `workspace/nu54/06-rc/plot_odom_path.py`
- 숫자 관계 (해석은 사용자): 정책 pitch −0.16 rad 근처면 앞으로 약 3 rad/s, 0 근처면 1.1~1.5 rad/s
- 기록 `workspace/nu54/06-rc/results/real/2026-12-01_runD1~D5_*`, `experiments.md` Part 6 "시연 리허설" (해석 칸 2개는 사용자), Issue #12·#8 체크리스트·코멘트
- 회고: [retros/2026-12-01_session27_demo-rehearsal.md](retros/2026-12-01_session27_demo-rehearsal.md)

### 2026-12-01 — 후진: 보상 목표 속도 램프 재학습 (Issue #7, 세션 28)

- 요청 (사용자): "이제 뒤로 가는 것을 해야합니다." 실물 sel 5는 vel −1.0에도 +3.3 cm/s로 후진이 안 됨 (세션 23·27). 순서는 사용자 선택 **재학습 먼저** (펌웨어 `policy offset` 보정은 뒤로 미룸)
- 기존 평가 확인: 시뮬레이션 속도 추종은 5단계부터 목표의 20~30 %이고, 오프셋 DR이 들어가기 전 7단계도 3~4 cm/s → 오프셋만의 문제가 아님. 3·4단계(명령이 에피소드 내내 고정)는 65~85 % 따라갔지만 1.5초 안에 넘어짐
- **환경**: `balance_bot_env_cmd.py`에 `vel_target_ramp`(m/s², 0 = 끔) 추가 — 보상의 목표 속도에만 가속 한계, 관측의 `cmd_vel`은 계단 그대로. 위치 벌점 조건은 `vel_target == 0` 대신 `_cmd_vel == 0`
- **학습** `train_phase12_ramp_nu54.py` (`NU54_VEL_RAMP`, `NU54_CMD_RESAMPLE`): 10단계 best에서 200만 step, 명령 평균 5 s, 램프 0(대조군)·0.1·0.25·0.5 m/s², 4개 동시 약 9분 → `results/phase12_ramp*/`, 평가 `results/eval_phase12_ramp*_offset*.txt`
- 예측 (사용자) "넘어지지 않고 추종률↑" → **빗나감**: 램프 유무로 추종이 일정하게 좋아지지 않음, 오프셋 0 vel −1.0은 −5~−11 cm/s (목표의 20~45 %). 넘어짐은 램프 0.25만 1개
- **발견**: vel −1.0의 실제 속도가 오프셋 부호를 따름 (+0.1 → −25~−32 cm/s 도달, 0 → −5~−11, −0.1 → −2~−6). 실물 값(후진 +3.3, 명령 0 +5.5~11 cm/s)은 오프셋 −0.1 쪽과 같음 → 세션 26 "관측 문제" 가설을 뒷받침. 다음 후보: ① 오프셋 DR을 ±0.03으로 줄여 이어 학습(펌웨어 `policy offset`으로 실물 균형점을 맞춤 전제) ② 펌웨어 offset 보정만 (오프셋 +쪽으로 옮기면 뒤로 감) ③ 관측에 쌓인 값 추가
- `experiments.md` Part 5 12단계 (해석 칸 2개는 사용자), Issue #7 코멘트. 실물·펌웨어는 건드리지 않음

- **세션 28 (이어서) 오프셋 DR 범위 줄이기**: 10단계 best에서 ±0.05·±0.02·0으로 200만 step 이어 학습 (`NU54_PITCH_OFFSET_MAX`). 예측 (사용자) "범위 작을수록 후진이 목표에 근접" → **빗나감**: 오프셋 0에서 vel −1.0은 −6.7·−9.3·−6.7 cm/s (대조군 −11, 목표 −25), 범위 ±0.05·0은 vel ±1.0이 대칭 ±6~7 cm/s로 넘어짐은 줄었으나 추종은 그대로. 반면 평가 오프셋을 +0.05 rad만 주면 vel −1.0이 −23~−30 cm/s로 목표에 도달 → 속도는 `cmd_vel`보다 오프셋이 좌우. 결과 `results/phase12_off*/`, `experiments.md` Part 5 12단계 (2) (해석 칸 2개는 사용자). 재학습 두 번(램프, 오프셋 범위)과 세션 26의 세 번 모두 추종 불변 → 다음은 관측·보상 구조 또는 펌웨어 offset 보정

- **세션 28 (이어서) 펌웨어 offset 보정 → 실물 후진 성공**: 사용자 선택으로 `policy offset` 사용 (11-29 "보정 안 함"의 예외). 케이블 없이 RUN당 offset 하나: 0°(기존) +5.5~11 / −6° +6.4 / −10° +3.6 / **−14° −1.6 cm/s** (명령 0, 모두 서 있음 22~65 s). **−14° + vel −1.0 → 뒤로 약 8.6 cm/s, 30 s 넘어지지 않음 (2.58 m)**. 명령 0 흐름이 0이 되는 offset은 약 −12.6° (시뮬레이션 환산 "−6° = 오프셋 0"은 빗나감). 후진 속도는 목표 −25의 약 28 %로 시뮬레이션 오프셋 0 평가와 같음. 기록 `workspace/nu54/05-command-conditioning/results/real/2026-12-01_runF1~F4*`, `experiments.md` Part 6 앞 "펌웨어 offset 보정으로 후진" (해석 칸 2개는 사용자). 감시 스크립트 `firmware/scripts/policy_run_seq.sh`(RUN 중 임의 CLI 명령, 출력 줄 위치가 달라 `model` 줄을 찾음). offset·cmd는 RAM이라 리셋하면 0
- 세션 28 (이어서) **F5 전진**: offset −14° + vel +1.0 → 앞으로 +5.9 cm/s (47 s, 2.78 m, 넘어지지 않음). 앞뒤 대칭 ±7 cm/s (명령 0 흐름 −1.6 위에 +7.5 / −7). 기록 `..._runF5_offset-14_vel+1.txt`
- 세션 28 (이어서) **앱(휴대폰 페이지) 조종도 됨**: 썸스틱 페이지에 `offset(도)` 칸(기본 −14) 추가, 연결하면 `policy offset -14.0` 전송. 보드 offset을 0으로 되돌려 두고 연결 → −14.0 확인. 케이블 없이 G1 RUN 117 s, 스틱 아래(cmd −0.95) −9.5 cm/s·위(+0.95) +6.2 cm/s·놓으면 −2.0 cm/s로 CLI 결과와 같음, overrun 0. **Flutter 앱 사양**: 연결 → 0.5 s 뒤 `policy cmd timeout 300` → `policy offset -14.0` → 50 ms마다 `policy cmd`. offset은 RAM이라 리셋하면 0이므로 앱이 연결할 때마다 보내야 함 (대안: 펌웨어 기본값을 −12.6~−14로 — 미수정). 기록 `workspace/nu54/06-rc/results/real/2026-12-01_runG1_*`
- 세션 28 (이어서) **바깥 속도 PI 루프 시뮬레이션** (`workspace/nu54/05-command-conditioning/eval_cmd_pi.py`, 10단계 best): Kp 1.5·Ki 3이 오프셋 ±0.05에서 명령 0 흐름 0, 목표 ±3/±6 cm/s에 0.3~0.5 안, `act_sd` 3~6 %. Kp 6은 넘어짐. 오프셋이 ±0.05 밖이면 한쪽 방향이 포화. **진동은 시뮬레이션에 거의 없음**(act_sd 1~3 % vs 실물 18~22 %) → 실물 요소. 다음: 펌웨어 `policy vhold`(Kp 1~2 시작), 실물 진동 고속 캡처. `experiments.md` Part 6 앞 "바깥 속도 루프(PI) 시뮬레이션" (해석 칸 2개는 사용자)
- 세션 28 (이어서) **H1 offset −12.5° 명령 0**: 57 s 넘어지지 않고 흐름 +0.35 cm/s (0.2 m) → 문제 1(중립에서 뒤로 물러남)은 offset −12.5°로 해결. 폰 페이지 offset 기본값을 −12.5로 변경. 기록 `..._runH1_offset-12.5.txt`
- 세션 28 (이어서) **펌웨어 `policy vhold` 구현·실물 확인**: 바깥 속도 PI (Kp 1.5, Ki 3, vmax 0.06 m/s). I1 offset −10°(원래 +3.6 cm/s 흐름) + vhold + cmd 0 → 15 s 뒤 평균 +0.11 cm/s, 43 s에 0.15 m. 진동 지표(act_sd 22 %)는 그대로, 사용자 느낌은 "줄었으나 여전히 떨림". 다음: 폰 스틱으로 비례 확인(vhold ON, 스틱 중간값), 진동 계측. 리셋하면 vhold off
- 세션 28 (이어서) **진동 계측**: 펌웨어에 마지막 2 s를 5 ms 단위로 남기는 `policy fdump` 추가(RAM +6 KB). **약 10 Hz 안정 진동**(pitch·rate·좌우 출력 모두, actor 출력 sd 0.37, 듀티 ±36 %), 50 ms dump의 "매 샘플 뒤집힘"은 이것의 에일리어싱. 듀티 배율 45: 주파수 10.5 Hz, 진폭만 30 % 감소(사용자 "좀 덜 떠는 듯"). 속도 평균 2: 8.5 Hz, 안 좋아짐. → 정책 폐루프 성질(학습 환경에 없는 실물 지연 의심). 해결 후보: 지연·모터 응답을 넣어 재학습, 임시로 scale 45~50. `analyze_fast.py`, 기록 `..._runJ1~J3_fast_*`, `experiments.md` Part 6 앞 "진동 계측"
- 세션 28 (이어서) **지연 재학습 전 진단**: 시뮬레이션에서 행동 지연 최대 40 ms, 모터 지연 τ 30 ms, 데드밴드 듀티 18 %를 각각 넣어도 10 Hz 진동이 안 생김(τ 50 ms 이상은 넘어짐) → 지연 재학습은 효과 없을 가능성이 커서 보류. 다음 후보: 백래시·센서 잡음·기계 공진 시뮬레이션, 실물 분리 시험(바퀴 든 채 / `vel zero` / 다른 정책). `eval_delay.py`, `eval_plant_gap.py`
- 세션 28 (이어서) **모터 응답 측정**: 펌웨어 `policy mtest step|ramp <duty%>`(2 ms 기록 1.5 s). 실물 무부하 시상수 16~30 ms·지연 0~4 ms·데드밴드 약 5 %·정상 속도 선형. MJCF 값으로 계산한 시뮬레이션은 43 ms·7 %·힘 14~38 % 작음 → **실물 모터가 시뮬레이션보다 빠르고 마찰이 작아** 모터 지연·데드밴드는 10 Hz 진동 원인이 아님. 남은 후보: 기어 유격(엔코더는 모터축), 부하·IMU·루프 타이밍. 이 상태에서 지연 재학습은 근거 없음. `analyze_mtest.py`·`fit_mtest.py`, `experiments.md` "모터 응답 측정"
- 세션 28 (이어서) **시뮬레이션 모터를 실측에 맞춤**: `sim_mtest.py`로 무부하 시험 재현, `nu54_motor.xml`(frictionloss 0.008, armature 3.2e-4) → 정상 3.51/7.61 rad/s·22~24 ms·시작 5.4 %로 실물과 일치. 이 모델에서 지연·모터 지연·데드밴드·조합 진단을 다시 돌려도 진동 안 나옴(rate sd 0.01~0.2 vs 실물 0.82). 모터는 원인 아님, 남은 후보 기어 유격·IMU·섀시. `eval_cmd_tracking.py`에 `NU54_MJCF` 추가

### 2026-12-01 — BLE 송신 교착 수정과 실물 시험 (Issue #8, 세션 29)

- 원인 (코드 분석): `bleNusDrvWrite`가 `tx_mutex`를 쥔 채 `-ENOMEM` 재시도(최대 500 ms), system workqueue의 flush 작업이 같은 mutex를 `K_FOREVER`로 기다림 → 같은 workqueue의 notify 완료 처리가 막혀 송신 버퍼가 안 돌아옴. 연결·해제 콜백도 mutex 무한 대기
- 수정 (`ble_nus.c` 한 파일, 커밋 `b439f35`): flush 작업은 `K_NO_WAIT`로 잡고 못 잡으면 다시 예약, 연결 콜백은 mutex 대신 `tx_reset` 원자 플래그, 재시도 루프는 연결이 끊기면 즉시 탈출, 쓰기의 mutex 대기는 최대 500 ms
- 실물 시험 (노트북 bleak으로 BLE 접속): `md 0x0 20000` 한 명령 **405,032 B(5003줄)를 10.2 s에 전부 수신**, 보드 송신 카운터 +405,039 B, **0 drop**, 멈춤 없음. `policy test` 40회 반복(약 33 KB)도 정상. 이전 멈춤은 `policy dump` 730 B 지점
- 못 한 것: 실제 RUN 기록의 `policy dump`를 BLE로 받는 시험 (모터 RUN 필요), 수정 전 펌웨어에서 `md`로 같은 증상이 재현되는지 (원인 확정은 "수정 후 멈추지 않음"까지)
- **nRF Toolbox는 입력창·Preset 모두 줄끝을 붙이지 않는다** (`rx` 증가량 = 글자 수). 에코만 보이고 명령이 실행되지 않아 처음엔 펌웨어 문제로 오인했고, 수정 전 펌웨어로 되돌려 같은 증상을 확인해 가려냈다. 앞으로 BLE 시험은 노트북 bleak(`~/projects/baram-term/.venv`)으로
- 휴대폰 adb 조작: 한글 자판이면 `input text`가 깨짐(영문 전환), 키보드가 전송 버튼을 가림. 시험용 Preset은 삭제하고 연결을 끊어 둠
- 결정: **QR 코드는 하지 않음** (README·Issue #8 체크리스트 갱신)

### 2026-12-01 — 실제 RUN 기록의 BLE policy dump 시험 (Issue #8, 세션 30)

- 세션 29에서 못 한 시험: 모터 RUN 뒤 `policy dump`를 BLE로 받기. 로봇을 바퀴가 허공에 뜨게 들고 sel 5·offset −12.5·cmd 0, USB 연결 상태로 버튼 시작 → 12 s 뒤 CLI 정지 (step 2636, overrun 0)
- RUN 뒤 노트북 bleak(`firmware/scripts/ble_cli.py`)으로 `policy dump` 전송: **22,103 B(270줄)를 0.2 s에 `end`까지 수신**, USB `policy dump`와 데이터 264행 모두 동일. 이전에 멈췄던 730 B 지점 통과, 이후에도 CLI·safety 응답 정상, 송신 카운터 600,537 B 0 drop
- 한계: 바퀴가 뜬 RUN (기록 길이 13 s, 최대 60 s면 약 100 KB), BLE를 RUN 뒤에 연결, 휴대폰 페이지 경유 dump는 시험 안 함
- 기록 `workspace/nu54/06-rc/results/real/2026-12-01_runQ1_ble_dump_wheels_up.txt`, CLAUDE.md의 "BLE dump하면 보드 멈춤" 문구 갱신
- **휴대폰 페이지 dump 버튼 되살림** (`workspace/nu54/06-rc/phone_stick/index.html`: 기존 `dump()`에 버튼 연결). 케이블 없는 RUN(바퀴 든 채, 약 13 s) 뒤 휴대폰에서 dump → 첫 시도 21,959 B `_partial`: USB dump의 앞부분과 일치하나 **마지막 63 B(끝 행 일부·`end`)가 없고** `ble info` drop 63 B. 연결 간격 30 ms·MTU 244. 원인(코드 분석): 마지막 조각을 보내는 flush 작업이 system workqueue에서 `-ENOMEM`이면 `k_msleep`로 기다림 → 같은 workqueue의 notify 완료 처리가 막혀 500 ms 뒤 버림 (노트북 bleak은 간격이 짧아 안 나타남)
- **수정 `ble_nus.c`**: `bleNusTxSend(conn, can_wait)`, flush 작업은 `can_wait=false`로 한 번만 시도하고 -ENOMEM이면 `tx_len`을 두고 2 ms 뒤 재예약(500 ms 넘으면 포기·drop 계산). J-Link 플래시 `Program & Verify` O.K.
- 재시험 (연결 간격 45 ms): 17,207 B(205행)를 `end`까지 받아 `_partial` 없음, 데이터 행이 USB dump와 모두 동일(휴대폰 쪽만 끝에 `cli# ` 프롬프트가 붙음), `ble info` **0 drop**. 기록 `workspace/nu54/06-rc/results/real/2026-12-01_runQ2_phone_dump_no_cable.txt`(성공), `..._runQ2a_..._partial_before_fix.txt`(수정 전). 한계: 바퀴가 뜬 짧은 RUN, 한 번씩만 시험(수정 전·후 각 1회라 재현성은 약함)

### 2026-12-02 — Flutter 앱 첫 버전: 스캔·연결·썸스틱 (Issue #8, 세션 31)

- 요청 (사용자): "이제 flutter앱을 개발하면되나요?" → 결정: **팀 공동 작업 없이 개인이 각자**, 앱은 **이 저장소**, 첫 화면은 **간소화**
- **Flutter 3.50.1** 설치 (`~/flutter`, `git clone -b stable`, `flutter config --android-sdk ~/Android/Sdk`). Android 쪽은 JDK 17 + SDK 34가 이미 있었고 `flutter doctor`의 cmdline-tools·Linux 경고는 이 앱에 필요 없음. PATH는 셸마다 `export PATH=$HOME/flutter/bin:$PATH ANDROID_HOME=$HOME/Android/Sdk` (`.bashrc`에는 안 넣음)
- **앱** `workspace/nu54/06-rc/flutter_app/` (`lib/nu54_link.dart` BLE, `lib/main.dart` 화면): 연결(스캔 `NU54` → 연결) · STOP · vel/yaw 최대 슬라이더(기본 0.3 / 0.5) · 썸스틱. 웹 `phone_stick`과 같은 순서: 연결 → MTU 247 → 알림 → 0.5 s → `policy cmd timeout 300` → `policy offset -12.5` → 50 ms마다 `policy cmd`. 앱이 가려지면 전송 멈춤. reset·dump·info·offset 칸은 뺌
- **BLE 패키지는 `flutter_reactive_ble`(BSD)**: `flutter_blue_plus` 2.x는 빌드 때 패키지·앱 이름을 보내는 라이선스 핑이 있고 `License.nonprofit` 선언이 필요해 쓰지 않음. 권한은 `permission_handler`. `reactive_ble_mobile`이 compileSdk 37을 요구해 앱 `compileSdk = 37` (minSdk·targetSdk는 flutter 기본값)
- **시험 (OnePlus 3T, Android 9, 디버그 APK, 모터 안 돌림 `mode off`)**:
  - 보드가 Chrome 옛 탭(썸스틱 페이지)과 연결돼 `adv: stopped` → 앱이 "NU54-BAL을 못 찾음". 탭을 닫은 뒤 연결됨
  - 첫 연결에서 `policy info`가 offset 0·timeout 0 → **앱이 한 번만 보낸 두 줄이 사라짐** (알림 구독 시점을 앱이 모르고, 펌웨어는 채널이 열릴 때 수신 큐를 비움). 스트림은 계속 오니 티가 안 났음. 고침: 보드 에코가 올 때까지 재시도(`_sendConfirmed`)
  - 전송률 13 Hz (쓰기 하나가 약 75 ms) → 쓰기를 최대 2개 겹쳐 보내게 해 **21 Hz, err 0**
  - 재시험: 보드 `pitch offset -12.5 deg`, `timeout 300 ms`, 스틱 위 → `cmd vel 0.30`, 왼쪽 → `cmd yaw +0.48` (adb `input swipe`로 누른 채 시리얼 `policy info`)
- **못 한 것**: 앱으로 **실물 RUN 조종** (바닥), 앱 background/끊김 때 보드 쪽 timeout 동작, Android 12+ 권한 흐름 (Android 9만 시험), 릴리스 빌드
- 회고: [retros/2026-12-02_session31_flutter-app.md](retros/2026-12-02_session31_flutter-app.md)

### 2026-12-02 — 실물 PID 모드: 10 Hz 떨림은 RL 때문인가 (Issue #13, 세션 32)

- 요청 (사용자): Instructables Arduino 밸런스 로봇이 덜 떠는 게 RL 때문인지 → 그 로봇은 손 튜닝 각도 PID(엔코더 없음)라 답하고, **실물에 PID 모드를 넣어 비교**. 사용자 추가: 칼만 필터·팀원 방식 자동 영점(ESP32, 같은 모터)
- **펌웨어** `firmware/projects/policy`: `policy pid on|off|gain|wheel|imax` (u = kp·θ + ki·∫θ + kd·θ' + kx·바퀴 각 + kv·바퀴 속도, 같은 관측·5 ms 루프), `policy est comp|kalman|q` (TKJ 2상태 칼만), `policy azero`, `policy offset cal`. 칼만 바이어스 보호(|자이로| > 200 dps·|각| > 45° 게이트, RUN 시작 |bias| > 1°/s면 0). FLASH 272768 B, J-Link 플래시 Verify OK
- **도구**: `firmware/scripts/policy_pid_sweep.sh <prefix> <초> "<kp> <ki> <kd> [<kx> <kv>]" ...` (게인마다 버튼 RUN 하나, fdump·dump 자동 저장, 게인이 안 들어가면 `policy stop` 뒤 재시도·중단), 시뮬레이션 `sim_pid_azero.py`·`sim_pid_wheel.py`
- **실물 결과** (영점 cal −6.15°, 자세한 표는 `experiments.md` 세션 32):
  - 각도만(kv 0): kp 15~50 모두 1~3 s에 앞으로 달려 나감. **떨림 경계는 kd 0.2~0.3** (kd ≤ 0.2 없음, 0.3·0.5 10~12 Hz), kp 25·kd 0.05는 안 떪
  - 바퀴 항 `wheel 0.05 0.07` + `15 15 0.2`: **20 s 섬** (앞으로 0.4~0.5 m 간 뒤 멈춤), ki 0도 섬. 대신 10 Hz 성분이 생김
  - 같은 날 비교 (6~13 Hz 대역 rate rms): **sel 5 정책 0.81~0.86 · PID comp 0.23~0.60 · PID kalman 0.70~0.81**. 사용자 관찰도 같음 ("정책은 떨림이 더 커 보였다", "kalman은 선 뒤로 떨림이 심해짐"). 봉우리는 정책·PID 모두 10 Hz
  - 칼만 바이어스는 포화 없이도 흐름 (들어 올림 1.2 s에 +10°/s, 균형 21 s에 −1.4°/s, 참값 −0.17°/s, gated 0)
- **사고**: 20 s CLI 정지 순간 버튼이 눌려 RUN이 새로 시작 → 기록 덮임(F1 첫 시도), 저장 중 버튼 → dump 16줄에서 끊김(P2kf). 넘어진 뒤 mode가 OFF가 아니라 `pid gain`이 거부(C4) → 스크립트 수정
- 회고: [retros/2026-12-02_session32_pid-vs-policy.md](retros/2026-12-02_session32_pid-vs-policy.md)

### 2026-12-02 — 10 Hz 떨림 시뮬레이션 재현 (Issue #13, 세션 33)

- 요청 (사용자): 세션 32 다음 후보 중 "떨림 시뮬레이션 재현". 예측 (사용자, 실행 전): "지연 없이도 생김"
- **도구** `workspace/nu54/05-command-conditioning/sim_pid_shake.py`: 펌웨어와 같은 PID 식, 지표는 실물과 같은 식(0.5 s 창, 6~13 Hz 대역 rate rms). 모드 `real`(실물 fdump에 같은 지표, 기존 표와 일치 확인) · `sweep`(kd × IMU/행동 지연) · `backlash`(MJCF 변형: 섀시 → 모터 허브 → 바퀴, 허브-바퀴 관절에 유격) · `plant_real`/`plant_sim`(10 Hz 부근 G = rate/act) · `fit`(armature·관성·토크 격자). 환경변수 `NU54_MJCF`·`NU54_PLANT`·`NU54_DELAYS`
- **결과**: 예측 빗나감. `nu54.xml`은 지연 0에서 kd 0.5까지 조용. 지연(5~40 ms)·기어 유격(0.5~3°)만으로는 10 Hz가 안 나오고 6 Hz 이하로 출렁이다 넘어짐 (kd가 클수록 오히려 지연에 강함 = 실물과 반대)
- **발견**: 10~11 Hz 플랜트 응답이 실물 |G| 2.0~2.4·위상 +14~+50°, 시뮬레이션 0.6~1.2·+104~+110° → **실물이 이득 약 2배 + 지연 약 20 ms** (주파수별 환산 17~23 ms로 일관). 크기를 맞춘 플랜트(armature 1.6e-4 + 토크 ×1.3, 또는 관성 ×0.5 + 토크 ×1.3) + IMU 15 ms면 kd 0.25~0.3에서 10~11 Hz가 생기지만 포화까지 커져 2~3 s에 넘어지고 실물에서 조용했던 게인도 불안정 → **부분 재현**. 남은 가설: 10 Hz 부근에만 있는 차이(공진) 또는 진폭을 묶는 비선형(마찰·유격)
- 기록 `docs/experiments.md` "10 Hz 떨림 시뮬레이션 재현" S1~S5 (해석 칸은 사용자), 결과 `workspace/nu54/05-command-conditioning/results/sim_pid_shake_2026-12-02_{delay,backlash,plant,matched}.txt`, Issue #13 체크리스트·코멘트. 실물·펌웨어는 건드리지 않음
- 회고: [retros/2026-12-02_session33_shake-sim.md](retros/2026-12-02_session33_shake-sim.md)

### 2026-12-02 — IMU 필터(DLPF)로 떨림 지연 출처 가르기 (Issue #13, 세션 34)

- 요청 (사용자): "이슈13 이어서". 세션 33 회고의 다음 실험 후보 B (A는 사인파 주입 G(f)). 예측 (사용자, 실행 전): "필터 1이면 눈에 띄게 줄어든다"
- **펌웨어** `imu.c`: `imu dlpf 1..6` (RAM, 리셋하면 3, 출력 200 Hz 유지). FLASH 272952 B, J-Link 플래시 Verify OK. 스크립트 `firmware/scripts/policy_imu_dlpf_sweep.sh <prefix> <초> "<게인>" <dlpf>...` (필터마다 `policy_pid_sweep.sh`를 부름, 끝나면 3으로 복귀)
- **실물** (PID `15 15 0.3` + `wheel 0.05 0.07`, comp, offset −6.2°, 15 s, 조건당 1회): 6~13 Hz 대역 rate rms **필터 3: 1.71~1.81 @ 6 Hz · 필터 1: 0.69~0.83 @ 12 Hz · 필터 5: 1.45~1.78 @ 6 Hz**. 필터 1은 rate sd 0.77 / pitch sd 0.010 (필터 3 1.85 / 0.043)로 진폭이 크게 줄고 포화가 거의 없음(0~2 % vs 32~62 %), 봉우리가 12 Hz로 옮겨 감. 필터 3과 5는 거의 같음
- 사고: 필터 1 `policy dump`가 302행 중 109줄에서 끊김(`_partial`, 원인 미확인). 다시 받으려다 RAM에 이미 필터 5 RUN이 있어 **다른 RUN이 받아졌고 지움** (dump는 마지막 RUN 하나뿐이라 끊긴 dump는 다음 RUN 전에만 다시 받을 수 있음)
- 한계: 조건당 1회, 필터 3 RUN이 세션 32 E3(kd 0.2)와 다른 게인(kd 0.3)이라 직접 비교 불가
- 세션 34 (이어서) **반복** (필터 3·1 번갈아 8 RUN, `policy_imu_dlpf_repeat.sh`, 예측 "필터 1이 매번 낮다" → **빗나감**): 같은 날 앞 RUN과 합친 kd 0.3 + 바퀴 항에서 **필터 3은 4번 중 1번(16.8 s, 큰 6 Hz), 필터 1은 4번 중 2번(15·17.6 s, 둘 다 pitch sd 0.010~0.012, 포화 0~2 %) 섬**, 나머지는 2~5 s에 넘어짐. kd 0.2 게인은 필터 3·1 모두 2~3 s에 넘어짐(세션 32 E3는 20 s 섰음). r5~r8 후반 RUN이 모두 짧음 → 배터리·영점 등 조건 변화 의심(미확인). **결론: 필터 1 효과는 확정 못 함, RUN 편차가 큼.** 도구 수정: `policy_run_watch.sh`가 2 s 안에 끝난 짧은 RUN을 놓치던 것을 step 수 변화로 감지(`START=<번호>`로 반복 스크립트 중간 재시작). 기록 `results/real/2026-12-02_s34b_r1~r8_*`
- 세션 34 (이어서) **조건 복구 확인**: 후반 RUN이 모두 짧았던 원인을 찾으려 배터리 교체(12.221 → 12.295 V, 0.6 % 차) · `policy offset cal` 다시(**−6.83°**, 아침 −6.15°) · 바퀴 점검(A 2784 · B 2883틱, 차 3.4 %, 앞으로). **배터리 교체로 보드가 재부팅되어 PID 설정·offset이 초기화**(다시 입력). 세션 32 기준 PID `15 15 0.2` + `wheel` 20 s 2번 **22.3·21.3 s 섬**(rate sd 0.11·0.04, 대역 0.01~0.10). 같은 게인이 r7·r8에서는 2.3~2.9 s에 넘어졌으므로 하드웨어 고장은 아님. 세 가지(배터리·재부팅·offset)가 동시에 바뀌어 원인은 못 가림. 기록 `results/real/2026-12-02_s34c_ref1·2_*`

### 2026-12-02 — 필터 3·1 반복 시도 중단 (Issue #13, 세션 35)

- 시작 전 점검: 보드는 재부팅 안 됨(PID `15 15 0.2` + wheel, comp, dlpf 3 유지), 배터리 전압은 사용자가 "넘어감"(미측정). 손으로 잡는 영점은 −10.4 → −2.3 → −4.3°로 매번 달라(sd는 작음 = 잡은 각도 자체가 다름) `policy offset -6.5`로 직접 설정(아침 −6.15·지난번 −6.83의 중간, 측정값 아님)
- 반복 스크립트(필터 3·1 번갈아 12 RUN) 시작: **RUN 1(필터 3, 시작 pitch −4.5°)은 앞으로 가다 약 5 s에 safety trip** (`results/real/2026-12-02_s35_r1_dlpf3_*`, dump 93행). 이후 사용자가 "손으로 잡고 RUN하는 이 작업은 앞으로 안 하겠다"고 해 자세 확인 방식을 바꿈: 사용자는 잡고 버튼만 누르고, Claude는 pitch가 −4~−9°에서 5번 연속 안정될 때 "지금 버튼"만 알림(버튼 누를 때 손이 틀어짐)
- **필터 3·1 12 RUN 완료** (kd 0.2 게인 `15 15 0.2` + wheel, comp, offset −6.5° 추정치, dlpf 3·1 번갈아, 15 s). 15 s 가까이 선 RUN: **필터 3은 6번 중 5번(r3·5·7·9·11, 17 s), 필터 1은 6번 중 3번(r4·8·12)**. 필터 1이 일찍 쓰러진 r2(6 s)·r6(10 s)·r10(2.5 s)과 필터 3의 r1(4.6 s)은 모두 포화 30~50 %, 시작 pitch는 −3~−8°로 서 있던 RUN과 겹침. 선 RUN의 6~13 Hz 대역 rms는 필터 3 0.03~1.5(r7만 1.1~1.5@8 Hz), 필터 1 0.06~0.57(@10~12 Hz). **필터 1이 눈에 띄게 줄인다는 예측(세션 34)은 빗나감** — 생존율은 오히려 필터 3이 높고 진폭은 비슷, 12 Hz 봉우리 위치만 필터 1에서 일관(r4·8·12) 필터 3은 8~12 Hz로 흩어짐. 결론: 필터 1을 기준으로 쓸 이유 없음(dlpf 3 유지). 배터리 전압은 미측정, 시작 자세 편차(−3~+7.6°)가 큰 채라 조건당 6회라도 통계적 확정은 못 함. 기록 `results/real/2026-12-02_s35_r1~r12_*`

### 2026-12-02 — PID 비교 일단 정리, 앱 제어 점검 시작 (Issue #13·#8, 세션 36)

- 요청 (사용자): "앱에서 제어하는 게 안 되는 게 시급" — 아침 시험에서 전진·후진이 안 됨
- 점검: 보드가 세션 32~35 PID 실험 때문에 `model pid`로 남아 있어 `policy cmd`가 **ignored by this model**. safety는 tip 잠금(count 11), offset −6.5°. BLE는 광고 중(정상). 휴대폰은 adb에 안 잡힘. 앱 코드는 세션 31 이후 변경 없음
- 결정 (사용자): PID는 결론만 정리하고 앱으로 이동. #13에 결론 코멘트, 남은 항목(G(f) 사인파 등)은 다음 후보로
- 다음: 보드 `pid off`·sel 5 복귀 → 휴대폰 연결 → 앱 연결 확인(offset −12.5·timeout 300) → 바닥 RUN
- 세션 36 (이어서) **앱 실물 RUN 4번** (`results/real/2026-12-02_s36_app1~4_*`, offset −12.5 + sel 5): 앱 연결·설정(offset −12.5, timeout 300)·스틱 cmd 도착 정상, 아침에 전진·후진이 안 된 것은 보드가 PID 모드(`cmd ignored`)였기 때문. 앱1 vel 최대 0.3은 흐름에 묻혀 전진 안 됨, 앱2 vel 최대 1.0은 끝까지 올릴 때만 +3~5 cm/s이고 놓으면 뒤로 밀림, **앱3·4 `policy vhold on` + vmax 0.08 m/s: 놓으면 멈추고 뒤로 안 밀림, 앱4에서 cmd 0.46 → 약 4 cm/s 전진(목표 3.7 cm/s와 일치) 후 0.3 m에서 정지**. 앱3에서 cmd_y 0인데 46 s에 약 17° 오른쪽으로 돎(좌우 바퀴 속도 차 적분, 정책에 방향 유지 없음). 다음: 앱에 vhold 켜기·요 보정(trim) 추가(리셋하면 vhold off라 앱이 보내야 함), 후진·좌우 확인, 펌웨어 기본값 여부 결정
- 세션 36 (이어서) **앱 수정 후 RUN 5** (`2026-12-02_s36_app5_vholdapp_trim.txt`, 47 s, 앞서 버튼 실수 RUN은 `..._app5a_accidental_button_3s.txt`): 앱 `nu54_link.dart`가 연결할 때 `policy vhold on`·`vhold vmax 0.080`을 에코 확인으로 보내고(보드 RAM을 비운 뒤 연결해 `vhold on`·offset −12.5·timeout 300·yaw 0.02 도착 확인), 화면에 yaw 보정 슬라이더(−0.2~0.2) 추가, vel 최대 기본 1.0. **후진 됨** (cmd_v −0.2~−0.3 → 바퀴 −1.1 rad/s, 0.25 m 뒤로), **전진 됨** (cmd_v 0.3~0.55 → +0.6~1.1 rad/s), **좌우 됨** (cmd_y ±0.1 → 5 s에 ±26~63° 회전, 부호는 명령과 일치, +가 왼쪽). **요 보정 0.02는 과함**: 스틱을 놓은 첫 10 s에 +7° 왼쪽으로 돎(세션 36 RUN 3은 보정 없이 −3.7°/10 s) → 필요한 보정은 약 0.007, 앱 기본값을 0.01로 낮춤(미빌드). 한계: 손으로 잡은 시작, 한 번씩, 회전량은 바퀴 속도 차 적분 근사. 다음: 기본값 0.01 빌드·설치, 바닥 RUN 시연 영상, 앱 background 때 보드 timeout 동작, vhold 펌웨어 기본값 여부
- 세션 36 (이어서) **앱 v1.2.0+3**: 화면 하단에 버전 표시, RESET 버튼(`safety reset` 전송, 모터는 안 켬). 보드가 `trip 1 (tip), lock 1`인 상태에서 앱 RESET → `trip 0, lock 0` 확인. 설명서 `docs/app-manual.md` 작성 (시연 전 준비·화면·사용 순서·한계·문제 해결). 시연은 2026-12-03 예정 → 전날 앱 1~2분 RUN 반복과 케이블 없는 연습 권장. 미확인: 앱 background 때 timeout, Android 12+ 권한, 긴 RUN

### 2026-12-03 — 블로그 초안: 명령 학습부터 Flutter 앱 조종까지 (Part 5~6)

- 지난 초안 3편(HW 브링업, PID 외란, sim-to-real)은 README에 게시 URL이 없음 → 게시했으면 URL을 진행표에 넣을 것
- 초안 `blog/drafts/command-and-phone-control.md`(+ 붙여 넣기용 `.txt`, 약 6900자): 한 편으로 (사용자 결정). 명령 관측 2개·명령 크기·10단계 학습 → 실물 회전 됨·앞으로 흐름 → BLE 썸스틱 페이지·20 Hz 루프 영향·케이블 없는 U턴(출발점 3 cm)·BLE dump 수정 → 재학습 5번 효과 없음, 속도가 기울기 어긋남을 따름 → 펌웨어 offset −12.5°·후진 8.6 cm/s → vhold 바깥 속도 루프 → Flutter 앱(flutter_reactive_ble, 에코 확인, 21 Hz, RESET) → 바닥 RUN·yaw 보정. 링크는 커밋 `2cedc6c` 기준
- PID 비교·10 Hz 떨림(세션 32~35)과 시뮬레이션 PD vs RL(세션 24)은 다음 글로 미룸 ("다음 계획"에 예고)
- 그림 `docs/images/blog_progress_steps_5-6.svg·png` 추가 (1~4 완료, 5~6 이번 글). 사진·영상 자리 3곳(썸스틱 페이지, 앱 화면, 바닥 조종 영상)은 사용자가 채움
- `/humanize-korean`은 아직 안 돌림

### 2026-12-03 — 팀 5분 발표 자료 (Issue #14, 세션 37)

- 요청 (사용자): 12-04 팀 진행 5분 스피치. 순서는 강화학습 설명 → 역할 분담과 진행 경험(분담 → 각자 진행, 수민 PID, 상호 RL) → sim-to-real 떨림. 형태는 슬라이드 + 대본, 영상은 균형 구간만 4배속, 실물 자료는 떨림 그래프만 (사용자 결정)
- 영상 `workspace/nu54/02-balance-bot-with-ppo/results/video/sim_balance_4x.mp4`: `raw/2026-11-23 15-49-51.mp4`(세션 14 녹화)의 224~336 s에서 MuJoCo 창만 잘라 4배속, 28 s
- 그래프 `workspace/nu54/05-command-conditioning/plot_talk_charts.py`(컨테이너, 나눔스퀘어 폰트를 `/tmp/fonts`로 복사) → `docs/images/talk-learning-curve.png`(1단계 에피소드 길이, 0.5 s → 30만~50만 step 급상승 → 85만 step 이후 50 s), `docs/images/talk-sim-vs-real-shake.png`(같은 sel 5 정책 2 s: 시뮬레이션 pitch sd 0.29°, 실물 runP3 sd 1.21° · 봉우리 9.5 Hz)
- 슬라이드 7장 (claude.ai Slides): https://claude.ai/artifact/N9gCQF74GEyzNpTPYDMfkp — 발표자 노트에 대본. 대본 `blog/drafts/2026-12-04_team-5min-talk.md`·`.txt`(git 제외, 약 1420자, 말하기 약 4분 30초)
- 채울 곳: 권준호 진행 내용(슬라이드 5 카드와 대본 `[ ]`). 리허설로 시간 재기는 사용자
- 회고: [retros/2026-12-03_session37_team-talk.md](retros/2026-12-03_session37_team-talk.md)
- 세션 37 (이어서, 12-04) **강화학습 설명을 6단계로 다시 구성** (사용자 요청): `raw/` 참고 화면 6장(강화학습 루프, CAD → 시뮬레이터, 관측·보상, 액터·크리틱, 배포, 도메인 랜덤화)을 덱 디자인의 한글 도식으로 다시 그림(스크린샷 대신 SVG + 글자). 2단계에는 우리 FreeCAD·MuJoCo 화면, 5·6단계에는 우리 로봇 값(C 헤더, 5 ms, 0.1~0.7 ms, IMU 영점·엔코더 계단). 순서: 표지 → 1~4단계 → 학습 결과(영상·그래프) → 5·6단계 → 팀 → 떨림 → 배운 점, 11장. 대본도 다시 씀 (약 1220자, 말로 약 3분 40초 + 영상·전환 11장)
- 세션 37 (이어서, 12-04) **덱 마무리** (사용자 편집 + 댓글 요청): 팀 진행·배운 점 슬라이드를 사용자가 뺌 → 대본에서도 빼고 9장 끝에 배운 점 한 문장. 6장 영상 → 스크린샷, 표지는 팀원 로봇 포스터 한 장(`docs/images/talk-cover-poster.jpg`), 5장 캡션에 PPO(Proximal Policy Optimization, 근접 정책 최적화), 5장 대본에 크리틱 설명(점수를 미리 매기는 코치, 학습 때만 씀), 7장 대본에 크리틱을 버리는 이유, 끝에 "감사합니다" 10장. 10장, 대본 약 1350자·목표 약 4분 20초. 리허설은 아직

### 2026-12-04 — 시연 앱이 스틱으로 안 움직임: 보드가 sel 2 (Issue #8, 세션 38)

- 요청 (사용자): 시연용 코드 리뷰, 앱 스틱으로 전진·방향 전환이 안 됨 → 들어 있는 코드 확인
- 점검: 저장소는 커밋 `bcc6636`과 같음(펌웨어·앱 미변경). 보드 `policy info`가 **`model phase2`**, `cmd … (ignored by this model)` — 세션 36 뒤 보드가 리셋되어(safety count 0, step 0) 기본 sel 2로 돌아감. 앱은 연결돼 offset −12.5·timeout 300·vhold on·vmax 0.080·yaw 0.01을 넣었지만 sel 2는 cmd를 읽지 않고 vhold도 sel 5에서만 동작(`policy.c:562`). 앱은 `policy sel 5`를 보내지 않았음
- 함께 찾은 문제: 앱 `_sendConfirmed`가 **보낸 글자의 에코**로 확인 → CLI가 입력을 그대로 되돌려 보내므로(`cli.c:372`) 보드가 거부(`stop first`)해도 성공으로 보임
- 조치 (사용자 "둘 다 진행"): ① 보드에 `policy sel 5` (응답 `used`) ② **앱 v1.2.1+4**: 연결할 때 `policy sel 5`를 먼저 보내고, 모든 설정을 응답에만 있는 글자(`model phase5`, `timeout 300 ms`, `offset -12.5 deg`, `vhold on,`, `vmax 0.080 m/s`)로 확인, 실패하면 "설정 실패: … → 로봇 정지 후 다시 연결", 전송 중 응답에 `ignored by this model`이 보이면 "보드가 명령을 무시함 (sel 5 아님)" 표시
- 시험 (OnePlus 3T, `mode off`, 모터 안 돌림): 보드를 리셋 직후처럼 sel 2·offset 0·timeout 0·vhold off로 만든 뒤 앱 연결 → `model phase5`, offset −12.5, timeout 300, vhold on 0.080 도착. 스틱 위 `cmd vel 1.00`, 왼쪽 `yaw 0.51`, 오른쪽 `yaw −0.49` (adb `input swipe` 누른 채 시리얼). 연결 중 시리얼로 `sel 2` → 앱 상태 줄 경고 확인 → `sel 5`로 복귀
- 설명서 `docs/app-manual.md` v1.2.1+4로 갱신. 못 한 것: 바닥 RUN, RUN 중 연결 시 거부 흐름(`stop first`) 실기 확인, 앱은 `pid off`를 보내지 않음(설명서에 남김)
- 회고: [retros/2026-12-04_session38_app-sel5.md](retros/2026-12-04_session38_app-sel5.md)
- 세션 38 (이어서) **시연 펌웨어 확인** (사용자 시험 뒤 USB로 읽음): 보드에 `imu dlpf` 명령이 있어 세션 34 빌드(`b52d386`, 이후 펌웨어 변경 없음). 떨림 관련 설정은 적용 안 된 상태: `pid off`(게인도 기본값 50·0·1, wheel 0), `dlpf 3`(기본값), 동작은 `model phase5` + `vhold on`. PID·필터 1은 비교 실험이었고 떨림을 없애지 못해 시연에는 쓰지 않음(PID 모드는 cmd도 무시). 마지막 RUN 6.7 s CLI 정지, safety `tip` 잠금(count 3) → 다음 RUN 전 RESET
- 세션 38 (이어서) **시연 제어 결정** (사용자: "오늘 바로 시연, 안정적인 조합"): **RL sel 5 + vhold 유지**, 펌웨어 변경 없음. 검토한 것: PID(`15 15 0.2` + wheel)는 기록상 정책보다 덜 떨지만(대역 0.01~0.60 vs sel 5 0.81~0.86) 같은 게인에서 2~3 s에 넘어진 RUN이 있고 영점(−6.2~−6.8°)에 민감, 스틱 명령 입력이 없음(펌웨어 추가 필요). 조합 후보(RL·PID 섞기, residual RL, 부드러움 벌점 재학습)는 시연 뒤 과제로
- 세션 38 (이어서) **발표 자료 정정**: 9장 카드 "PID도 똑같이 떤다" → "PID도 같은 10 Hz / 크기는 PID가 작지만 빠르기가 같다 → 로봇 쪽 특성이 원인", 발표자 노트·대본(`blog/drafts/2026-12-04_team-5min-talk.md`·`.txt`)도 같은 내용으로 (기록상 PID 대역 0.01~0.60 < sel 5 0.81~0.86, 봉우리는 둘 다 10 Hz)
