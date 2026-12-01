# 세션 30 회고 — 실제 RUN 기록의 BLE policy dump 시험 (2026-12-01)

- 범위: Issue [#8](https://github.com/AntonSangho/reinforcement-learning-for-robotics-nu54/issues/8). 사용자 요청 "실제 RUN 기록의 BLE policy dump 시험"
- 하드웨어: NU54-DK(USB 연결), 노트북 BLE. 펌웨어는 수정 없음(세션 29 `b439f35` 그대로)

## 1. 한 일

| 결과물 | 내용 |
|---|---|
| RUN | 바퀴 든 채 sel 5, offset −12.5, 버튼 시작 → CLI 정지 12 s, step 2636, overrun 0 |
| BLE dump | 노트북 bleak으로 `policy dump`: 22,103 B 0.2 s, `end`까지 수신, USB dump와 264행 동일 |
| 사후 확인 | `ble info` tx 600,537 B 0 drop, CLI·safety 정상 → 교착 수정이 RUN 기록 dump에서도 유효 |
| 스크립트 | `firmware/scripts/ble_cli.py`(명령 하나 보내고 `end`까지 저장) |

## 2. 잘된 점

- 시험 전 세션 29 회고의 "다음 세션 체크리스트"와 보드 카운터(tx 578 KB)로 수정 펌웨어가 올라가 있음을 먼저 확인했다
- USB dump를 먼저 떠 두고 BLE 결과와 줄 단위로 비교했다

## 2-1. 이어서: 휴대폰 페이지 dump

- `index.html`에 `dump` 버튼을 되살림 → 케이블 없는 RUN 뒤 휴대폰 dump가 63 B 부족한 `_partial` → 원인 `ble_nus.c` flush 작업의 sleep (system workqueue) → 재예약 방식으로 수정·플래시 → 재시험에서 17 KB 완전 수신, USB와 행 동일, 0 drop
- 배운 점: **노트북 bleak에서 되던 BLE 기능도 휴대폰(연결 간격 30~45 ms)에서는 다른 결함이 나온다.** 호스트마다 시험하고, 파일 크기·`end`·drop 카운터를 같이 본다

## 3. 남은 것·한계

- 바퀴가 뜬 13 s 기록(22 KB)만 시험. 60 s 최대 기록(약 100 KB), 바닥 RUN, 휴대폰 페이지 경유는 안 해 봄
- 휴대폰 dump는 성공 1회뿐 (바퀴가 뜬 짧은 RUN), 바닥 RUN·60 s 기록(약 100 KB)은 미시험

## 다음 세션 체크리스트

- [ ] (선택) 휴대폰 썸스틱 페이지의 BLE dump 버튼을 되살려 케이블 없는 시연 뒤 휴대폰에서 dump
- [ ] Flutter 앱(팀)이 연결 순서대로 구현하는지 확인
- [ ] 시연 리허설(#12)에서 앱 연결 순서 확인
