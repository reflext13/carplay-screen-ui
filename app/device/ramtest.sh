#!/usr/bin/env bash
# Starts our app from temporary memory. NOTHING is written to the display's storage: switch it off and on to go back.
# Usage: ramtest.sh          (display in flash mode: hold flash-chip pins 4+5 while powering on, then let go)
#        ramtest.sh --check  prepare and verify everything, but do not start it
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; X="${XFEL:-$HOME/xfel/xfel/xfel}"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; export OUT="$T/build"; O="$OUT"
stop(){ echo "STOPPED: $1"; echo "Storage is untouched. Switch the display off and on to go back to normal."; exit 1; }
here(){ lsusb -d 1f3a:efe8 >/dev/null 2>&1; }
load(){ "$X" write "$1" "$2" >/dev/null || stop "could not send $(basename "$2")"; "$X" read "$1" "$(stat -c%s "$2")" "$T/back" >/dev/null || stop "could not read back $(basename "$2")"; cmp -s "$2" "$T/back" || stop "$(basename "$2") did not arrive intact"; }
python3 "$H/make.py" >/dev/null || stop "build failed"
here || stop "display not found in flash mode"
[[ "$("$X" version)" == *D1/F133* ]] || stop "unexpected chip"
echo "1/5 Checking this is the same display"
"$X" spinor read 0 65536 "$T/boot" >/dev/null || stop "flash chip not readable - are the pins still held?"
cmp -s "$T/boot" <(head -c 65536 "$H/../../backup/dump1.bin") || stop "start-up block differs from the backup"
echo "2/5 Running its own start-up code"
load 0x20000 "$O/start.bin"; timeout 6 "$X" exec 0x20000 >/dev/null 2>&1 || true
for i in $(seq ${TRIES:-40}); do sleep 0.5; if here && timeout 6 "$X" version >/dev/null 2>&1; then break; fi; [ "$i" = "${TRIES:-40}" ] && stop "display did not return to flash mode"; done
echo "3/5 Checking the operating system in memory"
"$X" read 0x43fff000 48 "$T/note" >/dev/null || stop "memory not readable"; [ "$(head -c 4 "$T/note" | od -An -tx4 | tr -d ' ')" = 4e4f5445 ] || stop "memory did not survive the hand-back"
"$X" read 0x40000000 "$(stat -c%s "$O/os-expected.bin")" "$T/os" >/dev/null || stop "memory not readable"
python3 -I - "$T/os" "$O/os-expected.bin" <<'P' || stop "operating system in memory is not as expected"
import sys; a,b=[bytearray(open(f,'rb').read()) for f in sys.argv[1:]]; a[36:44]=b[36:44]=bytes(8)     # 8 bytes the start-up block fills in itself
sys.exit(len(a)!=len(b) or a!=b)
P
echo "4/5 Adding our app in memory"
load 0x43200000 "$O/app.bin"; load 0x43ffe000 "$O/launch.bin"
while read -r a new old; do "$X" write32 "$a" "$new" >/dev/null; [ $(( $("$X" read32 "$a") )) = $(( new )) ] || stop "change at $a did not arrive"; done < "$O/changes.txt"
[ "${1:-}" = --check ] && { echo "Everything is in place. Not started (--check)."; exit 0; }
echo "5/5 Starting"; timeout 6 "$X" exec 0x43ffe000 >/dev/null 2>&1 || true
echo "Started. Our Home should appear a few seconds after the logo. Switch off and on to go back."
