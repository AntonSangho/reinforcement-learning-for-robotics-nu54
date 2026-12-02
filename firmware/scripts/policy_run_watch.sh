#!/bin/bash
# policy RUN 감시: 버튼 시작을 최대 180초 기다린 뒤, 넘어지면 바로 끝내고 아니면 N초(기본 60)에 CLI 정지.
# 사용: policy_run_watch.sh [초] [baram-ctl --match 글자, 기본 if03]   (백그라운드로 띄운 뒤 사용자에게 버튼 안내)
# 끝나면 policy info·safety info 요약을 찍는다. dump는 정지 뒤에 따로 (RUN 중 dump는 링버퍼가 섞임).
C="baram-ctl --match ${2:-if03}"
mode() { $C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p; }
info() { $C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null; }
step_of() { sed -n 's/^step \([0-9]*\),.*/\1/p' | head -1; }
step0=$(info | step_of); short=0
# 2 s 안에 넘어진 짧은 RUN은 mode run 을 놓치므로 step 수가 바뀌면 이미 끝난 RUN으로 본다 (세션 34)
for i in $(seq 1 180); do
  inf=$(info); m=$(echo "$inf" | sed -n 2p)
  case "$m" in *"mode run"*) break;; esac
  s=$(echo "$inf" | step_of)
  if [ -n "$s" ] && [ "$s" != "$step0" ]; then short=1; echo "STOPPED (short RUN, $s steps): $m"; break; fi
  sleep 1
done
if [ $short = 0 ]; then case "$m" in *"mode run"*) ;; *) echo "NOT STARTED: $m"; exit 1;; esac; fi
t0=$(date +%s); [ $short = 0 ] && echo "started"
while [ $short = 0 ]; do
  m=$(mode); el=$(( $(date +%s) - t0 ))
  case "$m" in *"mode run"*) ;; *) echo "STOPPED at ~${el}s: $m"; break;; esac
  if [ $el -ge ${1:-60} ]; then $C send "policy stop" --until 'cli# $' --timeout 5 >/dev/null 2>&1; echo "CLI STOP at ${el}s"; break; fi
  sleep 2
done
$C send "policy info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2,5p
$C send "safety info" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2,3p
