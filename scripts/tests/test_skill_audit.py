#!/usr/bin/env python3
"""Stdlib regression tests for offline cross-repository audits (Python 3.9+)."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location("skill_audit", Path(__file__).resolve().parents[1] / "skill_audit.py")
audit_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit_tool)


class OfflineAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.hans = self.workspace / "Hansyangxingxiang"
        self.personal = self.workspace / "personal-notes"
        self.script_dir = self.hans / "scripts"
        self.script_dir.mkdir(parents=True)
        self.out_dir = self.hans / "docs" / "optimization"
        self.registry_path = self.out_dir / "skill_registry.json"
        self.canonical_rel = "shared/references/method-and-evidence.md"
        canonical = self.hans / self.canonical_rel
        canonical.parent.mkdir(parents=True)
        canonical.write_text("# Shared evidence\n", encoding="utf-8")
        (self.hans / "workflows").mkdir()
        self.config = {
            "schema_version": 1,
            "generated": {},
            "generated_personal": {self.canonical_rel: ["skills/ci-test-case"]},
            "external_skills": {"personal": ["ci-test-case"]},
            "skill_name_prefixes": ["ci-", "storage-"],
        }
        self.patch = mock.patch.multiple(
            audit_tool, HANS=self.hans, WORKSPACE=self.workspace,
            SCRIPT_DIR=self.script_dir, OUT_DIR=self.out_dir, REGISTRY_JSON=self.registry_path)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        paths = {"hans": self.hans, "personal": self.personal,
                 "workbuddy": self.workspace / "workbuddy-agents",
                 "installed": self.workspace / "not-installed"}
        self.roots = mock.patch.object(audit_tool, "repo_root", side_effect=paths.__getitem__)
        self.roots.start()
        self.addCleanup(self.roots.stop)

    def add_skill(self, relative, name, repo=None):
        directory = (repo or self.hans) / relative
        directory.mkdir(parents=True)
        (directory / "SKILL.md").write_text(
            "---\nname: %s\ndescription: Test helper. Not for production.\n---\n\n# Skill\n" % name,
            encoding="utf-8")
        return directory

    def run_main(self, *args):
        (self.script_dir / "skill_audit.config.json").write_text(json.dumps(self.config), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = audit_tool.main([*args, "--json"])
        return code, json.loads(out.getvalue())

    def test_missing_external_write_does_not_create_repository(self):
        result = audit_tool.Audit()
        audit_tool.check_generated(result, self.config, write=True)
        self.assertFalse(self.personal.exists())
        self.assertEqual(result.errors, 0)
        self.assertGreater(result.warnings, 0)
        self.assertIn("unverified", result.findings[0]["message"])

    def test_existing_repository_missing_skill_is_not_populated(self):
        self.personal.mkdir()
        result = audit_tool.Audit()
        audit_tool.check_generated(result, self.config, write=True)
        self.assertEqual(result.errors, 1)
        self.assertFalse((self.personal / "skills").exists())

    def test_present_skill_generated_content_and_drift(self):
        skill = self.add_skill("skills/ci-test-case", "ci-test-case", self.personal)
        generated = skill / "references" / "shared-method.md"
        result = audit_tool.Audit()
        audit_tool.check_generated(result, self.config, write=True)
        self.assertEqual(generated.read_bytes(), (self.hans / self.canonical_rel).read_bytes())
        audit_tool.check_generated(result, self.config, write=False)
        self.assertEqual(result.errors, 0)
        generated.write_text("drift", encoding="utf-8")
        audit_tool.check_generated(result, self.config, write=False)
        self.assertEqual(result.errors, 1)
        self.assertIn("drifted", result.findings[-1]["message"])

    def test_declared_external_names_resolve_but_unknown_names_fail(self):
        result = audit_tool.Audit()
        external = audit_tool.external_dependencies(self.config, [], result)
        names = {entry["name"] for entry in external}
        document = self.hans / "consumer.md"
        document.write_text("Use `ci-test-case` and `storage-unknown`.\n", encoding="utf-8")
        audit_tool.check_skill_name_refs(result, [document], names, self.config["skill_name_prefixes"])
        errors = [f for f in result.findings if f["level"] == "error"]
        self.assertEqual(len(errors), 1)
        self.assertIn("storage-unknown", errors[0]["message"])
        self.assertEqual(external[0]["availability"], "unverified-repository-unavailable")

    def test_external_metadata_never_claims_runtime_verification(self):
        self.add_skill("skills/ci-test-case", "ci-test-case", self.personal)
        result = audit_tool.Audit()
        _, discovered = audit_tool.discover_skills({"hans", "personal"}, result)
        external = audit_tool.external_dependencies(self.config, discovered, result)
        self.assertEqual(external[0]["availability"], "source-discovered")
        self.assertEqual(external[0]["runtime_verification"], "unverified")
        self.assertEqual(result.errors, 0)

    def test_existing_external_repo_missing_declared_name_is_error(self):
        self.personal.mkdir()
        result = audit_tool.Audit()
        external = audit_tool.external_dependencies(self.config, [], result)
        self.assertEqual(external[0]["availability"], "missing-skill")
        self.assertEqual(result.errors, 1)

    def test_offline_write_check_and_strict_failure(self):
        self.add_skill("skills/storage/storage-sample", "storage-sample")
        workflow = self.hans / "workflows" / "sample" / "WORKFLOW.md"
        workflow.parent.mkdir()
        workflow.write_text("# Example\n\n`storage-sample` and `ci-test-case`.\n", encoding="utf-8")
        code, result = self.run_main("--write")
        self.assertEqual(code, 0, result)
        self.assertFalse(self.personal.exists())
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        self.assertEqual([entry["name"] for entry in registry["skills"]], ["storage-sample"])
        self.assertEqual(registry["external_skills"][0]["availability"], "unverified-repository-unavailable")
        code, result = self.run_main("--check")
        self.assertEqual(code, 0, result)
        code, result = self.run_main("--check", "--strict-cross-repo")
        self.assertEqual(code, 1)
        self.assertTrue(any(f["check"] == "scope" and f["level"] == "error" for f in result["findings"]))
        self.assertFalse(self.personal.exists())

    def test_registry_consistency_checks_external_metadata(self):
        self.run_main("--write")
        registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        registry["external_skills"][0]["availability"] = "source-discovered"
        self.registry_path.write_text(json.dumps(registry), encoding="utf-8")
        code, result = self.run_main("--check")
        self.assertEqual(code, 1)
        self.assertTrue(any(f["check"] == "registry" and "external_skills" in f["message"]
                            for f in result["findings"]))


if __name__ == "__main__":
    unittest.main()
