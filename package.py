"""Create a reproducible MicroPythonOS streaming archive."""

from pathlib import Path
import json
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
FILES = (
    "MANIFEST.JSON",
    "assets/flying_pig.py",
    "assets/orchard.py",
    "assets/flight_audio.py",
    "res/flight_music.wav",
    "res/flight_flap.wav",
    "res/flight_crash.wav",
    "res/flight_pickup.wav",
    "res/flight_point.wav",
    "res/orchard.dat",
    "assets/flying_pig_presents.py",
    "res/lightningpiggy-logo.png",
    "icon_64x64.png",
)


def build(destination):
    prefix = json.loads((APP / FILES[0]).read_text())["fullname"] + "/"
    with ZipFile(destination, "w") as archive:
        root = ZipInfo(prefix)
        root.external_attr = (0o40755 << 16) | 0x10
        archive.writestr(root, b"")
        for name in FILES:
            archive.writestr(ZipInfo(prefix + name), (APP / name).read_bytes())


if __name__ == "__main__":
    build(ROOT / "Flappy-Pig.mpk")
