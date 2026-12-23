#!/usr/bin/env bash
# Usage: flash.sh            write the Nissan build (display must be in FEL mode)
#        FPS=45 flash.sh     same, with a lower CarPlay frame rate
#        DOT_X=18 DOT_Y=455 flash.sh   position of the floating circle in CarPlay
#        flash.sh --restore  put the original screens, icons and settings back
#        flash.sh --dry-run  read and build only, write nothing
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; X="$HOME/xfel/xfel/xfel"; STOCK="$R/backup/dump1.bin"
W="$R/build/run-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$W"
echo "ffa1311025e27af6685d1e02fc68e75e0e136db2e127023fe576d1ad364196d5  $STOCK" | sha256sum -c --quiet
lsusb -d 1f3a:efe8 >/dev/null || { echo "Display not found in FEL mode"; exit 1; }
[[ "$("$X" version)" == *D1/F133* ]] || { echo "Unexpected chip"; exit 1; }
[[ "$("$X" spinor)" == *"16777216 bytes"* ]] || { echo "Flash not readable - are the pins still shorted?"; exit 1; }
# regions: name start size. Nothing outside these is ever written.
REGIONS=("icons $((0x51f000)) $((0x8000))" "circle1 $((0x604000)) 4096" "circle2 $((0x7ff000)) 4096" "settings $((0xf90000)) $((0x70000))")
mapfile -t UIR < <(python3 "$R/build/tools/rootfs.py" "$STOCK" "$R/build/ui"); [ ${#UIR[@]} -gt 0 ] || { echo "Screen list missing"; exit 1; }
REGIONS=("${UIR[@]}" "${REGIONS[@]}")
SA=$((0xf90000))
cut_(){ dd if="$1" of="$4" bs=4096 skip=$(($2/4096)) count=$(($3/4096)) status=none; }
read2(){ "$X" spinor read "$1" "$2" "$3" >/dev/null; "$X" spinor read "$1" "$2" "$3.b" >/dev/null; cmp "$3" "$3.b" || { echo "Unstable read, nothing written"; exit 1; }; rm "$3.b"; }
echo "Checking this is the same display..."
"$X" spinor read 0 65536 "$W/boot.bin" >/dev/null; cmp "$W/boot.bin" <(head -c 65536 "$STOCK") || { echo "Bootloader differs from the backup, stopping"; exit 1; }
echo "Saving its current screens, icons and settings to $W ..."
for r in "${REGIONS[@]}"; do read -r n a l <<<"$r"; read2 $a $l "$W/$n-before.bin"; done
if [ "${1:-}" = --restore ]; then cp "$STOCK" "$W/new.bin"
else
  { head -c $SA "$STOCK"; cat "$W/settings-before.bin"; } > "$W/base.bin"
  python3 -I "$R/build/tools/build_image.py" "$W/base.bin" "$W/new.bin"
fi
for r in "${REGIONS[@]}"; do read -r n a l <<<"$r"; cut_ "$W/new.bin" $a $l "$W/$n-new.bin"
  [ "$(stat -c%s "$W/$n-new.bin")" = $l ] || { echo "Bad build size, nothing written"; exit 1; }
  cmp -s "$W/$n-before.bin" "$W/$n-new.bin" && echo "$n: already up to date" || echo "$n: will be written"; done
if [ "${1:-}" = --dry-run ]; then echo "Dry run: nothing written"; exit 0; fi
put(){ for try in 1 2 3; do "$X" spinor write "$1" "$3" || true; rm -f "$3.check"; "$X" spinor read "$1" "$2" "$3.check" >/dev/null || true
  cmp "$3" "$3.check" && { echo "verified $(basename "$3")"; return; }; echo "mismatch, retrying"; done
  echo "FAILED: keep the display powered and in FEL mode, then run flash.sh --restore"; exit 1; }
for r in "${REGIONS[@]}"; do read -r n a l <<<"$r"
  cmp -s "$W/$n-before.bin" "$W/$n-new.bin" || put $a $l "$W/$n-new.bin"; done
echo "Done. Disconnect power and restart the display."
