"""The dictation shortcut: hold to talk, or tap to start and tap again to stop.

Same rule as the GNOME extension: pressing the shortcut while idle starts a
dictation. If it was held for at least `hold_threshold` seconds, releasing it
stops the dictation (push to talk). A quicker tap leaves it recording until
the shortcut is pressed again.
"""

from __future__ import annotations

from enum import Enum

HOLD_THRESHOLD = 0.35
"""Seconds after which the shortcut counts as held."""


class Action(Enum):
    NONE = "none"
    START = "start"
    STOP = "stop"


class PushToTalk:
    def __init__(self, hold_threshold: float = HOLD_THRESHOLD) -> None:
        self.hold_threshold = hold_threshold
        self.recording = False
        self._pressed_at: float | None = None

    def press(self, now: float) -> Action:
        """The shortcut went down at time `now` (seconds, monotonic)."""
        if self.recording:
            self.recording = False
            self._pressed_at = None
            return Action.STOP
        self.recording = True
        self._pressed_at = now
        return Action.START

    def release(self, now: float) -> Action:
        """The shortcut went up at time `now`."""
        pressed_at, self._pressed_at = self._pressed_at, None
        if pressed_at is None or not self.recording:
            return Action.NONE
        if now - pressed_at >= self.hold_threshold:
            self.recording = False
            return Action.STOP
        return Action.NONE

    def cancel(self) -> None:
        """Forget the current dictation, e.g. after an error."""
        self.recording = False
        self._pressed_at = None
