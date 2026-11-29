"""An ordered list of cues with a 'standby' position."""

from typing import Iterable, Iterator

from src.cues.cue import Cue


class CueList:
    """Holds cues in order and tracks which one fires next (the standby cue)."""

    def __init__(self, cues: Iterable[Cue]) -> None:
        self._cues = list(cues)
        self._standby = 0

    def __iter__(self) -> Iterator[Cue]:
        return iter(self._cues)

    def __len__(self) -> int:
        return len(self._cues)

    @property
    def standby_index(self) -> int:
        return self._standby

    def load_all(self) -> None:
        for cue in self._cues:
            cue.load()

    def go(self) -> Cue | None:
        """Fire the standby cue and move standby to the next one.

        Returns the fired cue, or None if the end of the list was reached.
        """
        if self._standby >= len(self._cues):
            return None
        cue = self._cues[self._standby]
        cue.start()
        self._standby += 1
        return cue

    def skip(self) -> None:
        """Move standby forward one cue without firing anything."""
        self._standby = min(len(self._cues), self._standby + 1)

    def back(self) -> None:
        """Move standby back one cue. Does not stop anything that is playing."""
        self._standby = max(0, self._standby - 1)

    def stop_all(self) -> None:
        for cue in self._cues:
            cue.stop()
