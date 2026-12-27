"""Run by LVGL MicroPython from a disposable desktop filesystem."""

import sys
import time
import gc

sys.path.insert(0, "lib")
import lvgl as lv
import mpos

lv.init()
import mpos.fs_driver
fs_driver = lv.fs_drv_t()
mpos.fs_driver.fs_register(fs_driver, "M")
lv.group_create().set_default()
# In-memory RGB565 display. Never initialise board, speaker or sensor drivers.
w, h = map(int, sys.argv[1:3])
display = lv.display_create(w, h)
frame = bytearray(w * 24 * 2)
display.set_color_format(lv.COLOR_FORMAT.RGB565)
display.set_buffers(frame, None, len(frame), lv.DISPLAY_RENDER_MODE.PARTIAL)
display.set_flush_cb(lambda display, area, buffer: display.flush_ready())
mpos.DisplayMetrics.set_resolution(w, h)

opened = []
started = []


class DummySink:
    def __init__(self, rate):
        assert rate == 16000
        self.active = True
        self.chunks = 0
        self.nonzero = False
        opened.append(self)

    def write(self, buffer):
        assert self.active
        assert len(bytes(buffer)) == 512
        self.chunks += 1
        self.nonzero |= any(buffer)
        return 512

    def close(self):
        self.active = False


mpos.AudioManager.open_pcm = staticmethod(DummySink)
mpos.AudioManager.get_volume = staticmethod(lambda: 70)

APP = "com.lightningpiggy.flyingpig"
if sys.argv[3] == "play":
    mpos.AppManager.install_mpk("Flappy-Pig.mpk", "apps/" + APP)
else:
    mpos.AppManager.refresh_apps()

from mpos.ui import gesture_navigation as gestures

mpos.Activity().setContentView(lv.obj())
mpos.wait_for_render(iterations=35)
gc.collect()
gestures.handle_back_swipe()
gestures.handle_top_swipe()
start = gc.mem_alloc()
assert mpos.AppManager.start_app(APP)
a = mpos.ui.view.screen_stack[-1][0]
mpos.wait_for_render(iterations=3)
mpos.capture_screenshot("%dx%d-presents.raw" % (w, h))
from orchard import HOVER_AT, LIFT, FLYING, READY, PAUSED, OVER
import flight_audio

original_track = flight_audio._track


def observed_track(name):
    stream = original_track(name)
    started.append(name)
    return stream


flight_audio._track = observed_track
print("SAMPLES", len(a.audio.buffer))
assert len(a.audio.buffer) == 256

