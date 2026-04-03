import tkinter as tk
from tkinter import ttk

from core.db_manager import DBManager
from ui.connection_frame import ConnectionFrame
from ui.log_frame import LogFrame
from ui.migration_frame import MigrationFrame
from ui.tenant_frame import TenantFrame


class MigrationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MySQL Migration Manager")
        self.geometry("1280x820")
        self.minsize(1024, 680)
        try:
            self.state("zoomed")
        except tk.TclError:
            self.attributes("-fullscreen", True)

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self._configure_styles()

        self.db_manager: DBManager | None = None

        self.connection_frame = ConnectionFrame(self, self)
        self.connection_frame.pack(fill=tk.X, padx=8, pady=(8, 4))

        middle_pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        middle_pane.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        self.migration_frame = MigrationFrame(middle_pane, self)
        self.tenant_frame = TenantFrame(middle_pane, self)

        middle_pane.add(self.migration_frame, weight=45)
        middle_pane.add(self.tenant_frame, weight=55)

        self.log_frame = LogFrame(self, self)
        self.log_frame.pack(fill=tk.BOTH, expand=False, padx=8, pady=(4, 4))
        self.log_frame.configure(height=220)

        self._create_status_bar()

    def _configure_styles(self):
        self.style.configure("Header.TLabel", font=("Segoe UI", 10, "bold"))

    def _create_status_bar(self):
        status_frame = ttk.Frame(self, relief=tk.SUNKEN)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.lbl_conn_status = ttk.Label(status_frame, text="Disconnected", padding=(8, 2))
        self.lbl_conn_status.pack(side=tk.LEFT)

        ttk.Separator(status_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        self.lbl_file_count = ttk.Label(status_frame, text="0 migration files", padding=(8, 2))
        self.lbl_file_count.pack(side=tk.LEFT)

        ttk.Separator(status_frame, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=4)

        self.lbl_time = ttk.Label(status_frame, text="", padding=(8, 2))
        self.lbl_time.pack(side=tk.RIGHT)
        self._update_clock()

    def _update_clock(self):
        from datetime import datetime

        self.lbl_time.config(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self._update_clock)

    def update_connection_status(self, connected: bool, info: str = ""):
        if connected:
            self.lbl_conn_status.config(text=f"Connected: {info}")
        else:
            self.lbl_conn_status.config(text="Disconnected")

    def update_file_count(self, count: int):
        self.lbl_file_count.config(text=f"{count} migration files")

    def log(self, message: str, level: str = "info"):
        self.log_frame.log(message, level)
