"""Lag Doctor window. Keep this next to lag_doctor.py and run: python lag_doctor_gui.py"""
import ctypes
import queue
import statistics
import threading
import time
import tkinter as tk
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from lag_doctor import INTERNET_EXTRA_MS, ROUTER_SLOW_MS, find_router, ping

PUBLIC = ["1.1.1.1", "8.8.8.8"]   # two, so one bad server isn't blamed on your provider

ADVICE = {
    "ok": ("#1e3627", "All good",
           "Your connection looks healthy."),
    "home": ("#421d1d", "Problem at home: Wi-Fi, cable or router\n",
             "1. Plug in an Ethernet cable, or move closer to the router.\n"
             "2. Pause downloads and streams.\n3. Restart the router."),
    "isp": ("#3f4216", "Likely Internet provider\n",
            "1. Restart your modem.\n2. Check your provider's outage page.\n"
            "3. If it keeps happening, send them your event list."),
    "server": ("#351e5e", "Likely the game server, or the route to it\n",
               "Your home and internet look fine.\n1. Try switching to another game server region.\n"
               "2. Check the game's status page."),
    "route": ("#443617", "One outside server is slow\n",
              "Your connection is mostly fine. No action needed unless your game lags too."),
}

def diagnose(bad):
    """bad maps 'router', 'public1', 'public2' and maybe 'game' to True/False."""
    if bad["router"]:
        return "home"
    if bad["public1"] and bad["public2"]:
        return "isp"
    if bad.get("game"):
        return "server"
    if bad["public1"] or bad["public2"]:
        return "route"
    return "ok"

def is_bad(name, ms, history):
    if ms is None:
        return True
    if name == "router":
        return ms > ROUTER_SLOW_MS
    return bool(history) and ms > statistics.median(history) + INTERNET_EXTRA_MS

