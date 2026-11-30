import os
import tempfile
os.environ.setdefault("DB_PATH", os.path.join(tempfile.gettempdir(), "commandflow_test_import.db"))

import pytest
from app.db import Store
from app.mailer import MemoryMailer


@pytest.fixture
def store():
    return Store(":memory:")


@pytest.fixture
def mailer():
    return MemoryMailer()
