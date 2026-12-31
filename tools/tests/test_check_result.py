import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch


MODULE_PATH = Path(__file__).resolve().parents[1] / "check_result.py"
SPEC = importlib.util.spec_from_file_location("check_result", MODULE_PATH)
check_result = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(check_result)


class CheckResultTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.root_patch = patch.object(check_result, "ROOT", self.root)
        self.result_patch = patch.object(
            check_result, "RESULT_ROOT", self.root / ".agent" / "check-results"
        )
        self.root_patch.start()
        self.result_patch.start()

    def tearDown(self):
        self.result_patch.stop()
        self.root_patch.stop()
        self.temporary.cleanup()

    def init(self, increment="P3-I5"):
        args = SimpleNamespace(
            increment=increment,
            require=["test/analyzer-tests", "lint/analyzer-lint"],
        )
        with redirect_stdout(io.StringIO()):
            check_result.command_init(args)

    def import_log(self, kind, name, text, exit_code=None, parser="nx"):
        directory = check_result.result_dir("P3-I5")
        path = directory / "logs" / f"{name}.log"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        args = SimpleNamespace(
            increment="P3-I5",
            kind=kind,
            name=name,
            format=parser,
            exit_code=exit_code,
            log=str(path),
        )
        with redirect_stdout(io.StringIO()):
            return check_result.command_import(args)

    def test_msi_proposal_stays_unscheduled_across_verification_results(self):
        plans = self.root / "docs" / "plans"
        owner = plans / "MSI-fixture"
        owner.mkdir(parents=True)
        (plans / "README.md").write_text(
            "| key | plan | owner | lifecycle |\n"
            "| --- | --- | --- | --- |\n"
            "| MSI | [Fixture](MSI-fixture/README.md) | Test | active |\n",
            encoding="utf-8",
        )
        (owner / "README.md").write_text("# Fixture\n", encoding="utf-8")
        (owner / "increments.md").write_text(
            "| id | title | status | priority | depends_on | owned_modules | "
            "execution_mode | requires_owner_decision | pr | last_verified_commit |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
            "| MSI-43 | Registered fixture | pending | medium | [] | [docs] | "
            "autonomous | false | null | null |\n\n"
            "| checkpoint | scope |\n"
            "| --- | --- |\n"
            "| MSI-44 | Unscheduled replay proposal |\n",
            encoding="utf-8",
        )

        def registry():
            return subprocess.check_output(
                [
                    "node",
                    "-e",
                    "process.stdout.write(require(process.argv[1]).renderRegistry(process.cwd()))",
                    str(MODULE_PATH.with_name("roadmap.cjs")),
                ],
                cwd=self.root,
                text=True,
                encoding="utf-8",
            )

        original = registry()
        self.assertIn("| MSI-43 |", original)
        self.assertNotIn("MSI-44", original)
        increment = SimpleNamespace(increment="MSI-44")
        with redirect_stdout(io.StringIO()):
            check_result.command_init(
                SimpleNamespace(increment="MSI-44", require=["test/replay-fixture"])
            )
            self.assertEqual(
                check_result.command_conclusion(increment), check_result.EXIT_INCOMPLETE
            )
        self.assertEqual(registry(), original)

        run = subprocess.run(
            [sys.executable, "-c", "assert 2 + 2 == 4"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(run.returncode, 0)
        log = check_result.result_dir("MSI-44") / "logs" / "replay-fixture.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(run.stdout + run.stderr, encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            result = check_result.command_import(
                SimpleNamespace(
                    increment="MSI-44",
                    kind="test",
                    name="replay-fixture",
                    format="nx",
                    exit_code=run.returncode,
                    log=str(log),
                )
            )
            self.assertEqual(result, 0)
            self.assertEqual(check_result.command_conclusion(increment), 0)
        self.assertEqual(registry(), original)
        self.assertFalse(
            (check_result.result_dir("MSI-44") / "attestation.json").exists()
        )

    def test_run_resolves_windows_command_launcher(self):
        args = SimpleNamespace(
            increment="P3-I5",
            kind="test",
            name="platform-tests",
            command=["nx", "run", "platform:test"],
        )
        process = MagicMock()
        process.stdout = []
        process.wait.return_value = 0

        with (
            patch.object(
                check_result.shutil,
                "which",
                return_value="C:\\repo\\node_modules\\.bin\\nx.CMD",
            ),
            patch.object(
                check_result.subprocess, "Popen", return_value=process
            ) as popen,
        ):
            result = check_result.command_run(args)

        self.assertEqual(result, 0)
        popen.assert_called_once_with(
            ["C:\\repo\\node_modules\\.bin\\nx.CMD", "run", "platform:test"],
            cwd=self.root,
            env=check_result.command_environment(),
            stdout=check_result.subprocess.PIPE,
            stderr=check_result.subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=(
                check_result.subprocess.CREATE_NO_WINDOW
                if check_result.sys.platform == "win32"
                else 0
            ),
        )

    def test_windows_check_environment_is_local_and_noninteractive(self):
        with (
            patch.object(check_result.sys, "platform", "win32"),
            patch.dict(os.environ, {"PATH": "test-path"}, clear=True),
        ):
            environment = check_result.command_environment()
            self.assertEqual(environment["NX_NO_CLOUD"], "true")
            self.assertEqual(environment["NX_NATIVE_COMMAND_RUNNER"], "false")
            self.assertEqual(environment["NX_TUI"], "false")
            self.assertEqual(environment["PATH"], "test-path")
            self.assertNotIn("NX_NO_CLOUD", os.environ)

    def test_run_uses_shared_hidden_options_and_preserves_log_and_exit_evidence(self):
        args = SimpleNamespace(
            increment="P3-I5",
            kind="test",
            name="platform-tests",
            command=["nx", "run", "platform:test"],
        )
        process = MagicMock()
        process.stdout = ["first line\n", "failed check\n"]
        process.wait.return_value = 7
        output = io.StringIO()
        with (
            patch.object(check_result.shutil, "which", return_value="nx"),
            patch.object(
                check_result,
                "hidden_process_options",
                return_value={"creationflags": 32},
            ),
            patch.object(
                check_result.subprocess, "Popen", return_value=process
            ) as popen,
            redirect_stdout(output),
        ):
            self.assertEqual(check_result.command_run(args), 7)
        self.assertEqual(popen.call_args.kwargs["creationflags"], 32)
        self.assertEqual(output.getvalue(), "first line\nfailed check\n")
        record = check_result.read_records(check_result.result_dir("P3-I5"))[0]
        self.assertEqual(record["command"], args.command)
        self.assertEqual(record["status"], "fail")
        self.assertEqual(record["exit_code"], 7)
        self.assertEqual(record["evidence_source"], "exit_code")
        log = self.root / record["log"]
        self.assertEqual(log.read_text(encoding="utf-8"), output.getvalue())
        self.assertEqual(record["log_sha256"], check_result.file_hash(log))

    def test_windows_check_environment_preserves_explicit_overrides(self):
        requested = {
            "NX_NO_CLOUD": "false",
            "NX_NATIVE_COMMAND_RUNNER": "true",
            "NX_TUI": "true",
        }
        with (
            patch.object(check_result.sys, "platform", "win32"),
            patch.dict(os.environ, requested, clear=True),
        ):
            self.assertEqual(check_result.command_environment(), requested)

    def test_other_platform_check_environment_is_unchanged(self):
        with (
            patch.object(check_result.sys, "platform", "linux"),
            patch.dict(os.environ, {"PATH": "test-path"}, clear=True),
        ):
            self.assertEqual(check_result.command_environment(), {"PATH": "test-path"})

    def test_exit_code_results_produce_pass(self):
        self.init()
        self.assertEqual(self.import_log("test", "analyzer-tests", "anything", 0), 0)
        self.assertEqual(self.import_log("lint", "analyzer-lint", "anything", 0), 0)

        summary = check_result.build_summary("P3-I5")

        self.assertEqual(summary["conclusion"], "pass")
        self.assertEqual(summary["counts"]["pass"], 2)
        self.assertEqual({item["source"] for item in summary["checks"]}, {"exit_code"})

    def test_missing_required_check_is_incomplete(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)

        summary = check_result.build_summary("P3-I5")

        self.assertEqual(summary["conclusion"], "incomplete")
        self.assertEqual(summary["counts"]["missing"], 1)

    def test_failed_exit_code_overrides_success_looking_log(self):
        self.init()
        self.import_log("test", "analyzer-tests", "Successfully ran target test", 1)
        self.import_log("lint", "analyzer-lint", "anything", 0)

        summary = check_result.build_summary("P3-I5")

        self.assertEqual(summary["conclusion"], "fail")
        failed = next(item for item in summary["checks"] if item["status"] == "fail")
        self.assertEqual(failed["exit_code"], 1)

    def test_parsers_are_conservative(self):
        self.assertEqual(
            check_result.parse_log("12 passed in 1.2s", "pytest")[0], "pass"
        )
        self.assertEqual(
            check_result.parse_log("1 failed, 11 passed", "pytest")[0], "fail"
        )
        self.assertEqual(
            check_result.parse_log("ordinary output", "pytest")[0], "unknown"
        )
        self.assertEqual(
            check_result.parse_log(
                "Successfully ran target lint for project analyzer", "nx"
            )[0],
            "pass",
        )
        self.assertEqual(
            check_result.parse_log("NX Running target lint failed", "nx")[0],
            "fail",
        )

    def test_changed_log_invalidates_record(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        log = check_result.result_dir("P3-I5") / "logs" / "analyzer-tests.log"
        log.write_text("changed", encoding="utf-8")

        summary = check_result.build_summary("P3-I5")

        self.assertEqual(summary["conclusion"], "incomplete")
        changed = next(
            item for item in summary["checks"] if item["name"] == "analyzer-tests"
        )
        self.assertEqual(changed["source"], "changed_log")

    def test_owner_can_attest_only_after_pass(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        args = SimpleNamespace(
            increment="P3-I5",
            verified_by="owner-1",
            confirm="I-VERIFIED",
        )

        with redirect_stdout(io.StringIO()) as output:
            result = check_result.command_attest(args)

        self.assertEqual(result, 0)
        self.assertIn("OWNER_VERIFIED P3-I5", output.getvalue())
        attestation = json.loads(
            (check_result.result_dir("P3-I5") / "attestation.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(attestation["status"], "owner_verified")
        self.assertEqual(attestation["verified_by"], "owner-1")
        self.assertEqual(
            check_result.command_attestation(SimpleNamespace(increment="P3-I5")), 0
        )

    def test_owner_attestation_rejects_incomplete_gate(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        args = SimpleNamespace(
            increment="P3-I5",
            verified_by="owner-1",
            confirm="I-VERIFIED",
        )

        with self.assertRaisesRegex(
            check_result.CheckResultError, "requires a passing conclusion"
        ):
            check_result.command_attest(args)

    def test_owner_can_attest_without_identity_and_validate_round_trip(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        args = check_result.parser().parse_args(
            ["attest", "--increment", "P3-I5", "--confirm", "I-VERIFIED"]
        )
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(check_result.command_attest(args), 0)
            self.assertEqual(
                check_result.command_attestation(SimpleNamespace(increment="P3-I5")),
                0,
            )
        self.assertNotIn("verified_by", output.getvalue())
        attestation = json.loads(
            (check_result.result_dir("P3-I5") / "attestation.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertNotIn("verified_by", attestation)
        self.assertEqual(attestation["status"], "owner_verified")

    def test_identity_free_attestation_still_requires_explicit_confirmation(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        with self.assertRaisesRegex(
            check_result.CheckResultError, "must be I-VERIFIED"
        ):
            check_result.command_attest(
                SimpleNamespace(increment="P3-I5", verified_by=None, confirm="yes")
            )

    def test_identity_free_attestation_rejects_changed_requirements(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        check_result.command_attest(
            SimpleNamespace(increment="P3-I5", verified_by=None, confirm="I-VERIFIED")
        )
        manifest = check_result.result_dir("P3-I5") / "required.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["required"].reverse()
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(check_result.CheckResultError, "changed"):
            check_result.command_attestation(SimpleNamespace(increment="P3-I5"))

    def test_identity_free_attestation_rejects_incomplete_gate_and_changed_log(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        args = SimpleNamespace(
            increment="P3-I5", verified_by=None, confirm="I-VERIFIED"
        )
        with self.assertRaisesRegex(
            check_result.CheckResultError, "requires a passing"
        ):
            check_result.command_attest(args)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        check_result.command_attest(args)
        log = check_result.result_dir("P3-I5") / "logs" / "analyzer-tests.log"
        log.write_text("changed after review", encoding="utf-8")
        with self.assertRaisesRegex(check_result.CheckResultError, "no longer passes"):
            check_result.command_attestation(SimpleNamespace(increment="P3-I5"))

    def test_optional_identity_is_still_validated_when_supplied(self):
        for identity in ("", "invalid/name", None):
            with self.subTest(identity=identity):
                self.init()
                self.import_log("test", "analyzer-tests", "anything", 0)
                self.import_log("lint", "analyzer-lint", "anything", 0)
                check_result.command_attest(
                    SimpleNamespace(
                        increment="P3-I5", verified_by=None, confirm="I-VERIFIED"
                    )
                )
                path = check_result.result_dir("P3-I5") / "attestation.json"
                data = json.loads(path.read_text(encoding="utf-8"))
                data["verified_by"] = identity
                path.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(check_result.CheckResultError):
                    check_result.command_attestation(SimpleNamespace(increment="P3-I5"))

    def test_attestation_is_invalidated_when_latest_result_changes(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)
        check_result.command_attest(
            SimpleNamespace(
                increment="P3-I5",
                verified_by="owner-1",
                confirm="I-VERIFIED",
            )
        )
        self.import_log("test", "analyzer-tests", "failed", 1)

        with self.assertRaisesRegex(check_result.CheckResultError, "no longer passes"):
            check_result.command_attestation(SimpleNamespace(increment="P3-I5"))

    def test_attestation_requires_explicit_confirmation_phrase(self):
        self.init()
        self.import_log("test", "analyzer-tests", "anything", 0)
        self.import_log("lint", "analyzer-lint", "anything", 0)

        with self.assertRaisesRegex(
            check_result.CheckResultError, "must be I-VERIFIED"
        ):
            check_result.command_attest(
                SimpleNamespace(
                    increment="P3-I5",
                    verified_by="owner-1",
                    confirm="yes",
                )
            )

    def test_summary_file_contains_only_compact_results(self):
        self.init()
        self.import_log("test", "analyzer-tests", "large raw output", 0)
        self.import_log("lint", "analyzer-lint", "large raw output", 0)
        args = SimpleNamespace(increment="P3-I5")

        with redirect_stdout(io.StringIO()):
            check_result.command_summarize(args)

        summary_path = check_result.result_dir("P3-I5") / "summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["conclusion"], "pass")
        self.assertNotIn("large raw output", summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
