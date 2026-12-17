"""Lag Doctor window. Run directly with ``python gui.py``."""
import csv
import ctypes
import os
import queue
import subprocess
import threading
import time
import tkinter as tk
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from itertools import pairwise
from tkinter import filedialog, ttk

from lag_doctor import clean_host, diagnose, find_router, is_bad, ping

try:
    import psutil
except ImportError:
    psutil = None

PUBLIC = ["1.1.1.1", "8.8.8.8"]   # two, so one bad server isn't blamed on your provider
TIMELINE_WINDOW = timedelta(minutes=5)
REPORT_RETENTION = timedelta(days=1)

ADVICE = {
    "ok": ("#1e3627", "All good",
           "Your connection looks healthy."),
    "home": ("#421d1d", "Problem at home: Wi-Fi, cable or router\n",
                         ("1. Plug in an Ethernet cable, or move closer to the router.\n"
                            "2. Pause downloads and streams.\n3. Restart the router.")),
    "isp": ("#3f4216", "Likely Internet provider\n",
                        ("1. Restart your modem.\n2. Check your provider's outage page.\n"
                         "3. If it keeps happening, send them your event list.")),
    "server": ("#351e5e", "Likely the game server, or the route to it\n",
                             ("Your home and internet look fine.\n1. Try switching to another game server region.\n"
                                "2. Check the game's status page.")),
    "route": ("#443617", "One outside server is slow\n",
              "Your connection is mostly fine. No action needed unless your game lags too."),
}

def dark_title_bar(window):
    """Windows 10/11: match the title bar to the app. Does nothing elsewhere."""
    try:
        window.update_idletasks()
        handle = ctypes.windll.user32.GetParent(window.winfo_id())
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            handle, 20, ctypes.byref(value), ctypes.sizeof(value))
    except (AttributeError, OSError):
        pass

