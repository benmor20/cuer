"""Runs DMX effects and continuously sends the result to an output device.

DMX needs a steady stream of frames, so the engine keeps a background thread
that, many times a second, advances every running effect and sends the current
levels of all 512 channels.

If two effects want the same channel, the one started last wins (it takes that
channel over; the earlier effect carries on with whatever channels it has left).

Levels are floats from 0 (off) to 1 (full). The engine clamps every level it
stores, so an effect may stray outside that range without upsetting anything.
"""

import atexit
import sys
import threading
import time

from src.dmx.effects import Effect
from src.dmx.levels import Level, clamp, to_byte
from src.dmx.output import UNIVERSE_SIZE, DmxOutput


class EffectRun:
    """Handle to an effect that was started on a DmxEngine."""

    def __init__(self, engine: "DmxEngine", effect: Effect, started_at: float) -> None:
        self._engine = engine
        self._active = True
        self.effect = effect
        self.started_at = started_at
        self.channels = set(effect.channels)  # the channels this run still controls

    @property
    def is_running(self) -> bool:
        return self._active

    def cancel(self) -> None:
        """Stop the effect, leaving its channels at their current levels."""
        self._engine._cancel(self)


class DmxEngine:
    """One DMX universe (512 channels) and the output device that transmits it.

    refresh_rate: frames sent per second.
    blackout_on_stop: send all zeros when the engine stops, so the lights end in
        a known state rather than whatever the interface does when the stream ends.
    """

    def __init__(
        self, output: DmxOutput, refresh_rate: float = 40.0, blackout_on_stop: bool = True
    ) -> None:
        if refresh_rate <= 0:
            raise ValueError(f"refresh_rate must be > 0, got {refresh_rate}")
        self._output = output
        self._interval = 1.0 / refresh_rate
        self._blackout_on_stop = blackout_on_stop
        self._levels: list[Level] = [0.0] * UNIVERSE_SIZE  # index 0 is channel 1
        self._runs: list[EffectRun] = []
        self._owners: dict[int, EffectRun] = {}  # which run currently controls each channel
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_error: str | None = None
        atexit.register(self.stop)

    # --- lifecycle -------------------------------------------------------

    def start(self) -> None:
        """Open the output and begin sending frames. Safe to call more than once."""
        if self._thread is not None:
            return
        self._output.open()
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="dmx-output", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop sending (after a final blackout, if enabled) and close the output.

        Safe to call more than once. Also runs automatically when the program exits.
        """
        thread = self._thread
        if thread is None:
            return
        self._stop_event.set()
        thread.join()
        self._thread = None
        with self._lock:
            for run in list(self._runs):
                self._end(run)
            if self._blackout_on_stop:
                self._levels = [0.0] * UNIVERSE_SIZE
            frame = self._frame()
        self._send(frame)
        self._output.close()

    # --- running effects -------------------------------------------------

    def run(self, effect: Effect) -> EffectRun:
        """Start an effect. It takes over its channels from any earlier effect."""
        for channel in effect.channels:
            if not 1 <= channel <= UNIVERSE_SIZE:
                raise ValueError(f"DMX channel must be 1-{UNIVERSE_SIZE}, got {channel}")
        with self._lock:
            if self._thread is None:
                raise RuntimeError(
                    "The DMX engine is not running; call start() (loading a lighting cue does this)"
                )
            effect.begin({channel: self._levels[channel - 1] for channel in effect.channels})
            run = EffectRun(self, effect, time.monotonic())
            for channel in run.channels:
                previous = self._owners.get(channel)
                if previous is not None:
                    previous.channels.discard(channel)
                    if not previous.channels:
                        self._end(previous)
                self._owners[channel] = run
            self._runs.append(run)
            self._advance(run, run.started_at)  # apply the first step right away
            return run

    def level(self, channel: int) -> Level:
        """The current level (0 to 1) of a channel."""
        with self._lock:
            return self._levels[channel - 1]

    def _cancel(self, run: EffectRun) -> None:
        with self._lock:
            self._end(run)

    # --- internals (call with the lock held) -----------------------------

    def _advance(self, run: EffectRun, now: float) -> None:
        elapsed = now - run.started_at
        for channel, level in run.effect.levels_at(elapsed).items():
            if channel in run.channels:
                self._levels[channel - 1] = clamp(level)
        if run.effect.is_finished(elapsed):
            self._end(run)

    def _end(self, run: EffectRun) -> None:
        if not run._active:
            return
        run._active = False
        self._runs.remove(run)
        for channel in run.channels:
            if self._owners.get(channel) is run:
                del self._owners[channel]
        run.channels.clear()

    def _frame(self) -> bytes:
        return bytes(to_byte(level) for level in self._levels)

    # --- output thread ---------------------------------------------------

    def _loop(self) -> None:
        next_tick = time.monotonic()
        while not self._stop_event.is_set():
            with self._lock:
                now = time.monotonic()
                for run in list(self._runs):
                    self._advance(run, now)
                frame = self._frame()
            self._send(frame)
            next_tick += self._interval
            delay = next_tick - time.monotonic()
            if delay < 0:  # fell behind; don't try to catch up
                next_tick = time.monotonic()
                delay = 0.0
            self._stop_event.wait(delay)

    def _send(self, frame: bytes) -> None:
        print(frame[3])
        try:
            self._output.send(frame)
        except Exception as error:  # keep the show going; report each new problem once
            if str(error) != self._last_error:
                print(f"DMX output error: {error}", file=sys.stderr)
                self._last_error = str(error)
        else:
            self._last_error = None
