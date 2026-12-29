import datetime as dt
import os
import shutil
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")         # before numpy loads. More threads than free cores makes the tests crawl

import pandas as pd
import pytest

from nbaengine import config, floor, sources, v3

FIXTURES = Path(__file__).parent / "fixtures"
NAMES = {k: Path(v).name for k, v in sources.files(config.SEASON).items()}


def utc(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text).replace(tzinfo=dt.UTC)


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


@pytest.fixture(scope="session")
def frozen():
    """The committed model. The live job takes copies of the parts that move."""
    return v3.load_model()


@pytest.fixture(scope="session")
def plays(frozen):
    """What the sample's play-by-play gives: stints, how each rebuild went, how each game went, overtimes, shooters' tries."""
    return floor.season(config.SEASON, FIXTURES, frozen["career"])


@pytest.fixture
def raw(tmp_path):
    folder = tmp_path / "raw"
    folder.mkdir()
    for name in NAMES.values():
        shutil.copy(FIXTURES / name, folder / name)
    return folder
