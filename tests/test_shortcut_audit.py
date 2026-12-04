"""shortcut 债务机械判据的行为测试：真实基线 + 负向证明。

判据只认可观察结果：缺少升级条件、留模板占位符、no-trigger 未解决债务
必须命中；合规标记与合法文档模板必须放行；接入 check.sh 才会被执行。
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import shortcut_audit as sa  # noqa: E402


def make_root(tmp: Path) -> Path:
    root = tmp / "repo"
    (root / "src").mkdir(parents=True)
    return root


class ShortcutAuditTest(unittest.TestCase):

    def test_real_repo_baseline(self):
        report = sa.scan(REPO)
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["violations"], [])
        self.assertGreater(report["files_scanned"], 20)

    def test_valid_marker_passes(self):
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            (root / "src" / "a.py").write_text(
                "# shortcut: 单线程足够, QPS>100 时换线程池\n", encoding="utf-8")
            report = sa.scan(root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["markers"], 1)

    def test_missing_trigger_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            (root / "src" / "a.py").write_text(
                "# shortcut: 先用内存缓存，以后再说\n", encoding="utf-8")
            report = sa.scan(root)
            self.assertFalse(report["ok"])
            self.assertEqual(len(report["violations"]), 1)
            self.assertIn("两个字段", report["violations"][0]["reason"])

    def test_placeholder_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            (root / "src" / "a.js").write_text(
                "// shortcut: <上限>, <升级条件>\n", encoding="utf-8")
            report = sa.scan(root)
            self.assertFalse(report["ok"])
            self.assertIn("占位符", report["violations"][0]["reason"])

    def test_no_trigger_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            (root / "src" / "a.ts").write_text(
                "// shortcut: 已知上限, no-trigger\n", encoding="utf-8")
            report = sa.scan(root)
            self.assertFalse(report["ok"])
            self.assertIn("未解决债务", report["violations"][0]["reason"])

    def test_doc_templates_and_dist_are_excluded(self):
        """文档中的模板句与 dist 派生物不得判红——否则文档自身永久违规。"""
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            (root / "dist").mkdir()
            (root / "skills").mkdir()
            (root / "dist" / "a.py").write_text(
                "# shortcut: 未填, no-trigger\n", encoding="utf-8")
            (root / "skills" / "SKILL.md").write_text(
                "写 `shortcut: <上限>, <升级条件>`\n", encoding="utf-8")
            report = sa.scan(root)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["markers"], 0)

    def test_json_shape(self):
        with tempfile.TemporaryDirectory() as td:
            root = make_root(Path(td))
            report = sa.scan(root)
            json.dumps(report, ensure_ascii=False)
            self.assertEqual(report["schema"], sa.SCHEMA)
            self.assertIn("ok", report)

    def test_unified_gate_wires_shortcut_audit(self):
        gate = (REPO / "scripts" / "check.sh").read_text(encoding="utf-8")
        self.assertIn("shortcut_audit.py", gate, "统一门禁未接入 shortcut 判据")


if __name__ == "__main__":
    unittest.main()
