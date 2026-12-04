"""SQLite repository: the real persistence layer."""

import sqlite3

from domain.models import ASSIGNED, Job, Technician

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    assignee_id INTEGER,
    priority TEXT NOT NULL DEFAULT 'NORMAL'
);
CREATE TABLE IF NOT EXISTS technicians (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    available INTEGER NOT NULL,
    active_jobs INTEGER NOT NULL
);
"""


class SqliteJobRepository:
    def __init__(self, path: str) -> None:
        self._conn = sqlite3.connect(path, timeout=5)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    def add_job(self, job: Job) -> None:
        self._conn.execute(
            "INSERT INTO jobs (id, title, status, assignee_id, priority) VALUES (?, ?, ?, ?, ?)",
            (job.id, job.title, job.status, job.assignee_id, job.priority),
        )
        self._conn.commit()

    def add_technician(self, technician: Technician) -> None:
        self._conn.execute(
            "INSERT INTO technicians (id, name, available, active_jobs) VALUES (?, ?, ?, ?)",
            (technician.id, technician.name, int(technician.available), technician.active_jobs),
        )
        self._conn.commit()

    def get_job(self, job_id: int) -> Job | None:
        row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if row is None:
            return None
        return Job(row["id"], row["title"], row["status"], row["assignee_id"], row["priority"])

    def get_technician(self, technician_id: int) -> Technician | None:
        row = self._conn.execute(
            "SELECT * FROM technicians WHERE id = ?", (technician_id,)
        ).fetchone()
        if row is None:
            return None
        return Technician(row["id"], row["name"], bool(row["available"]), row["active_jobs"])

    def update_assignee(self, job_id: int, technician_id: int) -> None:
        cur = self._conn.execute(
            "UPDATE jobs SET assignee_id = ?, status = ? WHERE id = ?",
            (technician_id, ASSIGNED, job_id),
        )
        if cur.rowcount == 0:
            raise KeyError(job_id)
        self._conn.execute(
            "UPDATE technicians SET active_jobs = active_jobs + 1 WHERE id = ?",
            (technician_id,),
        )

    def close(self) -> None:
        self._conn.close()
