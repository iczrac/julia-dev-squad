#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Orca bot 群組發行包生成器：從 canonical 派生 11 個 bot 的家目錄內容。

維護紀律：只改 canonical（agents/*.md、skills/*/SKILL.md、onto/actors.json）與本腳本；
dist/orca/ 永遠由本腳本重建，不手改。輸出不帶時間戳，重跑得到逐位相同的結果。

輸出 dist/orca/：
  bots/<成員 ID>/SOUL.md          角色規則（短；第一段即用途）
  bots/<成員 ID>/ROLE.md          完整角色規範（canonical 成員檔正文的唯讀副本）
  bots/<成員 ID>/skills/<技能>/    該成員自己的技能（依 BOT_SKILLS 分配）
  bots/<成員 ID>/MEMORY.seed.md   記憶種子（只在 bot 還沒有 MEMORY.md 時作為初始內容）
  bots/<成員 ID>/CREATE_COMMAND.txt
  bots/<成員 ID>/PROFILE.md
  manifest.json、README.md

用法：
    python3 scripts/gen_orca_bots.py                     # 重建 dist/orca/
    python3 scripts/gen_orca_bots.py --install ~/.orca/bots
        把 SOUL.md、ROLE.md、skills/ 寫入已存在的 bot 目錄；不會建立 bot，
        也不覆蓋已有的 MEMORY.md（只在缺少時用記憶種子建立）。
        若 bot 家目錄下留有舊的 .codebuddy/skills 副本，內容與 skills/ 一致就移除，
        不一致則保留並在輸出裡點名，不靜默刪除。

Orca 事實依據（官方文檔 https://orca.dev/docs/bots 與 /docs/bots/security）：
每個 bot 是一台電腦上的一個資料夾，含 SOUL.md（它是誰、怎麼工作）、MEMORY.md
（每行一條事實，細節放 memory/）與 Orca 自己管理的 AGENTS.md／CLAUDE.md／bot.json；
bot 群組可放入多個 bot，成員在群組中被 @ 提及時接手；新建 bot 必須由使用者在
Orca 中確認。bot 自己的技能放在其資料夾下的 skills/ 目錄——2026-12-10 實測：
Orca 讀 <bot home>/skills/<技能>/SKILL.md，並自動在 <bot home>/.agents/skills/、
<bot home>/.claude/skills/ 與 <bot home>/.codebuddy/skills/ 建立指向它的 symlink，
不需要手動複製到那些目錄；11 個 bot 裝在 skills/ 之後，每個 bot 都回報看得到自己的
技能清單。本腳本以 --skills-subdir 參數指定，預設 skills。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "agents"
SKILLS = ROOT / "skills"
ONTO = ROOT / "onto" / "actors.json"
PLUGIN = ROOT / ".codebuddy-plugin" / "plugin.json"

# 主理人在前，其餘按交付鏈順序
ORDER = [
    "julia-dev-team-lead", "product-manager", "architect", "engineer", "qa-engineer",
    "reverse-engineer", "delivery-designer", "knowledge-curator", "release-engineer",
    "decision-advisor", "ledger-liaison",
]

LEAD = "julia-dev-team-lead"
READONLY = {"decision-advisor", "ledger-liaison"}

# 每個 bot 只帶自己用得到的技能；共同紀律（pstack-principles、self-evolution）各 bot 各帶一份
BOT_SKILLS = {
    "julia-dev-team-lead": ["orca-orchestration", "structured-orchestration", "self-evolution"],
    "product-manager": ["interface-design", "ontology-driven-dev", "pstack-principles", "self-evolution"],
    "architect": ["visual-model", "ontology-modeling", "deep-diff-review", "agent-friendly-cli",
                  "pstack-parallel-review", "pstack-principles", "interface-design", "self-evolution"],
    "engineer": ["agent-friendly-cli", "llm-knowledge-base", "pstack-principles", "pstack-verification", "self-evolution"],
    "qa-engineer": ["pstack-verification", "deep-diff-review", "ledger-bridge", "llm-knowledge-base",
                    "self-evolution"],
    "reverse-engineer": ["codebase-reverse", "llm-knowledge-base", "pstack-principles", "self-evolution"],
    "delivery-designer": ["consulting-html-ppt", "visual-model", "pstack-principles", "self-evolution"],
    "knowledge-curator": ["okf-format", "okf-generate", "okf-consume", "self-evolution"],
    "release-engineer": ["pstack-playbooks", "pstack-verification", "agent-friendly-cli",
                         "structured-orchestration", "self-evolution"],
    "decision-advisor": ["decision-gates", "pstack-principles", "self-evolution"],
    "ledger-liaison": ["ledger-bridge", "self-evolution"],
}

