"""Original sprites, type and orchard landscape for Flappy Pig."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math
import random
import struct
import zlib

APP = Path(__file__).resolve().parents[1] / "app"
assets = {}
INK = "#331735"
WHITE = "#fff9e7"
SUN = "#ffe75b"


def canvas(w, h):
    return Image.new("RGBA", (w, h))


def halo(im, colour=INK, width=1, shadow=0):
    out = Image.new("RGBA", (im.width + width * 2, im.height + width * 2 + shadow))
    out.paste(im, (width, width))
    mask = out.getchannel("A").filter(ImageFilter.MaxFilter(2 * width + 1))
    border = Image.new("RGBA", out.size, colour)
    border.putalpha(mask)
    if shadow:
        border.alpha_composite(border, (0, shadow))
    border.alpha_composite(out)
    return border


def tile(rows, palette):
    out = canvas(max(map(len, rows)), len(rows))
    pen = ImageDraw.Draw(out)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c in palette:
                pen.point((x, y), palette[c])
    return out


def pig(phase):
    """The orchard pilot wears Lightning Piggy's cycling helmet and yellow jersey."""
    out = canvas(46, 30)
    # Construct at playfield resolution. All phases use the same head and
    # snout, with three distinct feather silhouettes behind the shoulder.
    d = ImageDraw.Draw(out)
    ink = "#351936"
    pink = "#ff94b0"
    blush = "#ff5b82"
    red = "#ff3064"
    gold = "#ffdc3b"
    palette = dict(
        k=ink,
        p=pink,
        b=blush,
        y=gold,
        w="#fffcef",
        e="#e5d6ec",
        m="#bf99c8",
        v="#8040bb",
        h="#ffb5c3",
    )

    def stamp(x, y, rows):
        out.alpha_composite(tile(rows, palette), (x, y))

    # Curly tail and violet boots.
    stamp(
        0,
        18,
        [
            "k   kkk",
            "k  k  k",
            " k k  k",
            "  kkkk",
            "    k    kk",
            "     kkkkk",
        ],
    )
    stamp(
        8,
        21,
        [
            "    kkkkkkkkkkk",
            "   kppppppppppk",
            "  kpppppppppppk",
            " kppppbbkkkkpbk",
            " kppbbkkk  kpbk",
            " kvvkk     kvvk",
            "kvvvk      kvvvk",
            "kvvkk      kkvvk",
            " kk          kk",
        ],
    )
    d.ellipse((9, 13, 31, 26), fill=ink)
    d.ellipse((10, 14, 30, 25), fill=pink)
    d.polygon([(14, 15), (21, 14), (30, 17), (28, 26), (16, 25)], fill=gold, outline=ink)
    # A forward-reaching foreleg under the chin.
    stamp(
        23,
        21,
        [
            " kkkkkk       kk",
            "kppppppk    kkppk",
            "kpppppppkkkkppppk",
            " kppppppppppppbk",
            "  kbbppppppbbbk",
            "    kkbbbbbkkk",
            "      kkkkk",
        ],
    )
    # Rounded helmet and gold rim, dipping behind the ear.
    d.ellipse((12, 0, 39, 19), fill=ink)
    d.ellipse((13, 1, 38, 18), fill=red)
    d.arc((14, 1, 36, 17), 209, 253, fill="#ff7093")
    # The face is deliberately oversized for the 2-inch screen.
    d.ellipse((16, 6, 40, 24), fill=ink)
    d.ellipse((17, 7, 39, 23), fill=pink)
    d.polygon([(17, 8), (23, 5), (30, 5), (38, 8), (38, 10), (19, 15)], fill=red)
    d.line([(31, 4), (33, 6)], fill=ink)
    d.line([(34, 4), (36, 6)], fill=ink)
    stamp(
        14,
        9,
        [
            "                kkkkkkkkkk",
            "           kkkkkyyyyyyyyyyk",
            "        kkkyyyyykkkkkkkkkkk",
            "      kkyyykkkkk",
            "    kkyykkk",
            "  kkyykk",
            " kyykk",
            "  kk",
        ],
    )
    stamp(
        20,
        2,
        [
            "   kkkkkkk",
            "  kyyyyyk",
            "  kyyyyk",
            " kyyyykkkkk",
            " kyyyyyyyk",
            "kyyyyyyyk",
            "kkkkyyyk",
            "   kyyk",
            "  kyyk",
            "  kyk",
            "  kk",
        ],
    )
    stamp(
        13,
        8,
        [
            " kkkkk",
            "khhpppkk",
            "khhpppppk",
            " kppppppk",
            " kbppppbk",
            "  kbbpbk",
            "   kkkk",
        ],
    )
    # Chin strap, blush, happy eye and smile.
    d.line([(23, 13), (21, 17), (24, 21)], fill=ink)
    d.ellipse((23, 16, 28, 18), fill=blush)
    stamp(29, 14, ["  k", " kkk", "kk kk"])
    stamp(28, 19, ["kk  kk", " kkkk", "  kk"])
    stamp(
        35,
        13,
        [
            "   kkkkk",
            " kkhhbbbkk",
            " khbbbbbbk",
            "kbbkbbbkbbk",
            "kbbkbbbkbbk",
            "kbbkbbbkbbk",
            " kbbbbbbbk",
            " kkbbbbbkk",
            "   kkkkk",
        ],
    )
    wings = (
        [
            " kkkkkk",
            "kwwwwwwkk",
            "kwwwwwwwwkk",
            " keeewwwwwwkk",
            "  kwwwwwwwwwwk",
            "  kwwweewwwwwwk",
            "   keeewwwwwwwk",
            "    kwwwwwwwwwk",
            "    kwwweeeewwk",
            "     keeewwwwk",
            "       kmmmek",
            "        kkkk",
        ],
        [
            "      kkkkkk",
            "   kkkwwwwwwkk",
            " kkwwwwwwwwwwwk",
            "kwwwwwwwweewwwwk",
            " keeewwwwwwwwwwk",
            "  kwwwwweeeewwk",
            "   keeeewwwwmk",
            "    kkkmmmmkk",
            "       kkkk",
        ],
        [
            "        kkkkkk",
            "      kkwwwwwwk",
            "    kkwwwwwwwwk",
            "   kwwwwweewwwk",
            "  kwwwwwewwwwmk",
            " kwwwweewwwemk",
            " kwwwewwwweemk",
            "kwwwewwwemkkk",
            "kwwkwwemkk",
            " kekemkk",
            "  kkkk",
        ],
    )
    stamp(0, (5, 10, 16)[phase], wings[phase])
    return out


