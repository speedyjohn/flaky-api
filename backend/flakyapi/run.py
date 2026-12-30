"""What one client did to one drill. All times are seconds since its first call."""

import time
from dataclasses import dataclass, field

MAX_CALLS = 300


@dataclass
class Call:
    number: int
    client: str
    key: str | None
    arrived: float
    left: float | None = None
    status: int | None = None
    note: str = ""
    hung_up: bool = False
    booked: bool = False
    served: bool = False
    come_back_at: float | None = None


@dataclass
class Run:
    calls: list[Call] = field(default_factory=list)
    is_flooded: bool = False
    is_over: bool = False
    began: float = field(default_factory=time.monotonic)
    last_seen: float = 0.0

    @property
    def clock(self) -> float:
        return time.monotonic() - self.began

    def arrive(self, client: str, key: str | None) -> Call | None:
        """Writes a call down, or returns None when there were far too many."""
        if not self.calls:
            self.began = time.monotonic()
        self.last_seen = self.clock
        if len(self.calls) >= MAX_CALLS:
            self.is_flooded = True
            return None
        for other in self.calls:
            # A proxy may hide that a client hung up, but nobody calls again while still on the line.
            if other.client == client and other.left is None:
                other.left, other.hung_up = self.last_seen, True
        call = Call(len(self.calls) + 1, client, key, self.last_seen)
        self.calls.append(call)
        return call

    @property
    def served_clients(self) -> set[str]:
        return {call.client for call in self.calls if call.served}

    @property
    def booked(self) -> int:
        return sum(call.booked for call in self.calls)

    def quiet_since(self) -> float | None:
        """When the last call ended, or None while the bakery is still busy with one."""
        if not self.calls or any(call.left is None for call in self.calls):
            return None
        ends = [call.left for call in self.calls if call.left is not None]
        promised = [call.come_back_at for call in self.calls if call.come_back_at is not None]
        return max(self.last_seen, *ends, *promised)
