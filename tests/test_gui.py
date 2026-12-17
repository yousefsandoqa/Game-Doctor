import unittest
from collections import deque
from datetime import datetime
import subprocess
from unittest.mock import patch

from gui import App


class FakeCanvas:
    def __init__(self):
        self.points = []
        self.lines = []

    def delete(self, _tag):
        self.points.clear()
        self.lines.clear()

    def winfo_width(self):
        return 700

    def winfo_height(self):
        return 350

    def create_line(self, *coordinates, **options):
        self.lines.append((coordinates, options))

    def create_text(self, *_coordinates, **_options):
        pass

    def create_oval(self, *coordinates, **options):
        self.points.append((coordinates, options))


class TimelineTests(unittest.TestCase):
    def test_lag_timeline_plots_network_only(self):
        app = App.__new__(App)
        app.timeline = deque([{
            "timestamp": datetime.now(),
            "router": 5,
            "internet": 25,
            "game": 40,
            "cpu": 80,
            "memory": 90,
            "disk": 70,
            "gpu": 30,
            "verdict": "ok",
        }])
        app.chart = FakeCanvas()
        app.TEXT = "#ffffff"
        app.MUTED = "#94a3b8"

        App.draw_timeline(app)

        point_colors = {options["fill"] for _, options in app.chart.points}
        self.assertEqual(point_colors, {"#38bdf8", "#a78bfa", "#fbbf24"})

    def test_gpu_probe_does_not_open_a_console_window(self):
        app = App.__new__(App)
        with patch("gui.psutil") as metrics, patch("gui.subprocess.run") as run:
            metrics.cpu_percent.return_value = 10
            metrics.virtual_memory.return_value.percent = 20
            metrics.disk_usage.return_value.percent = 30
            run.return_value.returncode = 0
            run.return_value.stdout = "40\n"

            result = app.sample_pc()

        self.assertEqual(result["gpu"], 40)
        self.assertEqual(
            run.call_args.kwargs["creationflags"],
            getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def test_combined_table_row_includes_all_pc_metrics(self):
        sample = {
            "timestamp": datetime(2026, 12, 16, 12, 30, 45),
            "router": 5.2,
            "internet": 22.4,
            "game": 40.1,
            "cpu": 31.0,
            "memory": 72.0,
            "disk": 84.0,
            "gpu": 19.0,
            "verdict": "ok",
        }

        values = App.report_values(App.__new__(App), sample)

        self.assertEqual(values[4:8], ("31%", "72%", "84%", "19%"))
        self.assertEqual(len(values), 9)


if __name__ == "__main__":
    unittest.main()