def clean_host(text):
    """Accept 'https://host:port/path' style input and keep only the host (IPv4 or name)."""
    host = text.strip().split("://")[-1].split("/")[0]
    return host.split(":")[0]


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
        root.title("Game Doctor")
        root.configure(bg=self.BG, padx=16, pady=16)
        root.minsize(440, 500)
        dark_title_bar(root)

        top = tk.Frame(root, bg=self.BG)
        top.pack(fill="x")
        tk.Label(top, text="Game server (optional)", bg=self.BG, fg=self.MUTED).pack(side="left")
        self.server = tk.Entry(top, width=22, bg=self.CARD, fg=self.TEXT,
                               insertbackground=self.TEXT, disabledbackground=self.CARD,
                               disabledforeground=self.MUTED, relief="flat",
                               borderwidth=0, highlightthickness=0)
        self.server.pack(side="left", padx=8, ipady=5)
        self.button = tk.Button(top, text="Start", width=8, command=self.toggle,
                                bg="#2563eb", fg=self.TEXT, activebackground="#1d4ed8",
                                activeforeground=self.TEXT, relief="flat",
                                borderwidth=0, highlightthickness=0, cursor="hand2")
        self.button.pack(side="right")

        help_icon = tk.Label(top, text="?", width=3, bg=self.CARD, fg=self.TEXT, cursor="hand2")
        help_icon.pack(side="left", ipady=3)
        hint = tk.Toplevel(root)
        hint.withdraw()
        hint.overrideredirect(True)
        tk.Label(hint, bg="#334155", fg=self.TEXT, padx=10, pady=6, justify="left",
                 text="Optional: your game server's IP or hostname, not the game's website.\n"
                      "Don't know it? Leave this blank.").pack()

        def show_hint(event):
            hint.geometry(f"+{event.x_root + 12}+{event.y_root + 12}")
            hint.deiconify()

        help_icon.bind("<Enter>", show_hint)
        help_icon.bind("<Leave>", lambda event: hint.withdraw())

        self.banner = tk.Frame(root, bg=self.CARD, padx=16, pady=14, height=170, width=520)
        self.banner.pack(fill="x", pady=12)
        self.banner.pack_propagate(False)
        self.title = tk.Label(self.banner, font=("Segoe UI", 16, "bold"), bg=self.CARD,
                              fg=self.TEXT, anchor="w", text="Press Start, then play")
        self.title.pack(fill="x")
        self.tip = tk.Label(self.banner, bg=self.CARD, fg=self.TEXT, justify="left",
                            anchor="nw", wraplength=480, font=("Segoe UI", 10),
                            text="Turn off any VPN first.")
        self.tip.pack(fill="both", expand=True, pady=(8, 0))
        # re-wrap the advice whenever the window is resized
        self.tip.bind("<Configure>", lambda e: self.tip.config(wraplength=e.width - 8))

        tiles = tk.Frame(root, bg=self.BG)
        tiles.pack(fill="x")
        self.tiles = {}
        for column, (key, name) in enumerate(
                [("router", "Router"), ("public1", "Internet"), ("game", "Game server")]):
            box = tk.Frame(tiles, bg=self.CARD, pady=8)
            box.grid(row=0, column=column, sticky="ew", padx=3)
            tiles.columnconfigure(column, weight=1, uniform="tile")
            tk.Label(box, text=name, bg=self.CARD, fg=self.MUTED).pack()
            value = tk.Label(box, text="-", bg=self.CARD, fg=self.TEXT,
                             font=("Segoe UI", 18, "bold"))
            value.pack()
            self.tiles[key] = value

        tk.Label(root, text="Recent events", bg=self.BG, fg=self.MUTED,
                 anchor="w").pack(fill="x", pady=(12, 4))
        self.events = tk.Listbox(root, height=6, bg=self.CARD, fg=self.TEXT,
                                 borderwidth=0, highlightthickness=0)
        self.events.pack(fill="both", expand=True)
        root.after(200, self.refresh)

    def show(self, colour, headline, tip):
        self.banner.config(bg=colour)
        self.title.config(bg=colour, text=headline)
        self.tip.config(bg=colour, text=tip)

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
        self.button.config(text="Stop")
        game = clean_host(self.server.get())
        self.server.config(state="disabled")
        self.show(self.CARD, "Checking...", "Learning what is normal for your connection.")
        threading.Thread(target=self.monitor, args=(game, self.stop, self.results),
                         daemon=True).start()

    def monitor(self, game, stop, out):
        """Background thread: never touches the window, only fills the queue."""
        router = find_router()
        if not router or all(ping(router) is None for _ in range(3)):
            out.put(("error", "Can't reach your router. Check you're connected and "
                              "turn off any VPN. Some routers block ping."))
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
                bad = {n: is_bad(n, ms, history[n]) for n, ms in times.items()}
                for name, ms in times.items():
                    if ms is not None:
                        history[name].append(ms)
                recent.append(diagnose(bad))
                # Report a problem only if it shows up twice in 5 checks, to ignore blips.
                problems = [v for v in recent if v != "ok" and recent.count(v) >= 2]
                out.put(("sample", times, problems[-1] if problems else "ok", note))
                stop.wait(max(0, 1 - (time.monotonic() - started)))

    def refresh(self):
        while self.stop and not self.results.empty():
            item = self.results.get()
            if item[0] == "error":
                self.toggle()
                self.show("#dc2626", "Couldn't start", item[1])
                break
            _, times, verdict, note = item
            for name, label in self.tiles.items():
                if name in times:
                    ms = times[name]
                    label.config(text="lost" if ms is None else f"{ms:.0f} ms")
                else:
                    label.config(text="off")
            colour, headline, tip = ADVICE[verdict]
            previous = self.title.cget("text")
            self.show(colour, headline, f"{tip}\n{note}" if note else tip)
            if verdict != "ok" and headline != previous:
                self.events.insert(0, f"{datetime.now():%H:%M:%S}  {headline}")
                self.events.delete(50, "end")
        self.root.after(200, self.refresh)


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()