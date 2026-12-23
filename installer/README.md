# Installer (experimental)

Adds the redesign to **your own copy** of the display's software and writes back only the parts that changed. Your pairing data and keys stay on your display and in your own backup.

**Status:** the image it makes is byte-for-byte the one running on the display this project was made for. The installer itself has only been rehearsed against a simulated display, never used on a real one. You could end up with a display that needs its backup restored. Use at your own risk.

## Will it work on mine?
Only if the display holds exactly the same software (MCU `XFH-20250509-1043`, OS `F133-20220107`, 1024x600). The installer compares everything outside the settings area and stops if anything differs. There is no option to skip that, on purpose.

## You need
- A Linux PC with Python 3.8 or newer, and this whole project (it uses `build/ui` and `build/art`)
- [xfel](https://github.com/xboot/xfel), built from source. If it is not on your PATH, set `XFEL=/path/to/xfel`
- The display on a bench, not in the car, with steady power and a USB cable

## Flash mode
1. Disconnect all power and open the display. Find the 8-pin storage chip.
2. Connect USB to the PC. Hold pins 4 and 5 of that chip together, power the display on, **then let go**. The pins must not stay connected.
3. The screen stays dark. `xfel version` should mention `D1/F133`.

Count pins from the dot on the chip. Bridging the wrong pins can damage the display.

## Install
```bash
python3 installer/install.py check
```
```bash
python3 installer/install.py install --car-name "My Car"
```
It reads everything twice, saves a backup in `installer/my-backup`, builds the new version, asks you to type INSTALL, writes, and checks it all again. Allow 10 to 15 minutes. Add `--dry-run` to stop before writing.

`--car-name` sets the Bluetooth and CarPlay names. The artwork and start-up logo show Nissan whatever you choose.

**Copy the backup somewhere safe and never share it.** It holds your pairing data and key files.

## Put the original back
```bash
python3 installer/install.py restore installer/my-backup/backup-DATE.bin
```
This also returns your settings to how they were at the time of the backup.

If writing stops part-way, leave the display powered, check the cable, and run restore. If it lost power, enter flash mode again first: that mode is built into the main chip and does not depend on what is in storage.

## Rehearse without a display
```bash
python3 installer/rehearse.py installer/my-backup/backup-DATE.bin
```
