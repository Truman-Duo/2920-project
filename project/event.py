from dataclasses import dataclass
from enum import IntEnum


class EventType(IntEnum):
    # Lower values sort first in min-heap: completions before arrivals at same time
    JOB_COMPLETION = 0
    JOB_ARRIVAL = 1
    RR_TIME_SLICE = 2


@dataclass
class Event:
    time: float
    event_type: EventType
    job_id: int
    core_id: int = -1  # -1 for arrival / non-core events
