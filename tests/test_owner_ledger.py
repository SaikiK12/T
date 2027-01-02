"""The owner ledger only ever grows (L123): a short transcript must not drop what the file already holds."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import owner_ledger as ol


def row(ts, text, queued=False):
    if queued:
        return {"type": "attachment", "timestamp": ts, "attachment": {"type": "queued_command", "prompt": [
            {"type": "text", "text": text}], "origin": {"kind": "human"}}}
    return {"type": "user", "timestamp": ts, "message": {"content": text}}


class AppendOnly(unittest.TestCase):
    def run_on(self, d, rows):
        t = Path(d) / "t.jsonl"
        t.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        with mock.patch("sys.argv", ["x", "--transcript", str(t), "--out", str(Path(d) / "L.md")]):
            ol.main()
        return (Path(d) / "L.md").read_text(encoding="utf-8")

    def test_short_transcript_keeps_old_entries_and_adds_new_ones_once(self):
        with tempfile.TemporaryDirectory() as d:
            a = self.run_on(d, [row("2026-01-01T10:00:00Z", "Continue"), row("2026-01-02T10:00:00Z", "ligne 1\nligne 2")])
            b = self.run_on(d, [row("2026-01-03T10:00:00Z", "Continue"), row("2026-01-04T10:00:00Z", "kiro", True),
                                row("2026-01-04T10:01:00Z", "<local-command-stdout>x</local-command-stdout>"),
                                {**row("2026-01-04T10:02:00Z", "a skill's guide"), "sourceToolUseID": "toolu_1"},
                                {**row("2026-01-04T10:03:00Z", "You are @critic in the swarm"), "promptSource": "sdk"},
                                {**row("2026-01-04T10:04:00Z", "from the app"), "promptSource": "sdk", "origin": {"kind": "human"}}])
            self.assertTrue(b.startswith(a.rstrip("\n")))
            self.assertEqual(b.count("> Continue"), 2)
            self.assertIn("> kiro", b)
            self.assertNotIn("local-command", b)
            self.assertNotIn("skill's guide", b)
            self.assertNotIn("in the swarm", b)
            self.assertIn("> from the app", b)
            c = self.run_on(d, [row("2026-01-05T10:00:00Z", "<artifact-content-authored-by-others/>\nThis session is being continued from a previous conversation that ran out of context.\nprivate notes")])
            self.assertEqual(c, b)                                               # my own summary is not the owner
            again = self.run_on(d, [row("2026-01-04T10:00:00Z", "kiro", True)])
            self.assertEqual(again, b)

    def test_utf8_ledger_is_read_and_a_noop_does_not_rewrite(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "L.md"
            out.write_text("# ledger\n\n> déjà dit, 2 000 €\n", encoding="utf-8")
            before = out.read_bytes()
            t = Path(d) / "t.jsonl"
            t.write_text("", encoding="utf-8")
            with mock.patch("sys.argv", ["x", "--transcript", str(t), "--out", str(out)]):
                ol.main()
            self.assertEqual(out.read_bytes(), before)
            self.run_on(d, [row("2026-01-06T10:00:00Z", "encore 2 000 €")])
            text = out.read_text(encoding="utf-8")
            self.assertIn("déjà dit, 2 000 €", text)
            self.assertIn("encore 2 000 €", text)


if __name__ == "__main__":
    unittest.main()
