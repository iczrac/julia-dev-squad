"""版本号必须按仓库已有标签递增，避免并行 Orca 工作区抢同一个 git 标签。

背景（2026-12-09）：spec_check 要求当前版本已有 git 标签，而标签是整个仓库共享的。
两个工作区各自把版本加 1 会得到同一个号。本测试守护 `scripts/bump_version.py`：
  1. 没有冲突时就是 patch + 1；
  2. 下一个号已被别的分支占用时跳过它；
  3. 其他 major.minor 的标签不干扰；
  4. 两处声明位（plugin.json、README）一起更新；
  5. 真实仓库上的 --check 给出比当前版本大的号。
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import bump_version  # noqa: E402


class NextVersionTest(unittest.TestCase):
    def test_plain_patch_increment(self):
        self.assertEqual(bump_version.next_version("1.10.29", ["v1.10.28", "v1.10.29"]), "1.10.30")

    def test_skips_version_already_tagged_by_another_worktree(self):
        self.assertEqual(bump_version.next_version("1.10.29", ["v1.10.30"]), "1.10.31")

    def test_ignores_tags_of_other_minor_or_major(self):
        self.assertEqual(bump_version.next_version("1.10.29", ["v1.11.0", "v2.0.0", "release-1"]), "1.10.30")

    def test_rejects_malformed_version(self):
        with self.assertRaises(SystemExit):
            bump_version.next_version("1.10", [])


class BumpTest(unittest.TestCase):
    def _repo(self, root: Path) -> None:
        (root / ".codebuddy-plugin").mkdir(parents=True)
        (root / ".codebuddy-plugin" / "plugin.json").write_text(
            '{\n  "name": "demo",\n  "version": "9.9.9"\n}\n', encoding="utf-8")
        (root / "README.md").write_text("# demo\n\nTeam 型 · 版本 9.9.9 · 2 位成員\n", encoding="utf-8")

    def test_updates_both_declaration_sites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._repo(root)
            bump_version.bump(root, "9.9.10")
            self.assertEqual(json.loads((root / ".codebuddy-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"], "9.9.10")
            self.assertIn("版本 9.9.10", (root / "README.md").read_text(encoding="utf-8"))

    def test_refuses_when_readme_disagrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._repo(root)
            (root / "README.md").write_text("版本 8.0.0\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                bump_version.bump(root, "9.9.10")


class RealRepoTest(unittest.TestCase):
    def test_check_prints_unused_next_version(self):
        current = json.loads((REPO / ".codebuddy-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
        tags = bump_version.existing_tags(REPO)
        version = bump_version.next_version(current, tags)
        self.assertGreater(bump_version.parse(version), bump_version.parse(current))
        proc = subprocess.run([sys.executable, str(REPO / "scripts" / "bump_version.py"), "--check"],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), version)


if __name__ == "__main__":
    unittest.main()
