# Our own head unit app (prototype)
All screens, drawing, touch and animation are new code. CarPlay, video, sound and USB use the maker's library and modules through `maker.h`.

- `bash build.sh` builds `app.bin`. `python3 test.py shots` runs the checks and saves pictures. `python3 cost.py` measures drawing work. `python3 demo.py` records `demo.gif`.
- `app.c` screens and CarPlay logic, `gfx.c` drawing, `make_assets.py` artwork, `sim.py` emulator set-up.

Works: Home, Connect, CarPlay hand-over, Day/Night. The other tiles only show a message.
The clock shows a time given by the test. In the emulator the phone, USB, threads and iPhone picture are stand-ins.

## On the display (`device/`)
- `device.c`, `entry.S`: attach the app to the maker's program: screen output, touch, clock, and stepping aside while a camera view is open. If the program is not the exact version expected, nothing is attached and the normal menu runs.
- `ramtest.sh`: starts it from temporary memory, writes nothing to storage; `--check` does everything except start it. `make.py` builds its files.
- Tests: `device/test.py` (start-up, touch, camera, CarPlay hand-over), `device/test_boot.py` (start-up chain), `device/rehearse/run.sh` (script against a simulated display, with faults).
- Not tried on the real display yet. Before a permanent install: compressed artwork (281 KB free in storage) and a repacked `init.axf`. Details: `../analysis/STARTUP-AND-MEMORY.md`.
