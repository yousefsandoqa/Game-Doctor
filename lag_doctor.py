"""Lag Doctor: ping your router and the internet, and say where a spike starts.

Run:   python lag_doctor.py          (stop with Ctrl+C)
No extra packages needed.
"""
import argparse
import csv
import platform
import re
import statistics
import subprocess
import time
from collections import Counter, deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

OS = platform.system()
ROUTER_SLOW_MS = 20      # a healthy home network is usually well under this
INTERNET_EXTRA_MS = 75   # this far above your normal ping counts as a spike

LABELS = {
    "ok": "OK",
    "home": "HOME NETWORK (Wi-Fi, cable or router)",
    "outside": "BEYOND YOUR ROUTER (provider or route)",
}

def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=False,
                              errors="ignore", timeout=3,
                              # stops console windows flashing under the GUI
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (subprocess.TimeoutExpired, OSError):
        return ""


def find_router():
    if OS == "Windows":
        rows = re.findall(
            r"^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)\s+\S+\s+(\d+)",
            run(["route", "print", "-4"]), re.MULTILINE)
        return min(rows, key=lambda r: int(r[1]))[0] if rows else None
    if OS == "Darwin":
        match = re.search(r"gateway:\s*([\d.]+)", run(["route", "-n", "get", "default"]))
    else:
        match = re.search(r"default via ([\d.]+)", run(["ip", "route"]))
    return match.group(1) if match else None


def parse_ping(output):
    """Return the round-trip time in ms, or None if there was no reply."""
    match = re.search(r"[=<]\s*([\d.]+)\s*ms", output)
    return float(match.group(1)) if match else None


def ping(host):
    if OS == "Windows":
        cmd = ["ping", "-n", "1", "-w", "1000", host]
    elif OS == "Darwin":
        cmd = ["ping", "-c", "1", "-W", "1000", host]
    else:
        cmd = ["ping", "-c", "1", "-W", "1", host]
    return parse_ping(run(cmd))


def clean_host(text):
    """Accept a URL-like value and return only its IPv4 address or hostname."""
    host = text.strip().split("://")[-1].split("/")[0]
    return host.split(":")[0]


def diagnose(bad):
    """Classify lag indicators for router, public targets, and an optional game server."""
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
    """Return whether a sample exceeds its threshold or indicates packet loss."""
    if ms is None:
        return True
    if name == "router":
        return ms > ROUTER_SLOW_MS
    return bool(history) and ms > statistics.median(history) + INTERNET_EXTRA_MS


def classify(router_ms, internet_ms, baseline_ms):
    internet_bad = internet_ms is None or internet_ms > baseline_ms + INTERNET_EXTRA_MS
    router_bad = router_ms is None or router_ms > ROUTER_SLOW_MS
    if router_bad:
        return "home"
    return "outside" if internet_bad else "ok"


def main():
    parser = argparse.ArgumentParser(description="Find where lag spikes start.")
    parser.add_argument("--router", help="router IP (detected if omitted)")
    parser.add_argument("--target", default="1.1.1.1", help="internet host to ping")
    parser.add_argument("--log", default="lag_log.csv")
    args = parser.parse_args()

    router = args.router or find_router()
    if not router:
        raise SystemExit("Could not find your router. Use --router 192.168.1.1")

    print(f"Checking router {router} ...")
    if all(ping(router) is None for _ in range(3)):
        raise SystemExit("Your router did not answer ping. Check the IP, or turn off "
                         "any VPN. Some routers block ping.")

    print(f"Logging to {args.log}. Play your game, then press Ctrl+C for a summary.")
    history = deque(maxlen=120)   # recent internet pings, to learn what is normal
    counts = Counter()
    fmt = lambda ms: "lost" if ms is None else f"{ms:.0f} ms"

    with open(args.log, "a", newline="") as handle, ThreadPoolExecutor(2) as pool:
        writer = csv.writer(handle)
        if handle.tell() == 0:
            writer.writerow(["time", "router_ms", "internet_ms", "verdict"])
        try:
            while True:
                started = time.monotonic()
                router_ms, internet_ms = pool.map(ping, [router, args.target])
                if internet_ms is not None:
                    history.append(internet_ms)
                baseline = statistics.median(history) if history else 0
                verdict = classify(router_ms, internet_ms, baseline)
                counts[verdict] += 1
                now = datetime.now().isoformat(timespec="seconds")
                writer.writerow([now, router_ms, internet_ms, verdict])
                handle.flush()
                if verdict != "ok":
                    print(f"{now[11:]}  router {fmt(router_ms)}, internet "
                          f"{fmt(internet_ms)}  ->  {LABELS[verdict]}")
                time.sleep(max(0, 1 - (time.monotonic() - started)))
        except KeyboardInterrupt:
            pass

    total = sum(counts.values())
    print(f"\nChecked {total} times.")
    for key, label in LABELS.items():
        print(f"  {label}: {counts[key]}")


if __name__ == "__main__":
    main()