import re
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading
from datetime import datetime

from core.migrator import read_sql_file


class TenantFrame(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text="Tenant Databases", padding=8)
        self.app = app
        self.tenant_data: list[dict] = []

        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(btn_frame, text="Load Databases", command=self._load_databases).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btn_frame, text="Add", command=self._add_tenant).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(btn_frame, text="Remove", command=self._remove_tenant).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(btn_frame, text="Filter:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_filter = ttk.Entry(btn_frame, width=16)
        self.txt_filter.pack(side=tk.LEFT, padx=(0, 8))
        self.txt_filter.bind("<KeyRelease>", self._on_filter)

        ttk.Label(btn_frame, text="Version:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_version_filter = ttk.Entry(btn_frame, width=12)
        self.txt_version_filter.pack(side=tk.LEFT, padx=(0, 4))
        self.txt_version_filter.bind("<KeyRelease>", self._on_filter)

        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        columns = (
            "DatabaseID",
            "TenantID",
            "Server",
            "Port",
            "Database",
            "UserID",
            "Password",
            "VersionDB",
            "Env",
            "Status",
            "CreatedDate",
            "LastRun",
        )
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", selectmode="extended")

        self.tree.heading("#0", text="Sel")
        for col in columns:
            self.tree.heading(col, text=col)

        self.tree.column("#0", width=44, stretch=False)
        self.tree.column("DatabaseID", width=90)
        self.tree.column("TenantID", width=90)
        self.tree.column("Server", width=150)
        self.tree.column("Port", width=70)
        self.tree.column("Database", width=180)
        self.tree.column("UserID", width=100)
        self.tree.column("Password", width=120)
        self.tree.column("VersionDB", width=90)
        self.tree.column("Env", width=80)
        self.tree.column("Status", width=100)
        self.tree.column("CreatedDate", width=140)
        self.tree.column("LastRun", width=100)

        scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scroll_x = ttk.Scrollbar(self, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(fill=tk.X)

        self.checked_items: set[str] = set()
        self.tree.bind("<Button-1>", self._on_tree_click)

        self.lbl_summary = ttk.Label(self, text="Total: 0 | Selected: 0")
        self.lbl_summary.pack(fill=tk.X, pady=(0, 6))

        action_frame = ttk.Frame(self)
        action_frame.pack(fill=tk.X)

        self.btn_migrate = ttk.Button(action_frame, text="Run Customer Migration", command=self._run_migration)
        self.btn_migrate.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_migrate_with_version = ttk.Button(
            action_frame,
            text="Run Customer With Version",
            command=self._run_migration_with_version,
        )
        self.btn_migrate_with_version.pack(side=tk.LEFT, padx=(0, 12))

        self.btn_master_migrate = ttk.Button(action_frame, text="Run Master Migration", command=self._run_master_migration)
        self.btn_master_migrate.pack(side=tk.LEFT, padx=(0, 12))

        self.btn_view_logs = ttk.Button(action_frame, text="Xem nhật ký nâng cấp", command=self._view_upgrade_logs)
        self.btn_view_logs.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Button(action_frame, text="Select All", command=self._select_all).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(action_frame, text="Clear", command=self._clear_selected).pack(side=tk.LEFT)
        self.after(0, self.update_mode_buttons)

    def update_mode_buttons(self):
        selected_type = "customer"
        if hasattr(self.app, "migration_frame"):
            selected_type = self.app.migration_frame.script_type_var.get().strip().lower() or "customer"

        if selected_type == "master":
            self.btn_migrate.config(state=tk.DISABLED)
            self.btn_migrate_with_version.config(state=tk.DISABLED)
            self.btn_master_migrate.config(state=tk.NORMAL)
        else:
            self.btn_migrate.config(state=tk.NORMAL)
            self.btn_migrate_with_version.config(state=tk.NORMAL)
            self.btn_master_migrate.config(state=tk.DISABLED)

    def _parse_version4(self, value: str):
        m = re.match(r"^(\d+)\.(\d+)\.(\d+)\.(\d+)$", (value or "").strip())
        if not m:
            return None
        return tuple(int(m.group(i)) for i in range(1, 5))

    def _is_script_older_than_db(self, script_version: str, db_version: str) -> bool:
        s = self._parse_version4(script_version)
        d = self._parse_version4(db_version)
        if s is None or d is None:
            return False
        return s < d

    def _next_version(self, version: str) -> str | None:
        parsed = self._parse_version4(version)
        if parsed is None:
            return None
        major, minor, patch, build = parsed
        if build < 10:
            return f"{major}.{minor}.{patch}.{build + 1}"
        return f"{major + 1}.0.0.1"

    def _get_selected_script_version(self) -> str:
        return self.app.migration_frame.get_selected_version()

    def _require_db_manager(self):
        db = self.app.db_manager
        if db is None:
            try:
                db = self.app.connection_frame.get_db_manager()
                ok, msg = db.test_connection()
                if not ok:
                    messagebox.showerror("Kết nối", msg)
                    return None
                self.app.db_manager = db
                self.app.update_connection_status(True, f"{db.host}:{db.port}")
            except Exception as ex:
                messagebox.showerror("Kết nối", str(ex))
                return None
        return db

    def _load_databases(self):
        db = self._require_db_manager()
        if db is None:
            return

        master_db = self.app.connection_frame.get_master_database()
        if not master_db:
            messagebox.showwarning("Master database", "Vui lòng nhập Master database trước")
            return

        filter_text = self.txt_filter.get().strip()
        version_filter = self.txt_version_filter.get().strip().lower()
        rows = db.get_tenant_databases(master_db, filter_text)

        self.tenant_data = []
        self.checked_items.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

        for rec in rows:
            db_name = str(rec.get("Database") or "").strip()
            if not db_name:
                continue

            created = rec.get("CreatedDate")
            created_text = created.strftime("%d/%m/%Y %H:%M:%S") if hasattr(created, "strftime") else ""
            version_db = str(rec.get("VersionDB") or "---")
            status = str(rec.get("Status") or "Ready")

            if version_filter and version_filter not in version_db.lower():
                continue

            row = {
                "DatabaseID": rec.get("DatabaseID"),
                "TenantID": rec.get("TenantID"),
                "Server": rec.get("Server"),
                "Port": rec.get("Port"),
                "Database": db_name,
                "UserID": rec.get("UserID"),
                "Password": rec.get("Password"),
                "VersionDB": version_db,
                "Env": rec.get("Env"),
                "Status": status,
                "CreatedDate": created,
                "LastRun": "-",
            }
            self.tenant_data.append(row)

            values = (
                row["DatabaseID"],
                row["TenantID"],
                row["Server"],
                row["Port"],
                row["Database"],
                row["UserID"],
                row["Password"],
                row["VersionDB"],
                row["Env"],
                row["Status"],
                created_text,
                row["LastRun"],
            )
            self.tree.insert("", tk.END, iid=db_name, text="[ ]", values=values)

        self._update_summary()
        self.app.log(f"Đã tải {len(self.tenant_data)} tenant databases từ {master_db}", "info")

    def _add_tenant(self):
        db_name = simpledialog.askstring("Add Database", "Database name:", parent=self)
        if not db_name:
            return
        db_name = db_name.strip()
        if not db_name:
            return
        if self.tree.exists(db_name):
            messagebox.showwarning("Trùng dữ liệu", f"Database '{db_name}' đã có trong danh sách")
            return

        values = (None, None, None, None, db_name, None, None, "---", None, "Manual", "", "-")
        self.tree.insert("", tk.END, iid=db_name, text="[ ]", values=values)
        self._update_summary()

    def _remove_tenant(self):
        selected = self.tree.selection()
        if not selected:
            return
        for iid in selected:
            self.checked_items.discard(iid)
            self.tree.delete(iid)
        self._update_summary()

    def _on_filter(self, _event):
        self._load_databases()

    def _on_tree_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        col = self.tree.identify_column(event.x)
        if region != "tree" and col != "#0":
            return
        row_id = self.tree.identify_row(event.y)
        if not row_id:
            return

        if row_id in self.checked_items:
            self.checked_items.remove(row_id)
            text = "[ ]"
        else:
            self.checked_items.add(row_id)
            text = "[x]"
        self.tree.item(row_id, text=text)
        self._update_summary()

    def _select_all(self):
        self.checked_items = set(self.tree.get_children())
        for iid in self.tree.get_children():
            self.tree.item(iid, text="[x]")
        self._update_summary()

    def _clear_selected(self):
        self.checked_items.clear()
        for iid in self.tree.get_children():
            self.tree.item(iid, text="[ ]")
        self._update_summary()

    def _update_summary(self):
        total = len(self.tree.get_children())
        selected = len(self.checked_items)
        self.lbl_summary.config(text=f"Total: {total} | Selected: {selected}")

    def _validate_dbs(self, selected_dbs: list[str], script_version: str):
        blocked = []
        allowed = []
        for db_name in selected_dbs:
            values = self.tree.item(db_name, "values")
            db_version = str(values[7]) if len(values) > 7 else ""
            if self._is_script_older_than_db(script_version, db_version):
                blocked.append((db_name, db_version))
            elif self._parse_version4(script_version) and self._parse_version4(db_version):
                # Prevent version skipping: must upgrade step-by-step.
                if script_version != db_version:
                    expected = self._next_version(db_version)
                    if expected and script_version != expected:
                        blocked.append((db_name, f"MISSING:{expected}"))
                    else:
                        allowed.append(db_name)
                else:
                    allowed.append(db_name)
            else:
                allowed.append(db_name)

        for db_name, db_version in blocked:
            if db_version.startswith("MISSING:"):
                missing_ver = db_version.split(":", 1)[1]
                self.app.log(
                    f"Bỏ qua {db_name}: chưa nâng cấp phiên bản {missing_ver}. Vui lòng nâng cấp phiên bản này trước.",
                    "warning",
                )
            else:
                self.app.log(
                    f"Bỏ qua {db_name}: phiên bản script {script_version} nhỏ hơn phiên bản DB {db_version}",
                    "warning",
                )
            self._set_status(db_name, "Blocked")

        return allowed

    def _run_migration(self):
        db = self._require_db_manager()
        if db is None:
            return
        master_db = self.app.connection_frame.get_master_database().strip()
        if not master_db:
            messagebox.showwarning("Master database", "Vui lòng nhập Master database trước")
            return

        selected_dbs = list(self.checked_items)
        if not selected_dbs:
            messagebox.showwarning("Chạy Migration", "Vui lòng chọn ít nhất một database khách hàng")
            return

        selected_files = self.app.migration_frame.get_selected_files()
        if not selected_files:
            messagebox.showwarning("Chạy Migration", "Vui lòng chọn ít nhất một file migration")
            return

        script_version = self._get_selected_script_version()
        if not self._parse_version4(script_version):
            messagebox.showwarning("Script Version", "Script Version phải đúng định dạng x.x.x.x")
            return

        allowed = self._validate_dbs(selected_dbs, script_version)
        if not allowed:
            messagebox.showwarning("Chạy Migration", "DB đã chọn phiên bản cao hơn phiên bản cần nâng cấp")
            return

        selected_files = sorted(selected_files, key=lambda x: x[0])
        self._set_running_state(True)
        threading.Thread(
            target=self._migrate_worker,
            args=(db, allowed, selected_files, None, master_db, "CustomerMigration"),
            daemon=True,
        ).start()

    def _run_migration_with_version(self):
        db = self._require_db_manager()
        if db is None:
            return

        master_db = self.app.connection_frame.get_master_database().strip()
        if not master_db:
            messagebox.showwarning("Master database", "Vui lòng nhập Master database trước")
            return

        selected_dbs = list(self.checked_items)
        if not selected_dbs:
            messagebox.showwarning("Run Customer With Version", "Vui lòng chọn ít nhất một database khách hàng")
            return

        script_version = self._get_selected_script_version()
        if not self._parse_version4(script_version):
            messagebox.showwarning("Script Version", "Script Version phải đúng định dạng x.x.x.x")
            return

        version_files = self.app.migration_frame.get_all_files_current_version()
        if not version_files:
            messagebox.showwarning("Run Customer With Version", "Không tìm thấy file migration trong version đã chọn")
            return

        allowed = self._validate_dbs(selected_dbs, script_version)
        if not allowed:
            messagebox.showwarning("Run Customer With Version", "DB đã chọn phiên bản cao hơn phiên bản cần nâng cấp")
            return

        version_files = sorted(version_files, key=lambda x: x[0])
        self._set_running_state(True)
        threading.Thread(
            target=self._migrate_worker,
            args=(db, allowed, version_files, script_version, master_db, "CustomerMigrationByVersion"),
            daemon=True,
        ).start()

    def _run_master_migration(self):
        db = self._require_db_manager()
        if db is None:
            return

        master_db = self.app.connection_frame.get_master_database()
        if not master_db:
            messagebox.showwarning("Master database", "Vui lòng nhập Master database trước")
            return

        selected_files = self.app.migration_frame.get_selected_files()
        if not selected_files:
            messagebox.showwarning("Run Master Migration", "Vui lòng chọn ít nhất một file migration")
            return

        selected_files = sorted(selected_files, key=lambda x: x[0])
        self._set_running_state(True)
        script_version = self._get_selected_script_version()
        threading.Thread(
            target=self._master_migrate_worker,
            args=(db, master_db, selected_files, script_version),
            daemon=True,
        ).start()

    def _master_migrate_worker(self, db, master_db: str, selected_files, script_version: str):
        self.app.log(f"Bắt đầu chạy migration master: {master_db}", "info")

        ok_count = 0
        total_elapsed = 0
        failed_file = ""
        failed_error = ""
        for version, filename, path in selected_files:
            try:
                sql_content = read_sql_file(path)
                elapsed = db.execute_migration(master_db, version, filename, sql_content)
                total_elapsed += elapsed
                ok_count += 1
                self.app.log(f"MASTER {master_db} | OK {filename} ({elapsed} ms)", "success")
            except Exception as ex:
                self.app.log(f"MASTER {master_db} | ERROR {filename}: {ex}", "error")
                failed_file = filename
                failed_error = str(ex)
                break

        run_version = script_version or self._get_selected_script_version()
        if ok_count == len(selected_files):
            message_log = (
                f"DB: {master_db}\n"
                f"Kết quả: SUCCESS\n"
                f"Số file chạy: {ok_count}/{len(selected_files)}\n"
            )
            db.write_migration_log(master_db, run_version, "MasterMigration", "SUCCESS", message_log, total_elapsed)
        else:
            message_log = (
                f"DB: {master_db}\n"
                f"Kết quả: FAILED\n"
                f"Lỗi tại file: {failed_file}\n"
                f"Chi tiết lỗi: {failed_error}\n"
            )
            db.write_migration_log(master_db, run_version, "MasterMigration", "FAILED", message_log, total_elapsed)

        self.app.log(f"Hoàn tất migration master: {ok_count}/{len(selected_files)}", "info")
        self.app.after(0, lambda: self._set_running_state(False))

    def _migrate_worker(
        self,
        db,
        selected_dbs,
        selected_files,
        target_version: str | None,
        master_db_for_update: str | None,
        log_filename: str,
    ):
        run_logs = []
        run_status = "SUCCESS"
        run_total_elapsed = 0

        for db_name in selected_dbs:
            self._set_status(db_name, "Running")
            self.app.log(f"Bắt đầu migrate {db_name}", "info")

            ok_count = 0
            success_all = True
            total_elapsed = 0
            failed_file = ""
            failed_error = ""

            for version, filename, path in selected_files:
                try:
                    sql_content = read_sql_file(path)
                    elapsed = db.execute_migration(db_name, version, filename, sql_content)
                    total_elapsed += elapsed
                    run_total_elapsed += elapsed
                    ok_count += 1
                    self.app.log(f"{db_name} | OK {filename} ({elapsed} ms)", "success")
                except Exception as ex:
                    self.app.log(f"{db_name} | ERROR {filename}: {ex}", "error")
                    self._set_status(db_name, "Failed")
                    success_all = False
                    failed_file = filename
                    failed_error = str(ex)
                    break

            run_version = target_version or self._get_selected_script_version()
            if success_all:
                self._set_status(db_name, f"Done ({ok_count})")
                run_logs.append(f"{db_name}: SUCCESS ({ok_count}/{len(selected_files)} file, {total_elapsed} ms)")
                if target_version and master_db_for_update:
                    ok_u, msg_u = db.update_tenant_version(master_db_for_update, db_name, target_version)
                    if ok_u:
                        self._set_version_db(db_name, target_version)
                        self.app.log(f"{db_name} | Đã cập nhật VersionDB -> {target_version}", "success")
                    else:
                        self.app.log(f"{db_name} | Cập nhật VersionDB thất bại: {msg_u}", "warning")
            else:
                run_status = "FAILED"
                run_logs.append(
                    f"{db_name}: FAILED | file lỗi={failed_file} | lỗi={failed_error} | thời gian={total_elapsed} ms"
                )
                # Stop current DB on first error, then continue next DB.
                continue

        if master_db_for_update:
            run_version = target_version or self._get_selected_script_version()
            summary = "\n".join(run_logs) if run_logs else "Không có dữ liệu chạy."
            message_log = (
                f"Version chạy: {run_version}\n"
                f"Tổng DB: {len(selected_dbs)}\n"
                f"Kết quả toàn bộ: {run_status}\n"
                f"Tổng thời gian: {run_total_elapsed} ms\n"
                f"Chi tiết:\n{summary}"
            )
            db.write_migration_log(
                master_db_for_update,
                run_version,
                log_filename,
                run_status,
                message_log,
                run_total_elapsed,
            )

        self.app.after(0, lambda: self._set_running_state(False))

    def _view_upgrade_logs(self):
        db = self._require_db_manager()
        if db is None:
            return
        master_db = self.app.connection_frame.get_master_database().strip()
        if not master_db:
            messagebox.showwarning("Nhật ký nâng cấp", "Vui lòng nhập Master database trước")
            return
        self._open_log_window(master_db)

    def _open_log_window(self, db_name: str):
        db = self._require_db_manager()
        if db is None:
            return
        win = tk.Toplevel(self)
        win.title(f"Nhật ký nâng cấp - {db_name}")
        try:
            win.state("zoomed")
        except tk.TclError:
            win.geometry("1100x700")

        frame = ttk.Frame(win, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)

        filter_frame = ttk.Frame(frame)
        filter_frame.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(filter_frame, text="Từ ngày (dd/mm/yyyy):").pack(side=tk.LEFT, padx=(0, 4))
        txt_from = ttk.Entry(filter_frame, width=14)
        txt_from.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(filter_frame, text="Đến ngày (dd/mm/yyyy):").pack(side=tk.LEFT, padx=(0, 4))
        txt_to = ttk.Entry(filter_frame, width=14)
        txt_to.pack(side=tk.LEFT, padx=(0, 10))
        today_text = datetime.now().strftime("%d/%m/%Y")
        txt_from.insert(0, today_text)
        txt_to.insert(0, today_text)

        columns = ("id", "version", "type_update", "status", "applied_at", "message_log", "view")
        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")

        tree.heading("id", text="ID")
        tree.heading("version", text="Version")
        tree.heading("type_update", text="Type")
        tree.heading("status", text="Status")
        tree.heading("applied_at", text="Applied At")
        tree.heading("message_log", text="Message Log")
        tree.heading("view", text="View")

        tree.column("id", width=70, anchor=tk.CENTER, stretch=False)
        tree.column("version", width=110, anchor=tk.W)
        tree.column("type_update", width=150, anchor=tk.W)
        tree.column("status", width=120, anchor=tk.CENTER, stretch=False)
        tree.column("applied_at", width=180, anchor=tk.CENTER, stretch=False)
        tree.column("message_log", width=380, anchor=tk.W)
        tree.column("view", width=70, anchor=tk.CENTER, stretch=False)

        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        tree.tag_configure("status_success", foreground="#2e7d32")
        tree.tag_configure("status_failed", foreground="#c62828")

        logs_cache: list[dict] = []

        def _normalize_date(value: str) -> str:
            v = (value or '').strip()
            if not v:
                return ''
            for fmt in ('%d/%m/%Y', '%Y-%m-%d'):
                try:
                    return datetime.strptime(v, fmt).strftime('%Y-%m-%d')
                except ValueError:
                    continue
            raise ValueError('Sai ??nh d?ng ng?y, vui l?ng nh?p dd/mm/yyyy')

        def reload_logs():
            nonlocal logs_cache
            try:
                from_date = _normalize_date(txt_from.get())
                to_date = _normalize_date(txt_to.get())
            except ValueError as ex:
                messagebox.showwarning('Ng?y kh?ng h?p l?', str(ex))
                return
            logs_cache = db.get_migration_logs(db_name, from_date, to_date)
            for iid in tree.get_children():
                tree.delete(iid)
            for i, log in enumerate(logs_cache):
                applied_at = log.get("applied_at")
                applied_text = applied_at.strftime("%d/%m/%Y %H:%M:%S") if hasattr(applied_at, "strftime") else str(applied_at or "")
                status = str(log.get("status") or "")
                raw_message = str(log.get("message_log") or "")
                short_message = raw_message if len(raw_message) <= 120 else (raw_message[:117] + "...")
                tag = ""
                if status.upper() == "SUCCESS":
                    tag = "status_success"
                elif status.upper() in {"FAILED", "FAIL"}:
                    tag = "status_failed"
                tree.insert(
                    "",
                    tk.END,
                    iid=str(i),
                    values=(
                        log.get("id"),
                        log.get("version"),
                        log.get("type_update"),
                        status,
                        applied_text,
                        short_message,
                        "👁",
                    ),
                    tags=(tag,) if tag else (),
                )

        def delete_logs():
            try:
                from_date = _normalize_date(txt_from.get())
                to_date = _normalize_date(txt_to.get())
            except ValueError as ex:
                messagebox.showwarning('Ng?y kh?ng h?p l?', str(ex))
                return
            if not from_date and not to_date:
                messagebox.showwarning("Xóa log", "Vui lòng nhập ít nhất một mốc thời gian")
                return
            if not messagebox.askyesno("Xác nhận", "Xóa log trong khoảng thời gian đã chọn?"):
                return
            ok, msg, affected = db.delete_migration_logs(db_name, from_date, to_date)
            if ok:
                messagebox.showinfo("Xóa log", f"Đã xóa {affected} bản ghi")
                reload_logs()
            else:
                messagebox.showerror("Xóa log", msg)

        ttk.Button(filter_frame, text="Tải log", command=reload_logs).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(filter_frame, text="Xóa log theo thời gian", command=delete_logs).pack(side=tk.LEFT)

        def on_click(event):
            region = tree.identify("region", event.x, event.y)
            if region != "cell":
                return
            row_id = tree.identify_row(event.y)
            col_id = tree.identify_column(event.x)
            if not row_id or col_id != "#7":
                return

            idx = int(row_id)
            if 0 <= idx < len(logs_cache):
                message_log = str(logs_cache[idx].get("message_log") or "")
                self._open_message_log_preview(db_name, logs_cache[idx], message_log)

        tree.bind("<Button-1>", on_click)
        reload_logs()

    def _open_message_log_preview(self, db_name: str, log_row: dict, message_log: str):
        win = tk.Toplevel(self)
        win.title(f"Message Log - {db_name} | {log_row.get('type_update')}")
        try:
            win.state("zoomed")
        except tk.TclError:
            win.geometry("980x680")

        text = tk.Text(win, wrap=tk.NONE, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
        text.insert("1.0", message_log)
        text.config(state=tk.DISABLED)

        scroll_y = ttk.Scrollbar(win, orient=tk.VERTICAL, command=text.yview)
        scroll_x = ttk.Scrollbar(win, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

    def _set_status(self, db_name: str, status: str):
        def ui_update():
            if self.tree.exists(db_name):
                values = list(self.tree.item(db_name, "values"))
                if len(values) >= 12:
                    values[9] = status
                    values[11] = "now"
                    self.tree.item(db_name, values=tuple(values))

        self.app.after(0, ui_update)

    def _set_version_db(self, db_name: str, version: str):
        def ui_update():
            if self.tree.exists(db_name):
                values = list(self.tree.item(db_name, "values"))
                if len(values) >= 8:
                    values[7] = version
                    self.tree.item(db_name, values=tuple(values))

        self.app.after(0, ui_update)

    def _set_running_state(self, running: bool):
        if running:
            self.app.after(0, lambda: self.btn_migrate.config(state=tk.DISABLED))
            self.app.after(0, lambda: self.btn_migrate_with_version.config(state=tk.DISABLED))
            self.app.after(0, lambda: self.btn_master_migrate.config(state=tk.DISABLED))
            self.app.after(0, lambda: self.btn_view_logs.config(state=tk.DISABLED))
        else:
            self.app.after(0, lambda: self.btn_view_logs.config(state=tk.NORMAL))
            self.app.after(0, self.update_mode_buttons)