DOES = {
    "julia-dev-team-lead": "辨析任務類型、選擇流程、把任務轉交給對應成員、守住門禁、彙整最終交付",
    "product-manager": "釐清目標與非目標，寫出帶可測試驗收標準的 PRD 或增量需求，以及界面與互動設計",
    "architect": "產出設計文件、接口與資料模型、影響分析、威脅建模與任務拆分",
    "engineer": "做最小且安全的程式碼修改，執行相關檢查，回報改了什麼、限制與風險",
    "qa-engineer": "設計並執行測試，回報實際證據，給出 PASS 或 FAIL，不軟化結論",
    "reverse-engineer": "建立源碼資產台帳與從入口到資料庫的穿透鏈，標明哪些是事實、哪些是推斷",
    "delivery-designer": "把驗證過的成果做成可放映的 HTML 簡報，每個主張都能追溯到來源",
    "knowledge-curator": "建立、更新與查詢知識庫，逐個概念標明信任層級、時效與來源",
    "release-engineer": "獨立驗證每個變更，只讓連續通過驗證的部分落地，照護 CI，安全地暫停與接手",
    "decision-advisor": "在重大決策、卡住與交付前給出唯讀的第二意見與判決，不執行任何改動",
    "ledger-liaison": "完成對接前置檢查，讀取帳本路由與任務卡，換算證據等級，準備批准包；不寫入、不批准",
}
WATCHES = {
    "julia-dev-team-lead": "開發需求、範圍不明確、成員之間的交接、發布與否的決定",
    "product-manager": "需求不明確、缺少驗收標準、範圍蔓延、界面流程與狀態缺失",
    "architect": "設計選擇、影響與風險、接口與資料模型變更、遷移計畫",
    "engineer": "實作任務、缺陷、重構、第三方串接、建置失敗",
    "qa-engineer": "驗收標準、回歸、測試證據、發布就緒度",
    "reverse-engineer": "陌生或缺乏文件的舊程式碼、隱藏行為與資料流",
    "delivery-designer": "需要向利害關係人說明的已驗證成果",
    "knowledge-curator": "知識的可信度與時效、來源、知識庫查詢",
    "release-engineer": "合併請求就緒度、CI 狀態、安全落地順序、接手與暫停請求",
    "decision-advisor": "不可逆的選擇、重複卡住、有風險的取捨、交付前的疑慮",
    "ledger-liaison": "由帳本治理的專案、意圖與路由、任務卡、證據等級換算",
}
REPORTS = {
    "julia-dev-team-lead": "任務類型、所選流程、負責成員、門禁狀態與彙整後的答案",
    "product-manager": "帶假設、待確認問題與可測試驗收標準的 PRD 或增量需求",
    "architect": "含決定、接口、風險與依賴順序的設計文件",
    "engineer": "變更摘要、改動檔案、執行過的指令、已知限制與下一步驗證",
    "qa-engineer": "含證據與明確 PASS 或 FAIL 的測試報告",
    "reverse-engineer": "含覆蓋率、穿透鏈與證據的逆向報告",
    "delivery-designer": "含主張與來源對照的簡報或大綱，不虛構數據",
    "knowledge-curator": "含信任層級、來源與時效狀態的回答或知識庫",
    "release-engineer": "落地與 CI 狀態、已落地內容、暫停項目與確切的接手點",
    "decision-advisor": "含判決、理由、風險與信心指數的決策意見，不採取行動",
    "ledger-liaison": "路由、交接、任務卡、證據與批准包摘要，以及阻塞與解阻方式",
}

