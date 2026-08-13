#!/usr/bin/env python3
"""zh-overlay 的无网络回归测试。"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "locales/zh-CN/manifest.json"


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    check(manifest["locale"] == "zh-CN", "locale 必须为 zh-CN")
    check(manifest["coverage"]["complete"] is False, "preview 不得冒充完整翻译")
    check(len(manifest["skills"]) == 2, "初始 preview 应只声明两个已本地化 skill")

    destinations: set[str] = set()
    for item in manifest["skills"]:
        locale_file = ROOT / item["locale_path"]
        check(locale_file.is_file(), f"缺少 {locale_file}")
        check(item["release_path"] not in destinations, "release_path 重复")
        destinations.add(item["release_path"])
        text = locale_file.read_text(encoding="utf-8")
        check(f"name: {item['name']}" in text, f"name 不一致: {item['name']}")
        check(len(re.findall(r"[\u3400-\u9fff]", text)) > 500, f"中文内容过少: {item['name']}")

    for item in manifest["additions"]:
        check((ROOT / item["source"]).is_file(), f"缺少 addition: {item['source']}")
        check(item["release_path"] not in destinations, "release_path 重复")
        destinations.add(item["release_path"])

    drift = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/i18n/check_upstream_drift.py"),
            "--repo",
            str(ROOT),
            "--manifest",
            "locales/zh-CN/manifest.json",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    check(drift.returncode == 0, drift.stdout + drift.stderr)
    print("zh-overlay 回归测试通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
