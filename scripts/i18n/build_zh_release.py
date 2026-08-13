#!/usr/bin/env python3
"""把 zh-overlay 应用到一个位于上游基线的干净 worktree。"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git command failed")
    return result.stdout.strip()


def copy_file(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="locales/zh-CN/manifest.json")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--target-root", required=True)
    parser.add_argument("--source-ref", default=None)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    target = Path(args.target_root).resolve()
    if repo == target:
        raise RuntimeError("禁止在 zh-overlay 工作树内原位生成 release")
    if not (target / ".git").exists():
        raise RuntimeError("target-root 必须是独立的 Git worktree")

    manifest_path = (repo / args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    source_ref = args.source_ref or manifest["upstream"]["ref"]
    expected_head = git(repo, "rev-parse", source_ref)
    target_head = git(target, "rev-parse", "HEAD")
    if target_head != expected_head:
        raise RuntimeError(
            f"release worktree 不在目标上游提交：{target_head[:8]} != {expected_head[:8]}"
        )
    if git(target, "status", "--porcelain"):
        raise RuntimeError("release worktree 不是干净状态；拒绝覆盖")

    mappings = [
        (item["locale_path"], item["release_path"])
        for item in manifest["skills"]
    ] + [
        (item["source"], item["release_path"])
        for item in manifest["additions"]
    ]
    for source_rel, destination_rel in mappings:
        copy_file(repo / source_rel, target / destination_rel)

    metadata = {
        "schema_version": 1,
        "locale": manifest["locale"],
        "release_status": manifest["release_status"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "upstream_commit": expected_head,
        "overlay_commit": git(repo, "rev-parse", "HEAD"),
        "localized_skills": [item["name"] for item in manifest["skills"]],
        "coverage": manifest["coverage"],
        "warning": "Preview release: 未本地化的 skills 仍保留上游英文版本。"
    }
    (target / ".zh-release.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"已生成 zh release：{target}")
    print(f"已本地化 skills：{len(metadata['localized_skills'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
