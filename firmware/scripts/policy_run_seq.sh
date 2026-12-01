#!/bin/bash
# policy RUN 안에서 시각별로 임의의 CLI 명령을 보낸다 (세션 28, offset·cmd 를 RUN 중에 바꿔 보는 용도).
# 버튼 시작을 최대 180초 기다린 뒤 시작 시각 기준으로 명령을 보내고, 마지막 시각에 CLI 정지 → dump 저장.
# 넘어지면 (mode off) 바로 끝낸다.
#
# 사용: policy_run_seq.sh <저장 파일> <정지 초> "<초>|<CLI 명령>" ...
#   예: policy_run_seq.sh out.txt 20 "6|policy offset -8" "12|policy offset -10"
C="baram-ctl --match if03"
OUT=$1; END=$2; shift 2
DIR=$(dirname "$0")
mode() {  # 출력 줄 위치가 달라질 수 있어 "model" 줄을 찾고, 비면 세 번까지 다시 읽는다
  local m n
  for n in 1 2 3; do m=$($C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | grep -m1 '^model'); [ -n "$m" ] && break; done
  echo "$m"
}

for i in $(seq 1 180); do m=$(mode); case "$m" in *"mode run"*) break;; esac; sleep 1; done
case "$m" in *"mode run"*) ;; *) echo "NOT STARTED: $m"; exit 1;; esac
t0=$(date +%s.%N); echo "started"
el() { echo "$(date +%s.%N) - $t0" | bc; }
steps=("$@"); k=0
while true; do
  e=$(el); m=$(mode)
  case "$m" in *"mode run"*) ;; *) echo "STOPPED at ~${e%.*}s: $m"; break;; esac
  if (( $(echo "$e >= $END" | bc) )); then
    $C send "policy stop" --until 'cli# $' --timeout 5 >/dev/null 2>&1; echo "CLI STOP at ${e%.*}s"; break
  fi
  if [ $k -lt ${#steps[@]} ]; then
    ts=${steps[$k]%%|*}; cmd=${steps[$k]#*|}
    if (( $(echo "$e >= $ts" | bc) )); then
      $C send "$cmd" --until 'cli# $' --timeout 5 >/dev/null 2>&1
      echo "'$cmd' at $(printf '%.1f' "$(el)")s"
      k=$((k + 1)); continue
    fi
  fi
  sleep 0.3
done
sleep 0.5
$C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2,5p
$C send "safety info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2,3p
case "$(mode)" in *"mode off"*) ;; *) echo "not off, dump skipped"; exit 1;; esac
$C send "policy dump" --until 'cli# $' --timeout 30 > "$OUT" 2>/dev/null
echo "dump -> $OUT ($(grep -c '' "$OUT") lines)"
[ -f "$DIR/policy_dump_summary.py" ] && python3 "$DIR/policy_dump_summary.py" "$OUT" 60
