import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "sync_skill_library.py"


def run(cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)
    return p


def git(cmd, cwd):
    env = os.environ.copy()
    env.update({
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    })
    return run(["git", *cmd], cwd=cwd, env=env)


class SkillLibrarySyncTest(unittest.TestCase):
    def write_manifest(self, root: Path, data: dict) -> Path:
        m = root / "skill-library" / "manifest.json"
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return m

    def base_manifest(self):
        return {
            "schema": "skill-library/1",
            "index": {
                "tool": "sag-wiki",
                "add_command": ["sag", "add", "skill-library"],
                "check_command": ["sag", "check"],
                "query_example": ["sag", "<query>", "skill-library"],
            },
            "items": [],
        }

    def test_empty_manifest_exits_0_and_reports_zero(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skill-library").mkdir()
            self.write_manifest(root, self.base_manifest())
            p = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            report = json.loads(p.stdout)
            self.assertEqual(report["count"], 0)
            self.assertEqual(report["items"], [])

    def test_bad_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skill-library").mkdir()
            bad = {"schema": "skill-library/1", "items": [{"name": "x"}]}
            self.write_manifest(root, bad)
            p = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json"])
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("missing fields", p.stderr + p.stdout)

    def make_upstream_repo(self, root: Path) -> Path:
        repo = root / "upstream-repo"
        repo.mkdir()
        (repo / "skills" / "demo").mkdir(parents=True)
        (repo / "skills" / "demo" / "SKILL.md").write_text("v1\n", encoding="utf-8")
        r = git(["init", "-b", "master"], cwd=repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = git(["add", "."], cwd=repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = git(["commit", "-m", "init"], cwd=repo)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        return repo

    def manifest_for_local_repo(self, repo: Path, root: Path, upstream_hash=None):
        return {
            "schema": "skill-library/1",
            "index": {"tool": "sag-wiki", "add_command": ["sag", "add", "skill-library"], "check_command": ["sag", "check"], "query_example": ["sag", "<query>", "skill-library"]},
            "items": [{
                "name": "demo",
                "upstream_repo": str(repo),
                "upstream_path": "skills/demo",
                "upstream_ref": "master",
                "license": "MIT",
                "upstream_hash": upstream_hash,
                "snapshot_path": "skill-library/upstream/demo",
                "distilled_path": "skill-library/distilled/demo",
                "status": "candidate",
                "adopted_as": None,
                "notes": "test"
            }]
        }

    def test_same_hash_up_to_date_different_hash_update_available(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skill-library" / "upstream").mkdir(parents=True)
            (root / "skill-library" / "distilled").mkdir(parents=True)
            repo = self.make_upstream_repo(root)
            # first apply to establish snapshot/hash
            m = self.manifest_for_local_repo(repo, root, upstream_hash=None)
            mp = self.write_manifest(root, m)
            p = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json", "--apply"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            report = json.loads(p.stdout)
            self.assertEqual(report["items"][0]["status"], "pinned")
            # check again: up to date/pinned
            p2 = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json"])
            self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
            report2 = json.loads(p2.stdout)
            self.assertEqual(report2["items"][0]["status"], "pinned")
            self.assertEqual(report2["items"][0]["upstream_hash_actual"], report2["items"][0]["upstream_hash_manifest"])
            # change upstream
            (repo / "skills" / "demo" / "SKILL.md").write_text("v2 changed\n", encoding="utf-8")
            r = git(["add", "."], cwd=repo); self.assertEqual(r.returncode, 0, r.stderr)
            r = git(["commit", "-m", "update"], cwd=repo); self.assertEqual(r.returncode, 0, r.stderr)
            p3 = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json"])
            self.assertEqual(p3.returncode, 0, p3.stdout + p3.stderr)
            report3 = json.loads(p3.stdout)
            self.assertEqual(report3["items"][0]["status"], "update-available")
            self.assertNotEqual(report3["items"][0]["upstream_hash_actual"], report3["items"][0]["upstream_hash_manifest"])

    def test_apply_does_not_touch_distilled_or_canonical_skills(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skill-library" / "upstream").mkdir(parents=True)
            distilled = root / "skill-library" / "distilled" / "demo"
            distilled.mkdir(parents=True)
            marker = distilled / "PROVENANCE.md"
            marker.write_text("keep me\n", encoding="utf-8")
            canonical = root / "skills" / "canonical-demo" / "SKILL.md"
            canonical.parent.mkdir(parents=True)
            canonical.write_text("canonical\n", encoding="utf-8")
            repo = self.make_upstream_repo(root)
            self.write_manifest(root, self.manifest_for_local_repo(repo, root, upstream_hash=None))
            p = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json", "--apply"])
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep me\n")
            self.assertEqual(canonical.read_text(encoding="utf-8"), "canonical\n")
            # snapshot updated
            self.assertTrue((root / "skill-library" / "upstream" / "demo" / "SKILL.md").exists())

    def test_reindex_without_sag_is_non_fatal(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skill-library").mkdir()
            self.write_manifest(root, self.base_manifest())
            env = os.environ.copy()
            env["PATH"] = "/nonexistent"
            p = run([sys.executable, str(SCRIPT), "--root", str(root), "--manifest", "skill-library/manifest.json", "--reindex"], env=env)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            report = json.loads(p.stdout)
            self.assertFalse(report["reindex"]["ran"])
            self.assertTrue(report["reindex"]["ok"])


if __name__ == "__main__":
    unittest.main()
