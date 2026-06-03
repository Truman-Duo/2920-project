from abc import ABC, abstractmethod
from collections import deque
import heapq


class Scheduler(ABC):
    """Pluggable scheduler interface. Subclass to implement scheduling policies."""

    @abstractmethod
    def add_job(self, job_id: int, arrival_time: float, cpu_burst: float) -> None:
        """Called when a job arrives."""
        ...

    @abstractmethod
    def next_job(self) -> int | None:
        """Return the next job_id to dispatch, or None if queue empty."""
        ...

    @abstractmethod
    def has_jobs(self) -> bool:
        """Return True if the ready queue is non-empty."""
        ...


class FcfsScheduler(Scheduler):
    """First-Come, First-Served scheduler using a FIFO queue."""

    def __init__(self):
        self._queue: deque[int] = deque()

    def add_job(self, job_id: int, arrival_time: float, cpu_burst: float) -> None:
        self._queue.append(job_id)

    def next_job(self) -> int | None:
        return self._queue.popleft() if self._queue else None

    def has_jobs(self) -> bool:
        return len(self._queue) > 0


class SjfScheduler(Scheduler):
    """Non-preemptive Shortest Job First — min-heap ordered by cpu_burst."""

    def __init__(self):
        self._counter = 0
        self._heap: list[tuple[float, int, int]] = []

    def add_job(self, job_id: int, arrival_time: float, cpu_burst: float) -> None:
        heapq.heappush(self._heap, (cpu_burst, self._counter, job_id))
        self._counter += 1

    def next_job(self) -> int | None:
        if self._heap:
            return heapq.heappop(self._heap)[2]
        return None

    def has_jobs(self) -> bool:
        return len(self._heap) > 0


class RrScheduler(Scheduler):
    """Round Robin — FIFO queue. Preemption is handled by the Simulator."""

    def __init__(self):
        self._queue: deque[int] = deque()

    def add_job(self, job_id: int, arrival_time: float, cpu_burst: float) -> None:
        self._queue.append(job_id)

    def next_job(self) -> int | None:
        return self._queue.popleft() if self._queue else None

    def has_jobs(self) -> bool:
        return len(self._queue) > 0
