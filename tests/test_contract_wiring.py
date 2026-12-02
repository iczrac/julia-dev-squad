"""契约接线恒等式的行为测试：正向真实基线 + 三类负向证明。

判据只认可观察结果：import / 方法 / 调用三者必须一一对应。DIST.01 曾因
「只 import 不生成 test 方法」让契约从未执行而门禁全绿——这类缺口不会让
unittest discover 失败，故由生成期恒等式拦住，本测试证明该恒等式真的会命中。
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import gen_doc_contracts as gdc  # noqa: E402


def suite_lines(*names: str) -> tuple[list[str], list[str]]:
    """构造最小 import/body 夹具：每个 name 都完整接线。"""
    imports = [f"from src.contracts.{n} import contract_check as check_{n}" for n in names]
    body = ["class DocContractTest(unittest.TestCase):"]
    for n in names:
        body += [f"    def test_{n}(self):", f"        check_{n}(ROOT)", ""]
    return imports, body


class ContractWiringTest(unittest.TestCase):
    def test_real_suite_is_consistent(self):
        """真实生成物必须满足恒等式——防止未来有人改坏生成器还蒙混过关。"""
        suite = (REPO / "tests" / "test_doc_contracts.py").read_text(encoding="utf-8")
        imports = [ln for ln in suite.splitlines() if "import contract_check as check_" in ln]
        gdc.assert_contract_consistency(imports, suite.splitlines())

    def test_consistent_fixture_passes(self):
        imports, body = suite_lines("doc_gov_01", "doc_dist")
        gdc.assert_contract_consistency(imports, body)

    def test_import_without_method_fails(self):
        """DIST.01 原形：import 了 doc_dist，但方法阶段算成 doc_dist_11。"""
        imports, body = suite_lines("doc_gov_01")
        imports.append("from src.contracts.doc_dist import contract_check as check_doc_dist")
        with self.assertRaises(AssertionError) as ctx:
            gdc.assert_contract_consistency(imports, body)
        self.assertIn("doc_dist", str(ctx.exception))

    def test_method_without_import_fails(self):
        """反向失配：有方法却没 import，运行期会 NameError，也必须拦住。"""
        imports, body = suite_lines("doc_gov_01")
        body += ["    def test_doc_dist(self):", "        check_doc_dist(ROOT)"]
        with self.assertRaises(AssertionError):
            gdc.assert_contract_consistency(imports, body)

    def test_method_without_call_fails(self):
        """空壳方法：有 def 但没调用契约，契约同样从未执行。"""
        imports, body = suite_lines("doc_gov_01")
        body += ["    def test_doc_dist(self):", "        pass"]
        with self.assertRaises(AssertionError):
            gdc.assert_contract_consistency(imports, body)


if __name__ == "__main__":
    unittest.main()
