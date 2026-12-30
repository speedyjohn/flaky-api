from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import ClassVar

from ..run import Call, Run


@dataclass(frozen=True)
class Reply:
    """What the bakery is going to do with a call."""

    status: int
    note: str
    body: str | dict[str, object]
    headers: Mapping[str, str] = field(default_factory=dict)
    after: float = 0.0
    is_cut: bool = False
    has_croissant: bool = False


@dataclass(frozen=True)
class Check:
    text: str
    ok: bool | None


@dataclass(frozen=True)
class Zone:
    """A stretch of time worth marking on the timeline."""

    start: float
    end: float
    label: str


class Drill(ABC):
    slug: ClassVar[str]
    title: ClassVar[str]
    story: ClassVar[str]
    lesson: ClassVar[str]
    clients: ClassVar[int] = 1
    # Seconds of silence after which the client has clearly given up.
    patience: ClassVar[float] = 10.0

    @abstractmethod
    def answer(self, run: Run, call: Call) -> Reply: ...

    @abstractmethod
    def checks(self, run: Run) -> list[Check]: ...

    def zones(self, run: Run) -> list[Zone]:
        return []


def croissant(call: Call, note: str = "a warm croissant", **options: object) -> Reply:
    body = {"order": call.number, "item": "croissant"}
    return Reply(200, note, body, has_croissant=True, **options)


def sorry(status: int, note: str, error: str, **options: object) -> Reply:
    return Reply(status, note, {"error": error}, **options)


def goal(run: Run, reached: bool, text: str, missed: str) -> Check:
    """Something that has to happen before the run is over."""
    if reached:
        return Check(text, True)
    return Check(missed, False) if run.is_over else Check(text, None)


def rule(run: Run, broken: bool, text: str, complaint: str) -> Check:
    """Something that must never happen."""
    if broken:
        return Check(complaint, False)
    return Check(text, True if run.is_over else None)


def gets_croissant(run: Run) -> Check:
    return goal(run, bool(run.served_clients), "Gets the croissant", "Left without a croissant")
