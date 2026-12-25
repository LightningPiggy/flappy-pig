"""Exercise the MPK in an isolated copy of the MicroPythonOS desktop runtime."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(sys.argv[1]).resolve()
BIN = RUNTIME / "lvgl_micropython" / "build" / "lvgl_micropy_unix"


def run(fs, w, h, mode):
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    cmd = [BIN, "-X", "heapsize=8M", "-i", ROOT / "tests" / "emulator.py", str(w), str(h), mode]
    # The desktop binary remains in its interactive REPL after the test.
    # Require the success sentinel before stopping that session.
    with subprocess.Popen(
        cmd,
        cwd=fs,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    ) as proc:
        try:
            while line := proc.stdout.readline():
                print(line.decode().strip(), flush=True)
                if line.strip() == b"VERIFIED":
                    return
                if b"Traceback" in line:
                    proc.stdin.close()
                    print(proc.stdout.read().decode())
                    break
            raise RuntimeError(f"Emulator verification failed at {w}x{h}")
        finally:
            if proc.poll() is None:
                proc.kill()


for w, h in ((320, 240), (240, 320), (800, 480), (480, 320), (320, 170), (240, 240)):
    print(w, h, flush=True)
    with TemporaryDirectory() as temp:
        fs = Path(temp) / "internal_filesystem"
        shutil.copytree(
            RUNTIME / "internal_filesystem",
            fs,
            symlinks=True,
            ignore=shutil.ignore_patterns("prefs", "apps", "*.raw"),
        )
        (fs / "apps").mkdir()
        (fs / "builtin" / "apps").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "Flappy-Pig.mpk", fs / "Flappy-Pig.mpk")
        run(fs, w, h, "play")
        run(fs, w, h, "reload")
        for raw in fs.glob("*.raw"):
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb565le",
                    "-s",
                    f"{w}x{h}",
                    "-i",
                    raw,
                    ROOT / "docs" / (raw.stem + ".png"),
                ],
                check=True,
            )
