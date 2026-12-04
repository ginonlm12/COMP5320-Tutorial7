"""Tutorial 7: hand-written tests (HUMAN-ONLY).

Instructions:
1. Study the worked example, then complete the four TODOs yourself. Do NOT ask the AI to write or
   improve them.
2. Keep the `# HAND-WRITTEN: <what this test targets>` comment above every test you write. Name the
   bug, mutant or rule it targets (for example `# HAND-WRITTEN: kills mutant #17`).
3. Remove each `self.skipTest("TODO ...")` when you implement that test.

Run: uv run pytest tests/test_hand_written.py -v
"""

import unittest
from unittest.mock import MagicMock

from domain.errors import ConflictError
from domain.models import MANAGER, Caller, Job, Technician
from repository.memory import InMemoryJobRepository
from service.job_service import AssignJobService


class TestAssignJobService(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = InMemoryJobRepository()
        self.notifier = MagicMock()
        self.service = AssignJobService(self.repo, self.notifier)
        self.manager = Caller(user_id=1, role=MANAGER)

    def test_assign_succeeds_and_notifies_once(self) -> None:
        """WORKED EXAMPLE: a free technician gets the job and is notified exactly once."""
        # Arrange
        self.repo.add_job(Job(id=10, title="Fix boiler"))
        self.repo.add_technician(Technician(id=7, name="Lan", active_jobs=0))

        # Act
        result = self.service.assign(10, 7, self.manager)

        # Assert
        self.assertEqual(result.status, "ASSIGNED")
        self.assertEqual(result.assignee_id, 7)
        self.notifier.send.assert_called_once_with(7, "Job 10 assigned")

    def test_rejects_technician_with_exactly_three_active_jobs(self) -> None:
        """TODO 1: the boundary. A technician with exactly 3 active jobs is rejected with 409."""
        self.skipTest("TODO 1: Arrange a technician with 3 active jobs, Act, Assert ConflictError")

    def test_urgent_job_limit_is_four_active_jobs(self) -> None:
        """TODO 2: a rule the AI prompt never mentioned. Read the service: what limit applies to an URGENT job?"""
        self.skipTest("TODO 2: URGENT job with 3 active jobs is assigned; with 4 it is rejected (409)")

    def test_no_notification_when_technician_unavailable(self) -> None:
        """TODO 3: a failed assignment must not notify anyone."""
        self.skipTest("TODO 3: Arrange an unavailable technician, Act, Assert 409 and send() not called")

    def test_job_unchanged_when_assignment_fails(self) -> None:
        """TODO 4: a failed assignment must leave the job untouched."""
        self.skipTest("TODO 4: make the call fail, then Assert the job is still UNASSIGNED with no assignee")
