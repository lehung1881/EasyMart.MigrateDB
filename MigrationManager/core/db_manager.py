from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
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
            return True, "Kết nối thành công"
        except Error as e:
            return False, f"Lỗi kết nối: {e}"

    def get_tenant_databases(self, master_database: str, filter_text: str = "") -> List[Dict[str, Any]]:
        if not master_database:
            return []

        try:
            conn = self.get_connection(master_database)
            cursor = conn.cursor(dictionary=True)
            sql = (
                "SELECT DatabaseID, TenantID, Server, Port, `Database`, UserID, Password, "
                "VersionDB, Env, Status, CreatedDate "
                "FROM tenant_database"
            )
            params: tuple[Any, ...] = ()
            if filter_text:
                sql += " WHERE `Database` LIKE %s OR TenantID LIKE %s OR Env LIKE %s"
                keyword = f"%{filter_text}%"
                params = (keyword, keyword, keyword)

            sql += " ORDER BY CreatedDate DESC"
            cursor.execute(sql, params)
            rows = cursor.fetchall() or []
            cursor.close()
            conn.close()
            return rows
        except Error:
            return []

    def update_tenant_version(self, master_database: str, tenant_database_name: str, version: str) -> Tuple[bool, str]:
        if not master_database or not tenant_database_name or not version:
            return False, "Thiếu dữ liệu đầu vào"

        try:
            conn = self.get_connection(master_database)
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE tenant_database
                SET VersionDB = %s
                WHERE `Database` = %s
                """,
                (version, tenant_database_name),
            )
            conn.commit()
            affected = cursor.rowcount
            cursor.close()
            conn.close()

            if affected <= 0:
                return False, f"Không cập nhật được tenant '{tenant_database_name}'"
            return True, "Đã cập nhật VersionDB"
        except Error as e:
            return False, str(e)

    def get_connection(self, database: str):
        return mysql.connector.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=database,
            consume_results=True,
            use_pure=True,
        )

    def ensure_migration_table(self, database: str):
        conn = self.get_connection(database)
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS migration_history (
                id INT AUTO_INCREMENT PRIMARY KEY,
                version VARCHAR(255) NOT NULL,
                type_update VARCHAR(100) NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                checksum VARCHAR(64),
                execution_time_ms INT,
                status ENUM('SUCCESS', 'FAILED') DEFAULT 'SUCCESS',
                message_log TEXT,
                INDEX idx_version (version),
                INDEX idx_applied_at (applied_at)
            )
            """
        )
        # Keep schema aligned with latest requirements.
        try:
            cursor.execute("ALTER TABLE migration_history DROP COLUMN filename")
        except Error:
            pass
        try:
            cursor.execute(
                """
                ALTER TABLE migration_history
                ADD COLUMN type_update VARCHAR(100) NOT NULL DEFAULT 'CustomerMigration'
                """
            )
        except Error:
            pass

        conn.commit()
        cursor.close()
        conn.close()

    def get_current_version(self, database: str) -> Optional[str]:
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor(buffered=True)
            cursor.execute(
                """
                SELECT version FROM migration_history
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

    def get_migration_logs(self, database: str, from_date: str = "", to_date: str = "") -> List[Dict[str, Any]]:
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor(dictionary=True)
            sql = """
                SELECT id, version, type_update, applied_at, status, message_log, execution_time_ms
                FROM migration_history
            """
            conditions = []
            params: list[Any] = []
            if from_date:
                conditions.append("DATE(applied_at) >= %s")
                params.append(from_date)
            if to_date:
                conditions.append("DATE(applied_at) <= %s")
                params.append(to_date)
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY id DESC"
            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall() or []
            cursor.close()
            conn.close()
            return rows
        except Error:
            return []

    def delete_migration_logs(self, database: str, from_date: str = "", to_date: str = "") -> Tuple[bool, str, int]:
        if not from_date and not to_date:
            return False, "Thiếu khoảng thời gian", 0
        try:
            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            cursor = conn.cursor()
            sql = "DELETE FROM migration_history"
            conditions = []
            params: list[Any] = []
            if from_date:
                conditions.append("DATE(applied_at) >= %s")
                params.append(from_date)
            if to_date:
                conditions.append("DATE(applied_at) <= %s")
                params.append(to_date)
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            cursor.execute(sql, tuple(params))
            affected = cursor.rowcount
            conn.commit()
            cursor.close()
            conn.close()
            return True, "OK", affected
        except Error as e:
            return False, str(e), 0

    def write_migration_log(
        self,
        master_database: str,
        version: str,
        type_update: str,
        status: str,
        message_log: str,
        execution_time_ms: int,
        checksum: str = "",
    ) -> Tuple[bool, str]:
        try:
            self.ensure_migration_table(master_database)
            conn = self.get_connection(master_database)
            cursor = conn.cursor(buffered=True)
            cursor.execute(
                """
                INSERT INTO migration_history
                    (version, type_update, checksum, execution_time_ms, status, message_log)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (version, type_update, checksum, execution_time_ms, status, message_log),
            )
            conn.commit()
            cursor.close()
            conn.close()
            return True, "OK"
        except Error as e:
            return False, str(e)

    def execute_migration(self, database: str, version: str, filename: str, sql_content: str) -> int:
        start = time.time()
        conn = None

        try:
            if not sql_content or not sql_content.strip():
                # File rỗng: bỏ qua, coi như chạy thành công (no-op).
                return 0

            self.ensure_migration_table(database)
            conn = self.get_connection(database)
            conn.start_transaction()
            cursor = conn.cursor()

            # Execute whole SQL content as multi-statements (no manual split by ';').
            # Some mysql-connector versions do not support `multi=` on cursor.execute,
            # so we use connection-level iterator API.
            for result in conn.cmd_query_iter(sql_content):
                # Result set packets include `columns`; consume all rows to clear state.
                if isinstance(result, dict) and "columns" in result:
                    conn.get_rows()

            elapsed_ms = int((time.time() - start) * 1000)
            conn.commit()
            cursor.close()
            conn.close()
            return elapsed_ms

        except Exception:
            # try:
            #     if conn is not None:
            #         conn.rollback()
            # except Exception:
            #     pass
            raise
