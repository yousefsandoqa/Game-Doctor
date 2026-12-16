import unittest

from lag_doctor import (
    classify,
    clean_host,
    diagnose,
    is_bad,
    parse_ping,
)


class PingParsingTests(unittest.TestCase):
    def test_parse_ping_returns_round_trip_time(self):
        self.assertEqual(parse_ping("64 bytes from host: time=18.2 ms"), 18.2)

    def test_parse_ping_under_one_millisecond(self):
        self.assertEqual(parse_ping("time<1 ms"), 1.0)

    def test_parse_ping_returns_none_when_no_reply(self):
        self.assertIsNone(parse_ping("Request timed out"))


class DiagnosisTests(unittest.TestCase):
    def test_router_problem_takes_precedence(self):
        self.assertEqual(
            diagnose({"router": True, "public1": True, "public2": True}),
            "home",
        )

    def test_both_public_targets_slow_means_provider(self):
        self.assertEqual(
            diagnose({"router": False, "public1": True, "public2": True}),
            "isp",
        )

    def test_one_public_target_slow_means_route(self):
        self.assertEqual(
            diagnose({"router": False, "public1": True, "public2": False}),
            "route",
        )

    def test_game_only_problem_means_server(self):
        self.assertEqual(
            diagnose({"router": False, "public1": False, "public2": False, "game": True}),
            "server",
        )

    def test_healthy_samples_mean_ok(self):
        self.assertEqual(
            diagnose({"router": False, "public1": False, "public2": False}),
            "ok",
        )

    def test_classify_separates_router_and_outside_problems(self):
        self.assertEqual(classify(21, 20, 20), "home")
        self.assertEqual(classify(5, 120, 20), "outside")
        self.assertEqual(classify(5, 20, 20), "ok")


class InputAndThresholdTests(unittest.TestCase):
    def test_clean_host_strips_scheme_port_and_path(self):
        self.assertEqual(clean_host("https://game.example:443/status"), "game.example")

    def test_router_threshold(self):
        self.assertTrue(is_bad("router", 21, []))
        self.assertFalse(is_bad("router", 20, []))

    def test_internet_threshold_uses_median_baseline(self):
        baseline = [30, 40, 50]
        self.assertFalse(is_bad("public1", 115, baseline))
        self.assertTrue(is_bad("public1", 116, baseline))

    def test_packet_loss_is_bad(self):
        self.assertTrue(is_bad("public1", None, [20, 25, 30]))


if __name__ == "__main__":
    unittest.main()
