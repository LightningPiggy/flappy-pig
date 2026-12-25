import io
import json
import struct
import unittest
from zipfile import ZipFile
import zlib
import wave

import package


class ReleaseTests(unittest.TestCase):
    def test_reproducible_package(self):
        output = io.BytesIO()
        package.build(output)
        self.assertEqual(output.getvalue(), (package.ROOT / "Flappy-Pig.mpk").read_bytes())
        with ZipFile(output) as archive:
            root = "com.lightningpiggy.flyingpig/"
            self.assertEqual(archive.namelist(), [root] + [root + n for n in package.FILES])
            self.assertIsNone(archive.testzip())
            manifest = json.loads(archive.read(root + "MANIFEST.JSON"))
            self.assertEqual(manifest["name"], "Flappy Pig")
            self.assertEqual(manifest["fullname"], root.rstrip("/"))
            self.assertEqual(manifest["activities"][0]["entrypoint"], "assets/flying_pig.py")
            self.assertIn(root + manifest["activities"][0]["entrypoint"], archive.namelist())
            icon = archive.read(root + "icon_64x64.png")
            self.assertEqual(struct.unpack(">II", icon[16:24]), (64, 64))

    def test_audio_payload(self):
        with ZipFile(package.ROOT / "Flappy-Pig.mpk") as archive:
            root = "com.lightningpiggy.flyingpig/"
            self.assertIn(root + "assets/flight_audio.py", archive.namelist())
            peaks = {}
            for key in ("music", "flap", "crash", "pickup", "point"):
                audio = archive.read(root + "res/flight_" + key + ".wav")
                # The streaming mixer assumes a 44-byte header and whole
                # 256-sample blocks for seamless music loops.
                self.assertEqual(audio[36:40], b"data")
                if key == "music":
                    self.assertEqual((len(audio) - 44) % 512, 0)
                with wave.open(io.BytesIO(audio)) as track:
                    self.assertEqual(track.getframerate(), 16000)
                    self.assertEqual(track.getnchannels(), 1)
                    self.assertEqual(track.getsampwidth(), 2)
                    self.assertGreater(track.getnframes(), 0)
                    samples = track.readframes(track.getnframes())
                    self.assertEqual(len(samples), 2 * track.getnframes())
                    peaks[key] = max(abs(n) for (n,) in struct.iter_unpack("<h", samples))
                    self.assertGreater(peaks[key], 0)
            music_peak = peaks.pop("music")
            self.assertLessEqual(music_peak + max(peaks.values()), 32767)

    def test_artwork(self):
        keys = set()
        with (package.APP / "res" / "orchard.dat").open("rb") as f:
            while header := f.read(20):
                raw, w, h, n = struct.unpack("<12sHHI", header)
                key = raw.rstrip(b"\0").decode()
                self.assertNotIn(key, keys)
                keys.add(key)
                bpp = 2 if key.startswith("sky") else 4
                self.assertEqual(len(zlib.decompress(f.read(n))), w * h * bpp)
        for width in (128, 164, 218, 272, 310):
            for phase in range(3):
                self.assertIn(f"sky{width}-{phase}", keys)
