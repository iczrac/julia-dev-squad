# 署名與授權

本 Skill 的回路骨架（觸發門、七段提案、六步回路、禁區）為本專家包原創；以下三點為濃縮重述，不是原始文件複製或翻譯。OpenSpec 的 CLI、`openspec/` 目錄結構、工件依賴圖 schema、Stores 與遙測均未內嵌——引入它們會在 ledger 帳本之外形成第二事實源，違反兩倉邊界分工。

- **delta 格式**（`ADDED`／`MODIFIED`／`REMOVED`，`MODIFIED` 附舊文）：吸收自 OpenSpec 的 Delta Specs（`docs/concepts.md`）
- **行為契約單元**（Requirement＋Scenario；「實作可換而行為不變 → 不屬於規格」快速檢驗）：吸收自 OpenSpec 的規格寫作規則
- **檢查宣告**（宣稱的機械檢查必須真實存在，不存在的不算檢查）：吸收自 OpenSpec verify 技能的證據態紀律（`Not applicable`／`Not verified` 不得計為通過）；本倉不新增證據狀態，證據語義仍歸 ledger

來源：https://github.com/Fission-AI/OpenSpec · MIT License · Copyright (c) 2025 Fission AI Inc

完整授權條款見原始 repo 的 `LICENSE`。
