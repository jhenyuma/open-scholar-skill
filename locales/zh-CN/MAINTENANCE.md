# 中文 Overlay 维护流程

本目录是中文维护源；不要直接在 `zh-release` 修改生成文件。

## 上游更新

1. 在 `zh-overlay` 获取官方更新：`git fetch upstream`。
2. 运行漂移检测：

   ```bash
   python3 scripts/i18n/check_upstream_drift.py --ref upstream/main
   ```

3. 只复核标记为 `STALE`、`NEW` 或 `REMOVED` 的 skills。
4. 更新中文文件后，将 manifest 中相应 `upstream_blob` 与 `base_commit` 更新为已复核版本。
5. 在基于目标上游提交创建的干净 `zh-release` worktree 中运行构建器和验证器。

## 发布纪律

- `main` 只跟踪官方上游。
- `zh-overlay` 只保存本地化源、中文 additions、构建器和测试。
- `zh-release` 只保存生成产物；禁止手工修补。
- preview 未覆盖的 skills 保留英文，并在 `.zh-release.json` 明确声明；覆盖完成前不得标记为正式全中文 release。
- 不向官方 `upstream` 推送。
