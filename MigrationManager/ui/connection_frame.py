import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from core.config import load_config, save_config
from core.db_manager import DBManager


class ConnectionFrame(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text="Connection Settings", padding=10)
        self.app = app
        self.show_password = False

        config = load_config()

        row1 = ttk.Frame(self)
        row1.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(row1, text="Host:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_host = ttk.Entry(row1, width=20)
        self.txt_host.insert(0, config.get("host", "localhost"))
        self.txt_host.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row1, text="Port:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_port = ttk.Entry(row1, width=8)
        self.txt_port.insert(0, config.get("port", "3306"))
        self.txt_port.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row1, text="User:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_user = ttk.Entry(row1, width=18)
        self.txt_user.insert(0, config.get("user", "root"))
        self.txt_user.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row1, text="Password:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_password = ttk.Entry(row1, width=18, show="*")
        self.txt_password.insert(0, config.get("password", ""))
        self.txt_password.pack(side=tk.LEFT, padx=(0, 4))

        self.btn_toggle_pass = ttk.Button(row1, text="Show", width=6, command=self._toggle_password)
        self.btn_toggle_pass.pack(side=tk.LEFT, padx=(0, 12))

        row2 = ttk.Frame(self)
        row2.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(row2, text="Master database:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_master_db = ttk.Entry(row2, width=28)
        self.txt_master_db.insert(0, config.get("master_database", ""))
        self.txt_master_db.pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(row2, text="Migration Root Folder:").pack(side=tk.LEFT, padx=(0, 4))
        self.txt_folder = ttk.Entry(row2, width=36)
        self.txt_folder.insert(0, config.get("migration_folder", ""))
        self.txt_folder.pack(side=tk.LEFT, padx=(0, 4))

        ttk.Button(row2, text="Browse", command=self._browse_folder).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Button(row2, text="Test Connection", command=self._test_connection).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(row2, text="Save Config", command=self._save_config).pack(side=tk.LEFT, padx=(0, 6))

    def _toggle_password(self):
        self.show_password = not self.show_password
        self.txt_password.config(show="" if self.show_password else "*")
        self.btn_toggle_pass.config(text="Hide" if self.show_password else "Show")

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Select Migration Folder")
        if folder:
            self.txt_folder.delete(0, tk.END)
            self.txt_folder.insert(0, folder)
            self.app.migration_frame.load_files(folder)

    def _test_connection(self):
        db = self._create_db_manager()
        success, msg = db.test_connection()
        if success:
            self.app.db_manager = db
            self.app.update_connection_status(True, f"{self.txt_host.get()}:{self.txt_port.get()}")
            self.app.log("Connection successful", "success")
            messagebox.showinfo("Kết nối", msg)
        else:
            self.app.update_connection_status(False)
            self.app.log(msg, "error")
            messagebox.showerror("Lỗi kết nối", msg)

    def _save_config(self):
        config = {
            "host": self.txt_host.get(),
            "port": self.txt_port.get(),
            "user": self.txt_user.get(),
            "password": self.txt_password.get(),
            "master_database": self.txt_master_db.get().strip(),
            "migration_folder": self.txt_folder.get(),
        }
        save_config(config)
        self.app.log("Saved config", "success")
        messagebox.showinfo("Lưu cấu hình", "Đã lưu cấu hình thành công")

    def _create_db_manager(self) -> DBManager:
        return DBManager(
            host=self.txt_host.get(),
            port=int(self.txt_port.get() or 3306),
            user=self.txt_user.get(),
            password=self.txt_password.get(),
        )

    def get_db_manager(self) -> DBManager:
        return self._create_db_manager()

    def get_master_database(self) -> str:
        return self.txt_master_db.get().strip()


