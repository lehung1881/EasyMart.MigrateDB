import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import threading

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
        self.txt_filter = ttk.Entry(btn_frame, width=20)
        self.txt_filter.pack(side=tk.LEFT, padx=(0, 4))
        self.txt_filter.bind("<KeyRelease>", self._on_filter)

        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        columns = ("db_name", "current_ver", "status", "last_run")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="tree headings", selectmode="extended")

        self.tree.heading("#0", text="Sel")
        self.tree.heading("db_name", text="Database Name")
        self.tree.heading("current_ver", text="Current Ver")
        self.tree.heading("status", text="Status")
        self.tree.heading("last_run", text="Last Run")

        self.tree.column("#0", width=44, stretch=False)
        self.tree.column("db_name", width=210)
        self.tree.column("current_ver", width=110)
        self.tree.column("status", width=140)
        self.tree.column("last_run", width=90)

        scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.checked_items: set[str] = set()
        self.tree.bind("<Button-1>", self._on_tree_click)

        self.lbl_summary = ttk.Label(self, text="Total: 0 | Selected: 0")
        self.lbl_summary.pack(fill=tk.X, pady=(0, 6))

        action_frame = ttk.Frame(self)
        action_frame.pack(fill=tk.X)

        self.btn_migrate = ttk.Button(action_frame, text="Run Migration (Selected)", command=self._run_migration)
        self.btn_migrate.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_rollback = ttk.Button(action_frame, text="Rollback Last (Selected)", command=self._rollback_selected)
        self.btn_rollback.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(action_frame, text="Select All", command=self._select_all).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(action_frame, text="Clear", command=self._clear_selected).pack(side=tk.LEFT)

    def _require_db_manager(self):
        db = self.app.db_manager
        if db is None:
            try:
                db = self.app.connection_frame.get_db_manager()
                ok, msg = db.test_connection()
                if not ok:
                    messagebox.showerror("Connection", msg)
                    return None
                self.app.db_manager = db
                self.app.update_connection_status(True, f"{db.host}:{db.port}")
            except Exception as ex:
                messagebox.showerror("Connection", str(ex))
                return None
        return db

    def _load_databases(self):
        db = self._require_db_manager()
        if db is None:
            return

        filter_text = self.txt_filter.get().strip()
        dbs = db.get_databases(filter_text)

        self.tenant_data = []
        self.checked_items.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

        for name in dbs:
            current_ver = db.get_current_version(name)
            row = {
                "db_name": name,
                "current_ver": current_ver,
                "status": "Ready",
                "last_run": "-",
            }
            self.tenant_data.append(row)
            iid = name
            self.tree.insert("", tk.END, iid=iid, text="[ ]", values=(name, current_ver, row["status"], row["last_run"]))

        self._update_summary()
        self.app.log(f"Loaded {len(dbs)} databases", "info")

    def _add_tenant(self):
        db_name = simpledialog.askstring("Add Database", "Database name:", parent=self)
        if not db_name:
            return
        db_name = db_name.strip()
        if not db_name:
            return
        if self.tree.exists(db_name):
            messagebox.showwarning("Duplicate", f"Database '{db_name}' already exists in list")
            return

        db = self._require_db_manager()
        current_ver = db.get_current_version(db_name) if db else "---"
        row = {"db_name": db_name, "current_ver": current_ver, "status": "Manual", "last_run": "-"}
        self.tenant_data.append(row)
        self.tree.insert("", tk.END, iid=db_name, text="[ ]", values=(db_name, current_ver, row["status"], row["last_run"]))
        self._update_summary()

    def _remove_tenant(self):
        selected = self.tree.selection()
        if not selected:
            return
        for iid in selected:
            self.checked_items.discard(iid)
            self.tree.delete(iid)
        self.tenant_data = [t for t in self.tenant_data if t["db_name"] in self.tree.get_children()]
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

    def _run_migration(self):
        db = self._require_db_manager()
        if db is None:
            return

        selected_dbs = list(self.checked_items)
        if not selected_dbs:
            messagebox.showwarning("Run Migration", "Please select at least one database")
            return

        selected_files = self.app.migration_frame.get_selected_files()
        if not selected_files:
            messagebox.showwarning("Run Migration", "Please select at least one migration file")
            return

        selected_files = sorted(selected_files, key=lambda x: x[0])

        self._set_running_state(True)
        worker = threading.Thread(target=self._migrate_worker, args=(db, selected_dbs, selected_files), daemon=True)
        worker.start()

    def _migrate_worker(self, db, selected_dbs, selected_files):
        for db_name in selected_dbs:
            self._set_status(db_name, "Running")
            self.app.log(f"Start migrate {db_name}", "info")

            applied = set(db.get_applied_versions(db_name))
            ok_count = 0

            for version, filename, path in selected_files:
                if version in applied:
                    self.app.log(f"Skip {db_name}: {filename} (already applied)", "warning")
                    continue

                try:
                    sql_content = read_sql_file(path)
                    ok, msg, elapsed = db.execute_migration(db_name, version, filename, sql_content)
                    if ok:
                        ok_count += 1
                        self.app.log(f"{db_name} | OK {filename} ({elapsed} ms)", "success")
                    else:
                        self.app.log(f"{db_name} | FAIL {filename}: {msg}", "error")
                        self._set_status(db_name, "Failed")
                        break
                except Exception as ex:
                    self.app.log(f"{db_name} | ERROR {filename}: {ex}", "error")
                    self._set_status(db_name, "Failed")
                    break
            else:
                self._set_status(db_name, f"Done ({ok_count})")

            self._update_version(db, db_name)

        self.app.after(0, lambda: self._set_running_state(False))

    def _rollback_selected(self):
        db = self._require_db_manager()
        if db is None:
            return
        selected_dbs = list(self.checked_items)
        if not selected_dbs:
            messagebox.showwarning("Rollback", "Please select at least one database")
            return

        if not messagebox.askyesno("Confirm", "Rollback last migration on selected databases?"):
            return

        self._set_running_state(True)

        def worker():
            for db_name in selected_dbs:
                ok, msg = db.rollback_last(db_name)
                if ok:
                    self.app.log(f"{db_name} | {msg}", "warning")
                    self._set_status(db_name, "Rolled back")
                else:
                    self.app.log(f"{db_name} | Rollback failed: {msg}", "error")
                    self._set_status(db_name, "Rollback failed")
                self._update_version(db, db_name)
            self.app.after(0, lambda: self._set_running_state(False))

        threading.Thread(target=worker, daemon=True).start()

    def _set_status(self, db_name: str, status: str):
        def ui_update():
            if self.tree.exists(db_name):
                current = self.tree.item(db_name, "values")
                values = (current[0], current[1], status, "now")
                self.tree.item(db_name, values=values)

        self.app.after(0, ui_update)

    def _update_version(self, db, db_name: str):
        def ui_update(version):
            if self.tree.exists(db_name):
                current = self.tree.item(db_name, "values")
                values = (current[0], version, current[2], current[3])
                self.tree.item(db_name, values=values)

        ver = db.get_current_version(db_name)
        self.app.after(0, lambda: ui_update(ver))

    def _set_running_state(self, running: bool):
        state = tk.DISABLED if running else tk.NORMAL
        self.app.after(0, lambda: self.btn_migrate.config(state=state))
        self.app.after(0, lambda: self.btn_rollback.config(state=state))
