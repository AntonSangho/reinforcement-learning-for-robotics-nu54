#!/bin/bash
# IMU DLPF 반복 (세션 34, Issue #13): "<dlpf>:<게인>" 항목을 순서대로, 항목마다 버튼 RUN 하나씩.
# 저장 이름은 <prefix>_r<번호>_dlpf<n>_<게인>_{fast,dump}.txt. 끝나면 dlpf를 3으로 되돌린다.
# 저장 직후 dump 행 수가 `log N`보다 적으면(끊김) 다음 RUN 전에 한 번 다시 받는다.
# 사용: policy_imu_dlpf_repeat.sh <prefix> <초> "3:15 15 0.3 0.05 0.07" "1:15 15 0.3 0.05 0.07" ...
DIR=$(cd "$(dirname "$0")" && pwd)
PREFIX=${1:?prefix}; SECS=${2:?secs}; shift 2
C="baram-ctl --match if03"
n=$(( ${START:-1} - 1 ))
for item in "$@"; do
  n=$((n+1)); d=${item%%:*}; gain=${item#*:}
  r=$($C send "imu dlpf $d" --until 'cli# $' --timeout 5 2>/dev/null | sed -n 2p)
  echo "== run $n dlpf: $r"
  case "$r" in "dlpf $d"*) ;; *) echo "== dlpf not set ($d), stop"; break;; esac
  "$DIR/policy_pid_sweep.sh" "${PREFIX}_r${n}_dlpf${d}" "$SECS" "$gain" || break
  f=$(ls "${PREFIX}_r${n}_dlpf${d}"_*_dump.txt 2>/dev/null | head -1)
  [ -n "$f" ] || { echo "== no dump file, stop"; break; }
  want=$(sed -n 's/^log \([0-9]*\) (of.*/\1/p' "$f" | head -1)
  have=$(grep -cE '^ *[0-9]+ ' "$f")
  if [ -n "$want" ] && [ "$have" -lt "$want" ]; then
    echo "== dump truncated ($have < $want), retry"
    mv "$f" "${f%.txt}_partial.txt"
    $C send "policy dump" --until '^end$' --timeout 20 > "$f" 2>/dev/null
    have=$(grep -cE '^ *[0-9]+ ' "$f")
  fi
  echo "== run $n dump rows $have / $want"
done
$C send "imu dlpf 3" --until 'cli# $' --timeout 5 >/dev/null 2>&1
echo "== repeat sweep done (dlpf back to 3)"
