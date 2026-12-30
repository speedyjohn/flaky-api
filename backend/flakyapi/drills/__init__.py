from .base import Check, Drill, Reply, Zone
from .closed import Closed
from .crumbs import Crumbs
from .declined import Declined
from .hiccup import Hiccup
from .queue import Queue
from .rush import Rush
from .silence import Silence
from .twice import Twice

DRILLS: dict[str, Drill] = {
    drill.slug: drill
    for drill in (Hiccup(), Silence(), Declined(), Queue(), Closed(), Crumbs(), Twice(), Rush())
}

__all__ = ["DRILLS", "Check", "Drill", "Reply", "Zone"]
