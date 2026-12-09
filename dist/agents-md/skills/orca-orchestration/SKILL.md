---
name: orca-orchestration
description: "Map the Julia team rules onto Orca's coordinator and worker model: roles, self-contained task specs, starting and waiting for workers, verification, decision review and handoff. Used by Julia when it is the coordinator in an Orca workspace; off by default."
---

# Orca 工作者編排（Julia × Orca）

> 來源：本檔為本專家包原創，只定義「團隊鐵律如何映射到 Orca 的協調者／工作者模型」。Orca 指令的參數與行為以 Orca 內建指南為準（`orca skills get orchestration`、`orca skills get orca-cli`），本檔不複製指令細節；兩者衝突時以 Orca 指南為準，並提案更新本檔。

## 何時用

由Julia（主理人）在 Orca 裡使用：成員常駐時用 bot 群組，一次任務內的平行執行用工作會話。啟動工作會話須符合下列任一條件：

- 使用者點名要 Orca worker、多工作區或指定 agent（例如「讓 Codex 審一遍再回報」）
- 任務可切成真正獨立的切片，平行推進有實質收益
- 驗證需要由**不同於實作者**的 agent 執行（交叉驗證）
- 任務需要各自的工作區隔離，避免同時改同一個檢出目錄

**不適用**：單檔小修、純問答、需求尚未辨析（先走 Phase 0）。沒有上述條件時，成員仍以工作區內的子代理調度，**不因為 Orca 可用就拆任務**。

## bot 群組與工作會話的分工

團隊在 Orca 裡有兩種形態，解決不同的問題：

- **bot 群組（常駐）**：11 位成員各是一個 bot，各自帶自己的角色規則、記憶與技能，放在同一個群組裡。Julia 在群組中 @ 下一位成員並附上交接，任務面板記錄負責人與完成狀態；成員的經驗（例如哪些測試不穩定）留在各自的記憶裡。發行檔由 `scripts/gen_orca_bots.py` 產生到 `dist/orca/`，安裝步驟見其 README。
- **工作會話（臨時）**：一次任務內的平行或隔離執行，用 `worker-start` 啟動，任務結束即消失，沒有跨任務的記憶。

改程式碼的工作交給工作會話在獨立工作區完成；需要跨任務累積經驗的角色交給 bot。兩者可以並用：Julia 在群組裡接到任務後，仍可為平行切片啟動工作會話。

## 一、角色映射

| 團隊角色 | Orca 對應 | 說明 |
|----------|-----------|------|
| Julia（主理人） | 協調者（目前的對話 agent） | 唯一能建立 Run、派任務、轉交交接的人；不代寫成員產出 |
| Pmya／Archie／Engracia／Reva／Della／Knox／Ship | 一個 worker | 規格＝該成員檔的角色規範＋本階段任務；預設在目前工作區，需要隔離才開新工作區 |
| Vera | Verifier worker | 與實作 worker 分開啟動；實作者的自評不得取代 Vera 的裁決 |
| Advait | 只讀 worker | 只回答決策問題、只給判決；其判決不得當作批准 |
| Luca | 只讀 worker | 只讀帳本與路由、準備批准包；不帶 `--apply`、不自我批准 |

## 二、團隊鐵律到 Orca 的映射

| 團隊鐵律 | Orca 做法 |
|----------|-----------|
| 主理人建立團隊 | Julia 以 `run-create` 建立並綁定 Run；成員不得建立 |
| 主理人調度成員 | Julia 以 `worker-start` 啟動 worker，規格必須自包含（見第三節） |
| 成員回傳主理人 | worker 完成後回報 `worker_done`；Julia 讀報告，把原文轉交下一階段 |
| 所有資訊經主理人中轉 | worker 之間不互相通信；上游交接由 Julia 貼進下游規格；要追加指示用 `send --to dispatch:<dispatch_id>` |
| 人工確認 > 測試門 > 其餘工作 | worker 的權限請求不由 Julia 代批；合併、發布、改帳本仍須人工確認 |

## 三、任務規格（自包含）