class App:
    BG, CARD, TEXT, MUTED = "#0f172a", "#1e293b", "#f8fafc", "#94a3b8"

    def __init__(self, root):
        self.root = root
        self.results = queue.Queue()
        self.stop = None
        self.session_samples = deque()
        self.timeline = deque()
        self.report_rows = deque()
        self.last_pc_sample = 0
        self.last_retention_check = 0
        self.gpu_note = "GPU telemetry requires NVIDIA's nvidia-smi; otherwise shown as unavailable."
        root.title("Game Doctor")
        root.configure(bg=self.BG, padx=16, pady=16)
        root.minsize(640, 620)
        self.app_icons = [self.make_app_icon(size) for size in (32, 64)]
        root.iconphoto(True, *self.app_icons)
        dark_title_bar(root)
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=self.BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=self.CARD, foreground=self.TEXT,
                             padding=(14, 8), font=("Segoe UI", 10, "bold"))
        self.style.map("TNotebook.Tab", background=[("selected", "#2563eb")],
                       foreground=[("selected", self.TEXT)])
        self.style.configure("Accent.TButton", background="#2563eb", foreground=self.TEXT,
                     padding=(12, 6), borderwidth=0,
                     font=("Segoe UI", 9, "bold"), focuscolor="#2563eb")
        self.style.map("Accent.TButton",
                       background=[("disabled", "#334155"), ("pressed", "#1d4ed8"),
                                   ("active", "#1d4ed8")],
                       foreground=[("disabled", self.MUTED), ("!disabled", self.TEXT)])
        self.style.configure("Treeview", background=self.CARD, fieldbackground=self.CARD,
                             foreground=self.TEXT, rowheight=25, borderwidth=0)
        self.style.configure("Treeview.Heading", background="#334155", foreground=self.TEXT)

        top = tk.Frame(root, bg=self.BG)
        top.pack(fill="x", pady=(0, 12))
        tk.Label(top, text="Game server (optional)", bg=self.BG, fg=self.MUTED).pack(side="left")
        self.server = tk.Entry(top, width=22, bg=self.CARD, fg=self.TEXT,
                               insertbackground=self.TEXT, disabledbackground=self.CARD,
                               disabledforeground=self.MUTED, relief="flat", borderwidth=0)
        self.server.pack(side="left", padx=8, ipady=5)
        self.button = ttk.Button(top, text="Start", width=8, command=self.toggle,
                                 style="Accent.TButton", cursor="hand2")
        self.button.pack(side="right")
        help_icon = tk.Label(top, text="?", width=3, bg=self.CARD, fg=self.TEXT,
                             cursor="hand2")
        help_icon.pack(side="left", ipady=3)
        self.help_hint = tk.Toplevel(root)
        self.help_hint.withdraw()
        self.help_hint.overrideredirect(True)
        tk.Label(self.help_hint,
                 text="Optional: enter the game server's IP or hostname, not the game's website.\n"
                      "Leave blank if unknown.",
                 bg="#334155", fg=self.TEXT, padx=10, pady=7, justify="left").pack()

        def show_hint(_event):
            self.help_hint.update_idletasks()
            x = help_icon.winfo_rootx() + help_icon.winfo_width() + 8
            y = help_icon.winfo_rooty()
            width, height = self.help_hint.winfo_reqwidth(), self.help_hint.winfo_reqheight()
            if x + width > root.winfo_screenwidth():
                x = help_icon.winfo_rootx() - width - 8
            if y + height > root.winfo_screenheight():
                y = root.winfo_screenheight() - height - 8
            self.help_hint.geometry(f"+{max(0, x)}+{max(0, y)}")
            self.help_hint.deiconify()
            self.help_hint.lift()

        help_icon.bind("<Enter>", show_hint)
        help_icon.bind("<Leave>", lambda _event: self.help_hint.withdraw())

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True)
        self.timeline_tab = tk.Frame(self.tabs, bg=self.BG, padx=10, pady=10)
        self.health_tab = tk.Frame(self.tabs, bg=self.BG, padx=10, pady=10)
        self.report_tab = tk.Frame(self.tabs, bg=self.BG, padx=10, pady=10)
        self.tabs.add(self.timeline_tab, text="Lag timeline")
        self.tabs.add(self.health_tab, text="PC Health")
        self.tabs.add(self.report_tab, text="Combined view")
        self.build_timeline_tab()
        self.build_health_tab()
        self.build_report_tab()
        self.root.after(200, self.refresh)

    def build_timeline_tab(self):
        tk.Label(self.timeline_tab, text="Session activity", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(self.timeline_tab, text="Network latency only. Spikes are highlighted in red; "
             "connected lines show the rolling five-minute window.",
                 bg=self.BG, fg=self.MUTED).pack(anchor="w", pady=(2, 8))
        self.chart = tk.Canvas(self.timeline_tab, bg=self.CARD, height=350,
                               highlightthickness=0)
        self.chart.pack(fill="both", expand=True)
        self.chart.bind("<Configure>", lambda _e: self.draw_timeline())
        self.timeline_status = tk.Label(self.timeline_tab, text="Press Start to begin a session.",
                                        bg=self.BG, fg=self.MUTED, anchor="w")
        self.timeline_status.pack(fill="x", pady=(8, 0))

    def build_health_tab(self):
        tk.Label(self.health_tab, text="Live PC health", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(self.health_tab, text="Updated about once per second.", bg=self.BG,
                 fg=self.MUTED).pack(anchor="w", pady=(2, 10))
        self.health_values = {}
        for key, title in (("cpu", "CPU"), ("memory", "Memory"),
                           ("disk", "Disk storage"), ("gpu", "GPU")):
            card = tk.Frame(self.health_tab, bg=self.CARD, padx=14, pady=12)
            card.pack(fill="x", pady=4)
            tk.Label(card, text=title, bg=self.CARD, fg=self.MUTED,
                     font=("Segoe UI", 10, "bold")).pack(anchor="w")
            value = tk.Label(card, text="Waiting for metrics...", bg=self.CARD,
                             fg=self.TEXT, font=("Segoe UI", 15, "bold"))
            value.pack(anchor="w", pady=(3, 0))
            self.health_values[key] = value
        self.health_advice = tk.Label(self.health_tab, text="", bg="#1e293b", fg=self.TEXT,
                                      justify="left", anchor="nw", padx=14, pady=12,
                                      wraplength=540)
        self.health_advice.pack(fill="x", pady=(10, 0))
        self.health_advice.bind("<Configure>", lambda e: self.health_advice.config(
            wraplength=max(200, e.width - 24)))
        if psutil is None:
            self.health_values["cpu"].config(text="Install requirements.txt to enable PC metrics")

    def build_report_tab(self):
        self.report_banner = tk.Frame(self.report_tab, bg=self.CARD, padx=14, pady=10)
        self.report_banner.pack(fill="x", pady=(0, 10))
        self.report_title = tk.Label(self.report_banner, text="Press Start, then play",
                                     bg=self.CARD, fg=self.TEXT,
                                     font=("Segoe UI", 14, "bold"), anchor="w")
        self.report_title.pack(fill="x")
        self.report_tip = tk.Label(self.report_banner, text="Turn off any VPN first.",
                                   bg=self.CARD, fg=self.TEXT, justify="left", anchor="w",
                                   wraplength=560)
        self.report_tip.pack(fill="x", pady=(5, 0))
        self.report_tip.bind("<Configure>", lambda e: self.report_tip.config(
            wraplength=max(200, e.width - 8)))
        heading = tk.Frame(self.report_tab, bg=self.BG)
        heading.pack(fill="x")
        tk.Label(heading, text="Combined network + PC evidence", bg=self.BG, fg=self.TEXT,
                 font=("Segoe UI", 15, "bold")).pack(side="left")
        tk.Button(heading, text="Export CSV...", command=self.export_csv,
                  bg="#2563eb", fg=self.TEXT, relief="flat", padx=12, pady=6,
                  cursor="hand2").pack(side="right")
        self.report_summary = tk.Label(self.report_tab,
                                       text="Start monitoring to build a timestamped report.",
                                       bg=self.BG, fg=self.MUTED, justify="left", anchor="w")
        self.report_summary.pack(fill="x", pady=(8, 10))
        columns = ("time", "router", "internet", "game", "cpu", "memory", "disk", "gpu",
               "verdict")
        labels = ("Timestamp", "Router", "Internet", "Game", "CPU", "Memory", "Disk",
              "GPU", "Finding")
        widths = (132, 65, 68, 65, 50, 59, 54, 50, 100)
        table_frame = tk.Frame(self.report_tab, bg=self.BG)
        table_frame.pack(fill="both", expand=True)
        self.report_table = ttk.Treeview(table_frame, columns=columns, show="headings", height=12)
        for column, label, width in zip(columns, labels, widths):
            self.report_table.heading(column, text=label)
            self.report_table.column(column, width=width, minwidth=55, stretch=True,
                                     anchor="center")
        vertical_scroll = ttk.Scrollbar(table_frame, orient="vertical",
                        command=self.report_table.yview)
        horizontal_scroll = ttk.Scrollbar(table_frame, orient="horizontal",
                          command=self.report_table.xview)
        self.report_table.configure(yscrollcommand=vertical_scroll.set,
                        xscrollcommand=horizontal_scroll.set)
        self.report_table.grid(row=0, column=0, sticky="nsew")
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        tk.Label(self.report_tab, text="The export includes each sample and PC health "
                 "metrics. GPU is blank if this system cannot report utilization.",
                 bg=self.BG, fg=self.MUTED, justify="left").pack(fill="x", pady=(8, 0))

    @staticmethod
    def make_app_icon(size):
        """Draw a small network heartbeat icon using Tk's built-in photo image."""
        image = tk.PhotoImage(width=size, height=size)
        scale = size / 32
        points = [(4, 16), (10, 16), (13, 9), (17, 24),
                  (21, 12), (24, 16), (28, 16)]
        rows = []
        for y in range(size):
            row = []
            for x in range(size):
                nx, ny = (x + 0.5) / scale, (y + 0.5) / scale
                edge = (3 <= nx <= 29 and 3 <= ny <= 29 and
                        (nx < 5 or nx > 27 or ny < 5 or ny > 27))
                color = "#2563eb" if edge else "#0f172a"
                for start, end in pairwise(points):
                    dx, dy = end[0] - start[0], end[1] - start[1]
                    length_squared = dx * dx + dy * dy
                    along = max(0, min(1, ((nx - start[0]) * dx +
                                           (ny - start[1]) * dy) / length_squared))
                    distance = ((nx - start[0] - along * dx) ** 2 +
                                (ny - start[1] - along * dy) ** 2) ** 0.5
                    if distance <= 0.9:
                        color = "#67e8f9"
                        break
                row.append(color)
            rows.append("{" + " ".join(row) + "}")
        image.put(" ".join(rows))
        return image

    @staticmethod
    def format_ms(ms):
        return "lost" if ms is None else f"{ms:.0f} ms"

    def sample_pc(self):
        if psutil is None:
            return {"cpu": None, "memory": None, "disk": None, "gpu": None}
        try:
            cpu = psutil.cpu_percent()
            memory = psutil.virtual_memory().percent
            disk = psutil.disk_usage(os.path.abspath(os.sep)).percent
        except (OSError, AttributeError):
            cpu = memory = disk = None
        gpu = None
        try:
            result = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu",
                                     "--format=csv,noheader,nounits"], capture_output=True,
                                    text=True, timeout=1, check=False,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if result.returncode == 0:
                gpu = float(result.stdout.splitlines()[0].strip())
        except (OSError, subprocess.SubprocessError, ValueError, IndexError):
            pass
        return {"cpu": cpu, "memory": memory, "disk": disk, "gpu": gpu}

    def update_health(self, metrics):
        for key, value in metrics.items():
            self.health_values[key].config(
                text=f"{value:.0f}%" if value is not None else
                ("Not available" if key == "gpu" else "Unavailable"))
        advice = []
        if metrics["memory"] is not None and metrics["memory"] >= 90:
            advice.append("Memory is nearly full; close your browser or other unused apps.")
        if metrics["cpu"] is not None and metrics["cpu"] >= 90:
            advice.append("CPU use is very high; close demanding background apps.")
        if metrics["disk"] is not None and metrics["disk"] >= 90:
            advice.append("Your startup disk is nearly full; free up storage space.")
        if not advice:
            advice.append("No critical PC resource pressure detected.")
        if psutil is None:
            advice = ["Install dependencies from requirements.txt to enable CPU, memory, and disk metrics."]
        self.health_advice.config(text="\n".join(advice) + "\n" + self.gpu_note)

    def show(self, colour, headline, tip):
        self.report_banner.config(bg=colour)
        self.report_title.config(bg=colour, text=headline)
        self.report_tip.config(bg=colour, text=tip)

    def toggle(self):
        if self.stop:
            self.stop.set()
            self.stop = None
            self.button.config(text="Start")
            self.server.config(state="normal")
            self.show(self.CARD, "Stopped", "Press Start to check again.")
            return
        self.stop = threading.Event()
        self.results = queue.Queue()
        self.prune_session_data(datetime.now())
        self.button.config(text="Stop")
        game = clean_host(self.server.get())
        self.server.config(state="disabled")
        self.show(self.CARD, "Checking...", "Learning what is normal for your connection.")
        self.timeline_status.config(text="Waiting for the first network sample...")
        threading.Thread(target=self.monitor, args=(game, self.stop, self.results),
                         daemon=True).start()

    def monitor(self, game, stop, out):
        """Background thread: never touches the window, only fills the queue."""
        router = find_router()
        if not router or all(ping(router) is None for _ in range(3)):
            out.put(("error", ("Can't reach your router. Check you're connected and "
                               "turn off any VPN. Some routers block ping.")))
            return
        targets = {"router": router, "public1": PUBLIC[0], "public2": PUBLIC[1]}
        note = ""
        if game:
            if game.startswith("-") or all(ping(game) is None for _ in range(3)):
                note = "That game server didn't answer ping, so it isn't being checked."
            else:
                targets["game"] = game
        history = {name: deque(maxlen=120) for name in targets}
        recent = deque(maxlen=5)
        with ThreadPoolExecutor(len(targets)) as pool:
            while not stop.is_set():
                started = time.monotonic()
                times = dict(zip(targets, pool.map(ping, targets.values())))
                bad = {name: is_bad(name, ms, history[name]) for name, ms in times.items()}
                for name, ms in times.items():
                    if ms is not None:
                        history[name].append(ms)
                recent.append(diagnose(bad))
                problems = [v for v in recent if v != "ok" and recent.count(v) >= 2]
                out.put(("sample", datetime.now(), times,
                         problems[-1] if problems else "ok", note))
                stop.wait(max(0, 1 - (time.monotonic() - started)))

    def refresh(self):
        now = time.monotonic()
        if now - self.last_retention_check >= 1:
            self.prune_session_data(datetime.now())
            self.last_retention_check = now
        if now - self.last_pc_sample >= 1:
            self.latest_pc = self.sample_pc()
            self.update_health(self.latest_pc)
            self.last_pc_sample = now
        while self.stop and not self.results.empty():
            item = self.results.get()
            if item[0] == "error":
                self.toggle()
                self.show("#dc2626", "Couldn't start", item[1])
                break
            _, stamp, times, verdict, note = item
            sample = {"timestamp": stamp, "router": times.get("router"),
                      "internet": times.get("public1"), "game": times.get("game"),
                      **self.latest_pc, "verdict": verdict}
            self.session_samples.append(sample)
            self.timeline.append(sample)
            self.prune_session_data(stamp, redraw=False)
            self.draw_timeline()
            color, headline, tip = ADVICE[verdict]
            self.show(color, headline, f"{tip}\n{note}" if note else tip)
            row = self.report_table.insert("", 0, values=self.report_values(sample))
            self.report_rows.append((stamp, row))
            while len(self.report_rows) > 500:
                _, oldest_row = self.report_rows.popleft()
                self.report_table.delete(oldest_row)
            self.update_report_summary()
            self.timeline_status.config(
                text=f"Latest: {stamp:%H:%M:%S}  |  Router {self.format_ms(sample['router'])}  "
                     f"|  Internet {self.format_ms(sample['internet'])}  |  {headline.strip()}")
        self.root.after(200, self.refresh)

    def prune_session_data(self, now, redraw=True):
        timeline_cutoff = now - TIMELINE_WINDOW
        report_cutoff = now - REPORT_RETENTION
        old_timeline_count = len(self.timeline)
        old_report_count = len(self.session_samples)
        while self.timeline and self.timeline[0]["timestamp"] < timeline_cutoff:
            self.timeline.popleft()
        while self.session_samples and self.session_samples[0]["timestamp"] < report_cutoff:
            self.session_samples.popleft()
        while self.report_rows and self.report_rows[0][0] < report_cutoff:
            _, row = self.report_rows.popleft()
            self.report_table.delete(row)
        if redraw and len(self.timeline) != old_timeline_count:
            self.draw_timeline()
        if len(self.session_samples) != old_report_count:
            self.update_report_summary()

    def report_values(self, sample):
        return (sample["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                self.format_ms(sample["router"]), self.format_ms(sample["internet"]),
                self.format_ms(sample["game"]) if sample["game"] is not None else "—",
                f"{sample['cpu']:.0f}%" if sample["cpu"] is not None else "—",
                f"{sample['memory']:.0f}%" if sample["memory"] is not None else "—",
                f"{sample['disk']:.0f}%" if sample["disk"] is not None else "—",
                f"{sample['gpu']:.0f}%" if sample["gpu"] is not None else "—",
                sample["verdict"].upper())

    def update_report_summary(self):
        count = len(self.session_samples)
        spikes = sum(sample["verdict"] != "ok" for sample in self.session_samples)
        started = (
            self.session_samples[0]["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            if count else "—"
        )
        self.report_summary.config(
            text=(
                f"Oldest retained: {started}     Samples: {count}     Potential issues: {spikes}\n"
                "Table shows the newest 500 samples; CSV retains all samples from the last 24 hours."
            )
        )

    def draw_timeline(self):
        canvas = self.chart
        canvas.delete("all")
        width, height = max(300, canvas.winfo_width()), max(150, canvas.winfo_height())
        left, right, top, bottom = 52, width - 18, 30, height - 30
        bottom = max(top + 50, bottom)
        mid = bottom
        points = list(self.timeline)
        observed_ms = max(
            ((value or 0) for sample in points
             for value in (sample["router"], sample["internet"], sample["game"])),
            default=0,
        )
        max_ms = min(1000, max(20, ((observed_ms + 19) // 20) * 20))
        for i in range(5):
            y = top + (mid - top) * i / 4
            canvas.create_line(left, y, right, y, fill="#334155")
            canvas.create_text(left - 8, y, text=f"{max_ms * (1 - i / 4):.0f}", fill=self.MUTED,
                               anchor="e", font=("Segoe UI", 8))
        canvas.create_text(12, (top + mid) / 2, text="ms", fill=self.MUTED,
                           angle=90, font=("Segoe UI", 9))
        if not points:
            canvas.create_text(width / 2, height / 2,
                               text="Start monitoring to see the timeline",
                               fill=self.MUTED, font=("Segoe UI", 11))
            return
        plot_w = right - left
        first_time, last_time = points[0]["timestamp"], points[-1]["timestamp"]
        elapsed = (last_time - first_time).total_seconds()
        line_colors = {"router": "#38bdf8", "internet": "#a78bfa", "game": "#fbbf24"}
        tracks = {key: [] for key in line_colors}
        previous_time = None
        for sample in points:
            if (previous_time is not None and
                    (sample["timestamp"] - previous_time).total_seconds() > 2):
                for track in tracks.values():
                    track.append(None)
            x = right if elapsed <= 0 else left + plot_w * (
                (sample["timestamp"] - first_time).total_seconds() / elapsed)
            if sample["verdict"] != "ok":
                canvas.create_line(x, top, x, bottom, fill="#7f1d1d", width=2)
            for key in line_colors:
                value = sample[key]
                if value is None:
                    tracks[key].append(None)
                    continue
                y = mid - (min(value, max_ms) / max_ms) * (mid - top)
                tracks[key].append((x, y))
            previous_time = sample["timestamp"]
        for key, coordinates in tracks.items():
            previous = None
            for point in coordinates:
                if point is None:
                    previous = None
                    continue
                if previous is not None:
                    canvas.create_line(*previous, *point, fill=line_colors[key], width=2)
                canvas.create_oval(point[0] - 1.5, point[1] - 1.5,
                                   point[0] + 1.5, point[1] + 1.5,
                                   fill=line_colors[key], outline=line_colors[key])
                previous = point
        legend = [("Router", "#38bdf8"), ("Internet", "#a78bfa"),
                  ("Game", "#fbbf24")]
        legend.append(("Spike", "#ef4444"))
        for index, (label, color) in enumerate(legend):
            x = left + 105 * index
            canvas.create_line(x, 14, x + 12, 14, fill=color, width=3)
            canvas.create_text(x + 16, 14, text=label, fill=self.TEXT, anchor="w",
                               font=("Segoe UI", 8))
        canvas.create_text(left, height - 10,
                           text=first_time.strftime("%H:%M:%S"),
                           fill=self.MUTED, anchor="w", font=("Segoe UI", 8))
        canvas.create_text(right, height - 10,
                           text=last_time.strftime("%H:%M:%S"),
                           fill=self.MUTED, anchor="e", font=("Segoe UI", 8))

    def export_csv(self):
        if not self.session_samples:
            self.report_summary.config(text="No samples to export yet. Press Start and collect data first.")
            return
        path = filedialog.asksaveasfilename(
            parent=self.root, title="Export provider evidence", defaultextension=".csv",
            initialfile=f"lag-doctor-{datetime.now():%Y%m%d-%H%M%S}.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["timestamp", "router_ms", "internet_ms", "game_ms",
                             "cpu_percent", "memory_percent", "disk_percent",
                             "gpu_percent", "finding"])
            for sample in self.session_samples:
                writer.writerow([sample["timestamp"].isoformat(timespec="seconds"),
                                 sample["router"], sample["internet"], sample["game"],
                                 sample["cpu"], sample["memory"], sample["disk"],
                                 sample["gpu"], sample["verdict"]])
        self.report_summary.config(text=f"Exported {len(self.session_samples)} samples to {path}")


def main():
    window = tk.Tk()
    App(window)
    window.mainloop()


if __name__ == "__main__":
    main()