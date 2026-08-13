#!/usr/bin/env python3
"""检查中文本地化文件所对应的上游 skill 是否发生语义漂移。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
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


def skill_names(repo: Path, ref: str) -> set[str]:
    output = git(repo, "ls-tree", "-r", "--name-only", ref, ".claude/skills")
    return {
        Path(line).parent.name
        for line in output.splitlines()
        if line.endswith("/SKILL.md")
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="locales/zh-CN/manifest.json")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--ref", default=None)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    manifest_path = (repo / args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ref = args.ref or manifest["upstream"]["ref"]
    base = manifest["upstream"]["base_commit"]
    current_commit = git(repo, "rev-parse", ref)

    blocking: list[str] = []
    print(f"上游基线: {base}")
    print(f"检查目标: {ref} -> {current_commit}")

    for item in manifest["skills"]:
        locale_file = repo / item["locale_path"]
        if not locale_file.is_file():
            status = "LOCALE_MISSING"
            blocking.append(item["name"])
        else:
            try:
                current_blob = git(repo, "rev-parse", f"{ref}:{item['upstream_path']}")
            except RuntimeError:
                status = "UPSTREAM_REMOVED"
                blocking.append(item["name"])
            else:
                if current_blob == item["upstream_blob"]:
                    status = "CURRENT"
                else:
                    status = f"STALE ({item['upstream_blob'][:8]} -> {current_blob[:8]})"
                    blocking.append(item["name"])
        print(f"{status:32} {item['name']}")

    base_skills = skill_names(repo, base)
    current_skills = skill_names(repo, ref)
    new_skills = sorted(current_skills - base_skills)
    removed_skills = sorted(base_skills - current_skills)
    if new_skills:
        blocking.extend(f"NEW:{name}" for name in new_skills)
        print("新增上游 skills: " + ", ".join(new_skills))
    if removed_skills:
        blocking.extend(f"REMOVED:{name}" for name in removed_skills)
        print("删除上游 skills: " + ", ".join(removed_skills))

    localized = {item["name"] for item in manifest["skills"]}
    untranslated = sorted(current_skills - localized)
    print(f"本地化覆盖: {len(localized)}/{len(current_skills)}")
    print(f"尚未本地化: {len(untranslated)}")

    if blocking:
        print("\n检测到需要人工复核的上游变化；停止生成 release。", file=sys.stderr)
        return 2
    print("\n中文 overlay 与目标上游版本兼容。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
