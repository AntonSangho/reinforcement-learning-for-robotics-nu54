#!/bin/bash
# policy RUN 명령 순서 (Part 5, sel 5): 버튼 시작을 최대 180초 기다린 뒤, 시작 시각 기준으로 정해진 때에
# `policy cmd <vel> <yaw>` 를 보내고, 마지막 시각에 CLI 정지 → mode off 확인 → policy dump 를 저장한다.
# 넘어지면 (mode off) 바로 끝낸다. 멈추면 펌웨어가 cmd 를 0 으로 되돌린다.
#
# 사용: policy_run_cmd_seq.sh <저장 파일> <정지 초> "<초>:<vel>:<yaw>" ...
#   예: policy_run_cmd_seq.sh results/real/2026-11-29_runC2.txt 25 "5:0:0.5" "10:0:0" "15:0:-0.5" "20:0:0"
#       → 0~5 s 명령 0, 5 s 에 yaw +0.5, 10 s 에 0, 15 s 에 yaw -0.5, 20 s 에 0, 25 s 에 정지
C="baram-ctl --match if03"
OUT=$1; END=$2; shift 2
DIR=$(dirname "$0")
mode() { $C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p; }

for i in $(seq 1 180); do m=$(mode); case "$m" in *"mode run"*) break;; esac; sleep 1; done
case "$m" in *"mode run"*) ;; *) echo "NOT STARTED: $m"; exit 1;; esac
t0=$(date +%s.%N); echo "started"

el() { echo "$(date +%s.%N) - $t0" | bc; }
steps=("$@")
k=0
while true; do
  e=$(el)
  m=$(mode)
  case "$m" in *"mode run"*) ;; *) echo "STOPPED at ~${e%.*}s: $m"; break;; esac
  if (( $(echo "$e >= $END" | bc) )); then
    $C send "policy stop" --until 'cli# $' --timeout 5 >/dev/null 2>&1; echo "CLI STOP at ${e%.*}s"; break
  fi
  if [ $k -lt ${#steps[@]} ]; then
    IFS=: read -r ts v y <<< "${steps[$k]}"
    if (( $(echo "$e >= $ts" | bc) )); then
      $C send "policy cmd $v $y" --until 'cli# $' --timeout 5 >/dev/null 2>&1
      echo "cmd $v $y at $(printf '%.1f' "$(el)")s"
      k=$((k + 1))
      continue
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