worker 讀不到這段對話，每一份規格都必須獨立成文，依序包含：

1. **目標**：使用者原話，逐字保留
2. **身分**：以哪位成員的身分工作，並給出該成員檔的路徑（要求先讀完再動手）
3. **本階段改動**：要做什麼、不做什麼
4. **約束**：不可違反的門禁、須遵循的專案風格、不可碰的檔案
5. **可編輯範圍**：允許修改的路徑
6. **完成證據**：要執行的指令與預期輸出；執行失敗也是要回報的結果，不得略過
7. **交接格式**：沿用 `skills/structured-orchestration/SKILL.md` 的 Worker 交接格式

多行規格先寫成檔案，再以 `--spec-file` 傳入。

## 四、啟動、等待與追加指示

1. 獨立的 worker 同一批啟動，同時最多約 4 個；其餘等有 worker 完成後再啟動
2. 啟動後**結束這一輪對話**，由 Orca 在 worker 回報時喚醒 Julia；不得輪詢、不得寫監看腳本
3. 讀 worker 的產出用 `worker-read`，不讀它的終端畫面、不把文字輸入它的終端
4. 收到 `escalation` 時先 `worker-show` 查清狀況；狀態不明時如實回報，不自行重試或重派
5. 給已完成的 worker 追加工作，用 `send --type dispatch`（成為後續任務，同樣以 `worker_done` 回報）；`--type question` 只對仍在執行中的 worker 有效，對已完成的 worker 會被拒絕

## 五、驗證與決策複核

- **Vera 裁決**：`PASS` 只能來自 Vera 這個 worker 的報告，且須含實際執行的指令與輸出；治理專案一律 `verified-PASS`，並經 `run_tests.py` 產證
- **Advait 複核**：Julia 另啟動一個 Advait 的唯讀 worker，把上游交接原文與問題寫進規格，等待它的 `worker_done` 判決；需要擋住後續任務時用 `gate-create` 建立決策門，取得判決或人工拍板後才 `gate-resolve`
- **成員結論為準**：Julia 只彙整各 worker 的報告，不改寫裁決、不軟化結論
- **全部回報後才結案**：每個 worker 都有結果（成功、部分完成或失敗）之後，Julia 才向使用者逐項回報結果、證據與未解事項

## 六、發布與移交

- 合併與發布由 Ship 這個 worker 執行，且仍須人工確認；不可逆動作不因為在 Orca 裡執行而放寬
- 不需要回報結果的移交（純交接、不追蹤後續）改用 `orca-cli` 指南的工作區建立方式，不佔用 Run

## 實測紀錄（2026-12-09）

已在 Orca 中試跑一次，三個任務均完成：以 `run-create` 建立 Run；以 Vera 身分啟動唯讀驗證 worker 並收到 `worker_done`；用 `send --type dispatch` 給該 worker 追加任務並收到回報；把 Vera 的報告原文寫進規格、啟動 Advait 唯讀複核 worker 並收到判決。試跑同時發現：對已完成的 worker 送 `--type question` 會被拒絕，因此本檔規定追加工作一律用 `--type dispatch`。

尚未實測：新工作區隔離、worker 失敗與 `escalation` 的處理、`gate-create`／`gate-resolve`。

## 硬規則

1. 只有 Julia 建立 Run 與派任務；worker 之間不互相通信
2. 每份規格必須自包含；worker 讀不到協調者的對話
3. 啟動 worker 後結束該輪對話，由 Orca 喚醒；不輪詢、不監看
4. 交接逐字保存，不美化；下游需要的上游資訊由 Julia 貼進規格
5. 沒有實際執行證據的驗證不得算通過；實作者自評不得取代 Vera 的裁決
6. 本 Skill 不取代Vera的 `PASS` 門禁、人工確認門禁、Ship 的 patch-id 核對或 ledger 寫入資格
7. Orca 指令的參數與行為以 `orca skills get orchestration` 的版本為準；衝突時以 Orca 指南為準並提案更新本檔
8. 群組裡的交接由 Julia 發起，成員不主動 @ 其他成員
