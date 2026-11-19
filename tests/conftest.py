"""Shared fixtures for the Tutorial 7 starter."""

import pytest

from domain.models import MANAGER, STAFF, Caller
from repository.sqlite import SqliteJobRepository


@pytest.fixture
def manager() -> Caller:
    return Caller(user_id=1, role=MANAGER)


@pytest.fixture
def staff() -> Caller:
    return Caller(user_id=2, role=STAFF)


@pytest.fixture
def repo_factory(tmp_path):
    """Return a function that opens a NEW SqliteJobRepository (new connection) on one DB file."""
    path = str(tmp_path / "repair.db")
    opened = []

    def open_repo() -> SqliteJobRepository:
        repo = SqliteJobRepository(path)
        opened.append(repo)
        return repo

    yield open_repo
    for repo in opened:
        repo.close()
