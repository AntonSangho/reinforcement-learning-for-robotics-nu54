#!/bin/bash
# IMU DLPF 스윕 (세션 34, Issue #13): DLPF 값마다 `imu dlpf <n>`을 넣고 같은 PID 게인으로 버튼 RUN 하나씩 돌린다.
# 실제 RUN·저장은 policy_pid_sweep.sh에 맡긴다 (게인이 바뀌지 않으므로 prefix에 dlpf를 붙여 따로 부름).
# 사용: policy_imu_dlpf_sweep.sh <저장 prefix> <초> "<kp> <ki> <kd> [<kx> <kv>]" <dlpf>...
#   예: policy_imu_dlpf_sweep.sh workspace/nu54/05-command-conditioning/results/real/2026-12-02_s34 15 "15 15 0.3 0.05 0.07" 3 1 5
# 끝나면 dlpf를 기본값 3으로 되돌린다. USB 연결 상태에서 백그라운드로 띄운다.
DIR=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:?prefix}; SECS=${2:?secs}; GAIN=${3:?gain}; shift 3
C="baram-ctl --match if03"
for d in "$@"; do
  r=$($C send "imu dlpf $d" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p)
  echo "== dlpf: $r"
  case "$r" in "dlpf $d"*) ;; *) echo "== dlpf not set ($d), stop"; break;; esac
  "$DIR/policy_pid_sweep.sh" "${PREFIX}_dlpf${d}" "$SECS" "$GAIN" || break
done
$C send "imu dlpf 3" --until 'cli# $' --timeout 5 >/dev/null 2>&1
echo "== dlpf sweep done (dlpf back to 3)"
