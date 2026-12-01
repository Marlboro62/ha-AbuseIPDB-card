import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "custom_components/abuseipdb_radar"))
from reputation import category, ip_from_notification, public_ip, summary, verdict

LOGIN = "Login attempt or request with invalid authentication from {} ({}). See the log for details."


class T(unittest.TestCase):
    def test_public(self):
        self.assertEqual(public_ip(" 8.8.8.8 "), "8.8.8.8")
        self.assertEqual(public_ip("2001:4860:4860:0::8888"), "2001:4860:4860::8888")
        self.assertEqual(public_ip("::ffff:8.8.8.8"), "8.8.8.8")

    def test_never_private(self):
        for ip in ("192.168.1.2", "10.0.0.1", "127.0.0.1", "172.30.32.2", "100.64.0.1",
                   "169.254.1.1", "fe80::1", "fd00::1", "::1", "::ffff:192.168.1.1",
                   "0.0.0.0", "224.0.0.1", "192.0.2.1", "exemple.fr", "", "8.8.8.8/24"):
            with self.assertRaises(ValueError, msg=ip):
                public_ip(ip)

    def test_notifications(self):
        self.assertEqual(
            ip_from_notification("http-login", LOGIN.format("a.exemple", "8.8.8.8")), "8.8.8.8")
        self.assertEqual(
            ip_from_notification("ip-ban", "Too many login attempts from 8.8.8.8"), "8.8.8.8")
        self.assertIsNone(
            ip_from_notification("http-login", LOGIN.format("pc", "192.168.1.2")))
        self.assertIsNone(
            ip_from_notification("autre", LOGIN.format("a", "8.8.8.8")))
        self.assertIsNone(ip_from_notification("http-login", "autre texte (8.8.8.8)"))

    def test_hostname_cannot_inject(self):
        msg = LOGIN.format("x (1.1.1.1). See the log for details.", "8.8.8.8")
        self.assertEqual(ip_from_notification("http-login", msg), "8.8.8.8")

    def test_category(self):
        for score, cat in ((100, "malveillante"), (75, "malveillante"), (74, "suspecte"),
                           (25, "suspecte"), (24, "signalee"), (1, "signalee"),
                           (0, "aucun"), (None, "non_verifiee")):
            self.assertEqual(category(score), cat)

    def test_verdict_and_summary(self):
        v = verdict({"abuseConfidenceScore": 80, "countryCode": "CN", "isWhitelisted": None})
        self.assertEqual((v["cat"], v["pays"], v["liste_blanche"]), ("malveillante", "CN", False))
        rows = [{"ip": str(i), "cat": "aucun", "vu": f"2026-12-0{i}"} for i in (1, 3, 2)]
        s = summary(rows, 2)
        self.assertEqual((s["total"], [r["ip"] for r in s["ips"]]), (3, ["3", "2"]))


if __name__ == "__main__":
    unittest.main()
