from dataclasses import dataclass, field


@dataclass
class Job:
    job_id: int
    arrival_time: float
    cpu_burst: float
    start_time: float | None = None
    completion_time: float | None = None
    remaining_time: float | None = None

    def __post_init__(self):
        if self.remaining_time is None:
            self.remaining_time = self.cpu_burst
