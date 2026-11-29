# 세션 22 회고 — Part 6 BLE NUS, 휴대폰에서 CLI 시험 (2026-11-29)

- 범위: Issue [#8](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/8) (Part 6 RC 밸런스 봇)
- 커밋: 하지 않음 (사용자 요청 시)
- 참고: 같은 날 세션 21(Part 4 학습, #6)이 따로 진행 중이며 그 기록(`experiments.md` Part 4, `hardware.md` IMU 원인, `policy sel 3`)은 아직 커밋되지 않았다. 이번 플래시에 `policy sel 3` 변경도 함께 올라갔다

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| 휴대폰 검토 | OnePlus 3T(Android 9, BT 4.2 LE)는 Flutter BLE 조종에 충분. 위치 권한·위치 ON, 1M PHY |
| 원문 비교 | 원문 Part 6은 WiFi AP + WebSocket + 브라우저 썸스틱 (Web Bluetooth 아님). `{vel, yaw}` 20 Hz, 관측 6개 |
| 펌웨어 | nu54v-dk `ble_nus`를 policy에 복사(`NU54-BAL`), `cli.c` LF Enter. J-Link 플래시 |
| 휴대폰 시험 | adb로 화면 캡처·조작. nRF Toolbox에서 `policy info`·`dry`·`stop` 실행 |
| 루프 측정 | 연결 중 dry 24.6 s overrun 0, 주기 4143~5155 µs (연결 없음 4460~5100 µs) |
| 기록 | Issue #8 본문·코멘트, README 진행표 🟡, `00_progress.md` |

## 2. 잘된 점

- **앱보다 경로를 먼저 시험했다.** 사용자가 "nRF Connect로 먼저"를 골랐고, 이미 있는 nu54v-dk `ble_nus`를 거의 그대로 붙여 한 번에 빌드됐다. Flutter 앱을 만들기 전에 MTU 20 B 제한과 줄끝 문제를 찾았다. 앱에서 처음 만났다면 앱 버그인지 펌웨어 문제인지 가르기 어려웠을 것이다.
- **연결 전 기준값을 먼저 쟀다.** 휴대폰을 붙이기 전에 dry 10초로 주기·작업 시간을 남겨 두어, 연결 뒤 숫자를 바로 비교할 수 있었다.
- **adb로 휴대폰 상태를 직접 봤다.** "쓰기를 못 했다"는 말만으로는 어디서 막혔는지 몰랐다. 화면과 nRF Connect 로그를 보니 이미 연결·알림·쓰기까지 됐고, 문제는 형식(TEXT)과 길이(20 B)였다.

## 3. 시간이 걸린 점과 원인

| 문제 | 원인 | 다음에는 |
|---|---|---|
| nRF Connect로 명령이 실행되지 않음 | 4.29 쓰기 창에 BYTE ARRAY가 없어 CR을 못 붙임. 안내를 옛 버전 기준으로 함 | CLI 시험은 처음부터 **nRF Toolbox(UART)**. 줄끝 LF는 펌웨어가 받음 |
| 24 B 쓰기가 `GATT REQ NOT SUPPORTED` | MTU 요청이 없으면 20 B, 펌웨어는 긴 쓰기(prepare write) 미지원 | 앱은 `requestMtu`, 시험 명령은 짧게 |
| adb `no permissions` | 휴대폰 USB가 "충전" 모드라 udev 권한 없음 | USB 모드를 **파일 전송(MTP)** 으로 (sudo 불필요) |
| 한글 키보드라 `adb input text`가 자모로 바뀜 | Gboard 한국어 모드 | 입력 전에 키보드를 English로 |
| nRF Toolbox 스캔에 `NU54-BAL`이 안 보임 | nRF Connect가 연결을 쥐고 있어 광고가 멈춤 (연결 1개) | 다른 앱으로 바꿀 때 `ble info`로 `connected : False` 확인 |
| 내 탭이 nRF Connect 매크로 녹화를 켬, 프리셋 창이 닫히며 글자가 입력창에 들어감 | 좌표로 누른 버튼이 겹침, 키보드가 뜨며 레이아웃 이동 | 누르기 전후 스크린샷, 키보드를 내린 뒤 누름 |
| 휴대폰 연결 중 시리얼 첫 명령이 응답 없음 | cli_mgr가 채널을 BLE로 되돌리는 순간과 겹침 | 연결 중 시리얼 명령은 두 번 보내거나 휴대폰을 끊고 보냄 |

## 4. 알게 된 것 (질문으로 남김)

- 연결 중 주기 최소값이 4460 → 4143 µs로 내려갔다. 한 주기가 늦으면 다음 주기가 짧아지는 것으로 보인다. 정책 입장에서 5 ms가 0.3~0.9 ms 흔들리는 것은 얼마나 문제가 될까? 시뮬레이션은 항상 5 ms다
- 원문은 명령이 끊기면 0으로 둔다. BLE 감시 시간은 4초다. 4초 동안 마지막 명령으로 달리는 로봇은 안전한가?
- 원문 RC 정책의 관측은 6개(pitch, rate, 바퀴 속도 2, cmd_vel, cmd_yaw)다. 지금 실물 정책은 4개다. 명령을 따르게 하려면 무엇을 다시 해야 하나?

## 5. 다음 세션 체크리스트

- [ ] (Part 6 이어서) `policy cmd <vel> <yaw>` 명령 + 300 ms 타임아웃 → `policy info`에 표시만 (정책 연결은 Part 5 뒤). 휴대폰은 nRF Toolbox 프리셋 버튼으로
- [ ] 20 Hz 명령을 보내며 `policy dry` / RUN 중 period·overrun 확인 (오늘은 명령 몇 개만)
- [ ] QR 내용 정하기: 보드마다 이름이 같을 수 있으니 BLE 주소(`CC:6C:50:AB:02:26`) 또는 제조사 데이터 칩 ID
- [ ] Flutter 앱 설계 메모: `requestMtu`, Android 9 위치 권한 + 12 이상 `BLUETOOTH_SCAN/CONNECT`, 연결 1개
- [ ] RUN 하기 전 확인: 이번 펌웨어는 BLE가 켜져 있음. RUN 절차는 그대로이고, 휴대폰 연결 중이면 CLI 출력이 휴대폰으로 감 (baram-term에서 한 번 Enter로 되돌림)
- [ ] 세션 22 펌웨어(BLE·cli.c)와 기록 커밋 (사용자 요청 시). 세션 21 변경과 같은 파일(`policy` 프로젝트)이라 커밋을 나눌지 정하기
