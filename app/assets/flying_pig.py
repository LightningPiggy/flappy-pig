"""Flappy Pig for MicroPythonOS. All controls use a single press."""

import deflate
import gc
import struct
import time

import lvgl as lv
from mpos import Activity, SharedPreferences
from mpos.ui import topmenu
from orchard import HOVER_AT, Flight, FLYING, READY, PAUSED, OVER
from flight_audio import GameAudio

APP = "com.lightningpiggy.flyingpig"
ART = "apps/" + APP + "/res/orchard.dat"
MODES = ("all", "effects", "off")


class Artwork:
    def __init__(self):
        self.index = {}
        self.cache = {}
        with open(ART, "rb") as f:
            offset = 0
            while True:
                block = f.read(20)
                if not block:
                    break
                key, w, h, size = struct.unpack("<12sHHI", block)
                offset += 20
                self.index[key.decode().rstrip("\0")] = (offset, w, h)
                offset += size
                f.seek(offset)

    def get(self, name):
        if name not in self.cache:
            ofs, w, h = self.index[name]
            sky = name.startswith("sky")
            stride = (2 if sky else 4) * w
            data = bytearray(stride * h)
            with open(ART, "rb") as f:
                f.seek(ofs)
                with deflate.DeflateIO(f, deflate.ZLIB) as stream:
                    if stream.readinto(data) != len(data):
                        raise ValueError("Incomplete artwork")
            desc = lv.image_dsc_t(
                {
                    "header": {
                        "magic": lv.IMAGE_HEADER_MAGIC,
                        "w": w,
                        "h": h,
                        "stride": stride,
                        "cf": lv.COLOR_FORMAT.RGB565 if sky else lv.COLOR_FORMAT.ARGB8888,
                    },
                    "data_size": len(data),
                    "data": data,
                }
            )
            self.cache[name] = (desc, data)
        return self.cache[name][0]


class Sprite:
    def __init__(self, view):
        self.view = view
        self.image = lv.image(view.screen)
        self.image.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.image.set_antialias(False)
        self.image.set_pivot(0, 0)
        self.name = None
        self.zoom = 0
        self.x = self.y = None
        self.image.add_flag(lv.obj.FLAG.HIDDEN)

    def hide(self):
        if self.name is not None:
            self.name = None
            self.image.add_flag(lv.obj.FLAG.HIDDEN)

    def at(self, name, x, y, scale=1.0):
        art = self.view.art
        if name != self.name:
            self.image.set_src(art.get(name))
            self.image.remove_flag(lv.obj.FLAG.HIDDEN)
            self.name = name
        zoom = round(self.view.unit * scale * 256)
        if zoom != self.zoom:
            self.image.set_scale(zoom)
            self.zoom = zoom
        _, w, h = art.index[name]
        px = round(x * self.view.unit - w * zoom / 512)
        py = round(y * self.view.unit - h * zoom / 512)
        if px != self.x or py != self.y:
            self.image.set_pos(px, py)
            self.x, self.y = px, py


class Number:
    def __init__(self, view):
        self.digits = [Sprite(view) for _ in range(6)]
        self.last = None

    def show(self, n=None, x=0, y=0, scale=1.0):
        if self.last == (n, x, y, scale):
            return
        self.last = (n, x, y, scale)
        s = "" if n is None else str(n)
        x -= (len(s) - 1) * 6.5 * scale
        for i, d in enumerate(self.digits):
            if i < len(s):
                d.at(s[i], x + 13 * i * scale, y, scale)
            else:
                d.hide()


