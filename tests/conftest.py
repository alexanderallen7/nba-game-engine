import datetime as dt
import shutil
from pathlib import Path

import pandas as pd
import pytest

from nbaengine import config, sources, v1

FIXTURES = Path(__file__).parent / "fixtures"
NAMES = {k: Path(v).name for k, v in sources.files(config.SEASON).items()}


def utc(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc)


@pytest.fixture(scope="session")
def box():
    return sources.read_box(FIXTURES / NAMES["box"])


@pytest.fixture(scope="session")
def schedule():
    return sources.read_schedule(FIXTURES / NAMES["schedule"])


@pytest.fixture(scope="session")
def injuries():
    return sources.read_injuries(FIXTURES / NAMES["injuries"])


@pytest.fixture(scope="session")
def history():
    return pd.read_csv(FIXTURES / "from_history.csv", parse_dates=["day"])


@pytest.fixture
def frozen():
    """A fresh copy each time, because the live job moves the ratings on."""
    return v1.load_model()


@pytest.fixture
def raw(tmp_path):
    folder = tmp_path / "raw"
    folder.mkdir()
    for k in ("box", "schedule", "injuries"):
        shutil.copy(FIXTURES / NAMES[k], folder / NAMES[k])
    return folder
