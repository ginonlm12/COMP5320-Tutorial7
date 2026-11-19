"""Domain objects for the Field Repair Tracker."""

from dataclasses import dataclass

UNASSIGNED = "UNASSIGNED"
ASSIGNED = "ASSIGNED"

MANAGER = "manager"
STAFF = "staff"


@dataclass
class Job:
    id: int
    title: str
    status: str = UNASSIGNED
    assignee_id: int | None = None


@dataclass
class Technician:
    id: int
    name: str
    available: bool = True
    active_jobs: int = 0


@dataclass(frozen=True)
class Caller:
    user_id: int
    role: str
