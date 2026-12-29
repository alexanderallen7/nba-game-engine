"""python -m nbaengine live | site | verify | study"""
from __future__ import annotations

import argparse
import datetime as dt
from pathlib import Path

from . import config


def main() -> None:
    ap = argparse.ArgumentParser(prog="nbaengine")
    sub = ap.add_subparsers(dest="what", required=True)
    p = sub.add_parser("live", help="download the day's files, forecast the games that haven't started, grade the ones that have ended")
    p.add_argument("--folder", type=Path, default=config.LIVE, help="where the ledger is. Anything but the default is a practice run")
    p.add_argument("--raw", type=Path, default=config.RAW)
    p.add_argument("--no-download", action="store_true", help="use the files already there")
    p = sub.add_parser("site", help="build the site into _site")
    p.add_argument("--folder", type=Path, default=config.LIVE)
    p.add_argument("--out", type=Path, default=config.OUT)
    sub.add_parser("verify", help="check every stored forecast against its hash")
    p = sub.add_parser("study", help="the history run. Needs the full downloads and the file of older closing lines")
    p.add_argument("--odds", type=Path, required=True)
    a = ap.parse_args()

    if a.what == "live":
        from . import live, record
        note = "" if a.no_download else live.fetch(a.raw)
        row = live.run(dt.datetime.now(dt.UTC), a.raw, a.folder, note=note)
        if a.folder.resolve() == config.LIVE.resolve():
            record.save()
        print("\n".join(f"{k}: {v}" for k, v in row.items() if v != ""))
    elif a.what == "site":
        from . import sitebuild
        for name, count in sitebuild.build(a.folder, a.out).items():
            print(f"{name}: {count} numbers checked")
    elif a.what == "verify":
        from .ledger import Ledger
        book = Ledger(config.LIVE)
        book.verify()
        print(f"{len(book.forecasts)} forecasts match their hashes")
    else:
        from . import study
        study.run(a.odds)


if __name__ == "__main__":
    main()
