# NU54-DK 강화학습 셀프밸런싱 로봇

Shawn Hymel의 RL for Robotics 튜토리얼(Part 1~6)을 NU54-DK(nRF54L15)와 직접 만든 섀시로 따라간다.
**목표는 사용자가 강화학습을 스스로 익히는 것**이다. 결과를 대신 만들어 주기보다 이해를 돕는다.

## 세션 시작

1. `docs/00_progress.md`를 읽는다 (현재 단계, 결정 사항, 다음 할 일)
2. 이번 세션의 GitHub Issue 하나를 정한다 (`gh issue list`). 한 세션에 Issue 하나가 원칙.
   시뮬레이션(#2~#4)과 HW 브링업(#9)은 서로 의존하지 않으므로 번갈아 진행할 수 있다
3. 사전 조건을 점검한다
   - 학습: `docker info` (꺼져 있으면 사용자에게 `! sudo systemctl start docker` 요청), 컨테이너는 아래 "명령"의 `docker run`으로 띄운다 (PUID 없이 띄우면 Jupyter에서 `workspace/` 저장 불가)
   - 펌웨어: `~/ncs` v3.4.1, 보드 연결(`baram-ctl list`)
4. 최근 회고(`docs/retros/`)의 "다음 세션 체크리스트"를 확인한다

## 세션 끝

사용자가 중간에 끝내도 1~5는 한다 (세션 1 뒤 기록 누락 사례). 마지막에 다음 세션 시작 방법을 알려 준다.

1. Issue 체크리스트 갱신 (`gh issue edit` / 완료 시 close)
2. README 진행표 상태 (⬜ 🟡 ✅)
3. `docs/00_progress.md`에 날짜별 기록 추가
4. 회고 `docs/retros/YYYY-MM-DD_sessionNN_<주제>.md` (형식은 기존 회고를 따른다). 다른 세션이 나란히 돌 수 있으니 **번호는 `experiments.md`·`00_progress.md`·`docs/retros/`의 마지막 번호를 보고** 정하고, 공유 문서는 Edit·append로만 고친다 (세션 26·27이 같은 날)
5. 메모리와 이 파일을 개선한다
6. 커밋·push는 사용자가 요청할 때. 커밋 메시지에는 `Co-Authored-By: Claude` 서명을 넣는다 (nu54v-dk와 다름)

## 저장소 규칙

- 원본 폴더(`workspace/software/0N-*`, `workspace/mechanical/`, `Dockerfile.*`, `scripts/`)는 **수정하지 않는다** (upstream merge 용이). 고칠 때는 `workspace/nu54/`로 복사해서 고친다
- 내 섀시 모델·학습 코드: `workspace/nu54/` · 펌웨어: `firmware/` (HW 브링업 #9부터)
- 내 로봇 모델: `workspace/nu54/FreeCAD/scripts/build_nu54_model.py`(치수 상수) → `nu54/nu54.FCStd`·`meshes/` → `nu54/nu54.xml`. 값의 근거는 `hardware.md` §2. FreeCAD 좌표는 Bala2와 같이 +X 왼쪽 / **−Y 앞** (export `rpy_degrees=(0,0,90)`으로 MuJoCo 앞 = +X). 섀시 관성은 `inertia_utils`가 아니라 부품별 합 (무게중심이 기하 중심과 멀면 크게 틀림)
- FreeCAD는 `~/Applications/FreeCAD_1.1.4-*.AppImage` (`freecad`). 헤드리스는 `<AppImage> freecadcmd script.py`, 이때 `__name__`은 `'__main__'`이 아니라 파일 이름
- 학습 노트북 복사본은 `/workspace/software`로 chdir한다 (`train()`은 `runs/`를 작업 폴더에 쓰고, TensorBoard는 `/workspace/software`만 봄)
- `runs/`는 gitignore → 남길 결과(CSV·best model·`actor.onnx`+`.data`)는 `workspace/nu54/0N-*/results/`로 복사한다. 학습 끝 알림은 Claude가 `*_final.cleanrl_model` 생성을 백그라운드로 기다려 알린다
- 물리 timestep은 MJCF `<option timestep>`(nu54 5 ms)이다. 노트북의 `timestep=`은 실시간 표시용 sleep. 원본 `evaluate()`는 래퍼 때문에 `max_steps`를 못 읽어 `num_steps`(2048)에서 끊으므로 `replace(config, num_steps=10_000)`로 평가한다 (세션 14). ONNX와 같은 행동은 `agent.actor_mean`(평균), `evaluate()` 영상은 샘플 행동
- 이미지: `docs/images/`, 영어 소문자·하이픈/밑줄 이름
- 블로그 초안: `blog/drafts/` (**git에 넣지 않음**, `.gitignore`). 붙여 넣기용 `.txt`도 같이 만든다. 게시 후 URL은 README 진행표에 링크
- 학습 노트 `docs/rl-notes.md`: **답을 대신 써 넣지 않는다.** 질문, 힌트, 실험 제안까지만 한다. 사용자 답에 대한 힌트는 회고의 다음 세션 체크리스트에 적는다
- 값을 바꾸는 실험은 `docs/experiments.md`에 예측(실행 전) → 결과 → 해석. 노트북은 `workspace/nu54/0N-*/`에 복사해서 고친다
- 진행 단계를 안내할 때는 단계 이름 + 파일 경로 + 할 일을 함께 쓴다
- 모든 문서와 대화는 한국어. 코드 주석은 주변 코드 관례를 따른다

## 하드웨어 요약 (자세히: docs/hardware.md)

- MPU-6050(I2C 0x68, Qwiic J5 i2c21) · TB6612FNG · JGA25-370 12 V 170 rpm + 홀 엔코더 11 PPR(기어비 1:34, 1496틱/회전) · 바퀴 실측 지름 75 mm(사양 80), 트랙 폭 245 mm · 3S 18650 · STELA DC-DC (VM ≈ 배터리 전압)
- **엔코더 전원은 3.3 V** (출력이 nRF54L15 핀에 바로 들어감, 5 V 입력 불가)
- **보드 5 V는 VEXT로** (쇼트키 OR라 USB와 같이 꽂아도 됨). **VBAT는 충전 IC의 1셀 배터리 핀**이라 5 V를 넣지 않는다 (2026-11-22 이전)
- **PWM은 P1 포트에서만** → 모터 PWM은 P1.10(P4-8) / P1.14(P4-12) (LED2/LED4 핀). P1.12(VBAT_MON, 100 nF)는 쓰지 않는다
- 외부 버튼 P1.09(P4-7, COM → GND) = policy 시작·정지, 상태 LED P2.09(P2-23, RUN이면 켜짐, 저항 없음). 2026-11-25 빵판을 빼고 선으로 재배선
- 헤더는 **P4(왼쪽)와 P2(오른쪽)** 두 개. 핀 위치는 `docs/images/NU54V-DK_pinoutfrom_baram.png`와 회로도 시트 9가 기준 (옛 `nu-54dk_pinmap.png`는 P4의 `1.10`이 빠져 있음). 자유 핀은 P2.00~P2.06 7개 + LED 핀(P1.10, P1.14, P2.09, P2.07) + 입력 전용 버튼 핀. 확정 핀맵: `docs/hardware.md` §3
- **VCOM0를 쓰면 SWD가 죽는다** → CLI는 VCOM1

## 펌웨어 (HW 브링업 #9~)

- Zephyr, NCS v3.4.1, 보드 `nu54v_dk/nrf54l15/cpuapp`. 구조와 스크립트는 `~/projects/nu54v-dk`를 따른다 (그 저장소의 CLAUDE.md 참고)
- 앞 예제를 복사해 모듈을 하나씩 더한다. 모듈은 자기 CLI 명령으로 시험한다
- **플래시 방법은 보드 스위치에 따라 다르다.** `DISABLE_SWD` ON이면 온보드 DAP(`fw flash`)가 `No ACK`로 안 붙는다 → J-Link 케이블을 꽂고 `JLinkExe -device nRF54L15_M33 -if SWD -speed 4000`으로 `loadfile`. J-Link를 꽂으면 `/dev/ttyACM*` 번호가 바뀌므로 CLI는 `/dev/serial/by-id/...-if03`(VCOM1)으로 고른다. **baram-term은 `~/projects/baram-term/.venv/bin/baram-term <포트>`로 직접 띄운다** (VCOM0에 붙이지 않는다)
- 헤더 P2는 두 열(왼쪽 P2.xx, 오른쪽 P1.xx). `P1.0`(=P1.00)은 32 kHz 크리스털이라 신호에 쓰지 않는다 (PWMA는 `P1.10`). P2 포트는 GPIO 인터럽트가 안 된다 (엔코더는 타이머 폴링)
- 모터·엔코더 시험 전에 파워서플라이 ON과 **STELA DC-DC 스위치 J2 ON**을 확인한다 (카운트 0이면 전원부터. 한 모터만 0이면 `motor x 50`을 켜 두고 TB6612 핀 전압, `hardware.md` §3 배선 점검 순서. 모터가 안 돌거나 J-Link 플래시가 `Target voltage too low`면 전원·케이블부터 묻는다)
- 보드 CLI 시험은 `baram-term` 스킬(`baram-ctl`)로 보낸다. 포트를 직접 열지 않는다. 프롬프트는 `cli# ` (`--until 'cli# $'`). baram-term이 꺼져 있으면 Claude가 VCOM1(`-if03`)로 띄운다 (`~/projects/baram-term/.venv/bin/baram-term <포트>`, 백그라운드)
- 사용자가 손·눈으로 하는 실측(스톨 전류 등)은 이유를 먼저 설명하고, 명령을 보내기 직전에 알린다. `motor x duty ms`는 그 시간 동안 CLI를 막으므로 구동 시간 뒤에 `enc info`를 읽는다. 스톨은 전류보다 `enc` 틱으로 판단한다
- **`safety` 모듈이 누워 있으면(|pitch| > 45°) 모터를 잠근다.** 벤치 시험은 세워 들고 `safety reset`, 또는 `safety off`(리셋하면 다시 ON). duty 상한 60 %(`motor max n`). trip 확인은 `safety info`의 `count`로 (`baram-ctl read` 버퍼에 옛 trip 줄이 남음)
- 정책은 `workspace/software/rl/onnx_actor_to_c.py`로 `actor.h`를 만들어 쓴다 (순수 C). 실물 정책 펌웨어는 `firmware/projects/policy` (`policy info|test|sel|cmd|dry|start|stop|watch|vel|offset|scale|dump`). `sel 1·2` = 세션 14 1·2단계(은닉 16, `actor_phase1·2.h`), **`sel 3` = Part 4 DR 7단계, `sel 4` = DR 9b2(오프셋 ±0.15 + 위치 벌점 0.05)** (은닉 32, `actor_dr·dr2.h`, 추론 약 330 µs), **`sel 5` = Part 5 명령 조건 10단계** (관측 6개 = 4개 + `cmd_vel`·`cmd_yaw`, 은닉 48, `actor_cmd.h`, 추론 약 680 µs). 관측 배열은 6개이고 sel 1~4는 앞 4개만 읽는다. `policy cmd <vel> <yaw>` (−1~1, vel 1 = 0.25 m/s, yaw 1 = 1.0 rad/s 왼쪽), 멈추면 0, `cmd timeout <ms>`(기본 0 = 끔). **리셋하면 sel 2, offset 0, scale 60, cmd 0** → RUN 전에 다시 설정 (`policy cmd`가 "ignored by this model"이면 재부팅된 것, 세션 23). Part 3 정책(sel 2)은 scale 50 + offset −6이 필요했고, **sel 4는 보정 없이(offset 0, scale 60) 6/6 넘어지지 않음** (세션 21, 약 2 cm/s로 앞으로 흐름). 새 정책을 넣을 때는 `runTest`의 ONNX 기준값(`ref`)도 추가하고, 플래시 전에 `actor_*.c`를 호스트 gcc로 돌려 ONNX와 맞춘다. 생성기는 컨테이너에서 (`docker exec -u abc -w /workspace/software rl-robotics /opt/rl-env/bin/python rl/onnx_actor_to_c.py ...`, 호스트에는 onnx 없음)
- **IMU I2C 타임아웃은 3 ms** (`prj.conf` `CONFIG_I2C_NRFX_TRANSFER_TIMEOUT`, 기본 500 ms면 한 번 막힐 때 제어 루프가 0.5초 멈춰 넘어짐, 세션 20). 넘어진 원인이 이상하면 `policy info`의 period 최대·overrun·`imu fail (run max)`부터 본다
- **바퀴 속도 관측은 20 ms 평균(`policy vel avg 4`, 기본값)**. 5 ms 틱 차이는 틱 1개 = 0.84 rad/s 계단이라 정책이 덜덜 떤다 (세션 15)
- **실물 RUN 절차**: 모터가 도는 명령은 사용자 "준비됨" 뒤에만, 보내기 전에 `safety info`로 |pitch| < 10° 확인 (기울어진 채 시작 요청이 잦음 → ±5° 0.6초 유지 시 자동 시작). 넘어진 뒤에는 safety `tip` 잠금이라 버튼이 안 먹음 → RUN 사이 `safety reset`. **앞을 1 m 이상 비운다** (1분에 0.3 m쯤 흐름). 사용자는 시작 버튼만 누르고, **정지는 Claude가** 감시 스크립트를 백그라운드로 띄워 N초에 CLI 정지 ("60초에 버튼 정지"와 "버튼 누르지 말기"를 같이 안내하면 헷갈림, 세션 20). 사용자가 버튼을 여러 번 누르므로 **`firmware/scripts/policy_run_watch_multi.sh <prefix> <횟수> <초>`**(RUN마다 자동 dump, 3분 무입력이면 끝). **CLI 정지에 모터가 꺼지면 바로 넘어진다** → 버튼 신호 때 "N초에 모터 꺼짐, 손 가까이". **시작 자세**: 버튼 전에 safety pitch를 여러 번 읽어 ±3° 안에 가만히 있을 때 "지금 버튼" (사용자의 "똑바로"는 IMU로 약 −7°라 "약 N° 앞으로"로 안내, 손 뗀 직후 앞으로 돌던 RUN이 1.7 s에 넘어짐, 세션 21). 공간이 모자라면 "버튼으로 멈추고 들어서 옮기기, 밀지 않기". 기록은 **`mode off`를 확인한 뒤** `policy dump`(마지막 RUN 하나만, RUN 중 dump는 링버퍼가 섞임) → `workspace/nu54/03-sim-to-real/results/` (Part 4는 `04-domain-randomization/results/real/`), 요약은 `firmware/scripts/policy_dump_summary.py` (dump 11열이면 cmd·바퀴 차도). **명령 RUN은 `firmware/scripts/policy_run_cmd_seq.sh <파일> <초> "<초>:<vel>:<yaw>" ...`** (RUN 하나만 기다림 → 사용자가 또 RUN하면 `policy info` step 수로 알아채고 dump). cmd는 버튼 전에 넣으면 step 0부터 들어간다. 백그라운드 감시·웹 서버를 멈출 때 `pkill -f`·`pgrep -f`는 제 셸까지 죽인다 (세션 21·23·25·27, 네 번) → **TaskStop만**. 관찰은 자유 서술을 먼저 받고 숫자 요약. 플래시 전엔 J-Link 케이블이 보드에 꽂혀 있는지 먼저 묻는다 (RUN 때 빼 둠)
- **RUN 전 점검**: 바퀴 든 채 `motor a 30`·`motor b 30` 2초 → 틱 약 2500, 좌우 2 % 안, + duty에 앞으로 (손 회전만으로는 엔코더 오배선을 놓침, 세션 16). **두 엔코더 모두 0틱이고 바퀴가 안 돌면 STELA J2부터** (로봇을 옮기거나 J-Link를 꽂고 뺀 뒤 꺼짐, 세션 21에 두 번). 한쪽만 0이면 `motor x 30`을 켜 둔 채 `enc info`를 반복해 A·B 레벨 중 안 바뀌는 상을 찾는다 (세션 17: 3.3 V 미연결, 초록 선). **USB 없이 시험할 때는 부팅 로그 `Boot count`를 전후로 비교** (USB가 VEXT 끊김을 가림. 세션 16 재부팅 원인은 STELA J2 스위치 선). 빌드는 `firmware/scripts/fw build --project projects/policy`
- **같은 `firmware/projects/policy`를 다른 세션(Part 6 앱)이 동시에 고칠 수 있다** → 빌드·플래시 전 `git status firmware`·크기 변화를 보고, 낯선 변경은 덮어쓰지 말고 묻기. 플래시 뒤 CLI로 내 기능이 들어갔는지 확인 (세션 21)
- **policy 펌웨어에는 BLE NUS가 켜져 있다** (세션 22, 광고 이름 `NU54-BAL`, nu54v-dk `ble_nus` 복사, `firmware/conf/ble*.conf`). 휴대폰이 연결 + 알림을 켜면 CLI가 휴대폰으로 가고, VCOM1 입력이 오면 **마지막 입력 뒤 1초 동안** VCOM1에 머문다 (세션 25 수정 전에는 20 Hz 중 시리얼 명령이 반쪽 줄로 섞여 묻힘). 그동안 휴대폰 명령은 버려지므로 cmd timeout이면 0. CLI는 CR·LF 둘 다 Enter
- **휴대폰 조종은 Chrome 썸스틱 페이지** `workspace/nu54/06-rc/phone_stick/index.html` (세션 25, Web Bluetooth): 노트북 `python3 -m http.server 8000 --bind 127.0.0.1`(페이지 폴더에서, 백그라운드) + `adb reverse tcp:8000 tcp:8000` → `adb shell am start -a android.intent.action.VIEW -d http://localhost:8000/ com.android.chrome`. 연결 버튼·기기 선택은 사용자 손으로. 50 ms마다 `policy cmd`, 알림 켠 뒤 0.5 s에 `cmd timeout 300` (첫 채널 전환이 BLE 수신 큐를 비움). **휴대폰 RUN 감시는 `firmware/scripts/policy_run_watch_phone.sh <파일> <초>`** (RUN 중 CLI를 쓰지 않음, 기존 multi 감시는 2초마다 읽어 휴대폰 명령을 끊음). nRF Toolbox(UART)는 CLI 몇 줄 시험용. **시연식 RUN은 케이블 없이** (세션 27): 페이지를 연 뒤 휴대폰 케이블·로봇 USB를 빼고, 정지는 로봇 버튼, 넘어지면 페이지 `reset`, 끝나면 로봇 USB를 꽂아 시리얼 `policy dump` (리셋 안 됨). **BLE `policy dump`는 세션 30에 됨** (교착 수정 `b439f35` 뒤, 22 KB 0.2 s·USB dump와 줄 단위 동일, 노트북에서 `~/projects/baram-term/.venv/bin/python firmware/scripts/ble_cli.py 'policy dump' <파일>`, 휴대폰 페이지 `dump` 버튼도 됨: 케이블 없는 RUN 뒤 17 KB를 `end`까지 받아 USB dump와 행 동일. 처음엔 마지막 63 B(`end` 포함)가 빠진 `_partial`이었다 → flush 작업이 system workqueue에서 sleep하던 것을 재시도 예약으로 고침. 휴대폰 dump는 RUN이 끝난 뒤에만, 누르면 `policy stop`부터 보냄). 페이지는 연결하면 `policy offset -12.5`(칸에서 바꿈, 후진을 더 빨리 하려면 −14)을 보내고 20 Hz 자동 전송 (세션 28: 폰 조종도 후진 −9.5·전진 +6.2 cm/s, vel 최대 슬라이더를 올려야 함), 가려지면 끔. 고친 페이지는 **같은 탭에서 다시 불러온다** (`?v=`로 새 탭을 열면 옛 탭이 BLE 연결을 쥐고 계속 보냄). 페이지 상태는 Chrome 원격 디버깅 `adb forward tcp:9222 localabstract:chrome_devtools_remote` + CDP `Runtime.evaluate`로 읽는다. 경로 그림은 `workspace/nu54/06-rc/plot_odom_path.py <dump>` (컨테이너). **sel 5는 offset 0이면 후진 불가**(속도 명령 약 27 %, 흐름 약 11 cm/s). **`policy offset -12.5`가 명령 0 흐름 0 (실측 +0.35 cm/s), 후진은 `-14` + `policy cmd -1 0`이면 뒤로 약 8.6 cm/s, `policy cmd 1 0`이면 앞으로 약 5.9 cm/s** (세션 28, 정책 입력 = IMU pitch − offset, 4°당 흐름 약 3~5 cm/s 변함, 리셋하면 offset 0). cmd 0 흐름은 offset 0°에서 +5.5~11 → −6° +6.4 → −10° +3.6 → −14° −1.6 cm/s. 이어 학습(오프셋 DR 축소·램프·보상 값)으로는 추종이 안 올라, 보정이 현재 방법. **`policy vhold on`**(세션 28, sel 5): 바깥 속도 PI — `cmd`가 목표 속도(cmd × vmax 0.06 m/s)가 되어 명령 0 흐름을 스스로 지움 (offset −10°에서도 0.1 cm/s), `vhold gain <kp> <ki>`(기본 1.5 3)·`vhold vmax <m/s>`, 리셋하면 off. **`policy fdump`**(마지막 RUN 2 s를 5 ms로, 분석 `analyze_fast.py`는 컨테이너)와 **`policy mtest step|ramp <duty%>`**(바퀴를 든 채 모터 응답, `analyze_mtest.py`, `fit_mtest.py`). RUN의 **진동은 약 10 Hz 리밋 사이클**이다 (50 ms `policy dump`는 에일리어싱, 원인 미확인: 모터, 지연, 데드밴드는 시뮬레이션에서 재현 안 됨, `nu54_motor.xml`, `sim_mtest.py`). 플래시 뒤에는 `Verifying … Done`과 새 명령 존재를 확인한 뒤에 안내한다 (J-Link 미연결 실패를 놓침, 세션 28). "RUN 끝"이어도 `policy info`의 step 수가 안 바뀌면 RUN이 없던 것. **케이블 없는 RUN 절차**: 미리 `policy offset`·`policy cmd`·`cmd timeout 0`을 넣고 USB·J-Link를 뽑게 한 뒤 사용자가 버튼 시작·정지, 끝나면 USB를 꽂아 `policy dump` (바퀴가 바닥에 닿았는지 먼저 못 박기: 공중에서 시작한 RUN이 한 번 있었음). `firmware/scripts/policy_run_seq.sh`(USB 연결 시 RUN 중 임의 CLI 명령)는 출력 줄 위치가 달라 `sed -n 2p` 대신 `grep ^model`
- **Flutter 앱** (세션 31, 개인 작업·이 저장소): `workspace/nu54/06-rc/flutter_app/` (`lib/nu54_link.dart` BLE, `lib/main.dart` 화면). Flutter는 `~/flutter`(PATH에 없음): `export PATH=$HOME/flutter/bin:$PATH ANDROID_HOME=$HOME/Android/Sdk`, 빌드·설치 `flutter build apk --debug` → `adb install -r build/app/outputs/flutter-apk/app-debug.apk` → `adb shell am start -n kr.nu54.nu54_rc/.MainActivity`. BLE는 `flutter_reactive_ble`(BSD, `flutter_blue_plus` 2.x는 빌드 때 앱 이름을 보내는 라이선스 핑이라 쓰지 않음), compileSdk 37. **연결 버튼·권한은 사용자 손으로**, 시험은 보드를 `mode off`로 두고 `policy offset 0`·`policy cmd timeout 0`으로 되돌린 뒤 앱을 연결해 `policy info`에 −12.5·300이 들어왔는지로 확인 (앱이 보냈는지 가림). 스틱 값은 `adb shell input swipe x y x y 4000`(같은 점 누르기)으로 누른 채 시리얼 `policy info`의 `cmd vel/yaw`를 읽는다. **앱이 "NU54-BAL을 못 찾음"이면 먼저 `ble info`의 `connected`/`adv`**: Chrome 옛 탭이 연결을 쥐면 `adv: stopped`. **한 번만 보내는 명령은 보드 응답으로 확인·재시도** (알림 구독 직후 수신 큐가 비워져 사라짐, 앱 `_sendConfirmed`). **확인 글자는 응답에만 있는 것으로** (CLI가 입력을 에코해서 보낸 글자로 찾으면 거부돼도 성공으로 보임, 세션 38). 앱 v1.2.1+4 (세션 38, 설명서 `docs/app-manual.md`): 연결할 때 `policy sel 5`(리셋하면 sel 2라서)·`cmd timeout 300`·`offset -12.5`·`vhold on`·`vhold vmax 0.080`을 응답 확인으로 보내고(RUN 중이면 `stop first`로 거부 → 정지 후 다시 연결), 전송 중 `ignored by this model`이면 경고, 화면에 yaw 보정(기본 0.01)·RESET(`safety reset`) 버튼·하단 버전이 있다. 버전은 `pubspec.yaml`과 `lib/main.dart`의 `appVersion`을 같이 올린다. 바닥 RUN으로 전진·후진·좌우 확인됨 (`results/real/2026-12-02_s36_app*`). **앱이 안 먹으면 먼저 보드에서 `policy info`가 `model phase5`인지 본다** (PID·sel 2면 `cmd ignored`, PID 실험이 끝나면 `pid off`·`sel 5`로 되돌린다). sel 5는 `vhold` 없이는 명령 0에서 뒤로 흐르고 전진이 더뎌서 앱이 vhold를 켠다. 정책에 방향 유지가 없어 스틱을 놓으면 서서히 돈다(yaw 보정으로 상쇄)
- **실물 PID 모드** (세션 32, Issue #13): `policy pid on|off | gain <kp> <ki> <kd> | wheel <kx> <kv> | imax`, `policy est comp|kalman | q`, `policy azero`, `policy offset cal` (RAM, 리셋하면 PID off·comp). 정책과 같은 관측·루프 (u = kp·θ + ki·∫θ + kd·θ' + kx·바퀴 각 + kv·바퀴 속도). **기준 PID = `gain 15 15 0.2` + `wheel 0.05 0.07`, est comp, offset −6.2°** (20 s 섬, 10 Hz 대역 0.23~0.60, 같은 날 sel 5 0.81~0.86). 바퀴 항 없으면 못 섬, kd ≥ 0.3이면 10 Hz로 떪, 칼만은 더 떪(바이어스가 가속도 섞임으로 흐름). 게인 스윕은 **`firmware/scripts/policy_pid_sweep.sh <prefix> <초> "<kp> <ki> <kd> [<kx> <kv>]" ...`** (백그라운드, 사용자는 버튼만, RUN마다 fdump·dump 저장). 같은 게인 반복은 prefix를 바꿔 따로 부른다(파일 이름이 게인). **버튼 안내**: CLI 정지 순간에 누르면 새 RUN이 시작돼 기록이 덮이고, 저장 중에 누르면 dump가 끊긴다 → "모터 꺼지면 손으로만 받기, '저장 끝'까지 버튼 금지". 넘어진 직후 설정 명령은 "stop first"로 거부될 수 있어 응답을 확인한다. 떨림 비교는 fdump 0.5 s 창 6~13 Hz rate rms (컨테이너 numpy, `sim_pid_shake.py real`이 같은 식). **떨림 시뮬레이션 재현** (세션 33, `workspace/nu54/05-command-conditioning/sim_pid_shake.py`): 시뮬레이션은 이미 바퀴 속도 20 ms 평균. 지연·기어 유격만으로는 10 Hz가 안 나오고 느리게 무너짐. 10 Hz에서 act → rate 응답이 실물은 이득 약 2배 + 지연 약 20 ms (`plant_real`·`plant_sim`). 떨림 재현은 지연 크기보다 그 주파수의 이득·위상부터 비교한다. **IMU 필터 실험** (세션 34): `imu dlpf 1..6`(RAM, 리셋하면 3, 1 = 약 2 ms, 5 = 약 14 ms)과 `firmware/scripts/policy_imu_dlpf_sweep.sh <prefix> <초> "<게인>" <dlpf>...` (PID 게인 15 15 0.3 + wheel에서 필터 1이 진폭을 크게 줄이고 봉우리가 6 → 12 Hz로 옮겨 감, 조건당 1회). **리셋하면 PID 설정이 날아가므로** 플래시 뒤 `pid on`·`est comp`·`offset -6.2`·`wheel`을 다시 넣는다. `firmware/scripts/policy_imu_dlpf_repeat.sh <prefix> <초> "<dlpf>:<게인>" ...`(필터를 번갈아 반복, `START=<번호>`로 중간 재시작, 저장 직후 dump 행 수를 `log N`과 비교해 끊기면 다시 받음)도 있다. `policy_run_watch.sh`는 2 s 안에 끝난 짧은 RUN도 step 수 변화로 감지한다 (세션 34 전에는 놓침). **`policy dump`는 마지막 RUN 하나뿐**이라 끊긴(`log N`보다 줄 수가 적은) dump는 다음 RUN 전에만 다시 받는다
- **PID 반복 RUN 안내** (세션 35): 사용자는 손으로 잡고 버튼만 누른다. 자세를 여러 번 고쳐 달라고 하지 않는다 (버튼 누를 때 틀어지고 사용자가 의미 없다고 함). Claude는 `safety info` pitch를 읽어 −4~−9°에서 5번 연속 안정되면 "지금 버튼" 한 줄만 알린다 (안 되면 한 번만 방향 안내, 사용자가 "그냥 하세요"면 현재 pitch를 기록용으로 말하고 바로 신호). 손으로 `policy offset cal`을 재면 ±4°씩 달라지므로 받침 없이는 `policy offset <deg>`로 이전 값을 직접 넣는다
- sim ↔ real 관측 일치는 `docs/hardware.md` §4 체크리스트로 확인한다

## 명령

```sh
docker build --build-arg TARGETARCH=$(dpkg --print-architecture) -t rl-robotics -f Dockerfile.cpu .
docker run -d --rm --name rl-robotics -e PUID=$(id -u) -e PGID=$(id -g) \
  -p 3000:3000 -p 6006:6006 -v "${PWD}/workspace:/workspace" --shm-size=2g rl-robotics
docker stop rl-robotics   # 끝낼 때 (--rm이라 컨테이너도 지워짐)
# WebTop http://localhost:3000 · TensorBoard http://localhost:6006
```

- `docker run`은 **저장소 루트에서** (`${PWD}`). 홈에서 띄우면 root 소유 빈 `~/workspace`가 마운트된다 (세션 13). 확인: `docker inspect rl-robotics --format '{{range .Mounts}}{{.Source}}{{end}}'`
- **Part 5 학습** (`workspace/nu54/05-command-conditioning/`): 노트북 `train_with_ppo_cmd_nu54.ipynb`(10단계, 은닉 48, `NU54_RENDER=0`·`NU54_VEL_MAX`·`NU54_YAW_MAX`·`NU54_POS_PENALTY`, 헤드리스 약 1시간 7분), 명령 추종은 `eval_cmd_tracking.py <model> ...`(`NU54_HIDDEN`·`NU54_EVAL_OFFSET`). 단계별 return은 명령 분포가 달라 비교가 안 되므로 단계마다 추종 평가로 본다. **값 하나 바꿔 이어 학습**은 `train_phase11_cmd_nu54.py`(10단계 best에서 200만 step, `NU54_SIGMA_VEL`·`NU54_POS_PENALTY`·`NU54_CMD_RESAMPLE`, `-e OMP_NUM_THREADS=4`로 4개 동시 약 9분, 대조군 = 값 그대로). best가 학습 중간에서 골라지므로 `final_model`도 평가한다. 세션 26: 보상 값 3개 모두 명령 0 흐름(오프셋 부호를 따름)을 못 줄임 → 관측 문제로 보고 사용자 해석 대기
- **PD vs RL 비교·시연 영상** (`workspace/nu54/05-command-conditioning/`, 세션 24): `compare_pd_rl.py`(같은 관측·외란, `grid`, `NU54_PD="kp,kd;..."`, `NU54_RL=0`), `make_compare_video.py [none|offset|push]` → `results/video/`. 밀기는 `mj_applyFT`로 `qfrc_applied`에 넣는다 (env가 `xfrc_applied`는 지움). **오프스크린 렌더는 `-e MUJOCO_GL=osmesa -e PYOPENGL_PLATFORM=osmesa`** (이미지가 `PYOPENGL_PLATFORM=glx`라 안 붙이면 `mujoco.Renderer`가 없다고 나옴, EGL은 실패)
- **Part 4 학습** (`workspace/nu54/04-domain-randomization/`): 노트북 `train_with_ppo_dr_nu54.ipynb`(7단계, 헤드리스는 `NU54_RENDER=0` + `jupyter nbconvert --execute`), 후속 단계는 `train_phase8_nu54.py`(환경변수 `NU54_START_MODEL`·`NU54_EXP_NAME`·`NU54_POS_PENALTY`·`NU54_PITCH_OFFSET_MAX`), 견고성은 `eval_robustness.py`(`NU54_EVAL_POLICIES`·`NU54_EVAL_OFFSETS`). 헤드리스면 약 5000 step/s, 노트북에서 `OMP_NUM_THREADS=4`로 3개 병렬 가능 (단계당 약 7분). 데스크톱 원격 학습은 `ssh anton@192.168.124.106` (메모리 `desktop-headless-training`). env의 `step()`은 외력을 매번 지우므로 밀기 시험은 `mj_step`을 직접 부른다
- 시뮬레이션 확인 스크립트는 `docker exec -u abc rl-robotics /opt/rl-env/bin/python ...`로 돌린다 (호스트에는 mujoco 없음). **`-u abc`를 빼면 root로 돌아** `runs/`·`__pycache__`가 root 소유가 되고 Jupyter 학습이 `PermissionError`로 멈춘다 (세션 14). 고칠 때는 `docker exec -u root rl-robotics chown -R 1000:1000 <경로>`
