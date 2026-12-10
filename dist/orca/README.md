# Julia Dev Squad 的 Orca bot 群組

由 `scripts/gen_orca_bots.py` 從 canonical 成員檔與技能產生，**請勿手改**。版本 1.10.39，共 11 個 bot，每個 bot 一個目錄。

## 每個 bot 帶什麼

| 檔案 | 用途 | 安裝到 bot 目錄 |
|------|------|----------------|
| `SOUL.md` | 角色規則，第一段即用途 | 覆蓋 `SOUL.md` |
| `ROLE.md` | 完整角色規範（canonical 成員檔正文） | 放入 bot 目錄 |
| `skills/` | 這個成員自己用得到的技能，每個 bot 只帶自己用得到的技能 | 放入 bot 的技能目錄 |
| `MEMORY.seed.md` | 記憶種子 | 只在 bot 還沒有 `MEMORY.md` 時，複製為 `MEMORY.md` |
| `CREATE_COMMAND.txt` | 提議建立這個 bot 的指令 | 不安裝 |
| `PROFILE.md` | 給人看的簡介 | 不安裝 |

Orca 自己管理 bot 目錄裡的 `AGENTS.md`、`CLAUDE.md`、`bot.json`，手改會被覆蓋；角色規則全部放在 `SOUL.md`。

## 安裝步驟

1. **建立 bot**：新建 bot 必須由使用者在 Orca 中點擊確認，指令無法跳過。在任一個 bot 的對話中執行 `bots/<成員>/CREATE_COMMAND.txt` 裡的指令，再點擊卡片上的建立按鈕。也可以在 Orca 側邊欄手動建立，再把 `CREATE_COMMAND.txt` 裡的用途、關注、職責、回報內容填進去
2. **裝入角色**：執行 `python3 scripts/gen_orca_bots.py --install ~/.orca/bots`。它只處理已經存在的 bot 目錄，不會建立 bot，也不會覆蓋已有的 `MEMORY.md`；原有的 `SOUL.md` 會先留一份 `SOUL.md.previous`
3. **設定權限**：Advait 與 Luca 是唯讀角色，在 bot 設定中把新對話的權限設為 Ask for approval；其他 bot 依專案需要設定。Orca 的新 bot 預設是完全存取權限
4. **建立群組**：在 Orca 側邊欄的 Bots 下新增群組，把 11 個 bot 加入，Julia 所在的電腦必須是群組的主機
5. **確認技能可用**：對 Julia 說「列出你 `skills/` 目錄下的技能」，確認它看得到自己的技能

## 怎麼協作

- Julia 是入口：收到開發需求後先辨析任務類型，再在群組中 @ 下一位成員，並附上自包含的交接（目標、改動、約束、可編輯範圍、完成證據）
- 成員把產出回報到原對話，不主動 @ 其他成員；需要別的成員時交回 Julia 轉交
- 群組的任務面板記錄每項任務的負責人與完成狀態
- 改程式碼的工作由 bot 交給 worker 在獨立工作區完成，結果以分支與合併請求回來

## 技能目錄的位置

bot 自己的技能放在 `<bot home>/skills/`：Orca 讀 `<bot home>/skills/<技能>/SKILL.md`，並自動在 `<bot home>/.agents/skills/`、`<bot home>/.claude/skills/` 與 `<bot home>/.codebuddy/skills/` 建立指向它的 symlink，不需要手動複製到那些目錄（2026-12-10 實測：11 個 bot 裝在 `skills/` 之後，每個 bot 都回報看得到自己的技能清單）。安裝時用 `--skills-subdir` 指定，預設是 `skills`；`--install` 若發現 bot 家目錄下留有舊的 `.codebuddy/skills` 副本，內容與 `skills/` 一致就移除，不一致則保留並在輸出點名。

## 參考

- Orca bot 快速入門：https://orca.dev/docs/bots
- bot 安全與權限：https://orca.dev/docs/bots/security
- bot 群組與跨電腦協作：https://orca.dev/docs/bots （Work together in a group）
