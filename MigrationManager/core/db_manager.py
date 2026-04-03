from __future__ import annotations

from typing import List, Optional, Tuple
import hashlib
import time

import mysql.connector
from mysql.connector import Error


class DBManager:
    """Manage MySQL connection and migration operations."""

    def __init__(self, host: str, port: int, user: str, password: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password

    def test_connection(self) -> Tuple[bool, str]:
        try:
            conn = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                connection_timeout=5,
            )
            conn.close()
            return True, "Connected successfully"
        except Error as e:
            return False, f"Connection error: {e}"

    def get_databases(self, filter_text: str = "") -> List[str]:
        try:
            conn = mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
            )
            cursor = conn.cursor()
            cursor.execute("SHOW DATABASES")
            system_dbs = {"information_schema", "mysql", "performance_schema", "sys"}
            databases = [row[0] for row in cursor.fetchall() if row[0] not in system_dbs]
            if filter_text:
                ft = filter_text.lower()
                databases = [db for db in databases if ft in db.lower()]
            cursor.close()
            conn.close()
            return sorted(databases)
        except Error:
            return []

    def get_connection(self, database: str):
        return mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=database,
        )

    def ensure_migration_table(self, database: str):
        conn = self.get_connection(database)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS __migration_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                version VARCHAR(255) NOT NULL,
                filename VARCHAR(500) NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                checksum VARCHAR(64),
                execution_time_ms INT,
                status ENUM('SUCCESS', 'FAILED') DEFAULT 'SUCCESS',
                UNIQUE KEY uk_version (version)
            )
            """
        )
        conn.commit()
        cursor.close()
        conn.close()

    def get_current_version(self, database: str) -> Optional[str]:
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT version FROM __migration_history
                WHERE status = 'SUCCESS'
                ORDER BY id DESC LIMIT 1
                """
            )
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            return row[0] if row else "---"
        except Error:
            return "ERROR"

    def get_applied_versions(self, database: str) -> List[str]:
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT version FROM __migration_history
                WHERE status = 'SUCCESS'
                ORDER BY id ASC
                """
            )
            versions = [row[0] for row in cursor.fetchall()]
            cursor.close()
            conn.close()
            return versions
        except Error:
            return []

    def execute_migration(self, database: str, version: str, filename: str, sql_content: str) -> Tuple[bool, str, int]:
        checksum = hashlib.md5(sql_content.encode("utf-8")).hexdigest()
        start = time.time()

        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            conn.start_transaction()
            cursor = conn.cursor()

            # Keep parser simple but stable for typical migration scripts.
            statements = [s.strip() for s in sql_content.split(";") if s.strip()]
            for stmt in statements:
                cursor.execute(stmt)

            elapsed_ms = int((time.time() - start) * 1000)
            cursor.execute(
                """
                INSERT INTO __migration_history
                    (version, filename, checksum, execution_time_ms, status)
                VALUES (%s, %s, %s, %s, 'SUCCESS')
                """,
                (version, filename, checksum, elapsed_ms),
            )

            conn.commit()
            cursor.close()
            conn.close()
            return True, "OK", elapsed_ms

        except Error as e:
            elapsed_ms = int((time.time() - start) * 1000)
            try:
                conn.rollback()
            except Exception:
                pass

            try:
                conn2 = self.get_connection(database)
                cur2 = conn2.cursor()
                self.ensure_migration_table(database)
                cur2.execute(
                    """
                    INSERT IGNORE INTO __migration_history
                        (version, filename, checksum, execution_time_ms, status)
                    VALUES (%s, %s, %s, %s, 'FAILED')
                    """,
                    (version, filename, checksum, elapsed_ms),
                )
                conn2.commit()
                cur2.close()
                conn2.close()
            except Exception:
                pass
            return False, str(e), elapsed_ms

    def rollback_last(self, database: str) -> Tuple[bool, str]:
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, version, filename FROM __migration_history
                WHERE status = 'SUCCESS'
                ORDER BY id DESC LIMIT 1
                """
            )
            row = cursor.fetchone()
            if not row:
                cursor.close()
                conn.close()
                return False, "No successful migration to rollback"

            mid, version, filename = row
            cursor.execute("DELETE FROM __migration_history WHERE id = %s", (mid,))
            conn.commit()
            cursor.close()
            conn.close()
            return True, f"Rolled back {version} ({filename})"
        except Error as e:
            return False, str(e)
