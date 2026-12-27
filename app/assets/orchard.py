"""One-touch flight simulation. Distances use a 160-unit high playfield."""

READY = 0
FLYING = 1
PAUSED = 2
OVER = 3
GROUND = 152
# Five equal steps per 25 ms redraw. A 10 ms step caused the renderer
# to alternate between 20 and 30 ms of motion at a steady cadence.
TICK = 5
LIFT = 32
CLIMB = 28
FLAP_MS = 140
MAX_FALL = 29
WING_BEAT = 450
HOVER_AT = 885  # End of the first tap's arc, back at gate height.


class Flight:
    def __init__(self, width, seed=1):
        self.width = width
        self.scale = min(1.0, width / 153)
        self.x = width * 0.26
        # Preserve travel time between the end of one crate and the start
        # of the next, even on a square display with a full-size pig.
        self.spacing = min(101, max(74, 90 * self.scale, width * 0.42))
        self.seed = seed
        self.gates = []
        self.ready()

    def ready(self):
        self.state = READY
        self.takeoff = False
        self.resume_ms = 0
        self.score = self.cleared = self.bolts = self.flash = self.elapsed = self.carry = 0
        self.y, self.vy = 76.0, 0
        self.gates.clear()
        # Each entry tracks centre, half-gap, bonus taken, gate cleared.
        start = self.x + self.spacing * 1.22
        for i in range(int(self.width / self.spacing) + 2):
            gate = [start + self.spacing * i, 76, 46, False, False]
            if i:
                self._next(gate, self.gates[-1][1])
            self.gates.append(gate)

    def _next(self, gate, previous):
        self.seed = (self.seed * 109 + 89) % 65521
        # Leave a broad, mostly level path while the player learns the controls.
        half_gap = max(30, 44 - self.cleared // 2)
        shift = min(24, 6 + self.cleared)
        target = 50 + self.seed % 53
        gate[1] = max(previous - shift, min(previous + shift, target))
        gate[2] = half_gap
        gate[3] = gate[4] = False

    def tap(self):
        if self.state == PAUSED:
            self.state = FLYING
            self.resume_ms = 600
            return
        self.resume_ms = 0
        if self.state == OVER:
            self.ready()
        self.takeoff = self.state == READY
        self.state = FLYING
        self.vy = min(0, self.vy)
        self.flap_until = self.elapsed + FLAP_MS
        self.beat_at = self.elapsed + WING_BEAT

    def sky_step(self):
        # Hold for four gaps and fade for two. Use the actual distance to
        # the next scoring line, so changing speed or pausing stays smooth.
        step = (self.cleared // 6) % 3 * 48
        gap = self.cleared % 6
        if gap < 4:
            return step
        gate = self.gates[self.cleared % len(self.gates)]
        remaining = (gate[0] - self.x + 21 * self.scale) / self.spacing
        return step + 24 * (gap - 4) + min(23, max(0, int(24 * (1 - remaining))))

    def pause(self):
        if self.state == FLYING:
            self.state = PAUSED

    def advance(self, ms, held=False):
        # Substep slow frames so collisions are never skipped. Don't replay
        # seconds of unobserved action if the OS stalled a callback.
        if self.state != FLYING:
            return
        dt = max(0, min(ms, 100))
        if self.resume_ms:
            grace = min(dt, self.resume_ms)
            self.resume_ms -= grace
            dt -= grace
        repeated = False
        self.carry += dt
        while self.carry >= TICK and self.state == FLYING:
            if held and self.elapsed >= self.beat_at:
                self.beat_at += WING_BEAT
                repeated = True
            # After the first arc, wait at gate height for another flap.
            # Discard elapsed time while hovering so resuming never jumps.
            if self.takeoff and self.elapsed >= HOVER_AT:
                self.carry = 0
                self.vy = 0
                break
            self.carry -= TICK
            self._step(held)
        return repeated

    def _step(self, held):
        self.elapsed += TICK
        self.flash = max(0, self.flash - TICK)
        flapping = self.elapsed <= self.flap_until
        if held and not flapping:
            self.takeoff = False
        if flapping or held:
            lift = LIFT if flapping else CLIMB
            if self.cleared < 7 and self.y >= 50:
                lift = min(lift, max(0, (self.cleared - 2) * 7, (self.y - 54) * 4))
            self.vy = max(-lift, self.vy - 2)
        else:
            self.vy = min(MAX_FALL, self.vy + 0.5)
        self.y += self.vy * 0.005
        ry = self.scale * 7
        if self.y < ry:
            self.y, self.vy = ry, 0
        if self.y > GROUND - ry:
            self.state = OVER
            return
        travel = self.spacing * 0.5 / max(119, 169 - self.cleared * 2)
        # Recycle in fixed slots so the view keeps the same LVGL objects.
        for gate in self.gates:
            gate[0] -= travel
            if gate[0] < -18:
                last = max(self.gates, key=lambda g: g[0])
                gate[0] += self.spacing * len(self.gates)
                self._next(gate, last[1])
            dx = gate[0] - self.x
            dy = abs(self.y - gate[1])
            # Wings, ears and feet can graze a crate.
            if abs(dx) < 21 * self.scale and dy + ry > gate[2]:
                self.state = OVER
                return
            if not gate[3] and abs(dx) <= 10 * self.scale and dy < 11 * self.scale:
                gate[3] = True
                self.bolts += 1
                self.score += 1
                self.flash = 320
            if not gate[4] and dx < -21 * self.scale:
                self.cleared += 1
                self.score += 1
                gate[4] = True
