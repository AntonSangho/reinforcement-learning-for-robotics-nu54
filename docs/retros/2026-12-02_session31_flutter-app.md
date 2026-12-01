# 세션 31 회고 — Flutter 앱 첫 버전 (2026-12-02)

- 범위: Issue [#8](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/8). 사용자 요청 "이제 flutter앱을 개발하면되나요?" → 개인 작업·이 저장소·간소한 첫 화면으로 결정
- 하드웨어: NU54-DK(USB, 모터 안 돌림), OnePlus 3T. 펌웨어는 수정 없음

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| 환경 | Flutter 3.50.1 `~/flutter`, Android SDK 연결 (`flutter doctor`는 Linux 데스크톱·cmdline-tools만 경고) |
| 앱 | `workspace/nu54/06-rc/flutter_app/` 연결·STOP·슬라이더 2개·썸스틱, 웹 `phone_stick`과 같은 전송 순서 |
| 시험 | 설정(offset −12.5·timeout 300) 도착, 스틱 위 → vel 0.30, 왼쪽 → yaw +0.48, 21 Hz err 0 |

## 2. 잘된 점

- 웹 페이지(`index.html`)와 Issue #8의 "Flutter 앱 사양"을 먼저 읽고 순서·부호를 그대로 옮겼다
- 시험 전에 보드의 offset·timeout을 일부러 0으로 돌려 놓아서 "앱이 보냈는지"를 가릴 수 있었고, 그 덕에 한 번만 보낸 두 줄이 사라지는 문제를 잡았다
- 스틱 시험을 `adb input swipe`(같은 점 누르기) + 시리얼 `policy info`로 사람 손 없이 했다

## 3. 막힌 곳과 배운 점

- **패키지 선택**: `flutter_blue_plus` 2.x는 빌드 때 패키지·앱 이름을 보내는 라이선스 핑과 라이선스 구분 선언이 있다 → BSD인 `flutter_reactive_ble`. 새 패키지는 라이선스·텔레메트리를 먼저 본다
- **`NU54-BAL을 못 찾음`의 원인은 앱이 아니라 보드가 이미 연결돼 광고를 멈춘 것**(`ble info`: `connected: True`, `adv: stopped`, 휴대폰 `dumpsys bluetooth_manager`의 GATT Client Map에 chrome). 웹 페이지 옛 탭이 연결을 쥠 (이미 알던 증상). 앱 안내 문구에 "다른 앱이 연결 중일 수 있음"을 넣을 만하다
- **한 번만 보내는 명령은 확인이 필요하다**: 알림 구독이 실제로 켜진 시점을 `flutter_reactive_ble`이 알려 주지 않고 펌웨어는 채널이 열릴 때 수신 큐를 비운다. 고정 0.5 s는 웹(`await startNotifications()`)에서만 맞았다. 20 Hz 스트림은 계속 와서 설정 두 줄이 사라진 것이 화면에 안 보였다 → 보드 에코로 확인·재시도
- **전송률**: 쓰기를 하나씩 기다리면 13 Hz (쓰기 약 75 ms). 2개까지 겹치니 21 Hz

## 4. 남은 것·한계

- 앱으로 **바닥 RUN 조종**은 안 했다 (모터 시험은 사용자 준비 뒤)
- 앱이 background로 갈 때 `pauseStream`이 보드 timeout으로 이어지는지, 연결이 끊기면 보드 cmd가 0이 되는지는 안 봤다
- Android 9(권한: 위치)만 시험. 12 이상(SCAN·CONNECT)은 미시험. 디버그 APK만

## 다음 세션 체크리스트

- [ ] 앱으로 바닥 RUN: 시작 버튼 → 스틱 위·아래·좌우, offset −12.5에서 명령 0 흐름 0 (세션 28 H1과 같은지), RUN 감시는 `firmware/scripts/policy_run_watch_phone.sh <파일> <초>`
- [ ] 앱을 닫거나 화면을 끄면 보드 `cmd`가 0이 되는지 (`policy info`)
- [ ] 필요하면 `reset`·`dump` 버튼 추가 (웹 페이지 `index.html`의 `dump()`·`safety reset` 참고)
- [ ] 연결이 안 될 때 문구 개선 (Chrome 탭·다른 앱이 쥐고 있을 수 있음)
- [ ] 블로그 초안: 앱 개발 과정 (`blog/drafts/`)
