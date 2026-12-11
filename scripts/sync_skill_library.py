#!/usr/bin/env python3
"""同步/檢查 skill-library 上游快照（stdlib only）。

預設只讀：比對 manifest.upstream_hash 與上游現況，不改任何檔案。
--apply：僅更新 upstream 快照與 manifest 的 hash/metadata/status；不改 distilled/、不改 skills/。
--reindex：若本機有 sag，重建索引；無 sag 則提示並 exit 0（可選外部工具）。
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCHEMA = "skill-library/1"
REQUIRED_ITEM_FIELDS = [
    "name",
    "upstream_repo",
    "upstream_path",
    "upstream_ref",
    "license",
    "upstream_hash",
    "snapshot_path",
    "distilled_path",
    "status",
    "adopted_as",
    "notes",
]
ALLOWED_STATUS = {"candidate", "pinned", "update-available", "adopted", "deprecated"}
TEXT_EXTS = {".md", ".txt", ".json", ".yaml", ".yml"}


def die(msg: str) -> None:
    raise SystemExit(msg)


def load_manifest(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"manifest not found: {path}")
    except json.JSONDecodeError as e:
        die(f"invalid manifest json: {path}: {e}")
    if not isinstance(data, dict):
        die("manifest must be a JSON object")
    if data.get("schema") != SCHEMA:
        die(f"manifest.schema must be {SCHEMA!r}")
    if not isinstance(data.get("items"), list):
        die("manifest.items must be a list")
    names = set()
    for i, item in enumerate(data["items"]):
        if not isinstance(item, dict):
            die(f"manifest.items[{i}] must be an object")
        missing = [k for k in REQUIRED_ITEM_FIELDS if k not in item]
        if missing:
            die(f"manifest.items[{i}] missing fields: {missing}")
        name = item["name"]
        if not isinstance(name, str) or not name.strip():
            die(f"manifest.items[{i}].name must be a non-empty string")
        if name in names:
            die(f"duplicate manifest item name: {name}")
        names.add(name)
        for k in ["upstream_repo", "upstream_path", "upstream_ref", "license", "snapshot_path", "notes"]:
            if not isinstance(item[k], str):
                die(f"manifest.items[{i}].{k} must be a string")
        for k in ["upstream_hash", "distilled_path", "adopted_as"]:
            if item[k] is not None and not isinstance(item[k], str):
                die(f"manifest.items[{i}].{k} must be string or null")
        status = item["status"]
        if status not in ALLOWED_STATUS:
            die(f"manifest.items[{i}].status invalid: {status}")
    return data


def is_text_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in TEXT_EXTS


def collect_text_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root] if is_text_file(root) else []
    files = [p for p in root.rglob("*") if is_text_file(p)]
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def normalize_bytes(data: bytes) -> bytes:
    # Normalize line endings for stable hash across platforms; keep content otherwise intact.
    return data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def hash_tree(root: Path) -> str:
    files = collect_text_files(root)
    h = hashlib.sha256()
    for path in files:
        rel = path.relative_to(root).as_posix() if root.is_dir() else path.name
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(normalize_bytes(path.read_bytes()))
        h.update(b"\0")
    return h.hexdigest()


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)


def owner_repo_is_none(repo: str) -> bool:
    return github_owner_repo(repo) is None

def github_owner_repo(repo: str) -> tuple[str, str] | None:
    s = repo.strip()
    prefixes = ["https://github.com/", "http://github.com/", "git@github.com:"]
    for p in prefixes:
        if s.startswith(p):
            s = s[len(p):]
            if s.endswith(".git"):
                s = s[:-4]
            parts = [p for p in s.split("/") if p]
            if len(parts) >= 2:
                return parts[0], parts[1]
            return None
    # plain owner/repo shorthand (no scheme, no local path)
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", s):
        return tuple(s.split("/", 1))  # type: ignore[return-value]
    return None


def fetch_upstream(item: dict, dest: Path, root: Path) -> Path:
    """Fetch upstream path into dest; return the fetched root path."""
    repo = item["upstream_repo"]
    ref = item["upstream_ref"]
    upath = item["upstream_path"].strip("/")
    # Local path (repo is "." or an existing directory) — use current workspace snapshot.
    repo_path = (root / repo).resolve() if not os.path.isabs(repo) else Path(repo)
    if repo in {".", ""} or (owner_repo_is_none(repo) and repo_path.exists()):
        src = repo_path / upath
        if not src.exists():
            die(f"upstream_path not found in local repo: {upath}")
        # ref is informational for local snapshots (HEAD/current workspace).
        return copy_selected(src, dest / "content")

    owner_repo = github_owner_repo(repo)
    if owner_repo is None:
        # Generic git clone fallback for non-GitHub public repos.
        clone = dest / "_repo"
        cp = run(["git", "clone", "--depth", "1", "--branch", ref, repo, str(clone)])
        if cp.returncode != 0:
            # ref may be a commit/tag not accepted by --branch in shallow clone
            cp2 = run(["git", "clone", repo, str(clone)])
            if cp2.returncode != 0:
                die_cmd("git clone", cp2)
            cp3 = run(["git", "checkout", ref], cwd=clone)
            if cp3.returncode != 0:
                die_cmd("git checkout", cp3)
        src = clone / upath
        if not src.exists():
            die(f"upstream_path not found in repo: {upath}")
        return copy_selected(src, dest / "content")

    owner, name = owner_repo
    # Prefer local git clone of public GitHub repo (no auth needed for public).
    repo_url = f"https://github.com/{owner}/{name}.git"
    clone = dest / "_repo"
    cp = run(["git", "clone", "--depth", "1", "--branch", ref, repo_url, str(clone)])
    if cp.returncode != 0:
        cp2 = run(["git", "clone", "--depth", "1", repo_url, str(clone)])
        if cp2.returncode != 0:
            die_cmd("git clone", cp2)
        cp3 = run(["git", "checkout", ref], cwd=clone)
        if cp3.returncode != 0:
            die_cmd("git checkout", cp3)
    src = clone / upath
    if not src.exists():
        die(f"upstream_path not found in repo: {upath}")
    return copy_selected(src, dest / "content")


def die_cmd(name: str, cp: subprocess.CompletedProcess) -> None:
    msg = (cp.stderr or cp.stdout or "").strip()
    tail = msg.splitlines()[-1] if msg else "unknown error"
    die(f"{name} failed: {tail}")


def copy_selected(src: Path, dest: Path) -> Path:
    if src.is_dir():
        for path in collect_text_files(src):
            rel = path.relative_to(src)
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, out)
        if not dest.exists():
            dest.mkdir(parents=True, exist_ok=True)
        return dest
    if not is_text_file(src):
        die(f"upstream file is not an allowed text type: {src.name}")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest / src.name)
    return dest


def snapshot_root_for(item: dict, root: Path) -> Path:
    snap = Path(item["snapshot_path"])
    if not snap.is_absolute():
        snap = root / snap
    return snap


def validate_paths(item: dict, root: Path) -> None:
    for key in ["snapshot_path", "distilled_path"]:
        val = item[key]
        if val is None:
            continue
        p = Path(val)
        if p.is_absolute() or ".." in p.parts:
            die(f"{item['name']}.{key} must be a relative path without '..'")
        # keep paths under skill-library/
        full = (root / p).resolve()
        lib = (root / "skill-library").resolve()
        if lib not in full.parents and full != lib:
            die(f"{item['name']}.{key} must stay under skill-library/")


def status_for(item: dict, actual_hash: str | None, snapshot_exists: bool, error: str | None) -> str:
    if error:
        return "error"
    if not snapshot_exists:
        return "missing-snapshot"
    pinned = item.get("upstream_hash")
    if pinned and actual_hash and pinned != actual_hash:
        return "update-available"
    if pinned and actual_hash == pinned:
        # preserve adopted/deprecated/pinned as pinned/up-to-date signal via field
        if item.get("status") in {"adopted", "deprecated"}:
            return item["status"]
        return "pinned"
    return item.get("status", "candidate")


def check_item(item: dict, root: Path, apply: bool) -> dict:
    validate_paths(item, root)
    report = {
        "name": item["name"],
        "status": None,
        "upstream_hash_manifest": item.get("upstream_hash"),
        "upstream_hash_actual": None,
        "snapshot_path": item["snapshot_path"],
        "applied": False,
        "error": None,
    }
    snapshot_path = snapshot_root_for(item, root)
    try:
        with tempfile.TemporaryDirectory() as td:
            fetched = fetch_upstream(item, Path(td), root)
            actual_hash = hash_tree(fetched)
            report["upstream_hash_actual"] = actual_hash
            snapshot_exists = snapshot_path.exists()
            changed = bool(item.get("upstream_hash")) and item["upstream_hash"] != actual_hash
            missing = not snapshot_exists
            if apply and (changed or missing or not item.get("upstream_hash")):
                # Only update upstream snapshot + manifest metadata. Never touch distilled/ or skills/.
                parent = snapshot_path.parent
                parent.mkdir(parents=True, exist_ok=True)
                if snapshot_path.exists():
                    if snapshot_path.is_dir():
                        shutil.rmtree(snapshot_path)
                    else:
                        snapshot_path.unlink()
                shutil.copytree(fetched, snapshot_path)
                item["upstream_hash"] = actual_hash
                item["fetched_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                item["status"] = "update-available" if changed and snapshot_exists else ("pinned" if item.get("status") in {"candidate", "pinned"} else item["status"])
                report["applied"] = True
                snapshot_exists = True
            report["status"] = status_for(item, actual_hash, snapshot_exists, None)
    except SystemExit as e:
        report["error"] = str(e)
        report["status"] = "error"
    except Exception as e:  # defensive: report, do not crash silently
        report["error"] = f"{type(e).__name__}: {e}"
        report["status"] = "error"
    item["last_checked_at"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if report["error"]:
        item["last_error"] = report["error"]
    elif "last_error" in item:
        item["last_error"] = None
    return report


def run_reindex(manifest: dict, root: Path) -> dict:
    sag = shutil.which("sag")
    if not sag:
        return {"ran": False, "ok": True, "message": "sag not found in PATH; skip reindex (optional)."}
    index = manifest.get("index") or {}
    add_cmd = index.get("add_command") or ["sag", "add", "skill-library"]
    check_cmd = index.get("check_command") or ["sag", "check"]
    for cmd in [add_cmd, check_cmd]:
        if not isinstance(cmd, list) or not all(isinstance(x, str) for x in cmd):
            return {"ran": False, "ok": False, "message": "invalid index command in manifest"}
    cp1 = run(add_cmd, cwd=root)
    if cp1.returncode != 0:
        return {"ran": True, "ok": False, "message": (cp1.stderr or cp1.stdout).strip()[-400:]}
    cp2 = run(check_cmd, cwd=root)
    if cp2.returncode != 0:
        return {"ran": True, "ok": False, "message": (cp2.stderr or cp2.stdout).strip()[-400:]}
    return {"ran": True, "ok": True, "message": "sag index rebuilt"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="skill-library/manifest.json")
    ap.add_argument("--root", default=".")
    ap.add_argument("--apply", action="store_true", help="update upstream snapshots + manifest metadata only")
    ap.add_argument("--reindex", action="store_true", help="rebuild SAG index if sag is installed")
    ap.add_argument("--json", action="store_true", help="emit JSON report (default)")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    manifest_path = (root / args.manifest).resolve() if not os.path.isabs(args.manifest) else Path(args.manifest)
    manifest = load_manifest(manifest_path)

    reports = [check_item(item, root, apply=args.apply) for item in manifest["items"]]

    reindex = None
    if args.reindex:
        reindex = run_reindex(manifest, root)

    if args.apply:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    out = {
        "schema": SCHEMA,
        "manifest": str(manifest_path.relative_to(root)) if manifest_path.is_relative_to(root) else str(manifest_path),
        "mode": "apply" if args.apply else "check",
        "count": len(reports),
        "items": reports,
        "reindex": reindex,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))

    # exit non-zero only for hard errors (bad manifest handled earlier). item errors reported in JSON.
    return 0


if __name__ == "__main__":
    sys.exit(main())
