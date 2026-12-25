import argparse
import sqlite3
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Create an online SQLite backup.")
    parser.add_argument("--database", default="bizledger.db")
    parser.add_argument("--output", default="backups/bizledger-backup.db")
    args = parser.parse_args()

    source = Path(args.database)
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(source) as source_db, sqlite3.connect(destination) as backup_db:
        source_db.backup(backup_db)
    print(destination)


if __name__ == "__main__":
    main()
