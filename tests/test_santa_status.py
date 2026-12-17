"""Synthetic fixtures only. Standard-library suite needs no account or network."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import unittest
import tempfile
import zipfile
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

    def test_public_ranked_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            z = Path(tmp) / "board.zip"
            with zipfile.ZipFile(z, "w") as arc:
                arc.writestr("../board.csv", "\ufeffRank,TeamId,TeamName,Score\n"
                             "2,12,PRIVATE,202\n1,10,PRIVATE,101\n")
            board = s.read_archive(z)
            self.assertEqual(board, [(1, 10, 101), (2, 12, 202)])
            self.responses["ranked-csv", None] = board
            self.assertIn("position 2", self.run_report())
            with zipfile.ZipFile(z, "w") as arc:
                arc.writestr("ties.csv", "Rank,TeamId,Score\n1,10,101\n1,11,101\n3,12,202")
            self.assertEqual(s.read_archive(z)[1], (1, 11, 101))
            with zipfile.ZipFile(z, "w") as arc:
                arc.writestr("bad.csv", "Rank,TeamId,Score\n1,10,101\n3,11,202")
            with self.assertRaises(ValueError):
                s.read_archive(z)

    def test_deny_arbitrary_cli_operations(self):
        self.assertEqual(s.command("ranked-csv")[1:5], ["competitions", "leaderboard",
                                                         "santa-2026", "--download"])
        self.assertEqual(set(s.COMMANDS), {"submission-limits", "submissions",
                                          "leaderboard", "team-submissions"})
        for kind in ("submit", "files", "download", "submission-download", "config"):
            with self.assertRaises(KeyError):
                s.command(kind)
        for val in ("a b", "x\n--debug", "x" * 4097):
            with self.assertRaises(ValueError):
                s.command("leaderboard", val)
        with self.assertRaises(ValueError):
            s.command("team-submissions", "--debug")


if __name__ == "__main__":
    unittest.main()
