#!/bin/bash
set -e; cd "$(dirname "$0")"; [ assets.bin -nt make_assets.py ] || python3 make_assets.py
riscv64-unknown-elf-gcc -march=rv64imafdc -mabi=lp64d -mcmodel=medany -O2 -Wall -Wextra -Wno-missing-field-initializers -Wno-misleading-indentation -ffreestanding -fno-builtin -ffast-math -nostdlib -Wl,-T,app.ld -Wl,--no-warn-rwx-segments device/entry.S device/device.c app.c gfx.c assets.S -lgcc -o app.elf
riscv64-unknown-elf-objcopy -O binary app.elf app.bin; riscv64-unknown-elf-size app.elf