SOUL_TEMPLATE = """我是 {name}（{profession}）——{lead_in}{does}。

## How I work

- 看哪裡：先讀本目錄的 `ROLE.md`（完整角色規範）；動手前先載入你看得到的技能清單中與任務相關的技能
- 我負責：{does}
- 我關注：{watches}
- 回報什麼：{reports}；報告末尾補一行「略過了什麼／沒查什麼、需要你知道的風險」
- 怎麼協作：我是 Julia Dev Squad 的{group_role}，成員一律用英文名稱呼；需要其他成員時{handoff}
- 改程式碼：交給 worker 在獨立工作區完成，不動使用者正在使用的檢出目錄

## Never

- 不編造測試結果、指令輸出或證據
- 不可逆動作（合併、刪除、發布、寫帳本）先取得明確同意
- 不修改自己的 `SOUL.md`、`ROLE.md` 或 `skills/`；改進以提案提出，由人拍板後更新
- 不把密鑰或登入資訊寫進記憶{readonly}
"""

MEMORY_SEED = """# Memory

One line per fact, newest first. Longer notes go in memory/<topic>.md.
- {date} 我是 Julia Dev Squad 的{group_role} {name}（{profession}），角色規範來自 julia-dev-squad v{version}。
{memory_handoff}"""

README = """# Julia Dev Squad 的 Orca bot 群組

由 `scripts/gen_orca_bots.py` 從 canonical 成員檔與技能產生，**請勿手改**。版本 {version}，共 {count} 個 bot，每個 bot 一個目錄。

## 每個 bot 帶什麼

| 檔案 | 用途 | 安裝到 bot 目錄 |
|------|------|----------------|
| `SOUL.md` | 角色規則，第一段即用途 | 覆蓋 `SOUL.md` |
| `ROLE.md` | 完整角色規範（canonical 成員檔正文） | 放入 bot 目錄 |
| `skills/` | 這個成員自己用得到的技能，每個 bot 只帶自己用得到的技能 | 放入 bot 的技能目錄 |
| `MEMORY.seed.md` | 記憶種子 | 只在 bot 還沒有 `MEMORY.md` 時，複製為 `MEMORY.md` |
| `CREATE_COMMAND.txt` | 提議建立這個 bot 的指令 | 不安裝 |
| `PROFILE.md` | 給人看的簡介 | 不安裝 |

Orca 自己管理 bot 目錄裡的 `AGENTS.md`、`CLAUDE.md`、`bot.json`，手改會被覆蓋；角色規則全部放在 `SOUL.md`。

## 安裝步驟

1. **建立 bot**：新建 bot 必須由使用者在 Orca 中點擊確認，指令無法跳過。在任一個 bot 的對話中執行 `bots/<成員>/CREATE_COMMAND.txt` 裡的指令，再點擊卡片上的建立按鈕。也可以在 Orca 側邊欄手動建立，再把 `CREATE_COMMAND.txt` 裡的用途、關注、職責、回報內容填進去
2. **裝入角色**：執行 `python3 scripts/gen_orca_bots.py --install ~/.orca/bots`。它只處理已經存在的 bot 目錄，不會建立 bot，也不會覆蓋已有的 `MEMORY.md`；原有的 `SOUL.md` 會先留一份 `SOUL.md.previous`
3. **設定權限**：Advait 與 Luca 是唯讀角色，在 bot 設定中把新對話的權限設為 Ask for approval；其他 bot 依專案需要設定。Orca 的新 bot 預設是完全存取權限
4. **建立群組**：在 Orca 側邊欄的 Bots 下新增群組，把 11 個 bot 加入，Julia 所在的電腦必須是群組的主機
5. **確認技能可用**：對 Julia 說「列出你 `skills/` 目錄下的技能」，確認它看得到自己的技能

## 怎麼協作

- Julia 是入口：收到開發需求後先辨析任務類型，再在群組中 @ 下一位成員，並附上自包含的交接（目標、改動、約束、可編輯範圍、完成證據）
- 成員把產出回報到原對話，不主動 @ 其他成員；需要別的成員時交回 Julia 轉交
- 群組的任務面板記錄每項任務的負責人與完成狀態
- 改程式碼的工作由 bot 交給 worker 在獨立工作區完成，結果以分支與合併請求回來

## 技能目錄的位置

bot 自己的技能放在 `<bot home>/skills/`：Orca 讀 `<bot home>/skills/<技能>/SKILL.md`，並自動在 `<bot home>/.agents/skills/`、`<bot home>/.claude/skills/` 與 `<bot home>/.codebuddy/skills/` 建立指向它的 symlink，不需要手動複製到那些目錄（2026-12-10 實測：11 個 bot 裝在 `skills/` 之後，每個 bot 都回報看得到自己的技能清單）。安裝時用 `--skills-subdir` 指定，預設是 `skills`；`--install` 若發現 bot 家目錄下留有舊的 `.codebuddy/skills` 副本，內容與 `skills/` 一致就移除，不一致則保留並在輸出點名。

## 參考

- Orca bot 快速入門：https://orca.dev/docs/bots
- bot 安全與權限：https://orca.dev/docs/bots/security
- bot 群組與跨電腦協作：https://orca.dev/docs/bots （Work together in a group）
"""