def crate():
    out = canvas(28, 110)
    d = ImageDraw.Draw(out)
    for x, w, col in [(9, 11, INK), (11, 7, "#b46839"), (12, 5, "#faad53")]:
        d.rectangle((x, 0, x + w - 1, 109), col)
    for i in range(6):
        d.rectangle((13, 7 + i * 13, 14, 12 + i * 13), "#dc8046")
    for x, y in [(4, 46), (12, 44), (0, 56)]:
        leaf = tile(
            ["  kkkkkkk", " kggggggk", "kggggddk", "kgdddk", "kdk"],
            dict(k=INK, g="#b9db35", d="#4e8d36"),
        )
        out.alpha_composite(leaf, (x, y))
    for y in (62, 86):
        d.rounded_rectangle((2, y, 25, y + 23), radius=2, fill=INK)
        d.rectangle((4, y + 2, 23, y + 21), "#a14e38")
        for x in (4, 9, 14, 19):
            d.rectangle((x, y + 5, x + 3, y + 18), "#df8143")
            d.line((x, y + 5, x, y + 18), "#ffad58")
        for j in (y + 2, y + 18):
            d.rectangle((4, j, 23, j + 3), "#f6a24f")
            d.line((5, j, 22, j), "#ffd988")
            for x in (6, 21):
                d.point((x, j + 2), INK)
        apple = tile(
            [
                "       kkk",
                "     kkgkk",
                "    kkggk",
                " kkkkdkkk",
                "krRRrRRRrk",
                "kRwwRRRRrk",
                "kRwRRRRRrk",
                "krRRRRRRrk",
                "krRRRRRrrk",
                " krrRrrrk",
                "  kkkkkk",
            ],
            dict(k=INK, g="#a9d943", d="#468454", r="#ba2840", R="#ff4252", w=WHITE),
        )
        out.alpha_composite(apple, (9, y + 6))
    return out


