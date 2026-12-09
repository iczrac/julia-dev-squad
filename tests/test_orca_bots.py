"""Orca bot 群組发行包必须与 canonical 一致，且每个 bot 只带自己用得到的技能。

2026-12-09 之前，团队只有「插件」一种发行形态，bot 只是靠绝对路径去读仓库的外部文件。
本测试守护 `scripts/gen_orca_bots.py` 的产物：
  1. 11 个 bot 的名字与 `onto/actors.json` 一致；
  2. 每个 bot 的技能目录与分配表一致，且内容与 canonical 逐字相同；
  3. `SOUL.md` 第一段是用途，含 `## Never`，不带任何本机绝对路径；
  4. `ROLE.md` 是 canonical 成员档正文的副本；
  5. 重复生成得到逐字节相同的结果。
"""

import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import gen_orca_bots  # noqa: E402

BOTS = REPO / "dist" / "orca" / "bots"


class OrcaBotsTest(unittest.TestCase):
    def test_bots_match_actors(self):
        members = gen_orca_bots.load()["members"]
        actors = {m["id"]: m["name"] for m in members}
        self.assertEqual(len(actors), 11)
        self.assertEqual({a["file"]: a["name"] for a in gen_orca_bots.json.loads((REPO / "onto" / "actors.json").read_text(encoding="utf-8"))["actors"]}, actors)
        self.assertEqual(sorted(p.name for p in BOTS.iterdir() if p.is_dir()), sorted(actors))
        manifest = gen_orca_bots.json.loads((BOTS.parent / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual({b["id"]: b["name"] for b in manifest["bots"]}, actors)

    def test_each_bot_carries_only_its_declared_skills(self):
        for stem, skills in gen_orca_bots.BOT_SKILLS.items():
            bot = BOTS / stem
            got = sorted(p.name for p in (bot / "skills").iterdir() if p.is_dir())
            self.assertEqual(got, sorted(skills), f"{stem} 的技能目录与分配表不一致")
            for skill in skills:
                self.assertEqual((bot / "skills" / skill / "SKILL.md").read_text(encoding="utf-8"),
                                 (REPO / "skills" / skill / "SKILL.md").read_text(encoding="utf-8"),
                                 f"{stem}/{skill} 的技能内容与 canonical 不一致")

    def test_readonly_bots_are_declared_readonly(self):
        self.assertEqual(gen_orca_bots.READONLY, {"decision-advisor", "ledger-liaison"})
        for stem in gen_orca_bots.READONLY:
            soul = (BOTS / stem / "SOUL.md").read_text(encoding="utf-8")
            self.assertIn("只讀：不修改任何檔案", soul)

    def test_soul_is_short_purpose_first_and_machine_independent(self):
        for member in gen_orca_bots.load()["members"]:
            soul = (BOTS / member["id"] / "SOUL.md").read_text(encoding="utf-8")
            first = soul.split("\n", 1)[0]
            self.assertIn(member["name"], first)
            self.assertIn(member["profession"], first)
            self.assertIn("## Never", soul)
            self.assertLess(len(soul.encode("utf-8")), 2500, f"{member['id']} 的 SOUL.md 过长")
            for machine_path in ("/Volumes/", "/Users/", "C:\\\\"):
                self.assertNotIn(machine_path, soul, f"{member['id']} 的 SOUL.md 带本机路径")

    def test_role_is_copy_of_canonical_body(self):
        for member in gen_orca_bots.load()["members"]:
            role = (BOTS / member["id"] / "ROLE.md").read_text(encoding="utf-8")
            self.assertTrue(role.endswith(member["body"] + "\n"), f"{member['id']} 的 ROLE.md 不是 canonical 正文的副本")

    def test_generation_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            gen_orca_bots.build(Path(tmp), "2026-12-09")
            actual = sorted(p.relative_to(BOTS.parent).as_posix() for p in BOTS.parent.rglob("*") if p.is_file())
            rebuilt = sorted(p.relative_to(tmp).as_posix() for p in Path(tmp).rglob("*") if p.is_file())
            self.assertEqual(rebuilt, actual)
            for rel in actual:
                self.assertEqual((Path(tmp) / rel).read_bytes(), (BOTS.parent / rel).read_bytes(), f"{rel} 与重新生成的结果不一致")


if __name__ == "__main__":
    unittest.main()
