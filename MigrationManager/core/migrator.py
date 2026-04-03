import os
from typing import List, Tuple


def scan_migration_files(folder: str) -> List[Tuple[str, str, str]]:
    """
    Scan folder migration, return list (version, filename, full_path).
    Support many file naming styles, only requires *.sql.
    """
    if not folder or not os.path.isdir(folder):
        return []

    results = []

    for fname in sorted(os.listdir(folder)):
        full_path = os.path.join(folder, fname)
        if not os.path.isfile(full_path):
            continue
        if not fname.lower().endswith(".sql"):
            continue

        # Use file stem as unique version key, e.g.:
        # V001_description.sql -> V001_description
        # Script_0.0.0.1_add_table.sql -> Script_0.0.0.1_add_table
        version = os.path.splitext(fname)[0]
        results.append((version, fname, full_path))

    return results


def read_sql_file(filepath: str) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()
