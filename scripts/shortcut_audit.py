#!/usr/bin/env python3
"""捷徑債務機械判據：把 pstack-principles 的 shortcut 紀律釘進 check.sh。

纪律原文（skills/pstack-principles/SKILL.md §捷徑債務盤點）：
  在程式旁寫 `shortcut: <上限>, <升級條件>`，兩項皆須填；沒有任何一項
  的捷徑視為債務，不得留。稽核時升級條件缺失者標 `no-trigger`（靜默腐爛
  風險最高）。

本脚本把这条纪律变成会失败的判据：
  - 扫描范围只限真实代码文件（*.py / *.ts / *.tsx / *.js / *.go / *.rs）。
    agents/*.md、skills/*/SKILL.md、README 中的 `shortcut: <上限>, <升级条件>`
    是纪律模板说明，不是实际标记，故不纳入——否则文档自身会永久判红。
  - dist/、.git/、node_modules/、__pycache__/ 是派生物或缓存，不扫。
  - 判据自身与它的测试夹具必须引用模板字符串才能证明「占位符会失败」，
    属元层引用而非产品代码标记，按固定路径排除；负向测试在临时目录造文件，
    不受此排除影响。
  - 每个标记必须恰好两个字段（上限、升级条件），以逗号分隔且均非空。
  - 未替换的模板占位符（<上限> / <升级条件> 等）视为未填。
  - `no-trigger` 是审计时标记的未解决债务，不得留在代码中。

只读，不修改任何文件。退出码：0 零违规；1 有违规；2 输入错误。

用法：
    python3 scripts/shortcut_audit.py --root . --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA = "shortcut-audit/1"
CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".go", ".rs"}
EXCLUDE_DIRS = {".git", "dist", "node_modules", "__pycache__", ".venv", "venv"}
SELF_FILES = {"scripts/shortcut_audit.py", "tests/test_shortcut_audit.py"}
MARK_RE = re.compile(r"(?:shortcut|ponytail):\s*(.*)$", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"<[^<>]*>|（[^（）]*填[^（）]*）|\bTBD\b|\bTODO\b", re.IGNORECASE)
UNRESOLVED = {"no-trigger", "no_trigger", "never", "none", "n/a", "na", "-"}


def iter_code_files(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix not in CODE_SUFFIXES:
            continue
        if any(part in EXCLUDE_DIRS for part in path.relative_to(root).parts):
            continue
        found.append(path)
    return sorted(found)


def check_line(text: str) -> str | None:
    """返回违规原因；合规返回 None。"""
    fields = [f.strip() for f in text.split(",")]
    if len(fields) != 2:
        return f"需两个字段（上限, 升级条件），实际 {len(fields)} 个"
    limit, trigger = fields
    if not limit or not trigger:
        return "上限或升级条件为空"
    if PLACEHOLDER_RE.search(limit) or PLACEHOLDER_RE.search(trigger):
        return "仍为未替换的模板占位符"
    if trigger.lower().strip("` ") in UNRESOLVED:
        return "升级条件为未解决债务（no-trigger 等），不得留在代码中"
    return None


def scan(root: Path) -> dict:
    markers: list[dict] = []
    violations: list[dict] = []
    for path in iter_code_files(root):
        rel = path.relative_to(root).as_posix()
        if rel in SELF_FILES:
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            m = MARK_RE.search(line)
            if not m:
                continue
            payload = m.group(1).strip()
            item = {"file": rel, "line": lineno, "marker": payload}
            markers.append(item)
            reason = check_line(payload)
            if reason:
                violations.append({**item, "reason": reason})
    return {
        "schema": SCHEMA,
        "root": root.name,
        "files_scanned": len(iter_code_files(root)),
        "markers": len(markers),
        "violations": violations,
        "ok": not violations,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="捷徑債務機械判據（只讀）")
    ap.add_argument("--root", default=".", help="仓库根目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"输入错误：目录不存在 {root}", file=sys.stderr)
        return 2
    try:
        report = scan(root)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"输入错误：{exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Shortcut audit · 扫描 {report['files_scanned']} 个代码文件 · "
              f"标记 {report['markers']} · 违规 {len(report['violations'])}")
        for v in report["violations"]:
            print(f"  {v['file']}:{v['line']} — {v['reason']}（{v['marker']}）")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
