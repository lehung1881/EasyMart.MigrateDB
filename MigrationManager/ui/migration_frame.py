import tkinter as tk
from tkinter import ttk
from core.migrator import scan_migration_files, read_sql_file


class MigrationFrame(ttk.LabelFrame):
    def __init__(self, parent, app):
        super().__init__(parent, text="📂 Migration Files", padding=8)
        self.app = app
        self.files = []  # List of (version, filename, full_path)

        # Buttons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(
            btn_frame, text="✅ Select All", command=self._select_all
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            btn_frame, text="❌ Deselect", command=self._deselect_all
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            btn_frame, text="🔄 Refresh", command=self._refresh
        ).pack(side=tk.LEFT)

        # File list with checkboxes
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        self.file_listbox = tk.Listbox(
            list_frame,
            selectmode=tk.EXTENDED,
            font=("Consolas", 10),
            activestyle="none",
        )
        scrollbar = ttk.Scrollbar(
            list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview
        )
        self.file_listbox.configure(yscrollcommand=scrollbar.set)

        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Checkbox tracking
        self.check_vars = []

        # Bind selection event
        self.file_listbox.bind("<<ListboxSelect>>", self._on_file_select)

        # Preview
        ttk.Label(self, text="📄 File Preview:", style="Header.TLabel").pack(
            anchor=tk.W
        )
        self.txt_preview = tk.Text(
            self,
            height=8,
            font=("Consolas", 9),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="white",
            state=tk.DISABLED,
            wrap=tk.NONE,
        )
        preview_scroll = ttk.Scrollbar(
            self, orient=tk.VERTICAL, command=self.txt_preview.yview
        )
        self.txt_preview.configure(yscrollcommand=preview_scroll.set)

        self.txt_preview.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        preview_scroll.pack(fill=tk.Y, side=tk.RIGHT)

    def load_files(self, folder: str):
        self.files = scan_migration_files(folder)
        self.file_listbox.delete(0, tk.END)
        self.check_vars.clear()

        for version, filename, _ in self.files:
            self.file_listbox.insert(tk.END, f"  ☐  {filename}")
            self.check_vars.append(False)

        self.app.update_file_count(len(self.files))
        self.app.log(
            f"📂 Đã load {len(self.files)} migration files", "info"
        )

        # Bind click to toggle checkbox
        self.file_listbox.bind("<Button-1>", self._toggle_check)

    def _toggle_check(self, event):
        index = self.file_listbox.nearest(event.y)
        if 0 <= index < len(self.files):
            self.check_vars[index] = not self.check_vars[index]
            version, filename, _ = self.files[index]
            prefix = "  ☑" if self.check_vars[index] else "  ☐"
            self.file_listbox.delete(index)
            self.file_listbox.insert(index, f"{prefix}  {filename}")

            # Show preview
            self._show_preview(index)

    def _on_file_select(self, event):
        selection = self.file_listbox.curselection()
        if selection:
            self._show_preview(selection[0])

    def _show_preview(self, index: int):
        if 0 <= index < len(self.files):
            _, _, full_path = self.files[index]
            try:
                content = read_sql_file(full_path)
                self.txt_preview.config(state=tk.NORMAL)
                self.txt_preview.delete("1.0", tk.END)
                self.txt_preview.insert("1.0", content)
                self.txt_preview.config(state=tk.DISABLED)
            except Exception as e:
                self.txt_preview.config(state=tk.NORMAL)
                self.txt_preview.delete("1.0", tk.END)
                self.txt_preview.insert("1.0", f"Error: {e}")
                self.txt_preview.config(state=tk.DISABLED)

    def _select_all(self):
        for i in range(len(self.files)):
            self.check_vars[i] = True
            _, filename, _ = self.files[i]
            self.file_listbox.delete(i)
            self.file_listbox.insert(i, f"  ☑  {filename}")

    def _deselect_all(self):
        for i in range(len(self.files)):
            self.check_vars[i] = False
            _, filename, _ = self.files[i]
            self.file_listbox.delete(i)
            self.file_listbox.insert(i, f"  ☐  {filename}")

    def _refresh(self):
        folder = self.app.connection_frame.txt_folder.get()
        if folder:
            self.load_files(folder)

    def get_selected_files(self):
        """Trả về list (version, filename, full_path) đã được chọn"""
        return [
            self.files[i]
            for i in range(len(self.files))
            if self.check_vars[i]
        ]