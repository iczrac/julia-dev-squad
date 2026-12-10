# Skill Library（外部技能學習庫）

`skill-library/` 是**外部技能的學習/索引層**，不是 Julia 的 canonical skill 真值。canonical 技能仍只在 `skills/*/SKILL.md`；本目錄只做「看得見、可追蹤、可升級、可蒸餾」的來源管理。

## 三層設計

- `skill-library/upstream/<name>/`：上游原始快照（immutable，僅溯源/diff）。**不直接給 bot 用**，也不直接升格為 canonical skill。
- `skill-library/distilled/<name>/`：蒸餾稿（按 Julia 角色/缺口重命名、重構、裁剪；不保留上游名稱與內部結構）。每份蒸餾稿需附 `PROVENANCE.md`，連回上游快照與 `manifest.json` 條目。
- `skill-library/manifest.json`：真值清單（source of truth）。每筆記錄來源、授權、上游 hash、快照/蒸餾位置、狀態與採納結果。

## manifest 欄位（schema: skill-library/1）

`items[]` 每筆：
- `name`：本地條目名（穩定 id）
- `upstream_repo`：上游 repo（如 `owner/repo` 或 URL）
- `upstream_path`：上游路徑（檔案或目錄）
- `upstream_ref`：上游 ref（branch/tag/commit）
- `license`：上游授權
- `upstream_hash`：上游內容 sha256（normalize 後）
- `snapshot_path`：`skill-library/upstream/<name>/...`
- `distilled_path`：`skill-library/distilled/<name>/...` 或 `null`
- `status`：`candidate | pinned | update-available | adopted | deprecated`
- `adopted_as`：採納後的 canonical skill 名稱，或 `null`
- `notes`：備註

可選欄位（由 sync 寫入）：`fetched_at`、`last_checked_at`、`last_error`。

## SAG-Wiki（SAG2）索引/檢索

SAG-Wiki 用於把 `skill-library/` 建成可檢索索引（索引是**可重建產物**，不入門禁真值、不當權威事實）。

- 安裝/用法：<https://github.com/Zleap-AI/SAG-Wiki>
- 建索引：`sag add skill-library && sag check`
- 查詢示例：`sag "<問題>" skill-library`

若本機未安裝 `sag`：`scripts/sync_skill_library.py --reindex` 與 `scripts/sag_index_skill_library.sh` 會給出清楚提示並以 exit 0 結束（索引為可選外部工具）；`bash scripts/check.sh` 不依賴 sag。

## 同步/升級規程（禁止靜默覆蓋）

1. `python3 scripts/sync_skill_library.py`：只讀檢查（預設不改檔）。比對 manifest 的 `upstream_hash` 與上游現況，回報 `up-to-date / update-available / missing-snapshot / error`。
2. 人工審查差異（看上游 snapshot diff/清單）。
3. `python3 scripts/sync_skill_library.py --apply`：僅更新 `skill-library/upstream/<name>/` 快照與 manifest 的 `upstream_hash`/`fetched_at`/狀態；**不改** `skill-library/distilled/`，**不改** `skills/` canonical。
4. 人拍板後再重蒸餾/升級 distilled（更新 `PROVENANCE.md`），必要時才由既有進化流程決定是否採納為 canonical skill。
5. `python3 scripts/sync_skill_library.py --reindex`（可選）：重建 SAG 索引。

禁止：靜默覆蓋 distilled/canonical；自動把上游內容直接升格為 canonical skill；執行上游內容。
