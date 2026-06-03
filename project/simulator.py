import heapq
from pathlib import Path

import pandas as pd

from event import Event, EventType
from job import Job
from scheduler import Scheduler


class Simulator:
    def __init__(self, scheduler: Scheduler, num_cores: int = 4, time_slice: float | None = None):
        self.scheduler = scheduler
        self.num_cores = num_cores
        self.time_slice = time_slice  # None = non-preemptive; float = RR quantum

        self._jobs: dict[int, Job] = {}
        self._event_queue: list[tuple[float, int, int, Event]] = []
        self._event_counter = 0
        self._cores: list[int | None] = [None] * num_cores  # None=idle, else job_id
        self._completed_count = 0
        self._total_events_processed = 0

    def load_workload(self, csv_path: Path) -> None:
        df = pd.read_csv(csv_path)
        for _, row in df.iterrows():
            job = Job(
                job_id=int(row["job_id"]),
                arrival_time=float(row["arrival_time"]),
                cpu_burst=float(row["cpu_burst"]),
            )
            self._jobs[job.job_id] = job
            self._push_event(Event(job.arrival_time, EventType.JOB_ARRIVAL, job.job_id, -1))

    def _push_event(self, event: Event) -> None:
        heapq.heappush(
            self._event_queue,
            (event.time, int(event.event_type), self._event_counter, event),
        )
        self._event_counter += 1

    def _pop_event(self) -> Event:
        return heapq.heappop(self._event_queue)[3]

    def _find_idle_core(self) -> int | None:
        for i in range(self.num_cores):
            if self._cores[i] is None:
                return i
        return None

    def _dispatch(self, current_time: float) -> None:
        while True:
            core = self._find_idle_core()
            if core is None:
                return
            job_id = self.scheduler.next_job()
            if job_id is None:
                return

            job = self._jobs[job_id]
            if job.start_time is None:
                job.start_time = current_time

            self._cores[core] = job_id

            if self.time_slice is not None and job.remaining_time > self.time_slice:
                self._push_event(
                    Event(
                        current_time + self.time_slice,
                        EventType.RR_TIME_SLICE,
                        job.job_id,
                        core,
                    )
                )
            else:
                self._push_event(
                    Event(
                        current_time + job.remaining_time,
                        EventType.JOB_COMPLETION,
                        job.job_id,
                        core,
                    )
                )

    def run(self) -> dict:
        while self._event_queue:
            event = self._pop_event()
            current_time = event.time
            self._total_events_processed += 1

            if event.event_type == EventType.JOB_ARRIVAL:
                job = self._jobs[event.job_id]
                self.scheduler.add_job(job.job_id, job.arrival_time, job.cpu_burst)
                self._dispatch(current_time)

            elif event.event_type == EventType.JOB_COMPLETION:
                self._cores[event.core_id] = None
                job = self._jobs[event.job_id]
                job.completion_time = current_time
                self._completed_count += 1
                self._dispatch(current_time)

                if self._completed_count % 10000 == 0:
                    print(f"  Completed {self._completed_count} jobs, "
                          f"current time = {current_time:.0f}s, "
                          f"queue size = {len(self._event_queue)}")

            elif event.event_type == EventType.RR_TIME_SLICE:
                core = event.core_id
                job = self._jobs[event.job_id]

                job.remaining_time -= self.time_slice

                self._cores[core] = None

                self.scheduler.add_job(job.job_id, job.arrival_time, job.remaining_time)

                self._dispatch(current_time)

        return self._build_results()

    def _build_results(self) -> dict:
        completed = [j for j in self._jobs.values() if j.completion_time is not None]
        n = len(completed)

        # waiting_time = completion - arrival - cpu_burst
        # Works for both preemptive (RR) and non-preemptive (FCFS, SJF).
        waiting_times = [
            j.completion_time - j.arrival_time - j.cpu_burst for j in completed
        ]
        total_wait = sum(waiting_times)

        arrival_min = min(j.arrival_time for j in completed)
        completion_max = max(j.completion_time for j in completed)
        total_time = completion_max - arrival_min

        total_busy = sum(j.cpu_burst for j in completed)

        return {
            "jobs": completed,
            "avg_waiting_time": total_wait / n if n > 0 else 0.0,
            "total_waiting_time": total_wait,
            "max_waiting_time": max(waiting_times) if waiting_times else 0.0,
            "std_waiting_time": float(
                (sum((w - total_wait / n) ** 2 for w in waiting_times) / n) ** 0.5
            ) if n > 0 else 0.0,
            "completed_jobs": n,
            "total_simulation_time": total_time,
            "cpu_utilization": total_busy / (self.num_cores * max(total_time, 1e-9)),
        }
