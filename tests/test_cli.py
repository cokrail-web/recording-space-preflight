import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from recording_space_preflight.core import MIB


def cli(*args):
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run([sys.executable, "-m", "recording_space_preflight", *map(str, args)],
                          capture_output=True, encoding="utf-8", env=env)


SAMPLE = ["--sample-bytes", "8388608", "--sample-seconds", "60", "--minutes", "45"]


class CliTests(unittest.TestCase):
    def test_manual_json_and_default_reserve(self):
        run = cli(*SAMPLE, "--free-bytes", str(2 * 1024 * MIB), "--json")
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads(run.stdout)
        self.assertEqual(report["schema_version"], 1)
        self.assertEqual(report["estimated_output_bytes"], 360 * MIB)
        self.assertEqual(report["margin_bytes"], 90 * MIB)
        self.assertEqual(report["reserve_bytes"], 1024 * MIB)
        self.assertEqual(report["required_free_bytes"], 1474 * MIB)
        self.assertTrue(report["fits_estimate"])
        self.assertEqual(report["free_space_source"], "manual")
        self.assertTrue(report["estimate_only"])

    def test_exit_one_on_shortfall(self):
        run = cli(*SAMPLE, "--free-bytes", str(449 * MIB), "--reserve-mib", 0, "--json")
        self.assertEqual(run.returncode, 1, run.stderr)
        report = json.loads(run.stdout)
        self.assertFalse(report["fits_estimate"])
        self.assertEqual(report["shortfall_bytes"], MIB)

    def test_turkish_text_and_language_independent_json(self):
        common = [*SAMPLE, "--free-bytes", str(2 * 1024 * MIB)]
        tr = cli(*common, "--lang", "tr")
        en = cli(*common, "--lang", "en")
        self.assertEqual(tr.returncode, 0, tr.stderr)
        self.assertIn("Tahmini çıktı", tr.stdout)
        self.assertIn("Yalnızca tahmindir", tr.stdout)
        self.assertIn("Estimate only", en.stdout)
        self.assertEqual(json.loads(cli(*common, "--json", "--lang", "tr").stdout),
                         json.loads(cli(*common, "--json", "--lang", "en").stdout))

    def test_sample_file_and_dest_are_read_only_and_not_reported(self):
        with tempfile.TemporaryDirectory(prefix="private-test-") as root:
            folder = Path(root) / "özgün klasör"
            folder.mkdir()
            sample = folder / "özel örnek.mp4"
            original = bytes(range(100))
            sample.write_bytes(original)
            run = cli("--sample-file", sample, "--sample-seconds", 10, "--target-seconds", 20,
                      "--dest", folder, "--reserve-mib", 0, "--json")
            # Capacity is environment-dependent; either valid result is acceptable.
            self.assertIn(run.returncode, (0, 1), run.stderr)
            report = json.loads(run.stdout)
            self.assertEqual(report["sample_bytes"], len(original))
            self.assertEqual(report["estimated_output_bytes"], 200)
            self.assertEqual(report["free_space_source"], "measured")
            self.assertNotIn(str(sample), run.stdout)
            self.assertNotIn("private-test-", run.stdout)
            self.assertNotIn("mp4", run.stdout)
            self.assertNotIn("özel", run.stdout)
            self.assertEqual(sample.read_bytes(), original)
            self.assertEqual(list(folder.iterdir()), [sample])

    def test_missing_destination_is_localized_error(self):
        with tempfile.TemporaryDirectory() as root:
            missing = Path(root) / "missing"
            run = cli(*SAMPLE, "--dest", missing, "--lang", "tr", "--json")
            self.assertEqual(run.returncode, 2)
            self.assertEqual(run.stdout, "")
            self.assertIn("Hedef dizinin", run.stderr)
            self.assertNotIn(str(missing), run.stderr)

    def test_empty_or_missing_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            empty = Path(root) / "empty.mp4"
            empty.touch()
            for infile in (empty, Path(root) / "missing.mp4", Path(root)):
                with self.subTest(infile=infile):
                    run = cli("--sample-file", infile, "--sample-seconds", 10, "--minutes", 1,
                              "--free-bytes", 10, "--json")
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(run.stdout, "")
                    self.assertIn("non-empty regular sample file", run.stderr)

    def test_invalid_arguments(self):
        base = [*SAMPLE, "--free-bytes", "1000"]
        for args in (
            ["--sample-bytes", "0", "--sample-seconds", "60", "--minutes", "45", "--free-bytes", "1000"],
            [*base, "--dest", "."],
            [*base, "--target-seconds", "5"],
            [*base, "--margin-percent", "-1"],
            [*base, "--reserve-mib", "1.5"],
            [*base, "--margin-percent", "1" * 20],
        ):
            with self.subTest(args=args):
                self.assertEqual(cli(*args).returncode, 2)

    def test_version_and_help(self):
        self.assertIn("0.1.0", cli("--version").stdout)
        self.assertIn("--sample-seconds", cli("--help").stdout)
