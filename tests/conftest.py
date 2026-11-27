import os
import shutil
import tempfile
from pathlib import Path

import pytest

# Create one fresh database for the entire pytest session.
# Tests share this database so dependent tests can use earlier test data.
TEST_DIR = Path(tempfile.mkdtemp(prefix="dfi_pytest_"))
TEST_DB = TEST_DIR / "test_database.sqlite3"

# Set before importing the FastAPI application.
os.environ["DB_PATH"] = str(TEST_DB)


def pytest_sessionfinish(session, exitstatus):
    """Remove the isolated test database after the complete test session."""
    shutil.rmtree(TEST_DIR, ignore_errors=True)
