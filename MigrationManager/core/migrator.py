import os
import re
from typing import List, Tuple


def scan_migration_files(folder: str) -> List[Tuple[str, str, str]]:
    """
    Scan thư mục migration, trả về list (version, filename, full_path)
    Quy ước tên file: V001_description.sql, V002_xxx.sql,...
    """
    if not folder or not os.path.isdir(folder):
        return []

    pattern = re.compile(r"^(V\d+)_.+\.sql$", re.IGNORECASE)
    results = []

    for fname in sorted(os.listdir(folder)):
        match = pattern.match(fname)
        if match:
            version = match.group(1).upper()
            full_path = os.path.join(folder, fname)
            results.append((version, fname, full_path))

    return results


def read_sql_file(filepath: str) -> str:
    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()