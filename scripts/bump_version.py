#!/usr/bin/env python3
"""版本号递增：按仓库已存在的标签计算下一个未被占用的 patch 版本。

为什么需要：`spec_check` 要求当前版本已有 git 标签，而 git 标签是整个仓库共享的。
Orca 每个任务一个工作区，两个工作区若各自把 1.10.29 加 1，会抢同一个 `v1.10.30`。
本脚本把「已有标签」算进来：
    下一个版本 = max(当前版本, 同 major.minor 的已有标签) + 1（patch）

用法：
    python3 scripts/bump_version.py --check   # 只打印下一个版本，不写盘
    python3 scripts/bump_version.py            # 写入两处声明位（plugin.json、README）

之后：先 `git tag -f v<版本>` 让测试套件通过；产证并提交后，再 `git tag -f v<版本>` 把标签移到新提交。
dist 内的版本声明位由 `python3 scripts/gen_doc_contracts.py` 重建，不在此处理。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
README_DECL_RE = re.compile(r"版本\s+([0-9][\w.]*)")


def parse(version: str) -> tuple[int, int, int]:
    m = VERSION_RE.fullmatch(version.strip())
    if not m:
        raise SystemExit(f"版本号格式不合法：{version!r}（应为 X.Y.Z）")
    return tuple(int(x) for x in m.groups())


def next_version(current: str, tags: list[str]) -> str:
    """同 major.minor 下，比当前版本与所有已有标签都大的下一个 patch。"""
    base = parse(current)
    same = [tuple(int(x) for x in m.groups())
            for t in tags for m in [TAG_RE.match(t.strip())] if m]
    top = max([x for x in same if x[:2] == base[:2]] + [base])
    return f"{top[0]}.{top[1]}.{top[2] + 1}"


def existing_tags(root: Path) -> list[str]:
    proc = subprocess.run(["git", "-C", str(root), "tag", "--list"], capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"读取 git 标签失败：{proc.stderr.strip()[:200]}")
    return [line for line in proc.stdout.splitlines() if line.strip()]


def bump(root: Path, version: str) -> None:
    plugin = root / ".codebuddy-plugin" / "plugin.json"
    readme = root / "README.md"

    text = plugin.read_text(encoding="utf-8")
    current = json.loads(text)["version"]
    old_line, new_line = f'"version": "{current}"', f'"version": "{version}"'
    if text.count(old_line) != 1:
        raise SystemExit(f"plugin.json 中 {old_line} 出现 {text.count(old_line)} 次，无法唯一替换")
    plugin.write_text(text.replace(old_line, new_line), encoding="utf-8")

    text = readme.read_text(encoding="utf-8")
    m = README_DECL_RE.search(text)
    if not m or m.group(1) != current:
        raise SystemExit("README 中找不到与 plugin.json 一致的版本声明位")
    readme.write_text(text[:m.start(1)] + version + text[m.end(1):], encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="按仓库已有标签计算并写入下一个 patch 版本")
    ap.add_argument("--check", action="store_true", help="只打印下一个版本，不写盘")
    args = ap.parse_args()

    current = json.loads((ROOT / ".codebuddy-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    version = next_version(current, existing_tags(ROOT))
    if not args.check:
        bump(ROOT, version)
    print(version)
    if not args.check:
        print(f"已写入 v{current} → v{version}。先执行 git tag -f v{version}，"
              f"重建派生物并跑通 scripts/check.sh；提交后再执行 git tag -f v{version}。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
