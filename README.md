# CarPlay screen UI

A redesigned UI for a CarPlay screen that's being used in a Nissan Note E11.

Display: MCU `XFH-20250509-1043`, OS `F133-20220107`, 1024x600.

| Folder | What it is | State |
|---|---|---|
| [`app/`](app/) | **New app**: our own menu, written from scratch | Runs in the emulator only, not tried on the display |
| [`build/`](build/) | **Current redesign (v3)**, graphite and crimson: restyled versions of the maker's screens | Installed and working |
| [`build/versions/v2-simple/`](build/versions/v2-simple/) | **Earlier redesign (v2)** | Replaced by v3 |
| [`analysis/`](analysis/) | Notes on how the display and its CarPlay code work | |

![New app](app/shots/device-home.png)
![Current redesign](build/preview-emulated-home.png)

## Left out on purpose
Firmware images, backups and the maker's unpacked program files are not here: they contain this unit's Bluetooth pairing data and CarPlay key files. The build, test and flash scripts need them, so they only run where `backup/`, `analysis/rootfs/` and `build/emu/{app.bin,lib}` are also present. **Keep the original backup somewhere safe; this repository cannot restore the display.**

## Please read before using
- Unofficial hobby project. Not made, approved or supported by the display's maker, Apple or Nissan; their names, logos and original screen designs belong to them.
- Made for one specific display. `build/flash.sh` checks for that unit's own backup and stops on anything else. Do not bypass that check: writing the wrong data can leave a display unable to start.
- Use at your own risk, and never test it while driving.