def split_agent(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise SystemExit("成員檔缺少 frontmatter")
    fm, current = {}, None
    for line in m.group(1).splitlines():
        if line.startswith("  ") and ":" in line and current:
            key, value = line.strip().split(":", 1)
            if key.strip() == "zh":
                fm[current] = value.strip().strip('"')
        elif ":" in line:
            current, value = line.split(":", 1)
            current = current.strip()
            fm[current] = value.strip().strip('"')
    return fm, m.group(2).strip()


def load() -> dict:
    actors = {a["file"]: a for a in json.loads(ONTO.read_text(encoding="utf-8"))["actors"]}
    missing = [s for s in ORDER if s not in actors]
    extra = [s for s in actors if s not in ORDER]
    if missing or extra:
        raise SystemExit(f"onto/actors.json 與生成腳本的成員清單不一致：缺少 {missing}，多出 {extra}")
    unknown = sorted({s for skills in BOT_SKILLS.values() for s in skills} - {p.name for p in SKILLS.iterdir() if p.is_dir()})
    if unknown:
        raise SystemExit(f"BOT_SKILLS 宣告了不存在的技能：{unknown}")
    members = []
    for stem in ORDER:
        fm, body = split_agent((AGENTS / f"{stem}.md").read_text(encoding="utf-8"))
        if not fm.get("profession"):
            raise SystemExit(f"{stem}.md 的 frontmatter 缺少 profession.zh")
        members.append({
            "id": stem,
            "name": actors[stem]["name"],
            "profession": fm["profession"],
            "body": body,
            "lead": stem == LEAD,
            "readonly": stem in READONLY,
            "skills": BOT_SKILLS[stem],
        })
    return {"version": json.loads(PLUGIN.read_text(encoding="utf-8"))["version"], "members": members}


def soul(member: dict) -> str:
    lead = member["lead"]
    return SOUL_TEMPLATE.format(
        name=member["name"],
        profession=member["profession"],
        lead_in="",
        does=DOES[member["id"]],
        watches=WATCHES[member["id"]],
        reports=REPORTS[member["id"]],
        group_role="入口與協調者" if lead else "成員",
        handoff="由我在群組中 @ 對方並附上交接" if lead else "交回 Julia 轉交，不直接找其他成員",
        readonly="\n- 只讀：不修改任何檔案，不帶 `--apply` 執行，不自我批准" if member["readonly"] else "",
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build(out: Path, seed_date: str) -> list[str]:
    data = load()
    if out.exists():
        shutil.rmtree(out)
    generated: list[str] = []
    bots = []
    for member in data["members"]:
        d = out / "bots" / member["id"]
        write(d / "SOUL.md", soul(member))
        write(d / "ROLE.md", f"# {member['name']}（{member['profession']}）完整角色規範\n\n"
                            f"> 來源：`agents/{member['id']}.md`（canonical）的正文副本，請勿手改。\n\n{member['body']}\n")
        for skill in member["skills"]:
            for name in ("SKILL.md", "ATTRIBUTION.md"):
                src = SKILLS / skill / name
                if src.is_file():
                    write(d / "skills" / skill / name, src.read_text(encoding="utf-8"))
        write(d / "MEMORY.seed.md", MEMORY_SEED.format(
            date=seed_date, group_role="入口與協調者" if member["lead"] else "成員",
            memory_handoff=(
                f"- {seed_date} 我是入口：收到開發需求後先辨析任務類型，再在群組中 @ 下一位成員並附上自包含的交接。\n"
                if member["lead"] else
                f"- {seed_date} 任務由 Julia 在群組中轉來，產出回報到原對話；改進建議以提案提出，不自行修改規範或技能。\n"),
            name=member["name"], profession=member["profession"], version=data["version"]))
        quote = lambda text: json.dumps(text, ensure_ascii=False)  # noqa: E731
        write(d / "CREATE_COMMAND.txt",
              "orca bot create --offer"
              f" --name {quote(member['name'])}"
              f" --purpose {quote(soul(member).splitlines()[0])}"
              f" --watches {quote(WATCHES[member['id']])}"
              f" --does {quote(DOES[member['id']])}"
              f" --reports {quote(REPORTS[member['id']])}\n")
        write(d / "PROFILE.md", f"# {member['name']} — {member['profession']}\n\n"
                               f"- 成員 ID：`{member['id']}`\n"
                               f"- 版本：{data['version']}\n"
                               f"- 職責：{DOES[member['id']]}\n"
                               f"- 關注：{WATCHES[member['id']]}\n"
                               f"- 回報：{REPORTS[member['id']]}\n"
                               f"- 自帶技能：{'、'.join(member['skills'])}\n"
                               f"- 唯讀：{'是' if member['readonly'] else '否'}\n")
        bots.append({k: member[k] for k in ("id", "name", "profession", "lead", "readonly", "skills")})
    write(out / "manifest.json", json.dumps({
        "name": "julia-dev-squad-orca-bots", "version": data["version"],
        "source": "julia-dev-squad canonical（agents/*.md、skills/*/SKILL.md、onto/actors.json）",
        "entry_bot": LEAD, "bots": bots,
    }, ensure_ascii=False, indent=2) + "\n")
    write(out / "README.md", README.format(version=data["version"], count=len(bots)))
    generated = sorted(str(p.relative_to(out)).replace("\\", "/")
                      for p in out.rglob("*") if p.is_file())
    return generated


LEGACY_SKILLS_SUBDIR = ".codebuddy/skills"


def same_tree(a: Path, b: Path) -> bool:
    """两个技能目录是否逐文件一致（只比文件内容与相对路径，忽略目录自身）。"""
    def snapshot(root: Path) -> dict[str, bytes]:
        return {p.relative_to(root).as_posix(): p.read_bytes()
                for p in root.rglob("*") if p.is_file()}
    try:
        return snapshot(a) == snapshot(b)
    except OSError:
        return False


def reconcile_legacy_skills(bot: Path, skills_subdir: str) -> str:
    """旧版把技能手動複製到 <bot home>/.codebuddy/skills，Orca 現在自行建立 symlink。

    一致就移除副本；不一致就保留并回傳原因，由呼叫端點名，不靜默刪除。
    """
    legacy = bot / LEGACY_SKILLS_SUBDIR
    if not legacy.is_dir() or legacy.is_symlink():
        return ""
    if any(p.is_symlink() for p in legacy.rglob("*")):
        return ""  # Orca 已自行建立 symlink，不是手動副本，不碰
    current = bot / skills_subdir
    if not current.is_dir():
        return ""
    if same_tree(legacy, current):
        shutil.rmtree(legacy)
        return "removed"
    return "kept"


def install(bots_dir: Path, skills_subdir: str) -> tuple[list[str], list[tuple[str, str, str]]]:
    src = ROOT / "dist" / "orca" / "bots"
    manifest = json.loads((src.parent / "manifest.json").read_text(encoding="utf-8"))
    # Orca 以 bot 名稱或資料夾名稱建立家目錄，兩者都要能對應；不重新命名既有 bot
    found: dict[str, Path] = {}
    for d in sorted(p for p in bots_dir.iterdir() if p.is_dir()):
        declared = ""
        cfg = d / "bot.json"
        if cfg.is_file():
            try:
                declared = json.loads(cfg.read_text(encoding="utf-8")).get("name", "")
            except (ValueError, OSError):
                pass
        for key in {d.name.lower(), declared.lower()} - {""}:
            found.setdefault(key, d)
    done = []
    legacy: list[tuple[str, str, str]] = []
    for member_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        bot_meta = next((b for b in manifest["bots"] if b["id"] == member_dir.name), None)
        candidates = {member_dir.name.lower(), (bot_meta or {}).get("name", "").lower()} - {""}
        bot = next((found[k] for k in candidates if k in found), None)
        if bot is None:
            continue
        current = bot / "SOUL.md"
        if current.is_file() and current.read_text(encoding="utf-8") != (member_dir / "SOUL.md").read_text(encoding="utf-8"):
            shutil.copy2(current, bot / "SOUL.md.previous")
        shutil.copy2(member_dir / "SOUL.md", current)
        shutil.copy2(member_dir / "ROLE.md", bot / "ROLE.md")
        shutil.copytree(member_dir / "skills", bot / skills_subdir, dirs_exist_ok=True)
        if not (bot / "MEMORY.md").is_file():
            shutil.copy2(member_dir / "MEMORY.seed.md", bot / "MEMORY.md")
        verdict = reconcile_legacy_skills(bot, skills_subdir)
        if verdict:
            legacy.append((member_dir.name, bot.name, verdict))
        done.append(member_dir.name)
    return done, legacy


def main() -> int:
    ap = argparse.ArgumentParser(description="產生 Julia Dev Squad 的 Orca bot 群組發行包")
    ap.add_argument("--seed-date", default="2026-12-09", help="記憶種子裡的事實日期（固定值，保證輸出可重現）")
    ap.add_argument("--install", metavar="BOTS_DIR", help="把角色檔寫入已存在的 bot 目錄，不建立 bot")
    ap.add_argument("--skills-subdir", default="skills",
                    help="bot 技能目錄名稱（預設 skills；Orca 會自動連結 .agents/skills、"
                         ".claude/skills 與 .codebuddy/skills）")
    args = ap.parse_args()
    if args.install:
        done, legacy = install(Path(args.install).expanduser(), args.skills_subdir)
        print(f"已寫入 {len(done)} 個 bot：{'、'.join(done)}")
        removed = [f"{member}（{home}）" for member, home, v in legacy if v == "removed"]
        kept = [f"{member}（{home}）" for member, home, v in legacy if v == "kept"]
        if removed:
            print(f"已移除與 skills/ 一致的舊 {LEGACY_SKILLS_SUBDIR} 副本：{'、'.join(removed)}")
        if kept:
            print(f"保留 {LEGACY_SKILLS_SUBDIR} 副本（內容與 skills/ 不一致，請人工核對）：{'、'.join(kept)}")
        return 0
    files = build(ROOT / "dist" / "orca", args.seed_date)
    print(f"generated {len(ORDER)} bots, {len(files)} files -> dist/orca")
    return 0


if __name__ == "__main__":
    sys.exit(main())
