import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import compose_e2e_preflight as preflight


class ComposeE2EPreflightTest(unittest.TestCase):
    def test_conflicting_modes_and_weekends_fail_before_docker(self):
        for flags, fixture_date, message in (
            (["--verify-created", "--run-fixture"], "2026-11-20", "not allowed"),
            (["--run-fixture"], "2026-11-21", "must be a weekday"),
            (["--run-fixture"], "2026-11-22", "must be a weekday"),
        ):
            with self.subTest(flags=flags, fixture_date=fixture_date):
                result = subprocess.run(
                    [
                        sys.executable,
                        str(preflight.ROOT / "tools/compose_e2e_preflight.py"),
                        *flags,
                        "--fixture-date",
                        fixture_date,
                        "--image-prefix",
                        "omni-p5-i4-e2e-build-123456789abc",
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_source_label_changes_when_file_content_changes_without_a_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "pyproject.toml"
            source.write_bytes(b"original")
            snapshot = root / "snapshot"
            with (
                patch.object(preflight, "ROOT", root),
                patch.object(
                    preflight.subprocess,
                    "check_output",
                    return_value=b"pyproject.toml\0",
                ),
            ):
                before = preflight.fixture_source_digest(os.environ, snapshot)
                source.write_bytes(b"modified")
                after = preflight.fixture_source_digest(os.environ)

            self.assertNotEqual(before, after)
            self.assertEqual((snapshot / source.name).read_bytes(), b"original")