def sky(w, phase):
    rng = random.Random(533)
    out = canvas(w, 160)
    d = ImageDraw.Draw(out)

    def rect(x, y, a, b, c):
        d.rectangle((x, y, a, b), c)

    def ball(x, y, r, c):
        d.ellipse((x - r, y - r, x + r, y + r), c)

    def poly(pts, c):
        d.polygon(pts, c)

    def colour(day, dusk, night):
        return (day, dusk, night)[phase]

    top = colour((49, 156, 244), (119, 90, 189), (17, 21, 89))
    end = colour((164, 230, 251), (255, 169, 102), (78, 98, 195))
    for y in range(160):
        t = min(1, y / 128)
        d.line((0, y, w, y), tuple(round(a + (b - a) * t) for a, b in zip(top, end)))
    if phase == 2:
        for i in range(w // 4):
            x, y = rng.randrange(w), rng.randrange(110)
            if i % 10 == 0:
                rect(x - 1, y, x + 1, y, WHITE)
                rect(x, y - 1, x, y + 1, WHITE)
            d.point((x, y), WHITE)
        ball(w - 43, 30, 10, WHITE)
        ball(w - 47, 26, 10, "#20287f")
    if phase == 1:
        ball(w * 3 // 5, 118, 16, "#ffdd8f")
        ball(w * 3 // 5, 118, 13, "#fff4a8")
    # Backlit clouds with a flat, cool base.
    for x, y, r in (
        (w // 8, 36, 13),
        (w - 8, 67, 9),
        (-5, 83, 8),
        (w // 2 + 17, 58, 8),
        (w - 72, 18, 6),
        (w // 3, 94, 5),
    ):
        for dy, c in [
            (3, colour("#bcdcf8", "#ed917e", "#5c58b9")),
            (0, colour(WHITE, "#ffe7ba", "#8580df")),
        ]:
            ball(x, y + dy - r // 2, r, c)
            ball(x - r, y + dy - r // 3, r * 2 // 3, c)
            ball(x + r, y + dy - r // 4, r * 3 // 4, c)
            rect(x - r * 2, y + dy, x + r * 2, y + dy + r // 2, c)
            rect(x - r * 5 // 2, y + dy + r // 3, x + r * 5 // 2, y + dy + r // 2, c)
    for i, c in enumerate(
        (
            colour("#67b8cc", "#99678e", "#3848a0"),
            colour("#448d9c", "#705578", "#263d81"),
            colour("#5aa775", "#b46d64", "#25557a"),
            colour("#92c35d", "#e19759", "#19817a"),
        )
    ):
        for x in range(w):
            h = int(
                122
                + 5 * i
                + 5 * math.sin(0.068 * x + i * 2)
                + 2 * math.cos(0.13 * x + i)
                + rng.random() * 1.5
            )
            d.line((x, h, x, 159), c)
    # Windmill, cottage and split-rail fence.
    mx = w - 32
    building = colour("#ffeabd", "#ffc894", "#b2b4d7")
    beam = colour("#855064", "#844657", "#463770")
    poly([(mx - 8, 135), (mx - 5, 111), (mx + 5, 111), (mx + 8, 135)], building)
    rect(mx - 2, 128, mx + 2, 135, beam)
    rect(mx + 1, 120, mx + 3, 123, SUN if phase == 2 else beam)
    rect(mx + 9, 128, mx + 21, 135, building)
    poly([(mx + 7, 128), (mx + 13, 122), (mx + 19, 122), (mx + 23, 128)], "#cf594d")
    poly([(mx - 8, 114), (mx, 105), (mx + 8, 114)], beam)
    for sign in (-1, 1):
        for xsign in (-1, 1):
            d.line((mx, 113, mx + xsign * 10, 113 + sign * 10), beam, 3)
            d.line((mx + xsign * 4, 113 + sign * 4, mx + xsign * 10, 113 + sign * 10), building, 1)
    ball(mx, 113, 2, beam)
    ball(mx, 113, 1, building)
    rect(0, 141, w, 143, beam)
    d.line((0, 141, w, 141), building)
    for x in range(0, w, 18):
        rect(x, 139, x + 2, 149, beam)
        rect(x, 138, x + 1, 145, building)

    def tree(x, y, r):
        rect(x - r // 6, y - r * 2, x + r // 6, y, INK)
        rect(x - r // 6 + 1, y - r * 2, x + r // 6 - 1, y, "#b56540")
        for j in (-1, 1):
            d.line((x, y - r // 2, x + j * r // 2, y - r), INK, 3)
            d.line((x, y - r // 2, x + j * r // 2, y - r), "#b56540")
        y -= r * 3 // 2
        for i, c in enumerate(
            (
                INK,
                colour("#286050", "#5b4958", "#233569"),
                colour("#609537", "#bb6447", "#185675"),
                colour("#b9d83d", "#e9953c", "#26927d"),
            )
        ):
            for a, b in ((-4, 2), (4, 1), (0, -3)):
                ball(x + a * r // 10, y + b * r // 10 - i, r * 6 // 10 + 1 - i, c)
        for a, b in ((-5, 0), (2, -2), (5, 3)):
            xx, yy = x + a * r // 10, y + b * r // 10
            ball(xx, yy, r // 6 + 1, INK)
            ball(xx, yy, r // 6, "#fa3f51")
            rect(xx - 1, yy - 1, xx, yy - 1, "#ff9b80")

    for i in range(41, w - 49, 49):
        tree(i, 141, rng.randrange(7, 11))
    tree(20, 151, 18)
    grass = colour(
        ("#2c6355", "#70a53b", "#c5e743"),
        ("#754350", "#c27943", "#ffc94e"),
        ("#19285c", "#186175", "#44b498"),
    )
    for i, c in enumerate(grass):
        for x in range(0, w, 2):
            rect(x, rng.randint(144, 148) + i, x + 1, 159, c)
    for x in range(0, w, 2):
        rect(x, rng.randint(152, 155), x + 1, 159, grass[1])
        rect(x, rng.randint(155, 158), x + 1, 159, grass[0])
        if rng.randrange(7) == 2:
            yy = rng.randint(146, 150)
            rect(x, yy, x + 1, yy + 1, WHITE if x % 3 else "#ff6d61")
    return out


FONT = {
    "A": "0e11111f111111",
    "B": "1e11111e11111e",
    "C": "0f10101010100f",
    "D": "1e11111111111e",
    "E": "1f10101e10101f",
    "F": "1f10101e101010",
    "G": "0f10101711110f",
    "H": "1111111f111111",
    "I": "0e04040404040e",
    "J": "0702020212120c",
    "K": "11121418141211",
    "L": "1010101010101f",
    "M": "111b1515111111",
    "N": "11191515131111",
    "O": "0e11111111110e",
    "P": "1e11111e101010",
    "Q": "0e11111115120d",
    "R": "1e11111e141211",
    "S": "0f10100e01011e",
    "T": "1f040404040404",
    "U": "1111111111110e",
    "V": "111111110a0a04",
    "W": "1111111515150a",
    "X": "11110a040a1111",
    "Y": "11110a04040404",
    "Z": "1f01020408101f",
    " ": "00000000000000",
    "0": "0e11111111110e",
    "1": "040c040404040e",
    "2": "1e01010e10101f",
    "3": "1e01010e01011e",
    "4": "02060a121f0202",
    "5": "1f10101e01011e",
    "6": "0e10101e11110e",
    "7": "1f010204040808",
    "8": "0e11110e11110e",
    "9": "0e11110f01010e",
    "+": "0004041f040400",
}


def letters(text, size=1, bold=0, gold=False):
    im = canvas((6 * size + bold) * len(text) - size, 7 * size)
    pen = ImageDraw.Draw(im)
    for i, c in enumerate(text):
        for y, bits in enumerate(bytes.fromhex(FONT[c])):
            for x in range(5):
                if bits & (16 >> x):
                    u = i * (6 * size + bold) + x * size
                    colour = (("#fff684", "#ffbe41") if gold else (WHITE, "#ffcbcb"))[y >= 5]
                    pen.rectangle((u, y * size, u + size + bold - 1, (y + 1) * size - 1), colour)
    return im


def button(word, width=82, secondary=False):
    im = canvas(width, 17)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, width - 1, 16), radius=3, fill="#432559" if secondary else "#9a2551")
    d.rounded_rectangle((0, 0, width - 1, 13), radius=3, fill="#76457d" if secondary else "#e53e64")
    d.line((2, 0, width - 3, 0), "#db92e0" if secondary else "#ff95a1")
    t = halo(letters(word), shadow=1)
    im.alpha_composite(t, ((width - t.width) // 2, 3))
    return halo(im, shadow=1)


def pack():
    # Compact independent DEFLATE streams allow sky changes without keeping
    # every resolution and time of day resident.
    for phase in range(3):
        assets["pig%d" % phase] = pig(phase)
        for width in (128, 164, 218, 272, 310):
            assets["sky%d-%d" % (width, phase)] = sky(width, phase)
    assets["bottom"] = crate().transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    # Keep apples upright even on the lower stack.
    assets["bottom"].paste(crate().crop((0, 62, 28, 110)), (0, 0))
    assets["top"] = crate()
    for name in ("top", "bottom"):
        old = assets[name]
        extra = 34
        im = canvas(28, 110 + extra)
        im.paste(old, (0, extra if name == "top" else 0))
        patch = old.crop((0, 0 if name == "top" else 76, 28, 34 if name == "top" else 110))
        im.paste(patch, (0, 0 if name == "top" else 110))
        assets[name] = im
    # Native RGB565 skies and full-height crates avoid transforming the
    # largest moving areas every frame on the three target displays.
    for width, height, source in ((320, 240, 218), (240, 320, 128), (800, 480, 272)):
        suffix = str(width) + "x" + str(height)
        unit = height / 160
        for phase in range(3):
            bg = assets["sky%d-%d" % (source, phase)]
            offset = (round(source * unit) - width) // 2
            bg = bg.resize((round(source * unit), height), Image.Resampling.NEAREST)
            assets["sky%s-%d" % (suffix, phase)] = bg.crop((offset, 0, offset + width, height))
        scale = min(unit, width / 153)
        for key in ("top", "bottom"):
            assets[key + str(width)] = assets[key].resize(
                (round(28 * scale), round(144 * scale)), Image.Resampling.NEAREST
            )
    badge = canvas(66, 15)
    ImageDraw.Draw(badge).rounded_rectangle((0, 0, 65, 14), radius=4, fill="#491f46")
    assets["badge"] = halo(badge)
    for c in "0123456789":
        assets[c] = halo(letters(c, 2, 1), width=2, shadow=1)
    assets["title"] = halo(letters("FLAPPY PIG", 2, 1, True), width=2, shadow=2)
    assets["over"] = halo(letters("GAME OVER", 2, 1), width=2, shadow=2)
    assets["paused"] = halo(letters("PAUSED", 2, 1), width=2, shadow=2)
    assets["best"] = halo(letters("BEST", 1, 1, True), shadow=1)
    assets["points"] = halo(letters("SCORE", 1, 1), shadow=1)
    assets["play"] = button("HOLD TO FLY")
    assets["resume"] = button("RESUME", 56)
    assets["retry"] = button("RETRY", 56)
    assets["exit"] = button("EXIT", 40, True)
    assets["ready"] = halo(letters("GET READY", 1, 1, True), shadow=1)
    assets["gaps"] = halo(letters("GAPS"), shadow=1)
    for mode, label in (("all", "MUSIC + FX"), ("effects", "FX ONLY"), ("off", "MUTED")):
        assets["tag-" + mode] = halo(letters(label), shadow=1)
    for mode in ("close", "pause", "all", "effects", "off"):
        im = canvas(16, 16)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 15, 15), radius=3, fill="#932950")
        d.rounded_rectangle((0, 0, 15, 13), radius=3, fill="#c73757")
        if mode == "pause":
            for x in (4, 9):
                d.rectangle((x, 3, x + 2, 11), WHITE)
        elif mode == "effects":
            im.alpha_composite(letters("FX"), (3, 4))
        elif mode in ("all", "off"):
            d.rectangle((2, 6, 5, 9), WHITE)
            d.polygon([(4, 6), (7, 3), (7, 12), (4, 9)], WHITE)
            if mode == "all":
                d.rectangle((11, 3, 12, 9), SUN)
                d.rectangle((11, 3, 14, 4), SUN)
                d.rectangle((9, 9, 12, 11), SUN)
            else:
                d.line((10, 5, 14, 9), WHITE, width=1)
                d.line((10, 9, 14, 5), WHITE, width=1)
        else:
            for a, b in [(4, 11), (11, 4)]:
                d.line((a, 4, b, 11), WHITE, width=2)
        assets[mode] = halo(im, shadow=1)
    bolt = tile(
        [
            "     yyy",
            "    yyy",
            "   yyy",
            "  yyy",
            " yyyyooo",
            "yyyyyyyy",
            "   yyyy",
            "   yyy",
            "  yyy",
            "  yy",
            " y",
            "y",
        ],
        dict(y=SUN, o="#ff9d12"),
    )
    assets["bolt"] = halo(halo(bolt, "#8d361e"), "#fffbb1")
    assets["spark"] = tile(["  w", "  y", "wywyw", "  y", "  w"], dict(w=WHITE, y=SUN))
    assets["bonus"] = halo(letters("+1", 1, 1, True), shadow=1)
    with (APP / "res" / "orchard.dat").open("wb") as stream:
        for name, im in assets.items():
            w, h = im.size
            if name.startswith("sky"):
                data = bytearray()
                for r, g, b, a in im.get_flattened_data():
                    data.extend(struct.pack("<H", (r >> 3) << 11 | (g >> 2) << 5 | b >> 3))
            else:
                data = im.tobytes("raw", "BGRA")
            packed = zlib.compress(data, 9)
            stream.write(struct.pack("<12sHHI", name.encode(), w, h, len(packed)))
            stream.write(packed)
    icon = canvas(64, 64)
    ImageDraw.Draw(icon).rounded_rectangle((0, 0, 63, 63), radius=12, fill="#319cf4")
    icon.alpha_composite(pig(0).resize((62, 40), Image.Resampling.NEAREST), (1, 12))
    icon.alpha_composite(assets["spark"], (13, 8))
    icon.alpha_composite(assets["spark"], (51, 49))
    icon.save(APP / "icon_64x64.png")


if __name__ == "__main__":
    pack()
