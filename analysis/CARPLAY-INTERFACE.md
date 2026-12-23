# How the main app controls CarPlay

Worked out from the saved firmware only. **[ran]** = executed in the emulator with our own code. **[read]** = read from the program code, not run.

## Overview
- `carplay.mod` does wired CarPlay, `wireless.mod` does wireless CarPlay, wireless Android Auto, AirPlay and Android mirroring. `auto.mod` does wired Android Auto.
- The main app installs a module, opens it, then sends numbered commands. Arguments are an array of 8-byte values. **[ran]** for `carplay.mod`
- The module calls back into the app with events. The app does the video decoding, sound output, microphone and USB traffic; the module does the Apple protocol and authentication. **[read]**

| App function | Address |
|---|---|
| Install module (path, 0) -> id | `0xe918120c` |
| Open module (id, 0) -> handle | `0xe918123e` |
| Command (handle, number, link type or 0, args) | `0xe9181224` |

The app wraps all link types in one internal library ("lib_link"): set callback `0xe9219c7c`, start `0xe9219d06`, video size `0xe9219c94`, status callback pointer `0xe932a238`.

## Wired commands (`carplay.mod`)
| No. | Meaning | Arguments | Evidence |
|---|---|---|---|
| 17 | Authentication chip bus | text, `carplayI2cName` = `/dev/twi2` | ran |
| 14 | Home icon label | text, `carplayIconLabel` | ran (stored), name read |
| 18 | Car name | text, `carplayCarName` | ran (stored), name read |
| 15 | Device name | text | ran (stored), meaning likely |
| 16 | Pointer to shared data | pointer | ran, meaning unknown |
| 9 / 24 | Video size / screen size | width, height | ran |
| 10 | Frame rate | value (`linkFrameRate` = 33) | ran |
| 11 | Bluetooth ID | text | ran |
| 1 | Initialise | event callback, two USB send callbacks | ran |
| 2 / 3 / 5 | Start / stop / hide | - | read |
| 19 | Start sound only | - | read |
| 4 | Show (empty function) | - | read |
| 6 / 7 | iPhone attached / removed | - | read |
| 13 | Data received from USB | channel (0 = iPhone control, 1 = network), pointer, length | read |
| 8 | Touch | pressed flag, then x1, y1, x2, y2 (order and flag need checking) | read |
| 12 | Button or knob | key code | ran (accepted) |
| 20 | Option, two choices | 0 or 1 | ran, meaning unknown |
| 21 | Night mode | 0 or 1 | ran |
| 25 | Audio state | value | ran |
| 22 / 23 | Disconnect / reconnect (not used by the app) | - | read |

## Events from the module to the app [read]
The first value is the event number.

| Event | Meaning |
|---|---|
| 0 / 1 / 2 | Video start / stop / data (pointer, length), H.264 |
| 3 / 4 / 5 | Sound start / stop / data |
| 6 / 7 / 8 | Microphone start / stop / data |
| 11 | Status code, below |
| 12 / 13 / 14 | Echo cancelling start / stop / process |
| 15 | Unknown |
| 16 | Phone's date and time |

Status codes seen in the module: 3 attached, 8 removed, 4 video size set, 6 video started, 12 / 14 / 28 iPhone asks for the unit's own screen. Others (13, 24, 26, 27) not identified. The app translates them through the table at `0xe92b1a0c`.

## Wireless commands (`wireless.mod`, wireless CarPlay) [read]
100 initialise, 101 start, 102 stop, 104 hide, 108 / 128 video / screen size, 109 frame rate, 110 Bluetooth address, 111 key, 116 authentication chip bus, 118 Bluetooth disconnected, 121 start sound only, 125 night mode, 129 audio state. 107 is probably touch. 103, 113-115, 117, 119, 120, 122, 123, 126, 127, 131 not identified. The link type goes in the third argument (1 CarPlay, 2 Android Auto, 3 AirPlay, 4 Android mirroring).

## Apple authentication chip
- On `/dev/twi2`; the module holds the value `0x23` as its address (probably 0x11 shifted, plus the read bit).
- Registers used: 0x04, 0x10, 0x11, 0x12, 0x20, 0x21, 0x30, 0x31, 0x4E. The module's messages name `kMFiAuthReg_AuthControlStatus`. **[read]**
- Whether the chip is fitted, and which version, needs checking on the real display.

## Things to keep in mind
- Initialising `carplay.mod` also opens `/dev/spinor2` (the display's storage). Reason not established. The app has a separate per-unit licence check before it offers CarPlay. Leave both alone.
- Not run yet: a real iPhone connection, video, sound, touch, or anything in `wireless.mod`.

## Tools
`build/carplay/drive_carplay.py` repeats the emulator test. `xref.py`, `show.py`, `sem.py`, `wraps.py` read the disassembly and need the listing files next to them.
