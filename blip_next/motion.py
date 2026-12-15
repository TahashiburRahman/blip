"""Horizontal cloud travel in screen pixels and normalized secondary pose channels."""

from dataclasses import dataclass
from math import copysign, expm1, sin, sqrt, tau


@dataclass(frozen=True)
class Frame:
    x: int
    direction: int
    speed: float
    lean: float
    scarf: float
    bob: float
    phase: float


def _ease(value, goal, dt, delay):
    return value + (goal - value) * -expm1(-dt / delay)


class Motion:
    """Keep subpixel position internally; accept integer window moves or drags."""

    def __init__(self):
        self.direction = 1
        self._time = None
        self._x = 0.0
        self._mode = None
        self._rest()

    def _rest(self):
        self._velocity = self._lean = self._scarf = self._bob = self._phase = 0.0

    def step(self, now, x, max_x, mode, target=None, *, pacing=1.0):
        """Pass monotonic seconds and the current window's left edge.

        Follow targets are desired left edges, before applying the comfort radius.
        Pass None when the cursor is out of range. Other modes hold the pet still.
        """
        limit = max(0, int(max_x))
        x = min(limit, max(0, round(x)))
        elapsed = 0 if self._time is None else now - self._time
        self._time = now
        if x != round(self._x) or self._x > limit or mode != self._mode:
            self._x = float(x)
            self._rest()
            elapsed = 0
        self._mode = mode
        if not limit or mode not in ("Roam", "Follow cursor"):
            self._rest()
            return Frame(x, self.direction, 0, 0, 0, 0, 0)

        following = mode == "Follow cursor"
        cruise = 82 if following else 42
        # Never replay a suspended desktop. Small substeps make turning independent
        # of how often Tk redraws the sprite.
        remaining = min(0.15, max(0, elapsed)) * pacing
        while remaining > 0:
            dt = min(remaining, 1 / 120)
            remaining -= dt
            if following:
                delta = 0 if target is None else target - self._x
                goal = self._x + copysign(max(0, abs(delta) - 30), delta)
                goal = min(limit, max(0, goal))
                if goal != self._x:
                    self.direction = 1 if goal > self._x else -1
            else:
                if self._x <= 0 or self._x >= limit:
                    self.direction = 1 if self._x <= 0 else -1
                goal = limit if self.direction > 0 else 0

            distance = goal - self._x
            accel = 330 if following else 105
            # Brake over the stopping distance; never coast in the wrong direction
            # after a cursor reversal, and never reflect past the desktop edge.
            desired = copysign(min(cruise, sqrt(2 * accel * abs(distance))), distance)
            if self._velocity * distance <= 0:
                self._velocity = 0
            change = max(-accel * dt, min(accel * dt, desired - self._velocity))
            self._velocity += change
            travel = self._velocity * dt
            if abs(travel) >= abs(distance):
                self._x = goal
                self._velocity = 0
            else:
                self._x += travel

            signed = self._velocity / cruise
            self._phase = (self._phase + dt * tau * abs(signed) * 0.78) % tau
            self._lean = _ease(self._lean, signed, dt, 0.12)
            flutter = 0.22 * sin(2 * self._phase) * abs(signed)
            self._scarf = _ease(self._scarf, -0.78 * self._lean + flutter, dt, 0.24)
            self._bob = _ease(self._bob, sin(self._phase) * abs(signed), dt, 0.085)

        return Frame(
            round(self._x),
            self.direction,
            abs(self._velocity) / cruise,
            self._lean,
            self._scarf,
            self._bob,
            self._phase,
        )
