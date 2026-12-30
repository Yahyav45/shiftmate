#!/usr/bin/env python3
"""ShiftMate entry point.

Examples:
    python main.py                 # http://127.0.0.1:8000
    python main.py --seed          # insert demo data first (if empty)
    python main.py --port 9000 --host 0.0.0.0 --db my.db
"""

import argparse

from app.server import run


def main():
    parser = argparse.ArgumentParser(description="ShiftMate shift planner + sleep tracker")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default=None, help="SQLite file (default: shiftmate.db)")
    parser.add_argument("--seed", action="store_true", help="insert demo data if empty")
    args = parser.parse_args()
    run(host=args.host, port=args.port, db_path=args.db, seed=args.seed)


if __name__ == "__main__":
    main()
