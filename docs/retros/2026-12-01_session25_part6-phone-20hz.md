# 세션 25 회고 — 휴대폰 20 Hz 명령 RUN, CLI 채널 섞임 수정 (2026-12-01)

- 범위: Issue [#8](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/8) "휴대폰 연결 + 20 Hz 명령 중 RUN에서 5 ms 루프 확인". 처음에는 [#12](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/12) 준비 순서 2(물건 올리기·바닥 바꾸기)를 골랐으나 사용자가 "지금은 필요 없다"고 하고 남은 작업 목록을 요청 → #8을 고름
- 하드웨어: NU54-DK + 로봇, OnePlus 3T(adb), J-Link(플래시 뒤 뺌). 커밋: 하지 않음 (사용자 요청 시)

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| 남은 작업 목록 | 열린 Issue 체크리스트와 세션 24 회고를 종류별로 정리 (실물·학습·공부·블로그·전원부·정리) |
| 썸스틱 페이지 | `workspace/nu54/06-rc/phone_stick/index.html`: Web Bluetooth NUS, 50 ms마다 `policy cmd`, vel 최대 기본 0, STOP, Hz·지연 표시. `http.server` + `adb reverse`로 휴대폰 `localhost` |
| 펌웨어 수정 | `cli_mgr.c`: 로컬 입력 뒤 1 s UART에 머묾, 채널 전환 시 `cliLineReset()`(새 함수, `cli.c/h`), BLE로 돌아갈 때 `uartFlush(BLE)`. J-Link 플래시·verify |
| 감시 스크립트 | `firmware/scripts/policy_run_watch_phone.sh`: RUN 중에는 CLI를 쓰지 않고 N초에 정지·dump |
| 측정 | DRY A(연결만)·B(20 Hz, 수정 전)·C(20 Hz, 수정 후), RUN B1(벤치)·P1(명령 0)·P2(스틱 회전) → `workspace/nu54/06-rc/results/real/2026-12-01_*` |
| 기록 | `experiments.md` Part 6 (해석 칸 2개), `00_progress.md` 지금 상태·결정 2개·기록, Issue #8 |

## 2. 잘된 점

- **명령 도구를 사용자에게 먼저 고르게 했다.** 노트북 bleak(정확한 20 Hz)와 휴대폰 웹 페이지(실제 조종, 원문 Part 6 방식)의 차이를 설명하고 고르게 해서, 결과물이 Flutter 앱 전 시제품으로 남았다.
- **"측정이 이상하다"를 그대로 넘기지 않았다.** B 결과가 A와 같은 숫자로 나오자 DRY가 시작되지 않았음을 알아챘고, 휴대폰 화면의 `cli# p` / `olicy cmd` 흔적에서 한 글자씩 처리 + 줄 버퍼 공유라는 원인까지 코드로 확인했다.
- **안전 문제로 연결했다.** "시리얼 stop이 묻힌다"는 것은 기존 RUN 절차(Claude가 CLI로 정지)를 깨는 문제라서, RUN 전에 펌웨어 수정(A)과 휴대폰 STOP으로 RUN(B)을 사용자가 고르게 했다.
- **벤치 시험을 사용자가 먼저 제안했다.** 바퀴를 띄운 B1에서 cmd_y가 정책까지 가는 것과 회전 부호를 먼저 확인해서, 바닥 RUN은 결과만 보면 됐다.

## 3. 시간이 걸린 점과 원인

| 문제 | 원인 | 다음에는 |
|---|---|---|
| 첫 B 측정이 무효 (DRY 안 시작) | 20 Hz BLE 중 시리얼 명령이 줄 버퍼에서 섞임 | 수정한 펌웨어에서는 첫 시도에 됨. 측정 스크립트는 응답 정규식으로 성공을 확인 |
| 연결 직후 `cmd timeout 300`이 사라짐 | 첫 채널 전환 때 `logOpen` → `bleNusDrvOpen`이 수신 큐를 비움 | 페이지가 0.5 s 뒤에 보냄. 펌웨어에서 open 때 비우지 않게 할지는 보류 |
| Chrome 첫 실행 약관 화면 | 휴대폰 Chrome을 처음 엶 | 약관 동의는 사용자에게. 이제 끝남 |
| 기존 감시 스크립트가 휴대폰 명령을 끊음 | 2초마다 `policy info` → 그때마다 1 s UART에 머묾 | 휴대폰 RUN은 `policy_run_watch_phone.sh` |
| 시작 자세 | 사용자 "똑바로"가 IMU −5~−7° | 이전과 같이 "약 N° 앞으로"로 안내 |
| 페이지 서버를 끌 때 exit 144 (세 번째) | `pgrep -f "http.server 8000"`이 그 문자열이 든 제 셸까지 잡아 kill | 백그라운드로 띄운 것은 TaskStop으로 끈다. 패턴 kill 금지 |

## 4. 알게 된 것 (해석은 사용자 몫, 질문으로 남김)

- 20 Hz 명령은 작업 최대 시간을 늘렸지만(DRY 1.25 → 1.9~2.1 ms, RUN 2.3~3.0 ms) overrun은 한 번도 없었다
- 휴대폰으로 보낸 회전 명령도 CLI 때와 같이 따라갔다 (±0.5 → ±0.57~0.58 rad/s). 명령 0에서 흐름도 같았다 (6.9 cm/s)
- Chrome 101은 MTU를 244로 올렸다 (20 B로 나눌 필요는 없었음)
- 모터 A가 B보다 약 8 % 약해졌다 (첫 회는 21 %). 그래도 P1의 좌우 바퀴 차는 평균 −0.05 rad/s

## 5. 다음 세션 체크리스트

- [ ] (사용자) `experiments.md` Part 6 해석 칸 2개. 힌트:
  - 5 ms 주기 안에서 정책 스레드가 쓰는 시간(작업 최대)과 BLE·CLI 스레드는 어떤 관계일까? 스레드 우선순위가 다르면 무엇이 먼저 도나? 작업 최대 3 ms면 남은 여유는?
  - 정책은 명령이 CLI에서 왔는지 휴대폰에서 왔는지 알 수 있을까? 관측 6개 중 cmd 두 개가 같은 값이면 정책 입장에서 무엇이 다른가? 다른 것이 있다면 명령이 늦게 도착하는 것뿐 — 그 지연(약 20~60 ms)은 회전 속도 시간 상수에 비해 어떤가?
  - 세션 24 힌트 3개(PD vs RL)도 남아 있음
- [ ] 모터 A 약화 점검: 바퀴를 손으로 돌려 A·B 뻑뻑함 비교, 머리카락·먼지, 기어 소리. 다시 `motor a/b 30` 비교
- [ ] P2 15.5 s 이후 뒤로 기운 원인 (사용자 관찰을 다음에 물어보기, 공간·손 접촉 여부)
- [ ] #12 시연 리허설: 휴대폰 썸스틱으로 서기 + 회전 (페이지 vel 최대 0 유지), 공간 2 m 이상 또는 30초 안쪽
- [ ] #8 남은 것: QR 내용(BLE 주소 또는 칩 ID), Flutter 앱(팀). 페이지 동작(연결 → 0.5 s 뒤 timeout → 50 ms 전송, 끊기면 보드가 300 ms 뒤 0)을 앱 사양으로 넘기기
- [ ] (선택) 펌웨어: `bleNusDrvOpen`의 수신 큐 비우기를 없앨지, 명령마다 돌려보내는 응답(20 Hz × 약 50 B)을 끄는 조용한 모드가 필요한지
- [ ] 커밋 (사용자 요청 시): 세션 25 펌웨어(`cli_mgr.c`, `cli.c/h`), 스크립트 2개(`policy_run_watch_phone.sh`), 페이지, 결과, 문서
- [ ] (이월) 원문·영상 Part 4·5·6 정독, `rl-notes.md` 남은 답, #7 속도 추종 재학습, LED 저항, 배선도, `sudo rm -r ~/workspace`
