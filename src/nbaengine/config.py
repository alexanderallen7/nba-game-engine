"""Where things are, and the few settings everything shares."""
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"                      # downloads, never committed
WORK = ROOT / "data" / "work"                    # built from the downloads, never committed
MODELS = ROOT / "models"
RESULTS = ROOT / "results"
LIVE = ROOT / "live"
SITE = ROOT / "site"
OUT = ROOT / "_site"

BASE = "https://github.com/sportsdataverse/sportsdataverse-data/releases/download/"
EASTERN = ZoneInfo("America/New_York")           # a game belongs to its date here

FIRST_SEASON = 2008                              # a season goes by the year it ends
SEASON = 2027                                    # the one being played
FIRST_SCORED = 2010
SETTINGS_SEASONS = range(FIRST_SCORED, 2024)     # settings are picked on these
CHECK_SEASONS = range(2024, 2027)                # and looked at once on these

REGULAR, PLAYOFF, PLAY_IN = 2, 3, 5              # season_type in the source files
TEAMS = range(1, 31)                             # the league's 30 teams. All-Star sides have other numbers
