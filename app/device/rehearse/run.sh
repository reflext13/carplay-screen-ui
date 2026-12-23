#!/usr/bin/env bash
# Rehearses ramtest.sh against the stand-in display: one good run, one --check run and five faults, side by side.
H="$(cd "$(dirname "$0")" && pwd)"; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT; export XFEL="$H/xfel" PATH="$H:$PATH"; python3 "$H/../make.py" >/dev/null || exit 1
export TRIES=8
one(){ mkdir -p "$W/$1"; FAKE="$W/$1" FAULT="$2" bash "$H/../ramtest.sh" $3 >"$W/$1/out" 2>&1; r=$?; log="$W/$1/log"; s=0; grep -q "exec 0x43ffe000" "$log" 2>/dev/null && s=1; w=0; grep -qE "STORAGE|spinor (write|erase)" "$log" 2>/dev/null && w=1
  [ $r = $4 ] && [ $s = $5 ] && [ $w = 0 ] && echo "PASS $1: $(tail -2 "$W/$1/out" | head -1)" || echo "FAIL $1 exit $r started $s storage $w: $(tail -3 "$W/$1/out")"; }
one good "" "" 0 1 & one check "" --check 0 0 & one absent absent "" 1 0 & one wrong-os os "" 1 0 & one lost-memory ram "" 1 0 & one bad-transfer write "" 1 0 & one no-return usb "" 1 0 & wait
