import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

from core.migrator import scan_migration_files, read_sql_file


class MigrationFrame(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text="Migration Files", padding=8)
        self.app = app
        self.files = []
        self.loaded_folder = ""
        self.checked_indices = set()

        top_row = ttk.Frame(self)
        top_row.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(top_row, text="Loại:").pack(side=tk.LEFT, padx=(0, 4))
        self.script_type_var = tk.StringVar(value="customer")
        ttk.Radiobutton(
            top_row,
            text="Customer",
            variable=self.script_type_var,
            value="customer",
            command=self._on_type_changed,
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Radiobutton(
            top_row,
            text="Master",
            variable=self.script_type_var,
            value="master",
            command=self._on_type_changed,
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(top_row, text="Script Version:").pack(side=tk.LEFT, padx=(0, 4))
        self.script_version_var = tk.StringVar(value="")
        self.cbo_script_version = ttk.Combobox(
            top_row,
            textvariable=self.script_version_var,
            width=18,
            state="readonly",
            values=[],
        )
        self.cbo_script_version.pack(side=tk.LEFT, padx=(0, 12))
        self.cbo_script_version.bind("<<ComboboxSelected>>", self._on_version_changed)

        btn_row = ttk.Frame(self)
        btn_row.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(btn_row, text="Select All", command=self._select_all).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="Deselect", command=self._deselect_all).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="Refresh", command=self._refresh).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_row, text="Tạo phiên bản mới", command=self._create_new_version_folder).pack(side=tk.LEFT)

        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.file_tree = ttk.Treeview(
            list_frame,
            columns=("sel", "filename", "view"),
            show="headings",
            selectmode="browse",
        )
        self.file_tree.heading("sel", text="Sel")
        self.file_tree.heading("filename", text="File")
        self.file_tree.heading("view", text="View")

        self.file_tree.column("sel", width=60, anchor=tk.CENTER, stretch=False)
        self.file_tree.column("filename", width=520, anchor=tk.W)
        self.file_tree.column("view", width=70, anchor=tk.CENTER, stretch=False)

        scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=scroll.set)
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.file_tree.bind("<Button-1>", self._on_tree_click)

    def _version_key(self, name: str):
        parts = re.split(r"[^0-9]+", name)
        nums = tuple(int(p) for p in parts if p.isdigit())
        return nums if nums else (0,)

    def _parse_4part_version(self, value: str):
        m = re.match(r"^(\d+)\.(\d+)\.(\d+)\.(\d+)$", value.strip())
        if not m:
            return None
        return tuple(int(m.group(i)) for i in range(1, 5))

    def _compute_next_version(self, current: str) -> str:
        parsed = self._parse_4part_version(current)
        if not parsed:
            return "0.0.0.1"

        major, minor, patch, build = parsed
        if build < 10:
            return f"{major}.{minor}.{patch}.{build + 1}"

        return f"{major + 1}.0.0.1"

    def _get_type_folder(self, base_folder: str) -> str:
        folder = os.path.normpath(base_folder)
        selected_type = self.script_type_var.get().lower()
        customer_dir = os.path.join(folder, "Customer")
        master_dir = os.path.join(folder, "Master")

        if os.path.isdir(customer_dir) or os.path.isdir(master_dir):
            return customer_dir if selected_type == "customer" else master_dir
        return folder

    def _load_versions(self, base_folder: str):
        self.cbo_script_version["values"] = []
        self.script_version_var.set("")

        if not base_folder:
            return

        type_folder = self._get_type_folder(base_folder)
        if not os.path.isdir(type_folder):
            return

        sub_dirs = [d for d in os.listdir(type_folder) if os.path.isdir(os.path.join(type_folder, d))]

        if not sub_dirs:
            self.cbo_script_version["values"] = [os.path.basename(type_folder)]
            self.script_version_var.set(os.path.basename(type_folder))
            return

        versions = sorted(sub_dirs, key=self._version_key, reverse=True)
        self.cbo_script_version["values"] = versions
        self.script_version_var.set(versions[0])

    def _resolve_target_folder(self, base_folder: str) -> str:
        if not base_folder:
            return ""

        type_folder = self._get_type_folder(base_folder)
        if not os.path.isdir(type_folder):
            return ""

        selected_version = self.script_version_var.get().strip()
        if selected_version:
            candidate = os.path.join(type_folder, selected_version)
            if os.path.isdir(candidate):
                return candidate

        return type_folder

    def load_files(self, base_folder: str):
        self._load_versions(base_folder)
        self._load_files_from_selected(base_folder)

    def _load_files_from_selected(self, base_folder: str):
        target_folder = self._resolve_target_folder(base_folder)
        self.loaded_folder = target_folder

        self.files = scan_migration_files(target_folder)
        self.checked_indices.clear()

        for iid in self.file_tree.get_children():
            self.file_tree.delete(iid)

        for idx, (_, filename, _) in enumerate(self.files):
            self.file_tree.insert("", tk.END, iid=str(idx), values=("[ ]", filename, "👁"))

        script_type = self.script_type_var.get().capitalize()
        script_version = self.script_version_var.get().strip()
        self.app.update_file_count(len(self.files))
        self.app.log(f"Đã tải {len(self.files)} file migration {script_type} (version: {script_version})", "info")

    def _reload_from_connection_folder(self):
        folder = self.app.connection_frame.txt_folder.get().strip()
        if folder:
            self.load_files(folder)

    def _on_type_changed(self):
        if hasattr(self.app, "tenant_frame"):
            self.app.tenant_frame.update_mode_buttons()
        self._reload_from_connection_folder()

    def _on_version_changed(self, _event):
        folder = self.app.connection_frame.txt_folder.get().strip()
        if folder:
            self._load_files_from_selected(folder)

    def _create_new_version_folder(self):
        base_folder = self.app.connection_frame.txt_folder.get().strip()
        if not base_folder:
            messagebox.showwarning("Tạo Version", "Vui lòng chọn Migration Root Folder trước")
            return

        type_folder = self._get_type_folder(base_folder)
        os.makedirs(type_folder, exist_ok=True)

        all_dirs = [d for d in os.listdir(type_folder) if os.path.isdir(os.path.join(type_folder, d))]
        valid_versions = [v for v in all_dirs if self._parse_4part_version(v)]

        if valid_versions:
            latest = sorted(valid_versions, key=self._version_key, reverse=True)[0]
            new_version = self._compute_next_version(latest)
        else:
            new_version = "0.0.0.1"

        new_version_folder = os.path.join(type_folder, new_version)
        if os.path.exists(new_version_folder):
            messagebox.showwarning("Tạo Version", f"Thư mục version đã tồn tại: {new_version}")
            return

        os.makedirs(new_version_folder, exist_ok=False)

        if self.script_type_var.get().lower() == "customer":
            file_name = f"Script_{new_version}_empty.sql"
        else:
            file_name = f"Master_{new_version}_empty.sql"

        file_path = os.path.join(new_version_folder, file_name)
        with open(file_path, "w", encoding="utf-8"):
            pass

        self._load_versions(base_folder)
        self.script_version_var.set(new_version)
        self._load_files_from_selected(base_folder)

        self.app.log(f"Đã tạo version mới: {new_version} | file: {file_name}", "success")
        messagebox.showinfo("Tạo Version", f"Đã tạo {new_version} với file {file_name}")

    def _on_tree_click(self, event):
        region = self.file_tree.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.file_tree.identify_row(event.y)
        col_id = self.file_tree.identify_column(event.x)
        if not row_id:
            return

        index = int(row_id)
        if not (0 <= index < len(self.files)):
            return

        if col_id == "#1":
            if index in self.checked_indices:
                self.checked_indices.remove(index)
                sel_val = "[ ]"
            else:
                self.checked_indices.add(index)
                sel_val = "[x]"
            vals = list(self.file_tree.item(row_id, "values"))
            vals[0] = sel_val
            self.file_tree.item(row_id, values=tuple(vals))

        if col_id == "#3":
            self._open_preview_window(index)

    def _open_preview_window(self, index: int):
        if not (0 <= index < len(self.files)):
            return

        _, filename, full_path = self.files[index]
        try:
            content = read_sql_file(full_path)
        except Exception as e:
            messagebox.showerror("Xem File", f"Không thể đọc file: {e}")
            return

        win = tk.Toplevel(self)
        win.title(f"Xem File - {filename}")
        try:
            win.state("zoomed")
        except tk.TclError:
            win.attributes("-fullscreen", True)

        text = tk.Text(win, wrap=tk.NONE, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4", insertbackground="white")
        text.insert("1.0", content)
        text.config(state=tk.DISABLED)

        scroll_y = ttk.Scrollbar(win, orient=tk.VERTICAL, command=text.yview)
        scroll_x = ttk.Scrollbar(win, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

    def _select_all(self):
        self.checked_indices = set(range(len(self.files)))
        for idx in range(len(self.files)):
            iid = str(idx)
            vals = list(self.file_tree.item(iid, "values"))
            vals[0] = "[x]"
            self.file_tree.item(iid, values=tuple(vals))

    def _deselect_all(self):
        self.checked_indices.clear()
        for idx in range(len(self.files)):
            iid = str(idx)
            vals = list(self.file_tree.item(iid, "values"))
            vals[0] = "[ ]"
            self.file_tree.item(iid, values=tuple(vals))

    def _refresh(self):
        self._reload_from_connection_folder()

    def get_selected_files(self):
        return [self.files[i] for i in sorted(self.checked_indices)]

    def get_all_files_current_version(self):
        return list(self.files)

    def get_selected_version(self):
        return self.script_version_var.get().strip()
