# How the display starts, and how our app attaches (OS F133-20220107)

Read from the backup's own code; "emulated" means that piece was run in the emulator. Nothing here has run on the real display yet.

## Start-up
1. Start-up block (flash 0x0, runs at 0x20000) sets clocks and memory, copies the OS package (flash 0x10000) to 0x41000000, unpacks `melis-lzma` to 0x40000000, puts `melis-config` at 0x43000200, jumps to 0x40000000. Final jump: 0x28e02.
2. OS (unpacked 0x337568 bytes) runs `d:\startup.sh`, which loads `desktop.mod`, which opens `d:\apps\init.axf` (the menu program, fixed address 0xe9100000).
3. The menu program draws pages into a full-screen picture and hands it to 0xe91a0d4c, which copies it to the screen buffer.

## Memory
- 64 MB at 0x40000000, mapped one-to-one, code may run anywhere in it. OS heap: 0x4038df08 to 0x44000000; the end is one instruction at 0x4003a784.
- Our test ends the OS heap at 0x43200000: app 0x43200000, pictures 0x43400000 (12 MB), launcher 0x43ffe000, notes 0x43fff000. This leaves the OS about 46 of its 60 MB. Whether that is enough with CarPlay video running is not known.

## Functions used in init.axf
| Address | What |
|---|---|
| 0xe91a0d4c | show picture (pixels, x, y, w, h, stride, mode): hooked |
| 0xe918b08a | touch (1 down, 2 move, 0 up; 5 x values, 5 y values): hooked |
| 0xe931e3c8 / e174 / e3d0 | current screen buffer / bytes per line / bits per pixel (24) |
| 0xe91a09fc / 0xe91a0a84 | swap buffers / wait for refresh (single buffer) |
| 0xe931d8b8 | set only while a camera view is open |
| 0xe91a145c | clock: year, month, weekday, day, hour, minute, second (16-bit each) |
| 0xe918f97e, 0xe91a0ab8 | CarPlay video layer on/off, menu layer see-through on/off |
| 0xe9219ef6 | touch to the phone (link type, down, x, y) |
| esMODS_MOpen 0x401a2a9e (OS) | "open program": hooked, attaches the two hooks above |

## Memory-only test (`app/device/ramtest.sh`)
Flash mode, run the display's own start-up block with its last jump changed to return to flash mode, check the OS in memory against the backup, add app and three small changes, launch. No storage writes. Unproven until tried: that memory survives the return to flash mode, and that the OS starts normally after it.
