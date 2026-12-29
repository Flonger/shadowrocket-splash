"""Exercise the upgrade and refusal paths with synthetic version data."""
import unittest
from unittest.mock import Mock

from candidate import candidate
from update import RULES, render
from youtube import previous, resource, REPO, MODULE


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.rev = "b" * 40
        self.ref = "https://toolkit.ifansclub.com/pinned/" + self.rev + "/scripts/youtube-response.js"
        self.module = "yt=type=http-response,script-path=" + self.ref
        self.sample = b"adSlots adPlacements reel_watch_sequence $done" + b" " * 25000
        self.run_checks = Mock()

    def build(self):
        inputs = {MODULE: self.module.encode(), resource(self.rev): self.sample}
        return candidate(inputs.__getitem__, self.run_checks)

    def test_upgrade(self):
        old = previous()["script_commit"]
        rec = self.build()
        self.run_checks.assert_called_once_with(self.sample)
        new = rec["script_commit"]
        self.assertEqual(new, self.rev)
        def output(rev):
            return render("Plus", set(), RULES, rev)
        self.assertIn("https://raw.githubusercontent.com/" + REPO + "/" + self.rev, output(new))
        self.assertEqual(output(old).replace(old, new).replace(old[:8], new[:8]), output(new))
        self.assertEqual(render("Duo", set(), RULES[:3], new), render("Duo", set(), RULES[:3], old))

    def test_foreign_origin(self):
        self.module = self.module.replace("toolkit.ifansclub.com", "example.org")
        with self.assertRaises(ValueError):
            self.build()
        self.run_checks.assert_not_called()

    def test_duplicate_script(self):
        self.module += "\n" + self.module
        with self.assertRaises(ValueError):
            self.build()

    def test_replaced_content(self):
        self.module = self.module.replace(self.rev, previous()["script_commit"])
        self.rev = previous()["script_commit"]
        with self.assertRaises(ValueError):
            self.build()

    def test_unexpected_network(self):
        self.sample += b'https://example.org'
        with self.assertRaises(ValueError):
            self.build()

    def test_failed_simulation(self):
        self.run_checks.side_effect = RuntimeError("sample not filtered")
        with self.assertRaises(RuntimeError):
            self.build()


if __name__ == "__main__":
    unittest.main()
