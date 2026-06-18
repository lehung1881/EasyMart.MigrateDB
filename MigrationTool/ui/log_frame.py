import tkinter as tk
from tkinter import ttk
from datetime import datetime


class LogFrame(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text="Log / Output", padding=8)
        self.app = app

        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(toolbar, text="Clear", command=self.clear).pack(side=tk.LEFT)

        self.txt_log = tk.Text(
            self,
            height=10,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 9),
            bg="#111111",
            fg="#e8e8e8",
            insertbackground="#ffffff",
        )
        self.txt_log.pack(fill=tk.BOTH, expand=True)

        self.txt_log.tag_configure("info", foreground="#e8e8e8")
        self.txt_log.tag_configure("success", foreground="#4caf50")
        self.txt_log.tag_configure("warning", foreground="#ff9800")
        self.txt_log.tag_configure("error", foreground="#f44336")

    def log(self, message: str, level: str = "info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{timestamp}] {message}\n"
        self.txt_log.configure(state=tk.NORMAL)
        self.txt_log.insert(tk.END, line, level if level in {"info", "success", "warning", "error"} else "info")
        self.txt_log.see(tk.END)
        self.txt_log.configure(state=tk.DISABLED)

    def clear(self):
        self.txt_log.configure(state=tk.NORMAL)
        self.txt_log.delete("1.0", tk.END)
        self.txt_log.configure(state=tk.DISABLED)
