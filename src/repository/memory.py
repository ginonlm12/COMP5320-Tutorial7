"""In-memory repository used for fast unit tests."""

from dataclasses import replace

from domain.models import ASSIGNED, Job, Technician


class InMemoryJobRepository:
    def __init__(self) -> None:
        self._jobs: dict[int, Job] = {}
        self._technicians: dict[int, Technician] = {}

    def add_job(self, job: Job) -> None:
        self._jobs[job.id] = replace(job)

    def add_technician(self, technician: Technician) -> None:
        self._technicians[technician.id] = replace(technician)

    def get_job(self, job_id: int) -> Job | None:
        job = self._jobs.get(job_id)
        return replace(job) if job else None

    def get_technician(self, technician_id: int) -> Technician | None:
        tech = self._technicians.get(technician_id)
        return replace(tech) if tech else None

    def update_assignee(self, job_id: int, technician_id: int) -> None:
        job = self._jobs.get(job_id)
        if job is None:
            raise KeyError(job_id)
        job.assignee_id = technician_id
        job.status = ASSIGNED
        self._technicians[technician_id].active_jobs += 1
