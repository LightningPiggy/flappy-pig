# Flappy Pig

![Flappy Pig pixel art](docs/social-preview.png)

Tap to flap through an orchard of apple crates. Clear a gap for one point and catch its lightning bolt for another. Every six gaps, the sky changes. The course speeds up and the openings narrow as you fly.

![Flappy Pig in the orchard at night](docs/800x480-night.png)

| Day | Dusk |
| --- | --- |
| ![Day](docs/320x240-day.png) | ![Dusk](docs/320x240-dusk.png) |

## Title screen

After the Lightning Piggy wordmark, the title screen shows your best score and the installed version. Tap the speaker to change the sound or **×** to leave before starting.

| 800 × 480 | 240 × 320 |
| --- | --- |
| ![Flappy Pig on Daddy Piggy](docs/800x480-start.png) | ![Flappy Pig on Piglet](docs/240x320-start.png) |

## Play

Press **TAP TO FLY** or tap anywhere on the field to start. Tap again each time you want to climb. Avoid the crates, grass and ceiling.

Tap **Pause** at the top right or swipe in from the left edge. Pulling down the system drawer also pauses flight. **Resume** gives you 600 ms to get ready, or tap to flap immediately. Tap **Exit** on the pause or results screen to leave.

On the start, pause or results screen, tap the **top-left speaker** to cycle between music with effects, effects only and muted. The game remembers your choice. Music starts on takeoff and stops on pause or game over. Sound effects mark flaps, bolts, cleared gaps and crashes. If the device has no audio output, the game continues silently.

The game works offline. A new best score is saved locally when a run ends. Pausing and the results screen both show how many points came from gaps and how many came from bolts.

## Install

[Flappy-Pig.mpk](Flappy-Pig.mpk) version 1.1.4 targets MicroPythonOS 0.25.0. Upgrades keep the same app ID, saved best score and sound setting. On a connected development board with mpremote, the commands below replace the previous game installation and restart the board.

```sh
mpremote resume fs cp Flappy-Pig.mpk :Flappy-Pig.mpk
mpremote resume exec "from mpos import AppManager; AppManager.install_mpk('Flappy-Pig.mpk', 'apps/com.lightningpiggy.flyingpig')" + reset
```

## Build and test

Python 3.11+ can build the package from the checked-in assets and run the unit tests. To redraw the original pixel art, use Pillow 12.1.1 and run `python3 scripts/art.py` before packaging.

```sh
python3 package.py
python3 -m unittest discover -s tests -v
python3 scripts/emulate.py /path/to/desktop-runtime
```

The last command needs FFmpeg and a Linux runtime containing `internal_filesystem/` and `lvgl_micropython/build/lvgl_micropy_unix`. It installs the MPK in a fresh temporary copy, taps the centre of **TAP TO FLY**, verifies that the pig rises and the gates move, tests both edge gestures and the pause and exit controls, replays a 26-point run, and checks the best score and mute setting after relaunch. Tests use an in-memory display and a dummy audio output. They check music looping, sound events, muting, retry and an unavailable output. The harness stops each interactive emulator after its verification marker because this build crashes on standalone interpreter exit even for a print-only script.

[Emulator captures](docs/) cover 320 × 240, 240 × 320, 800 × 480, 480 × 320, 320 × 170 and 240 × 240. An earlier USB check on an 800 × 480 ESP32-P4 running MicroPythonOS 0.25.0 verified installation, launch, simulated touch input and non-silent PCM with the amplifier enabled. Version 1.1.4 preloads its score graphics and uses native-size backgrounds and crates on 240 × 320, 320 × 240 and 800 × 480 when memory allows. The emulator does not measure physical touch accuracy, speaker quality or sustained on-device frame rates.

## Credits and security

The opening wordmark comes from the [Lightning Piggy app](https://github.com/LightningPiggy/LightningPiggyApp). See the [MIT licence](LICENSE.md) and [security policy](SECURITY.md).
