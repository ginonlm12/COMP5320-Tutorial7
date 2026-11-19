"""AssignJobService: assigns a repair job to a technician.

Rules (from the specification):
  caller is not a manager          -> 403
  job does not exist               -> 404
  technician does not exist        -> 409
  technician is not available      -> 409
  job is already assigned          -> 409
  technician has 3 active jobs     -> 409
  success                          -> save the assignment, then notify the technician once
"""

from domain.errors import ConflictError, ForbiddenError, NotFoundError
from domain.models import ASSIGNED, MANAGER, Caller, Job

MAX_ACTIVE_JOBS = 3


class AssignJobService:
    def __init__(self, repository, notifier) -> None:
        self._repository = repository
        self._notifier = notifier

    def assign(self, job_id: int, technician_id: int, caller: Caller) -> Job:
        if caller.role != MANAGER:
            raise ForbiddenError("Only managers can assign jobs")

        job = self._repository.get_job(job_id)
        if job is None:
            raise NotFoundError(f"Job {job_id} not found")

        technician = self._repository.get_technician(technician_id)
        if technician is None:
            raise ConflictError(f"Technician {technician_id} not found")
        if not technician.available:
            raise ConflictError(f"Technician {technician_id} is not available")
        if job.status == ASSIGNED:
            raise ConflictError(f"Job {job_id} is already assigned")
        if technician.active_jobs >= MAX_ACTIVE_JOBS:
            raise ConflictError(f"Technician {technician_id} has too many active jobs")

        self._repository.update_assignee(job_id, technician_id)
        self._notifier.send(technician_id, f"Job {job_id} assigned")
        return self._repository.get_job(job_id)
