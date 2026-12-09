"""只读角色的工具白名单必须落到工具层，不能只靠提示词约束。

2026-12-09 之前，决策顾问与帐本对接官在正文里声明「只读」，但所有成员档的
frontmatter 都没有 tools 白名单——发行到 Claude Code / CodeBuddy / Copilot 后，
这两个角色实际上 Write / Edit 都能用。本测试守护三件事：
  1. canonical 的只读成员声明了白名单，且只含读取与执行类工具；
  2. 白名单随生成器进入 dist（生成时不得丢字段）；
  3. 其余可写成员不被误限。
"""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
READONLY_ROLES = {"decision-advisor": "Advait", "ledger-liaison": "Luca"}
READ_ONLY_TOOLS = {"Read", "Grep", "Glob", "Bash", "Skill"}
DIST_AGENT_DIRS = [
    "dist/claude-code/agents",
    "dist/copilot/.github/agents",
]


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise AssertionError("成员档缺少 frontmatter")
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            key, value = line.split(":", 1)
            out[key.strip()] = value.strip()
    return out


class ReadonlyToolsTest(unittest.TestCase):
    def test_readonly_roles_declare_whitelist(self):
        for role, name in READONLY_ROLES.items():
            fm = frontmatter((REPO / "agents" / f"{role}.md").read_text(encoding="utf-8"))
            tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
            self.assertTrue(tools, f"{name}（{role}）未声明 tools 白名单")
            self.assertLessEqual(tools, READ_ONLY_TOOLS,
                                 f"{name}（{role}）白名单含非只读工具：{tools - READ_ONLY_TOOLS}")

    def test_whitelist_survives_dist_generation(self):
        for d in DIST_AGENT_DIRS:
            for role in READONLY_ROLES:
                fm = frontmatter((REPO / d / f"{role}.md").read_text(encoding="utf-8"))
                tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
                self.assertEqual(tools, READ_ONLY_TOOLS, f"{d}/{role}.md 丢失只读白名单")

    def test_writable_members_are_not_restricted(self):
        for f in sorted((REPO / "agents").glob("*.md")):
            if f.stem in READONLY_ROLES:
                continue
            fm = frontmatter(f.read_text(encoding="utf-8"))
            self.assertNotIn("tools", fm, f"{f.name} 是可写成员，不应被白名单限制")


if __name__ == "__main__":
    unittest.main()
