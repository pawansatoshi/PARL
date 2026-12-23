"""Synthetic fixtures only. Standard-library suite needs no account or network."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from tools import santa_status as s


class SantaTests(unittest.TestCase):
    def setUp(self):
        self.responses = {
            ("submission-limits", None): '{"numAllowedNow":98,"numTotal":4,"numToday":2}',
            ("submissions", None): json.dumps([
                dict(status="SubmissionStatus.PENDING", ref=775553),
                dict(status="SubmissionStatus.COMPLETE", ref=775554, publicScore="202.00000"),
                dict(status="SubmissionStatus.ERROR", ref=775555, description="PRIVATE")]),
            ("leaderboard", None): 'Next Page Token = PRIVATE==\n[{"teamId":10,"score":"101"}]',
            ("leaderboard", "PRIVATE=="): '[{"teamId":11,"score":"202"},{"teamId":12,"score":"202"}]',
            ("team-submissions", 11): '[{"id":775559}]',
            ("team-submissions", 12): '[{"id":775554}]',
        }

    def run_report(self, expected=0):
        def get(kind, arg=None):
            return self.responses[kind, arg]
        out = StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = s.report(get)
        self.assertEqual(code, expected)
        self.assertNotRegex(out.getvalue(), r"PRIVATE|77555|::|Traceback")
        return out.getvalue()

    def test_ties_pagination_and_private_fields(self):
        out = self.run_report()
        self.assertIn("position 3 | public score 202 | gap to leader 101", out)
        self.assertIn("latest PENDING | complete 1 | pending 1 | errors 1", out)
        self.assertIn("allowed now 98", out)

    def test_score_alone_does_not_identify_a_team(self):
        self.responses["team-submissions", 12] = "No submissions found"
        self.assertIn("Rank unconfirmed", self.run_report())

    def test_history_empty(self):
        self.responses["submissions", None] = "No submissions found"
        self.responses["submission-limits", None] = '{"numAllowedNow":100}'
        self.assertIn("No submission history", self.run_report())

    def test_official_serializer_omits_defaults(self):
        self.assertEqual(s.limits("{}"), (0, 0, 0))
        self.assertEqual(s.limits('{"numToday":100,"numTotal":101}'), (100, 101, 0))

    def test_bad_metadata_and_hostile_text(self):
        for key in self.responses:
            with self.subTest(key=key):
                old = self.responses[key]
                self.responses[key] = '::warning::PRIVATE'
                self.run_report(1)
                self.responses[key] = old

    def test_bad_numbers(self):
        for n in ["101\n::warning::", True, "-1", "NA", "1.2", "1e5", "5,555,555"]:
            with self.assertRaises(ValueError):
                s.score(n)
        for value in ["null", '{"numToday":true}', '{"numAllowedNow":101}', '{"other":3}']:
            with self.assertRaises(ValueError):
                s.limits(value)

    def test_duplicate_or_reordered_results(self):
        for row in ['[{"teamId":10,"score":"303"}]', '[{"teamId":12,"score":"2"}]']:
            self.responses["leaderboard", "PRIVATE=="] = row
            self.run_report(1)

    def test_partial_board_cannot_imply_missing_rank(self):
        self.responses["leaderboard", None] = "Next Page Token = PRIVATE==\n" + json.dumps(
            [dict(teamId=j, score=str(90+j)) for j in range(1, 5)])
        self.responses["leaderboard", "PRIVATE=="] = "PRIVATE"
        out = self.run_report()
        self.assertIn("last page reached 0", out)
        self.assertIn("Rank unconfirmed", out)

    def test_outdated_cli_notice_is_removed(self):
        notice = ("Warning: Looks like you're using an outdated `kaggle` version (installed: 2.2.5), "
                  "please consider upgrading to the latest version (2.2.6)\n")
        for body in ('{"numAllowedNow":100}', "Next Page Token = abc\n[]"):
            done = subprocess.CompletedProcess([], 0, stdout=(notice + body).encode())
            with patch("subprocess.run", return_value=done):
                self.assertEqual(s.query("/", "PRIVATE", "submission-limits"), body)
        self.assertEqual(s.without_notice("Warning: other\n{}"), "Warning: other\n{}")
        self.assertEqual(s.without_notice("{}\n" + notice), "{}\n" + notice)

    def test_leader_name_is_neutralised(self):
        self.responses["leaderboard", None] = json.dumps(
            [dict(teamId=10, teamName="Elf\n::error::x", score="101")])
        out = self.run_report()
        self.assertIn("Rank 1 Elf???error??x | score 101 | read ", out)
        self.assertEqual(s.label(None), "unnamed")
        self.assertEqual(len(s.label("a" * 500)), 60)

    def test_no_credential_no_requests(self):
        with patch.dict(os.environ, {}, clear=True), patch("subprocess.run") as run:
            with redirect_stdout(StringIO()):
                self.assertEqual(s.main(), 1)
            run.assert_not_called()

    def test_subprocess_isolation_and_error_redaction(self):
        with patch.dict(os.environ, KAGGLE_API_TOKEN="PRIVATE", OTHER="PRIVATE"):
            with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("PRIVATE", 1)) as run:
                out = StringIO()
                with redirect_stdout(out), redirect_stderr(out):
                    self.assertEqual(s.main(), 1)
                args, kw = run.call_args
                self.assertNotIn("PRIVATE", str(args))
                self.assertEqual(kw["env"]["KAGGLE_API_TOKEN"], "PRIVATE")
                self.assertNotIn("OTHER", kw["env"])
                self.assertFalse(Path(kw["cwd"]).exists())
                self.assertEqual(kw["stderr"], subprocess.DEVNULL)
                self.assertNotIn("PRIVATE", out.getvalue())

    def test_terminal_empty_page(self):
        self.responses["leaderboard", "PRIVATE=="] = "No results found"
        self.assertIn("last page reached 1", self.run_report())

    def test_repeated_cursor_is_bounded(self):
        self.responses["leaderboard", "PRIVATE=="] = (
            "Next Page Token = PRIVATE==\n" + self.responses["leaderboard", "PRIVATE=="])
        self.assertIn("last page reached 0", self.run_report())

    def test_deny_arbitrary_cli_operations(self):
        self.assertEqual(set(s.COMMANDS), {"submission-limits", "submissions",
                                          "leaderboard", "team-submissions"})
        for kind in s.COMMANDS:
            args = s.command(kind, 12 if kind == "team-submissions" else None)
            self.assertNotIn("--download", args)
            self.assertNotIn("privateScore", " ".join(args))
        for kind in ("ranked-csv", "submit", "files", "download", "submission-download", "config"):
            with self.assertRaises(KeyError):
                s.command(kind)
        for val in ("a b", "x\n--debug", "x" * 4097):
            with self.assertRaises(ValueError):
                s.command("leaderboard", val)
        with self.assertRaises(ValueError):
            s.command("team-submissions", "--debug")


if __name__ == "__main__":
    unittest.main()
