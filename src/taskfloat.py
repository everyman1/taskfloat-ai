#!/usr/bin/env python3
"""
TaskFloat AI — A lightweight floating task manager for Windows.
Built with Python standard library (Tkinter). No third-party dependencies.
"""

import json
import os
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, date


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DATA_FILE = os.path.join(DATA_DIR, "tasks.json")


# ---------------------------------------------------------------------------
# Data layer
# ---------------------------------------------------------------------------
def load_tasks():
    """Load tasks from the JSON data file."""
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def save_tasks(tasks):
    """Persist tasks to the JSON data file."""
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)


def new_task(title):
    """Create a task dict."""
    now = datetime.now().isoformat()
    return {
        "id": now.replace(":", "-").replace(".", "-"),
        "title": title.strip(),
        "completed": False,
        "created_at": now,
        "completed_at": None,
    }


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------
class TaskFloatApp:
    """Main task management window."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TaskFloat AI")
        self.root.geometry("640x520")
        self.root.minsize(480, 360)

        self.tasks = load_tasks()
        self._floating_window = None

        self._build_ui()
        self._refresh_list()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- UI construction ------------------------------------------------

    def _build_ui(self):
        # Header
        header = ttk.Frame(self.root, padding=(12, 8))
        header.pack(fill=tk.X)
        ttk.Label(header, text="TaskFloat AI",
                  font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)
        ttk.Button(header, text="Floating Widget",
                   command=self._toggle_floating).pack(side=tk.RIGHT)

        # --- Add task row ---
        add_frame = ttk.Frame(self.root, padding=(12, 4))
        add_frame.pack(fill=tk.X)

        self._task_var = tk.StringVar()
        self._entry = ttk.Entry(add_frame, textvariable=self._task_var,
                                font=("Segoe UI", 11))
        self._entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self._entry.bind("<Return>", lambda e: self._add_task())
        ttk.Button(add_frame, text="Add Task",
                   command=self._add_task).pack(side=tk.RIGHT)

        # --- Search row ---
        search_frame = ttk.Frame(self.root, padding=(12, 4))
        search_frame.pack(fill=tk.X)

        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *a: self._refresh_list())
        ttk.Entry(search_frame, textvariable=self._search_var,
                  font=("Segoe UI", 10)).pack(fill=tk.X)

        # --- Task list ---
        list_frame = ttk.Frame(self.root, padding=(12, 4))
        list_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("status", "title", "created")
        self._tree = ttk.Treeview(
            list_frame, columns=columns, show="headings",
            selectmode="browse", height=12,
        )
        self._tree.heading("status", text="")
        self._tree.heading("title", text="Task")
        self._tree.heading("created", text="Created")
        self._tree.column("status", width=28, anchor=tk.CENTER, stretch=False)
        self._tree.column("title", width=400)
        self._tree.column("created", width=140, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(list_frame, orient=tk.VERTICAL,
                            command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self._tree.bind("<Double-1>", lambda e: self._toggle_complete())
        self._tree.bind("<Delete>", lambda e: self._delete_task())

        # --- Action buttons ---
        btn_frame = ttk.Frame(self.root, padding=(12, 8))
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="Toggle Complete",
                   command=self._toggle_complete).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_frame, text="Delete Selected",
                   command=self._delete_task).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(btn_frame, text="Refresh",
                   command=self._refresh_list).pack(side=tk.LEFT)

        # Status bar
        self._status_var = tk.StringVar(value="Ready")
        status_bar = ttk.Label(self.root, textvariable=self._status_var,
                               relief=tk.SUNKEN, anchor=tk.W,
                               padding=(8, 2))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    # -- Core operations ------------------------------------------------

    def _add_task(self):
        title = self._task_var.get().strip()
        if not title:
            messagebox.showwarning("Empty task", "Please enter a task title.")
            return
        self.tasks.append(new_task(title))
        save_tasks(self.tasks)
        self._task_var.set("")
        self._refresh_list()
        self._refresh_floating()

    def _toggle_complete(self):
        sel = self._tree.selection()
        if not sel:
            return
        task_id = sel[0]
        for task in self.tasks:
            if task["id"] == task_id:
                task["completed"] = not task["completed"]
                task["completed_at"] = datetime.now().isoformat() if task["completed"] else None
                break
        save_tasks(self.tasks)
        self._refresh_list()
        self._refresh_floating()

    def _delete_task(self):
        sel = self._tree.selection()
        if not sel:
            return
        task_id = sel[0]
        for i, task in enumerate(self.tasks):
            if task["id"] == task_id:
                title = task["title"]
                if messagebox.askyesno("Delete Task", f'Delete "{title}"?'):
                    self.tasks.pop(i)
                    save_tasks(self.tasks)
                break
        self._refresh_list()
        self._refresh_floating()

    def _refresh_list(self):
        """Reload the treeview from self.tasks, applying the search filter."""
        kw = self._search_var.get().strip().lower()
        for row in self._tree.get_children():
            self._tree.delete(row)

        filtered = []
        for t in self.tasks:
            if kw and kw not in t["title"].lower():
                continue
            filtered.append(t)

        for t in filtered:
            status = "✔" if t["completed"] else "○"
            created = datetime.fromisoformat(t["created_at"]).strftime("%m-%d %H:%M")
            self._tree.insert("", tk.END, iid=t["id"],
                              values=(status, t["title"], created))

        done = sum(1 for t in filtered if t["completed"])
        self._status_var.set(f"{len(filtered)} tasks  |  {done} completed")

    # -- Floating widget ------------------------------------------------

    def _toggle_floating(self):
        if self._floating_window and self._floating_window.winfo_exists():
            self._floating_window.destroy()
            self._floating_window = None
        else:
            self._open_floating()

    def _open_floating(self):
        self._floating_window = TaskFloatWidget(self._on_floating_close)
        self._refresh_floating()

    def _on_floating_close(self):
        self._floating_window = None

    def _refresh_floating(self):
        if self._floating_window and self._floating_window.winfo_exists():
            self._floating_window.refresh(self.tasks)

    def _on_close(self):
        if self._floating_window and self._floating_window.winfo_exists():
            self._floating_window.destroy()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


# ---------------------------------------------------------------------------
# Floating always-on-top widget
# ---------------------------------------------------------------------------
class TaskFloatWidget(tk.Toplevel):
    """A compact always-on-top window that shows today's tasks & recent uncompleted."""

    def __init__(self, on_close_callback):
        super().__init__()
        self.overrideredirect(True)  # no title bar – we draw our own
        self.attributes("-topmost", True)
        self._on_close = on_close_callback

        # Position: top-right corner
        sw = self.winfo_screenwidth()
        self.geometry(f"280x380+{sw - 300}+50")

        self._build_ui()
        self._make_draggable()

        self.protocol("WM_DELETE_WINDOW", self._do_close)

    def _build_ui(self):
        # Custom title bar
        title_bar = tk.Frame(self, bg="#2c3e50", height=28)
        title_bar.pack(fill=tk.X)
        title_bar.pack_propagate(False)

        tk.Label(title_bar, text="TaskFloat AI", fg="white",
                 bg="#2c3e50", font=("Segoe UI", 10, "bold"),
                 anchor=tk.W).pack(side=tk.LEFT, padx=8)

        self._close_btn = tk.Label(title_bar, text="✕", fg="white",
                                    bg="#2c3e50", cursor="hand2",
                                    font=("Segoe UI", 10))
        self._close_btn.pack(side=tk.RIGHT, padx=8)
        self._close_btn.bind("<Button-1>", lambda e: self._do_close())

        # Body
        body = tk.Frame(self, bg="#f5f6fa")
        body.pack(fill=tk.BOTH, expand=True)

        # Sections
        self._today_frame = tk.Frame(body, bg="#f5f6fa")
        self._today_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(6, 0))

        self._recent_frame = tk.Frame(body, bg="#f5f6fa")
        self._recent_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

    def _make_draggable(self):
        self._drag_start_x = 0
        self._drag_start_y = 0
        # The title bar is the drag handle. Bind to it and its children.
        self._bind_drag(self)

    def _bind_drag(self, widget):
        if widget is self._close_btn:
            return
        for child in widget.winfo_children():
            self._bind_drag(child)
        widget.bind("<ButtonPress-1>", self._drag_start)
        widget.bind("<B1-Motion>", self._drag_move)

    def _drag_start(self, event):
        self._drag_start_x = event.x_root - self.winfo_x()
        self._drag_start_y = event.y_root - self.winfo_y()

    def _drag_move(self, event):
        self.geometry(f"+{event.x_root - self._drag_start_x}+"
                      f"{event.y_root - self._drag_start_y}")

    def _do_close(self):
        self.destroy()
        self._on_close()

    def refresh(self, all_tasks):
        """Rebuild content from the master task list."""
        today_str = date.today().isoformat()

        # Clear
        for w in self._today_frame.winfo_children():
            w.destroy()
        for w in self._recent_frame.winfo_children():
            w.destroy()

        today_tasks = [t for t in all_tasks
                       if not t["completed"]
                       and t["created_at"].startswith(today_str)]
        recent_pending = [t for t in all_tasks
                          if not t["completed"]
                          and not t["created_at"].startswith(today_str)]

        self._draw_section(self._today_frame, "Today's Tasks",
                           today_tasks, "#27ae60")
        self._draw_section(self._recent_frame, "Pending",
                           recent_pending, "#e67e22")

    @staticmethod
    def _draw_section(parent, title, tasks, color):
        header = tk.Label(parent, text=title, bg="#f5f6fa",
                          fg=color, font=("Segoe UI", 9, "bold"),
                          anchor=tk.W)
        header.pack(fill=tk.X, pady=(4, 2))

        if not tasks:
            empty = tk.Label(parent, text="(no tasks)", bg="#f5f6fa",
                             fg="#b0b0b0", font=("Segoe UI", 8),
                             anchor=tk.W)
            empty.pack(fill=tk.X, padx=4)
            return

        for t in tasks[:8]:  # show at most 8
            txt = t["title"]
            if len(txt) > 28:
                txt = txt[:27] + "…"
            lbl = tk.Label(parent, text=f"○  {txt}", bg="#f5f6fa",
                           fg="#2d3436", font=("Segoe UI", 8),
                           anchor=tk.W, justify=tk.LEFT)
            lbl.pack(fill=tk.X, padx=4, pady=1)

        if len(tasks) > 8:
            more = tk.Label(parent, text=f"  ... and {len(tasks) - 8} more",
                            bg="#f5f6fa", fg="#b0b0b0",
                            font=("Segoe UI", 7, "italic"))
            more.pack(fill=tk.X, padx=4)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    app = TaskFloatApp()
    app.run()


if __name__ == "__main__":
    main()
