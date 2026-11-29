#!/bin/bash
# policy RUN 여러 번 감시: 버튼 시작마다 policy_run_watch.sh 로 기다리고(60초 CLI 정지),
# 끝날 때마다 mode off 를 확인하고 policy dump 를 <prefix>_NN.txt 로 저장한다 (dump 는 마지막 RUN 만 남으므로).
# 사용: policy_run_watch_multi.sh <저장 prefix> [최대 RUN 수, 기본 5] [초, 기본 60]
#   예: policy_run_watch_multi.sh workspace/nu54/04-domain-randomization/results/real/2026-11-29_runDR4 5 60
# 시작 버튼을 180초 안에 누르지 않으면 끝난다.
DIR=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:?prefix}; MAX=${2:-5}; SECS=${3:-60}
C="baram-ctl --match if03"
for i in $(seq 1 "$MAX"); do
  echo "== RUN $i : waiting for button"
  out=$("$DIR/policy_run_watch.sh" "$SECS") || { echo "$out"; echo "== no more RUNs"; break; }
  echo "$out"
  m=$($C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p)
  case "$m" in *"mode off"*) ;; *) echo "not off: $m"; break;; esac
  f=$(printf "%s_%02d.txt" "$PREFIX" "$i")
  $C send "policy dump" --until 'cli# $' --timeout 30 > "$f" 2>/dev/null
  echo "saved $f ($(wc -l < "$f") lines)"
  [ -f "$DIR/policy_dump_summary.py" ] && python3 "$DIR/policy_dump_summary.py" "$f" 2>/dev/null | sed -n 1p
done
