import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tools import compose_e2e_preflight as preflight


class ComposeE2EPreflightTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("docker"), "Docker CLI unavailable")
    def test_render_fixture_without_creating_containers(self):
        env = preflight.clean_env()
        docker = ["docker", "compose"]
        if subprocess.run(
            [*docker, "version"], env=env, capture_output=True, timeout=15
        ).returncode:
            self.skipTest("Docker Compose plugin unavailable")
        project = f"omni-p5-i4-e2e-{secrets.token_hex(6)}"
        settings = {
            "OMNI_FLYWAY_ENABLED": "true",
            "OMNI_SEED_JOBS": "false",
            "POSTGRES_DB": "omni_fixture",
            "POSTGRES_USER": "fixture",
            "POSTGRES_PASSWORD": secrets.token_hex(24),
            "MINIO_ACCESS_KEY": "omni-fixture",
            "MINIO_SECRET_KEY": secrets.token_hex(24),
            "OUTPUT_READINESS_API_TOKEN": secrets.token_hex(32),
        }
        with tempfile.TemporaryDirectory() as folder:
            runtime = Path(folder).resolve()
            (runtime / "sqlite").mkdir()
            for filename in preflight.COMPOSE_FILES:
                shutil.copyfile(preflight.ROOT / filename, runtime / filename)
            env_file = runtime / ".env"
            env_file.write_text(
                "".join(f"{k}={v}\n" for k, v in settings.items()), encoding="utf-8"
            )

            def render(filename, *flags):
                args = [
                    *docker,
                    "--env-file",
                    str(env_file),
                    "-p",
                    project,
                    "-f",
                    str(runtime / filename),
                    "config",
                    "--format",
                    "json",
                    *flags,
                ]
                return json.loads(preflight.run(args, env))

            base = render(
                preflight.COMPOSE_FILES[0], "--no-env-resolution", "--no-consistency"
            )
            expected = preflight.isolated_model(base, runtime, project, settings)
            prefix = f"omni-p5-i4-e2e-build-{secrets.token_hex(6)}"
            preflight.add_fixture(expected, runtime, "2026-11-20", prefix)
            preflight.write_json(runtime / "isolated.compose.json", expected)
            actual = render("isolated.compose.json")
            preflight.validate(actual, expected, runtime, project, fixture=True)
            for name in preflight.APPS:
                self.assertEqual(actual["services"][name]["image"], f"{prefix}-{name}")
            for name in ("analyzer", "ingestor", "query-service"):
                worker = actual["services"][name]["environment"]
                self.assertEqual(worker["OUTPUT_READINESS_MODE"], "postgres")
                self.assertEqual(
                    worker["OUTPUT_READINESS_API_URL"],
                    "http://platform:8080/api/v1/jobs/output-readiness",
                )
                self.assertTrue(
                    worker["OUTPUT_READINESS_API_TOKEN"]
                    == actual["services"]["platform"]["environment"][
                        "OUTPUT_READINESS_API_TOKEN"
                    ]
                    == settings["OUTPUT_READINESS_API_TOKEN"]
                )

            for keys, value, message in (
                (("networks", "default", "internal"), False, "unowned network"),
                (("volumes", "postgres_data", "external"), True, "unowned volume"),
                (("services", "console", "ports"), ["80:80"], "inherited settings"),
                (("services", "query-service", "volumes"), [], "unexpected mounts"),
                (
                    ("services", "platform", "environment", "KAFKA_BOOTSTRAP_SERVERS"),
                    "localhost:9092",
                    "isolated Platform Kafka",
                ),
                (
                    (
                        "services",
                        "platform",
                        "environment",
                        "APP_SEED_JOB_DEFINITIONS_ENABLED",
                    ),
                    "true",
                    "stock seeder",
                ),
            ):
                with self.subTest(path=keys):
                    changed = deepcopy(actual)
                    target = changed
                    for key in keys[:-1]:
                        target = target[key]
                    target[keys[-1]] = value
                    # Exercise policy even if the unsafe value came from the template.
                    with self.assertRaisesRegex(RuntimeError, message):
                        preflight.validate(
                            changed, changed, runtime, project, fixture=True
                        )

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