class FlyingPig(Activity):
    def onCreate(self):
        self.timer = None
        self.prefs = SharedPreferences(APP)
        self.audio = GameAudio()
        self.mode = self.prefs.get_string("sound", "all")
        if self.mode not in MODES:
            self.mode = MODES[0]
        self.audio.mode(self.mode)
        self.best = self.prefs.get_int("best", 0)
        if not isinstance(self.best, int) or not 0 <= self.best <= 999999:
            self.best = 0
        display = lv.display_get_default()
        self.W = display.get_horizontal_resolution()
        self.H = display.get_vertical_resolution()
        self.unit = self.H / 160
        self.width = self.W / self.unit
        self.mid = self.width / 2
        self.corner = max(40, round(self.unit * 25))
        self.pause_size = max(66, round(self.unit * 36))
        self.game = Flight(self.width, time.ticks_ms() % 65521)
        self.art = Artwork()
        self.screen = lv.obj()
        self.screen.set_style_pad_all(0, 0)
        self.screen.set_style_border_width(0, 0)
        self.screen.remove_flag(lv.obj.FLAG.SCROLLABLE)
        self.sky = Sprite(self)
        self.sky_overlay = Sprite(self)
        self.sky_phase = None
        self.start_audio = False
        for width in (128, 164, 218, 272, 310):
            self.sky_width = width
            if self.width <= width:
                break
        self.prepare_scene()
        self.skies = [self.sky_prefix + str(i) for i in range(3)
                      if self.sky_prefix + str(i) in self.art.cache]
        self.obstacles = [(Sprite(self), Sprite(self), Sprite(self)) for _ in self.game.gates]
        self.sparkles = [Sprite(self) for _ in range(3)]
        self.pig = Sprite(self)
        self.bonus = Sprite(self)
        self.scrim = lv.obj(self.screen)
        self.scrim.remove_style_all()
        self.scrim.set_size(self.W, self.H)
        self.scrim.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.scrim.remove_flag(lv.obj.FLAG.SCROLLABLE)
        self.scrim.set_style_bg_color(lv.color_hex(0x261533), 0)
        self.scrim.set_style_bg_opa(145, 0)
        self.action = Sprite(self)
        self.sound = Sprite(self)
        self.sound_label = Sprite(self)
        self.gaps = Sprite(self)
        self.gap_count = Number(self)
        self.pickups = Sprite(self)
        self.pickup_count = Number(self)
        self.title = Sprite(self)
        self.button = Sprite(self)
        self.exit_button = Sprite(self)
        self.points = Sprite(self)
        self.score = Number(self)
        self.badge = Sprite(self)
        self.record = Sprite(self)
        self.high = Number(self)
        from mpos import AppManager
        version = self.version = lv.label(self.screen)
        version.set_text("v" + AppManager.get(APP).version)
        version.set_style_text_font(lv.font_montserrat_20 if self.H >= 400 else lv.font_montserrat_14, 0)
        version.set_style_text_color(lv.color_hex(0xFFF9E6), 0)
        version.set_style_bg_color(lv.color_hex(0x321732), 0)
        version.set_style_bg_opa(220, 0)
        version.set_style_pad_hor(5, 0)
        version.set_style_radius(4, 0)
        version.align(lv.ALIGN.BOTTOM_MID, 0, -max(2, self.H // 65))
        version.remove_flag(lv.obj.FLAG.CLICKABLE)
        # Keep touch handling independent of the driver reporting pointer
        # coordinates. The field covers the entire play and retry buttons.
        self.hint = lv.label(self.screen)
        self.hint.set_text("TAP OR HOLD TO KEEP FLYING" if self.W >= 280 else "TAP OR HOLD TO FLY")
        self.hint.set_style_text_font(lv.font_montserrat_24 if self.H >= 400 else lv.font_montserrat_14, 0)
        self.hint.set_style_text_color(lv.color_hex(0xFFF9E6), 0)
        self.hint.set_style_bg_color(lv.color_hex(0x321732), 0)
        self.hint.set_style_bg_opa(235, 0)
        self.hint.set_style_pad_all(5, 0)
        self.hint.set_style_radius(5, 0)
        self.hint.align(lv.ALIGN.CENTER, 0, self.H // 5)
        self.hint.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.held = False
        self.field = self.target(0, 0, self.W, self.H, self.press)
        for event in (lv.EVENT.RELEASED, lv.EVENT.PRESS_LOST):
            self.field.add_event_cb(self.release, event, None)
        self.audio_target = self.target(0, 0, self.corner, self.corner, self.next_mode)
        self.action_target = self.target(
            self.W - self.pause_size, 0, self.pause_size, self.pause_size, self.action_press
        )
        self.menu_scale = min(1.38, (self.width - 6) / 106)
        self.exit_x = self.mid + 32 * self.menu_scale
        self.exit_target = self.target(
            round((self.exit_x - 22 * self.menu_scale) * self.unit),
            round((103 - 12 * self.menu_scale) * self.unit),
            round(44 * self.menu_scale * self.unit),
            round(24 * self.menu_scale * self.unit),
            self.action_press,
        )
        # Exclude unused resolutions but preload every shared UI sprite,
        # including all score digits, before the first tap.
        for key in self.art.index:
            if not key.startswith(("sky", "top", "bottom")):
                self.art.get(key)
        self.idle = 0
        self.last_state = None
        self.draw()
        from flying_pig_presents import Presents
        # While the logo covers the controls every touch belongs to the field.
        self.audio_target.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.action_target.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.intro = Presents(self.screen, APP, self.W, self.H, self.enable_controls)
        self.setContentView(self.screen)

    def enable_controls(self):
        self.audio_target.add_flag(lv.obj.FLAG.CLICKABLE)
        self.action_target.add_flag(lv.obj.FLAG.CLICKABLE)

    def prepare_scene(self):
        # Keep the compact artwork as a fallback for other dimensions,
        # fragmented heaps or low free RAM on a small board.
        self.top_name, self.bottom_name = "top", "bottom"
        self.crate_scale = self.game.scale
        self.sky_prefix = "sky%d-" % self.sky_width
        self.sky_scale = max(1.005, (self.width + 1) / self.sky_width)
        prefix = "sky%dx%d-" % (self.W, self.H)
        gc.collect()
        if prefix + "0" in self.art.index and gc.mem_free() > self.W * self.H * 7 + 768 * 1024:
            native = (
                "top%d" % self.W,
                "bottom%d" % self.W,
                prefix + "0",
                prefix + "1",
                prefix + "2",
            )
            try:
                for key in native:
                    self.art.get(key)
            except MemoryError:
                for key in native:
                    self.art.cache.pop(key, None)
                gc.collect()
            else:
                self.top_name, self.bottom_name = native[:2]
                self.sky_prefix = prefix
                self.sky_scale = self.crate_scale = 1 / self.unit
                return
        self.art.get("top")
        self.art.get("bottom")
        self.art.get(self.sky_prefix + "0")
        for phase in ("1", "2"):
            if gc.mem_free() < self.sky_width * 320 + 320 * 1024:
                break
            try:
                self.art.get(self.sky_prefix + phase)
            except MemoryError:
                break

    def target(self, x, y, w, h, callback):
        target = lv.obj(self.screen)
        target.remove_style_all()
        target.set_pos(x, y)
        target.set_size(w, h)
        target.remove_flag(lv.obj.FLAG.SCROLLABLE)
        target.add_flag(lv.obj.FLAG.CLICKABLE)
        target.add_event_cb(callback, lv.EVENT.PRESSED, None)
        return target

    def show_sound(self):
        if self.game.state == FLYING:
            self.sound.hide()
            self.sound_label.hide()
            self.audio_target.remove_flag(lv.obj.FLAG.CLICKABLE)
        else:
            self.audio_target.add_flag(lv.obj.FLAG.CLICKABLE)
            self.sound.at(self.mode, 13, 13)
            label = "tag-" + self.mode
            w = self.art.index[label][1]
            self.sound_label.at(label, 26 + w / 2, 12)
            self.audio_target.set_width(round((28 + w) * self.unit))

    def next_mode(self, event):
        self.intro.dismiss()
        self.mode = MODES[(MODES.index(self.mode) + 1) % len(MODES)]
        self.audio.mode(self.mode)
        self.show_sound()
        try:
            self.prefs.edit().put_string("sound", self.mode).commit()
        except OSError:
            pass  # The active mode can still change with full storage.

    def action_press(self, event):
        self.intro.dismiss()
        g = self.game
        if g.state == OVER and time.ticks_diff(time.ticks_ms(), self.ended) < 350:
            return
        if g.state == FLYING:
            g.pause()
            self.draw()
        elif g.state != PAUSED or time.ticks_diff(time.ticks_ms(), self.paused_at) >= 300:
            self.finish()

    def release(self, event):
        self.held = False

    def press(self, event):
        self.intro.dismiss()
        before = self.game.state
        if before == OVER and time.ticks_diff(time.ticks_ms(), self.ended) < 350:
            return
        self.game.tap()
        self.held = before != PAUSED
        if before != FLYING:
            # Switch the display to the playfield immediately. Audio setup
            # and file I/O must not consume the first physics interval.
            self.draw()
            if before == OVER:
                self.audio.stop()
            # Return to LVGL before opening files or powering up the codec.
            self.start_audio = before == READY
            if not self.start_audio:
                self.audio.start()
        if before != PAUSED and not self.start_audio:
            self.audio.effect("flap")
        if before != FLYING:
            self.last = time.ticks_ms()
        # In flight the next timer paints the flap. Repainting every gate
        # here as well can introduce an extra partial frame on every tap.

    def draw(self):
        g, mid = self.game, self.mid
        state = g.state
        if state != self.last_state:
            self.last_state = state
            self.overlay()
        step = g.sky_step()
        if step != self.sky_phase:
            # Blend two cached images in LVGL, with no extra framebuffer.
            phase, mix = divmod(step, 48)
            source = self.skies[min(phase, len(self.skies) - 1)]
            target = self.skies[min((phase + 1) % 3, len(self.skies) - 1)]
            self.sky.at(source, mid, 80, self.sky_scale)
            if mix and source != target:
                self.sky_overlay.at(target, mid, 80, self.sky_scale)
                self.sky_overlay.image.set_style_image_opa(mix * 255 // 48, 0)
            else:
                self.sky_overlay.hide()
            self.sky_phase = step
        if state == READY:
            bounce = abs((self.idle // 90) % 12 - 6) * 0.75
            self.pig.at("pig%d" % ((0, 1, 2, 1)[(self.idle // 125) % 4]), mid, 69 + bounce, 1.35)
            for i, s in enumerate(self.sparkles):
                s.at(
                    "spark", mid + (-40, 39, 34)[i], (63, 77, 59)[i] + bounce, 1.4 if i == 0 else 1
                )
            return
        # Leave the actual impact position visible behind the results.
        if state == PAUSED:
            return
        if state == FLYING:
            if g.takeoff and g.elapsed >= HOVER_AT and not g.resume_ms:
                self.hint.remove_flag(lv.obj.FLAG.HIDDEN)
            elif not self.hint.has_flag(lv.obj.FLAG.HIDDEN):
                self.hint.add_flag(lv.obj.FLAG.HIDDEN)
            if g.resume_ms:
                self.title.at("ready", mid, 40, 1.3)
            else:
                self.title.hide()
        scale = g.scale
        for i, (top, bot, bolt) in enumerate(self.obstacles):
            x, y, gap, taken, _ = g.gates[i]
            if x > self.width + 15 or x < -15:
                top.hide()
                bot.hide()
                bolt.hide()
                continue
            top.at(self.top_name, x, y - gap - 72 * scale, self.crate_scale)
            bot.at(self.bottom_name, x, y + gap + 72 * scale, self.crate_scale)
            if taken:
                bolt.hide()
            else:
                bolt.at("bolt", x, y, scale)
        flap = 2 if g.vy < -12 else (1 if g.vy < 12 else 0)
        if self.held or (g.takeoff and g.vy == 0):
            flap = (0, 1, 2, 1)[(time.ticks_ms() // 125) % 4]
        self.pig.at("pig%d" % flap, g.x - 4 * scale, g.y, scale)
        for i, s in enumerate(self.sparkles):
            phase = (g.elapsed // 30 + 4 * i) % 12
            s.at(
                "spark",
                g.x - (20 + phase * 1.7) * scale,
                g.y + (i - 1) * 3 - g.vy * phase * 0.006,
                (1 - phase / 15) * scale,
            )
        if state == OVER:
            return
        if g.flash:
            self.bonus.at("bonus", g.x + 14, g.y - 24 + g.flash * 0.03)
        else:
            self.bonus.hide()
        self.score.show(g.score, mid, 15, 1.22)

    def overlay(self):
        g, mid = self.game, self.mid
        state = g.state
        self.bonus.hide()
        self.version.add_flag(lv.obj.FLAG.HIDDEN)
        self.points.hide()
        self.gaps.hide()
        self.gap_count.show()
        self.pickups.hide()
        self.pickup_count.show()
        self.record.hide()
        self.badge.hide()
        self.high.show()
        self.score.show()
        self.title.hide()
        self.button.hide()
        self.scrim.add_flag(lv.obj.FLAG.HIDDEN)
        self.exit_target.remove_flag(lv.obj.FLAG.CLICKABLE)
        self.exit_target.add_flag(lv.obj.FLAG.HIDDEN)
        self.exit_button.hide()
        if state != FLYING:
            self.held = False
            self.start_audio = False
        self.hint.add_flag(lv.obj.FLAG.HIDDEN)
        side = self.pause_size if state == FLYING else self.corner
        self.action_target.set_pos(self.W - side, 0)
        self.action_target.set_size(side, side)
        if state == FLYING:
            self.action.at("pause", self.width - 18, 18, 1.55)
        else:
            self.action.at("close", self.width - 13, 13)
        self.show_sound()
        if state == FLYING:
            return
        if state == READY:
            self.version.remove_flag(lv.obj.FLAG.HIDDEN)
            self.title.at("title", mid, 34, min(1.40, (self.width - 18) / 132))
            self.button.at("play", mid, 104, 1.15)
        else:
            self.scrim.remove_flag(lv.obj.FLAG.HIDDEN)
            if state == PAUSED:
                self.paused_at = time.ticks_ms()
                self.audio.stop()
            if state == OVER:
                self.audio.finish("crash")
                if self.best < g.score:
                    self.best = g.score
                    try:
                        self.prefs.edit().put_int("best", g.score).commit()
                    except OSError:
                        pass  # The session record still works if storage is full.
            self.title.at(
                "over" if state == OVER else "paused", mid, 34, min(1.4, (self.width - 12) / 120)
            )
            self.points.at("points", mid - 20, 60)
            self.score.show(g.score, mid + 23, 60, min(1.2, 3 / len(str(g.score))))
            self.gaps.at("gaps", mid - 31, 80)
            self.gap_count.show(g.cleared, mid - 6, 80, min(0.72, 1.8 / len(str(g.cleared))))
            self.pickups.at("bolt", mid + 15, 80, 0.84)
            self.pickup_count.show(g.bolts, mid + 33, 80, min(0.72, 1.8 / len(str(g.bolts))))
            self.button.at(
                "retry" if state == OVER else "resume",
                mid - 24 * self.menu_scale,
                103,
                self.menu_scale,
            )
            self.exit_button.at("exit", self.exit_x, 103, self.menu_scale)
            self.exit_target.remove_flag(lv.obj.FLAG.HIDDEN)
            self.exit_target.add_flag(lv.obj.FLAG.CLICKABLE)
        self.badge.at("badge", mid, 129)
        self.record.at("best", mid - 15, 129)
        self.high.show(self.best, mid + 16, 129, min(0.82, 2.4 / len(str(self.best))))

        if state == OVER:
            self.ended = time.ticks_ms()

    def advance(self, dt):
        g = self.game
        bolts, cleared = g.bolts, g.cleared
        if g.advance(dt, self.held):
            self.audio.effect("flap")
        if g.state == FLYING:
            if g.bolts != bolts:
                self.audio.effect("pickup")
            if g.cleared != cleared:
                self.audio.effect("point")
        self.draw()

    def tick(self, timer):
        now = time.ticks_ms()
        dt = time.ticks_diff(now, self.last)
        self.last = now
        if self.game.state == READY:
            self.idle += dt
            self.draw()
        elif self.game.state == FLYING:
            if topmenu.drawer_open:
                self.game.pause()
                self.draw()
            else:
                self.advance(dt)
                if self.start_audio:
                    self.start_audio = False
                    self.audio.start()
                    self.audio.effect("flap")
                    self.last = time.ticks_ms()

    def onResume(self, screen):
        super().onResume(screen)
        self.last = time.ticks_ms()
        if self.timer is None:
            self.timer = lv.timer_create(self.tick, 25, None)
        self.draw()

    def onPause(self, screen):
        self.intro.dismiss()
        if self.timer:
            self.timer.delete()
            self.timer = None
        self.start_audio = False
        self.game.pause()
        self.audio.stop()
        super().onPause(screen)

    def onBackPressed(self, screen):
        if self.game.state == FLYING:
            self.game.pause()
            self.draw()
            return True
        return False
