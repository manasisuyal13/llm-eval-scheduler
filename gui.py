import queue
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from jobs.tasks import JOB_TYPES, get_task, script_task
from scheduler.scheduler import Scheduler
from scheduler.storage import Storage

COLUMNS = {"name": ("Name", 170), "every": ("Schedule", 100), "status": ("Status", 90),
           "last": ("Last run", 120), "next": ("Next run", 120),
           "runs": ("Succeeded", 80), "fails": ("Failed", 70)}


def clock(value):
    return value.strftime("%a %H:%M:%S") if value else "-"


class SchedulerApp:
    def __init__(self, root):
        self.root = root
        self.results = queue.Queue()  # job threads report each finished run here
        self.scheduler = Scheduler(on_done=lambda job, ok: self.results.put(
            (job.name, job.last_run, ok, job.last_duration, job.message)))
        self.storage = Storage()
        root.title("Job Scheduler")
        root.geometry("880x580")
        root.minsize(840, 500)

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Treeview", rowheight=26)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

        form = ttk.LabelFrame(root, text="New job", padding=10)
        form.pack(fill="x", padx=10, pady=10)
        ttk.Label(form, text="Name").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Task").grid(row=0, column=1, sticky="w", padx=10)
        ttk.Label(form, text="Seconds / HH:MM / mon HH:MM").grid(row=0, column=2, sticky="w")
        self.name_entry = ttk.Entry(form, width=26)
        self.name_entry.grid(row=1, column=0)
        self.kind = ttk.Combobox(form, values=list(JOB_TYPES), state="readonly", width=22)
        self.kind.current(0)
        self.kind.grid(row=1, column=1, padx=10)
        self.interval_entry = ttk.Entry(form, width=28)
        self.interval_entry.grid(row=1, column=2)
        self.repeat = tk.BooleanVar(value=True)
        ttk.Checkbutton(form, text="Repeat", variable=self.repeat).grid(row=1, column=3, padx=10)
        ttk.Button(form, text="Add job", command=self.add_job).grid(row=1, column=4)

        # Bottom widgets are packed first so resizing never hides them
        self.status = ttk.Label(root, text="Scheduler stopped.", padding=(10, 4))
        self.status.pack(side="bottom", fill="x")
        bar = ttk.Frame(root, padding=10)
        bar.pack(side="bottom", fill="x")
        self.start_button = ttk.Button(bar, text="Start", command=self.start)
        self.stop_button = ttk.Button(bar, text="Stop", command=self.stop, state="disabled")
        self.start_button.pack(side="left")
        self.stop_button.pack(side="left", padx=5)
        ttk.Button(bar, text="Export history", command=self.export).pack(side="left", padx=5)
        ttk.Button(bar, text="View history", command=self.show_history).pack(side="left")
        ttk.Button(bar, text="Clear all", command=self.clear).pack(side="right")
        ttk.Button(bar, text="Delete", command=self.delete).pack(side="right", padx=5)
        ttk.Button(bar, text="Pause / Resume", command=self.pause).pack(side="right")

        log = ttk.LabelFrame(root, text="Activity log", padding=5)
        log.pack(side="bottom", fill="x", padx=10)
        self.feed = tk.Listbox(log, height=7, borderwidth=0, font=("Consolas", 10))
        self.feed.pack(fill="x")

        self.table = ttk.Treeview(root, columns=list(COLUMNS), show="headings")
        for key, (title, width) in COLUMNS.items():
            self.table.heading(key, text=title)
            self.table.column(key, width=width)
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.load()
        root.bind("<Return>", lambda _event: self.add_job())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.name_entry.focus()
        self.auto_refresh()

    def say(self, message):
        self.status.config(text=message)

    def load(self):
        for name, task, interval, repeat, paused in self.storage.load_jobs():
            func = get_task(task)
            if func:
                job = self.scheduler.add_job(name, func, interval, bool(repeat))
                job.paused = bool(paused)

    def save(self):
        names = {func: task for task, func in JOB_TYPES.items() if func}
        self.storage.save_jobs(
            [(j.name, getattr(j.func, "task_name", names.get(j.func)),
              j.interval, j.repeat, j.paused)
             for j in self.scheduler.jobs if j.next_run is not None])

    def add_job(self):
        func = JOB_TYPES[self.kind.get()]
        if func is None:
            path = filedialog.askopenfilename(filetypes=[("Python", "*.py")])
            if not path:
                return
            func = script_task(path)
        try:
            job = self.scheduler.add_job(self.name_entry.get(), func,
                                         self.interval_entry.get(), self.repeat.get())
        except ValueError as error:
            self.say(str(error))
            return
        self.name_entry.delete(0, "end")
        self.interval_entry.delete(0, "end")
        self.say(f"Added '{job.name}'.")
        self.refresh()
        self.save()

    def selected_ids(self):
        return [int(item) for item in self.table.selection()]

    def delete(self):
        for job_id in self.selected_ids():
            self.scheduler.remove_job(job_id)
        self.refresh()
        self.save()

    def pause(self):
        for job_id in self.selected_ids():
            self.scheduler.toggle_pause(job_id)
        self.refresh()
        self.save()

    def clear(self):
        if messagebox.askyesno("Clear all", "Delete every job?"):
            self.scheduler.clear()
            self.refresh()
            self.save()

    def export(self):
        target = filedialog.asksaveasfilename(defaultextension=".csv",
                                              filetypes=[("CSV", "*.csv")])
        if target:
            self.storage.export_csv(target)
            self.say("History exported.")

    def show_history(self):
        window = tk.Toplevel(self.root)
        window.title("Run history")
        window.geometry("760x360")
        choice = ttk.Combobox(window, values=["All", "success", "failed"], state="readonly")
        choice.current(0)
        choice.pack(anchor="w", padx=10, pady=5)
        columns = ["Finished", "Job", "Status", "Seconds", "Message"]
        table = ttk.Treeview(window, columns=columns, show="headings")
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=120)
        table.pack(fill="both", expand=True)

        def fill(_event=None):
            table.delete(*table.get_children())
            for row in self.storage.history(choice.get()):
                table.insert("", "end", values=row)

        choice.bind("<<ComboboxSelected>>", fill)
        fill()

    def start(self):
        self.scheduler.start()
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.say("Scheduler running.")

    def stop(self):
        self.scheduler.stop()
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.say("Scheduler stopped.")

    def close(self):
        self.scheduler.stop()
        self.save()
        self.root.destroy()

    def refresh(self):
        jobs = {str(job.job_id): job for job in self.scheduler.jobs}
        for item in self.table.get_children():
            if item not in jobs:
                self.table.delete(item)
        for item, job in jobs.items():
            upcoming = None if job.paused else job.next_run
            values = (job.name, job.interval, job.status, clock(job.last_run),
                      clock(upcoming), job.run_count, job.fail_count)
            if self.table.exists(item):
                self.table.item(item, values=values)  # keeps the selection
            else:
                self.table.insert("", "end", iid=item, values=values)
        self.drain()

    def drain(self):
        while not self.results.empty():
            name, finished, ok, duration, message = self.results.get()
            text = message if ok else f"Failed: {message}"
            self.feed.insert(0, f"{clock(finished)}  {name}: {text}")
            self.feed.delete(100, "end")
            self.storage.log_run(finished.isoformat(timespec="seconds"), name,
                                 "success" if ok else "failed", round(duration, 3), text)
            self.save()

    def auto_refresh(self):
        self.refresh()
        self.root.after(500, self.auto_refresh)