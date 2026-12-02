#!/bin/bash
# PID 게인 스윕 (세션 32, Issue #13): 게인마다 `policy pid gain` + `safety reset` 을 넣고 버튼 RUN 하나를 기다린 뒤
# (policy_run_watch.sh, 넘어지면 바로, 아니면 N초에 CLI 정지) policy fdump·dump 를 <prefix>_<이름>_fast.txt / _dump.txt 로 저장한다.
# USB 연결 상태에서 쓴다 (백그라운드로 띄우고 사용자는 게인마다 버튼만 누른다). 버튼을 180초 안에 안 누르면 끝.
# 사용: policy_pid_sweep.sh <저장 prefix> <초> "<kp> <ki> <kd> [<kx> <kv>]" ...  (kx kv 를 안 주면 0 0)
#   예: policy_pid_sweep.sh workspace/nu54/05-command-conditioning/results/real/2026-12-02_runA 10 "15 15 0.05" "15 15 0.1"
DIR=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:?prefix}; SECS=${2:?secs}; shift 2
C="baram-ctl --match if03"
for g in "$@"; do
  name=$(echo "$g" | tr ' ' '_')
  set -- $g; w="${4:-0} ${5:-0}"; g="$1 $2 $3"
  $C send "policy pid wheel $w" --until 'cli# $' --timeout 5 >/dev/null 2>&1
  r=$($C send "policy pid gain $g" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p)
  case "$r" in *"stop first"*)   # 넘어진 뒤 버튼을 눌러 mode 가 OFF 가 아니면 게인이 안 들어감 (세션 32 C4)
    $C send "policy stop" --until 'cli# $' --timeout 5 >/dev/null 2>&1
    $C send "policy pid wheel $w" --until 'cli# $' --timeout 5 >/dev/null 2>&1
    r=$($C send "policy pid gain $g" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p);;
  esac
  echo "$r"
  case "$r" in *"kd $(printf '%.3f' "$3") kx $(printf '%.3f' "${4:-0}") kv $(printf '%.3f' "${5:-0}")"*) ;; *) echo "== gain not set ($g), stop sweep"; break;; esac
  $C send "safety reset" --until 'cli# $' --timeout 5 >/dev/null 2>&1
  echo "== READY gain $g wheel $w : press the button"
  out=$("$DIR/policy_run_watch.sh" "$SECS") || { echo "$out"; echo "== no RUN, stop sweep"; break; }
  echo "$out"
  m=$($C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | grep -m1 '^model')
  case "$m" in *"mode off"*) ;; *) echo "not off: $m"; break;; esac
  $C send "policy fdump" --until '^end$' --timeout 20 > "${PREFIX}_${name}_fast.txt" 2>/dev/null
  $C send "policy dump" --until '^end$' --timeout 20 > "${PREFIX}_${name}_dump.txt" 2>/dev/null
  echo "saved ${PREFIX}_${name}_fast.txt ($(wc -l < "${PREFIX}_${name}_fast.txt") lines), _dump.txt"
done
echo "== sweep done"
