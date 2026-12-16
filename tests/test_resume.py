import csv
from pathlib import Path
import json
import random
import tempfile
import unittest
from parl import large_elf, elf, verify, cycle, finite


class Resume(unittest.TestCase):
    def test_cold_archive(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            cycle.import_history(root)
            self.assertEqual(len(cycle.recover(root, cycle.experiment_id())), 26)
            self.assertEqual(len(list((root / "history").glob("*.json"))), 48)

    def test_private_resume(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "examples.csv"
            root = Path(t) / "ledger"
            with f.open("w") as h:
                w = csv.writer(h)
                w.writerow(
                    ["id", "starting_values", "targets", "value_limit", "registers"]
                )
                w.writerow(["worked", "[3]", "[1,2,5,8]", 9, 48])
                w.writerow(["synthetic", "[4]", "[4,8,16]", 16, 48])
            self.assertEqual(large_elf.run_csv(f, root, 1, 3)["instructions"], 4)
            self.assertEqual(large_elf.run_csv(f, root, 1, 3)["instructions"], 6)
            before = sorted(root.rglob("*.json"))
            self.assertEqual(large_elf.run_csv(f, root, 2, 3)["instructions"], 6)
            self.assertEqual(before, sorted(root.rglob("*.json")))
            before[0].write_text("{}")
            with self.assertRaises(ValueError):
                large_elf.run_csv(f, root, 2, 3)

    def test_signed(self):
        randomizer = random.Random(698)
        for cap in (81, 256, 12345, 10**18):
            for start in [[3], [1] * 48]:
                t = [cap, cap - 1, cap // 2] + [
                    randomizer.randint(1, cap) for _ in range(13)
                ]
                for b in (8, 40, 64, 80):
                    p = large_elf.signed(start, t, cap, b)
                    if p is not None:
                        self.assertEqual(
                            elf.replay(start, t, cap, p),
                            verify.replay_fraction(start, t, cap, p),
                        )

    def test_finite(self):
        proof = finite.audit()
        self.assertEqual(proof["score_centibits"], 6398)
        self.assertEqual(proof["first"]["agreement"], 185379)
        self.assertFalse(proof["previous"]["sufficient"])
        for a in range(185364, 185379):
            self.assertFalse(finite.evaluate(a)["sufficient"])

    def test_cold_refinement(self):
        try:
            from parl.refine import Journal
        except ImportError:
            self.skipTest("optional solver packages unavailable")
        if not Path("data/open").exists():
            self.skipTest("run fetch_open for integration test")
        with tempfile.TemporaryDirectory() as t:
            for slug, target in [("barnhart2000", 4951), ("hoffman1993", 1313)]:
                j = Journal(slug, Path(t), Path("data/open"))
                self.assertEqual(j.score, target)
                j.step(
                    next(iter(j.done)), lambda: self.fail("completed trial repeated")
                )
                j.lock.close()
