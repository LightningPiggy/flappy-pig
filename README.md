<p align="center">
  <img src="docs/social-preview.png" width="100%" alt="Flappy Pig · Lightning Piggy">
</p>

<p align="center">
  <a href="https://github.com/LightningPiggy/flappy-pig/releases/download/v1.1.8/Flappy-Pig.mpk"><img width="420" src="docs/download.svg" alt="Download Flappy Pig v1.1.8 for MicroPythonOS"></a>
</p>

<p align="center">
  <strong>LIGHTNING PIGGY ARCADE</strong>　⚡　MicroPythonOS 0.25.0　·　Offline　·　One finger<br>
  <a href="#play">Controls</a>　·　<a href="https://github.com/LightningPiggy/flappy-pig/releases/tag/v1.1.8">Release notes</a>　·　<a href="app/assets/">Source</a>　·　<a href="tests/">Tests</a>　·　<a href="LICENSE.md">MIT</a>
</p>

# Flappy Pig

**How far can a pig fly on one flap?** Just far enough to find out you need another one.

Hold to climb through the orchard. Let go to glide between the apple crates. A gap earns **1 point**. Snag the bolt for **another point**. The first three gaps give you room to practise before the course speeds up and the openings start to shrink.

| ☀️ Day | 🌇 Sunset | 🌙 Night |
| :---: | :---: | :---: |
| ![Day](docs/320x240-day.png) | ![Sunset](docs/320x240-dusk.png) | ![Night](docs/320x240-night.png) |

**Orchard challenge**　Clear 18 gaps to see the sun come back up. Catch every bolt along the way for a perfect **36**. The sky fades between scenes as you fly.

## Play

| Touch | What happens |
| --- | --- |
| Hold the logo or playfield | Take off and climb. Try holding through the first three gaps. |
| Release | Glide down. |
| Tap | Flap once. After a single launch tap, Piggy hovers safely until the next press. |
| Pause or swipe from the left | Rest your wings. Resume gives you 600 ms to get ready. |
| Speaker | Switch between music and effects, effects only, and silent play. |

The title screen shows your best score and version. Press anywhere except the speaker and **×** to fly. Avoid the crates and grass. Brushing the top of the sky is safe.

| Ready | Hovering | Scorecard |
| :---: | :---: | :---: |
| ![Start](docs/320x240-start.png) | ![Takeoff](docs/320x240-flap.png) | ![Results](docs/320x240-over.png) |

Opening the system drawer pauses the game. Choose **Exit** from pause or results to leave. Your best score and audio choice stay on the device.

## Install

[Flappy-Pig.mpk](Flappy-Pig.mpk) version 1.1.8 targets MicroPythonOS 0.25.0. Upgrades keep the same app ID, saved best score and sound setting. On a connected development board with mpremote, the commands below replace the previous game installation and restart the board.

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

The last command needs FFmpeg and a Linux runtime containing `internal_filesystem/` and `lvgl_micropython/build/lvgl_micropy_unix`. It installs the MPK in a fresh temporary copy, tests both the opening logo and the illustrated play button, verifies that the pig rises and the gates move, tests both edge gestures and the pause and exit controls, replays a 26-point run, and checks the best score and mute setting after relaunch. Tests use an in-memory display and a dummy audio output. They check music looping, sound events, muting, retry and an unavailable output. The harness stops each interactive emulator after its verification marker because this build crashes on standalone interpreter exit even for a print-only script.

[Emulator captures](docs/) cover 320 × 240, 240 × 320, 800 × 480, 480 × 320, 320 × 170 and 240 × 240. An earlier USB check on an 800 × 480 ESP32-P4 running MicroPythonOS 0.25.0 verified installation, launch, simulated touch input and non-silent PCM with the amplifier enabled. The game preloads its score graphics and uses native-size backgrounds and crates on 240 × 320, 320 × 240 and 800 × 480 when memory allows. The emulator does not measure physical touch accuracy, speaker quality or sustained on-device frame rates.

## Credits and security

The opening wordmark comes from the [Lightning Piggy app](https://github.com/LightningPiggy/LightningPiggyApp). See the [MIT licence](LICENSE.md) and [security policy](SECURITY.md).

🏁 **Next cabinet**　[Trade your wings for wheels in Piggy Rally](https://github.com/LightningPiggy/piggy-rally).
