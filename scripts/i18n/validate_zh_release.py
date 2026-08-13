#!/usr/bin/env python3
"""验证生成的中文 release 是否只包含声明过的变更。"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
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
    return result.stdout.rstrip()


def chinese_ratio(text: str) -> float:
    body = text.split("---", 2)[-1]
    han = len(re.findall(r"[\u3400-\u9fff]", body))
    letters = len(re.findall(r"[A-Za-z\u3400-\u9fff]", body))
    return han / letters if letters else 0.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="locales/zh-CN/manifest.json")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--target-root", required=True)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    target = Path(args.target_root).resolve()
    manifest = json.loads((repo / args.manifest).read_text(encoding="utf-8"))
    failures: list[str] = []
    expected_changes = {".zh-release.json"}

    for item in manifest["skills"]:
        source = repo / item["locale_path"]
        destination = target / item["release_path"]
        expected_changes.add(item["release_path"])
        if not destination.is_file() or source.read_bytes() != destination.read_bytes():
            failures.append(f"本地化文件不一致: {item['name']}")
            continue
        text = destination.read_text(encoding="utf-8")
        if not re.search(rf"(?m)^name:\s*{re.escape(item['name'])}\s*$", text):
            failures.append(f"frontmatter name 错误: {item['name']}")
        if chinese_ratio(text) < 0.55:
            failures.append(f"中文指令占比过低: {item['name']}")
        for forbidden in ("Active voice preferred", "You are an expert", "PEEL pattern"):
            if forbidden in text:
                failures.append(f"残留英文写作规则 {forbidden!r}: {item['name']}")

    for item in manifest["additions"]:
        source = repo / item["source"]
        destination = target / item["release_path"]
        expected_changes.add(item["release_path"])
        if not destination.is_file() or source.read_bytes() != destination.read_bytes():
            failures.append(f"addition 不一致: {item['release_path']}")

    metadata_path = target / ".zh-release.json"
    if not metadata_path.is_file():
        failures.append("缺少 .zh-release.json")
    else:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("release_status") != manifest["release_status"]:
            failures.append("release status 与 manifest 不一致")
        if metadata.get("coverage", {}).get("complete") is not False:
            failures.append("preview release 必须明确标记 coverage.complete=false")

    status_output = git(target, "status", "--porcelain=v1", "--untracked-files=all")
    actual_changes = {
        line[3:]
        for line in status_output.splitlines()
        if len(line) >= 4
    }
    unexpected = sorted(actual_changes - expected_changes)
    missing = sorted(expected_changes - actual_changes)
    if unexpected:
        failures.append("未声明的 release 变更: " + ", ".join(unexpected))
    if missing:
        failures.append("预期 release 变更缺失: " + ", ".join(missing))

    if failures:
        print("验证失败：")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("中文 release 验证通过。")
    print(f"声明变更文件: {len(expected_changes)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
