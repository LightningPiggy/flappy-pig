"""One-touch flight simulation. Distances use a 160-unit high playfield."""

READY = 0
FLYING = 1
PAUSED = 2
OVER = 3
GROUND = 152
# Five equal steps per 25 ms redraw. A 10 ms step caused the renderer
# to alternate between 20 and 30 ms of motion at a steady cadence.
TICK = 5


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
        self.resume_ms = 0
        self.score = self.cleared = self.bolts = self.flash = self.elapsed = self.carry = 0
        self.y, self.vy = 76.0, 0
        self.gates.clear()
        # Each entry tracks centre, half-gap, bonus taken, gate cleared.
        start = self.x + self.spacing * 1.22
        for i in range(int(self.width / self.spacing) + 2):
            gate = [start + self.spacing * i, 76, 35, False, False]
            if i:
                self._next(gate, self.gates[-1][1])
            self.gates.append(gate)

    def _next(self, gate, previous):
        self.seed = (self.seed * 109 + 89) % 65521
        target = 47 + self.seed % 60
        gate[1] = max(previous - 33, min(previous + 33, target))
        gate[2] = max(26, 34 - self.cleared // 2)
        gate[3] = gate[4] = False

    def tap(self):
        if self.state == PAUSED:
            self.state = FLYING
            self.resume_ms = 600
            return
        self.resume_ms = 0
        if self.state == OVER:
            self.ready()
        self.state = FLYING
        self.vy = -118

    def pause(self):
        if self.state == FLYING:
            self.state = PAUSED

    def advance(self, ms):
        # Substep slow frames so collisions are never skipped. Don't replay
        # seconds of unobserved action if the OS stalled a callback.
        if self.state != FLYING:
            return
        dt = max(0, min(ms, 100))
        if self.resume_ms:
            held = min(dt, self.resume_ms)
            self.resume_ms -= held
            dt -= held
        self.carry += dt
        while self.carry >= TICK and self.state == FLYING:
            self.carry -= TICK
            self._step()

    def _step(self):
        self.elapsed += TICK
        self.flash = max(0, self.flash - TICK)
        self.vy = min(190, self.vy + 2)
        self.y += self.vy * 0.005
        ry = self.scale * 7
        if self.y < ry or self.y > GROUND - ry:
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
