import json
import pathlib
import sys
import unittest
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "custom_components/abuseipdb_radar"))
from reputation import category, ip_from_notification, parse_bans, public_ip, summary, verdict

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

    def test_bans(self):
        self.assertEqual(parse_bans(None), {})
        bans = parse_bans({
            "8.8.8.8": {"banned_at": "2026-12-01T10:00:00+01:00"},
            "9.9.9.9": {"banned_at": datetime(2026, 12, 1, 8)},
            "192.168.1.3": {"banned_at": "illisible"},
            "8.8.4.4": None, "pas une ip": {}, 12: {},
        })
        self.assertEqual(bans["8.8.8.8"], {"date": "2026-12-01T09:00:00+00:00", "locale": False})
        self.assertEqual(bans["9.9.9.9"]["date"], "2026-12-01T08:00:00+00:00")
        self.assertEqual(bans["192.168.1.3"], {"date": None, "locale": True})
        self.assertEqual(set(bans), {"8.8.8.8", "9.9.9.9", "192.168.1.3", "8.8.4.4"})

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

    def test_versions_match(self):
        base = pathlib.Path(__file__).parents[1] / "custom_components/abuseipdb_radar"
        version = json.loads((base / "manifest.json").read_text(encoding="utf8"))["version"]
        self.assertIn(f'VERSION = "{version}"', (base / "const.py").read_text(encoding="utf8"))
        card = (base / "frontend/abuseipdb-radar-card.js").read_text(encoding="utf8")
        self.assertIn(f'CARD_VERSION = "{version}"', card)
        self.assertIn("© Marlboro62", card)


if __name__ == "__main__":
    unittest.main()
