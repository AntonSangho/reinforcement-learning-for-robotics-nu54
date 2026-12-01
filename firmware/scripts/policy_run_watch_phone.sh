#!/bin/bash
# 휴대폰(BLE)이 20 Hz 로 policy cmd 를 보내는 동안의 RUN 감시 (Part 6, 세션 25).
# 로컬 CLI 명령이 하나 들어가면 cli_mgr 가 1초 동안 UART 에 머물러 휴대폰 명령이 끊기므로
# (cmd timeout 이 켜져 있으면 0 이 됨) RUN 중에는 CLI 를 쓰지 않는다:
#   버튼 시작을 3초마다 확인(최대 180초) → 시작되면 N초 동안 아무것도 보내지 않음 → CLI 정지
#   → mode off 확인 → policy dump 를 <파일> 로 저장 → 요약.
# 넘어지면 safety 가 모터를 끄고 정책은 N초까지 기다린다 (정지·dump 는 그대로).
# 사용: policy_run_watch_phone.sh <저장 파일> [초, 기본 30] [baram-ctl --match 글자, 기본 if03]
DIR=$(cd "$(dirname "$0")" && pwd)
OUT=${1:?file}; SECS=${2:-30}
C="baram-ctl --match ${3:-if03}"
info() { $C send "policy info" --until 'work max .* us' --timeout 3 2>/dev/null; }
for i in $(seq 1 60); do m=$(info | grep '^model'); case "$m" in *"mode run"*) break;; esac; sleep 3; done
case "$m" in *"mode run"*) ;; *) echo "NOT STARTED: $m"; exit 1;; esac
echo "started (seen within 3 s), quiet for ${SECS}s"
sleep "$SECS"
for i in 1 2 3; do
  $C send "policy stop" --until 'cli# $' --timeout 3 >/dev/null 2>&1
  r=$(info); echo "$r" | grep -q "mode off" && break
done
echo "$r" | grep -E '^model|^step|^period|^infer|^cmd'
$C send "safety info" --until 'cli# $' --timeout 3 2>/dev/null | sed -n 2,3p
$C send "policy dump" --until 'cli# $' --timeout 30 > "$OUT" 2>/dev/null
echo "saved $OUT ($(wc -l < "$OUT") lines)"
SCALE=$(grep -oE 'scale [0-9]+' "$OUT" | head -1 | awk '{print $2}')
python3 "$DIR/policy_dump_summary.py" "$OUT" "${SCALE:-60}" 2>/dev/null