g = a.game
assert a.intro.panel is not None
if sys.argv[3] == "play":
    from mpos.ui import testing as t
    mpos.wait_for_render(iterations=24)
    t._ensure_touch_indev()
    # Start on the logo, including over the hidden close button.
    t._touch_x, t._touch_y = (w - 24, 24) if w >= 320 else (w // 2, h // 2)
    t._touch_pressed = True
    t._touch_indev.read()

    assert a.intro.panel is None and g.state == FLYING and a.held
    assert a.start_audio and not started
    mpos.wait_for_render(iterations=6)
    assert a.held and g.elapsed > 0 and started == ["music", "flap"]
    t._touch_pressed = False
    t._touch_indev.read()
    assert not a.held
    a.audio.stop()
    started.clear()
    g.ready()
    a.draw()
    print("SPLASH TAKEOFF OK")
else:
    mpos.wait_for_render(iterations=50)
mpos.wait_for_render(iterations=35)
assert a.intro.panel is None
assert g.state == READY and a.timer is not None
assert lv.screen_active() == a.screen
assert a.version.get_text() == "v" + mpos.AppManager.get(APP).version
assert not a.version.has_flag(lv.obj.FLAG.HIDDEN)
assert gestures.system_gestures_enabled
assert gestures.back_rect.has_flag(lv.obj.FLAG.CLICKABLE)
assert gestures.top_rect.has_flag(lv.obj.FLAG.CLICKABLE)
cached = set(a.art.cache)
assert "bonus" in cached and all(d in cached for d in "0123456789")
if (w, h) in ((240, 320), (320, 240), (800, 480)):
    assert a.sky.zoom == 256 and a.crate_scale == 1 / a.unit


def snap(name):
    mpos.wait_for_render(iterations=2)
    mpos.capture_screenshot("%dx%d-%s.raw" % (w, h, name))
    gc.collect()
    print(name, gc.mem_alloc() - start, g.state, g.cleared, g.bolts)


def click(x=w // 2, y=h // 2):
    mpos.simulate_click(x, y, 0)


if sys.argv[3] == "reload":
    assert a.best >= 26
    assert a.mode == "off" and not started

    def no_device(rate):
        raise OSError("No speaker")

    mpos.AudioManager.open_pcm = staticmethod(no_device)
    click(12, 12)
    assert a.mode == "all"
    click(w // 2, round(104 * h / 160))
    mpos.wait_for_render(iterations=6)
    assert a.audio.failed and not a.audio.sink
    assert a.audio.timer is None and g.state == FLYING and g.elapsed > 0
    mpos.simulate_drag(2, h // 2, w // 2, h // 2, steps=4, step_delay_ms=5)
    assert g.state == PAUSED
    print("EDGE BACK OK")
    # Keep the isolated emulator independent of device-specific drawer
    # contents. Exercise the real edge recogniser and its open request.
    open_drawer = gestures.topmenu.open_drawer

    def mark_drawer_open():
        gestures.topmenu.drawer_open = True

    gestures.topmenu.open_drawer = mark_drawer_open
    click()
    mpos.simulate_drag(w // 2, 2, w // 2, h // 2, steps=4, step_delay_ms=5)
    mpos.wait_for_render(iterations=3)
    assert gestures.topmenu.drawer_open and g.state == PAUSED
    gestures.topmenu.drawer_open = False
    gestures.topmenu.open_drawer = open_drawer
    print("EDGE DRAWER OK")
    time.sleep_ms(310)
    click(round(a.exit_x * a.unit), round(103 * a.unit))
    assert a.timer is None
    print("RELOAD OK", a.best)
else:
    assert a.best == 0
    assert a.mode == "all" and not started
    snap("start")
    for mode in ("effects", "off", "all"):
        click(12, 12)
        assert a.mode == mode and g.state == READY
        assert mpos.SharedPreferences(APP).get_string("sound") == mode
    # Exercise the actual illustrated button and monitor the first
    # timer-driven frame, rather than only tapping the middle of the screen.
    before_y = g.y
    before_x = g.gates[0][0]
    click(w // 2, round(104 * h / 160))
    assert g.state == FLYING and a.button.name is None
    assert a.version.has_flag(lv.obj.FLAG.HIDDEN)
    mpos.wait_for_render(iterations=6)
    assert g.elapsed > 0 and g.y < before_y and g.gates[0][0] < before_x
    print("TAKEOFF OK", w // 2, round(104 * h / 160), g.elapsed)
    print("LIVE", started, len(opened), a.audio.failed, opened[-1].chunks)
    assert started == ["music", "flap"] and opened[-1].chunks and opened[-1].nonzero
    assert a.audio.music and not a.audio.failed
    click(w - 60, 30)
    assert g.state == PAUSED
    assert not opened[-1].active and a.audio.timer is None
    frozen = g.elapsed
    click(w - 12, 12)
    assert g.state == PAUSED and a.timer is not None
    mpos.wait_for_render(iterations=5)
    assert g.elapsed == frozen
    click(12, 12)
    assert a.mode == "effects" and g.state == PAUSED
    click()
    assert g.state == FLYING
    assert a.audio.music is None
    click()
    assert a.audio.fx and started[-1] == "flap"
    mpos.wait_for_render(iterations=3)
    assert opened[-1].nonzero and not a.audio.failed
    a.onPause(a.screen)
    assert not opened[-1].active
    assert g.state == PAUSED and a.timer is None
    a.onResume(a.screen)
    assert a.timer is not None
    click()
    assert g.state == FLYING
    # Fixed-step replay. The real timer and touch paths are tested above.
    a.timer.pause()
    assert g.resume_ms and a.mode == "effects"
    click(12, 12)
    assert -LIFT <= g.vy <= 0 and g.flap_until > g.elapsed and g.resume_ms == 0 and a.mode == "effects"
    assert mpos.SharedPreferences(APP).get_string("sound") == "effects"
    click(w - 60, 30)
    assert g.state == PAUSED
    click(12, 12)
    assert a.mode == "off" and g.state == PAUSED
    muted = len(started)
    click()
    click()
    assert len(started) == muted
    click(w - 60, 30)
    click(12, 12)
    assert a.mode == "all" and g.state == PAUSED
    g.seed = 6
    g.ready()
    click()
    a.tick(None)  # The live timer is paused for this replay.
    frames = 0
    looped = False
    pos = 0
    captures = ["day", "dusk", "night"]
    last_snap = 0
    fades = set()
    while g.cleared < 13:
        current = min((gate for gate in g.gates if not gate[4]), key=lambda gate: gate[0])
        if (g.takeoff and g.elapsed >= HOVER_AT) or (g.vy >= 0 and g.y >= current[1] + 6):
            g.tap()
        a.advance(20)
        if a.sky_phase % 48:
            assert a.sky_overlay.name == a.skies[(a.sky_phase // 48 + 1) % 3]
            fades.add(a.sky_phase)
            if a.sky_phase in (24, 72) and w == 800 and a.sky_phase != last_snap:
                last_snap = a.sky_phase
                snap("fade%d" % last_snap)
        else:
            assert a.sky_overlay.name is None
        # Simulate one 16 ms audio block per step, including an end-of-file wrap.
        a.audio._write()
        looped |= a.audio.music.tell() < pos
        pos = a.audio.music.tell()
        frames += 1
        assert g.state == FLYING and frames < 1300
        if g.cleared in (1, 7, 12) and (g.cleared // 6) == 3 - len(captures):
            if not current[4] and (current[0] - g.x) / g.spacing <= 0.37:
                snap(captures.pop(0))
    assert g.score == 26 and not captures and looped
    assert len(fades) >= 90
    assert set(a.art.cache) == cached
    print("GRAPHICS OK", a.sky.zoom, a.obstacles[0][0].zoom)
    assert started.count("point") == 13 and started.count("pickup") == 13
    assert a.best == 0 and mpos.SharedPreferences(APP).get_int("best", 0) == 0
    click(w - 12, 12)
    assert g.state == PAUSED
    snap("pause")
    click()
    while g.state == FLYING:
        a.advance(20)
    a.draw()
    assert g.state == OVER and a.best >= 26
    assert mpos.SharedPreferences(APP).get_int("best", 0) == a.best
    assert started.count("crash") == 1 and a.audio.music is None
    snap("over")
    assert opened[-1].nonzero and not a.audio.failed
    click()
    assert g.state == OVER
    click(w - 12, 12)
    assert a.timer is not None
    old_sink = opened[-1]
    time.sleep_ms(370)
    click()
    assert g.state == FLYING and not old_sink.active
    assert started[-2:] == ["music", "flap"] and a.audio.music
    assert not a.held
    for _ in range(15):
        a.advance(100)
    assert g.state == FLYING and g.takeoff and g.elapsed == HOVER_AT
    assert not a.hint.has_flag(lv.obj.FLAG.HIDDEN)
    snap("flap")
    click()
    assert not g.takeoff
    a.advance(20)
    assert a.hint.has_flag(lv.obj.FLAG.HIDDEN)
    while g.state == FLYING:
        a.advance(20)
    assert g.state == OVER and started.count("crash") == 2
    for _ in range(64):
        if not a.audio.fx:
            break
        a.audio._write()
    assert not a.audio.fx and a.audio.timer
    time.sleep_ms(160)
    a.audio._pump(a.audio.timer)
    assert not a.audio.timer and not a.audio.failed and not opened[-1].active
    click(12, 12)
    click(12, 12)
    assert a.mode == "off" and g.state == OVER
    muted = len(started)
    time.sleep_ms(370)
    click()
    assert g.state == FLYING and g.score == 0 and g.cleared == 0
    from mpos.ui import testing as t
    t._touch_x, t._touch_y = w // 2, h // 2
    t._touch_pressed = True
    t._touch_indev.read()
    assert a.held
    for _ in range(26):
        a.advance(100)
    assert g.cleared == 1 and g.state == FLYING
    for _ in range(35):
        a.advance(100)
    assert g.cleared == 3 and g.state == FLYING
    snap("hold-three")
    t._touch_pressed = False
    t._touch_indev.read()
    assert not a.held
    while g.state == FLYING:
        a.advance(20)
    a.draw()
    assert mpos.SharedPreferences(APP).get_int("best", 0) == a.best
    assert len(started) == muted
    time.sleep_ms(370)
    for frame in range(245):
        if frame % 40 == 0:
            click()
        a.advance(25)
    assert g.cleared == 3 and g.state == FLYING
    snap("tap-three")
    while g.state == FLYING:
        a.advance(20)
    time.sleep_ms(370)
    click(round(a.exit_x * a.unit), round(103 * a.unit))
    assert a.timer is None
    assert not any(s.active for s in opened)
    print(
        "AUDIO OK",
        len(opened),
        sum(s.chunks for s in opened),
        started.count("pickup"),
        started.count("point"),
        started.count("crash"),
    )
    print("FLIGHT OK", frames, a.best)
print("VERIFIED")
