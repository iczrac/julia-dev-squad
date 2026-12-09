---
name: llm-knowledge-base
description: "Extract knowledge from documents for source-constrained question answering: scenario, concept and entity extraction with provenance. Used by Engracia, with Vera checking coverage and citations in Workflow K."
---

# llm-knowledge-base — 知識萃取與來源約束問答

> 方法論來源：`sharptoolbox/LLM-knowledgeBase`（MIT）。本檔為濃縮重述，非原文複製。原始規範：https://github.com/sharptoolbox/LLM-knowledgeBase 。完整署名見同目錄 `ATTRIBUTION.md`。

## 何時使用

建置 RAG／知識庫問答、把大量文章或文件沉澱成結構化知識時。由Engracia（engineer）在 Workflow K 的數據／AI 應用中載入，Vera（qa-engineer）負責溯源驗證。

不適用：單次文件摘要、只需關鍵字搜索的場景。

## 核心方法

### 三層知識元模型
| 層 | 回答的問題 | 內容 |
|----|-----------|------|
| 場景 Scenario | 我要解決什麼問題 | 以「如何……」描述，含觸發條件、目標、階段（階段中 `uses` 概念／實體） |
| 概念 Concept | 需要什麼方法／思維單元 | 定義＋IPO（輸入→處理→輸出）或 decomposition（子概念分解），可混合 |
| 實體 Entity | 涉及哪些具體人／工具／產品 | 類型、定義、層級關係；**不具有 IPO** |

**概念 vs 實體判準**：能否賦予完整 IPO？通用思維加工動作＝概念；具名的方法論產品／工具／框架＝實體（例如「麦肯錫七步法」「SBR 模型」「Cursor」皆為實體）。

### 兩輪萃取
1. **第一輪快掃**：瀏覽全部原文，建立候選場景／概念／實體清單與來源，完成初步去重。
2. **第二輪填充**：逐項補定義、IPO、子概念分解、關係、來源；保留進度記錄，寫入後執行結構／引用／來源／重複項檢查。

### 來源約束（最重要的防幻覺紀律）
`raw/` 中的原始文章是**唯一**事實來源：

- 回答只能使用原文，必須標註對應來源
- 不得編造模型中不存在的概念、不得引用原始資料外的知識
- 不得以模型自身常識替代原文作者觀點
- 知識庫未覆蓋的問題，明確說「範圍不足」

問答順序：使用者問題 → 讀取元模型 → 匹配場景並建立回答大綱 → 依 `sources` 定位原文 → 組織結構化答案並標註來源。

### 建模產物
`model/scenarios.yaml`、`model/concepts.yaml`、`model/entities.yaml`；跨層引用用 `scenario://`、`concept://`、`entity://` 前綴，來源用相對於知識庫根目錄的路徑。

## 與其他 Skill 的關係

- 與 `ontology-modeling` 互補：後者建模**業務系統**（物件／行為／規則…），本 Skill 建模**知識領域**（場景／概念／實體）。
- 與 `ontology-driven-dev` 無衝突：本 Skill 可用於其需求探索階段的背景知識整理。

## 與團隊協作

Engracia負責萃取與模型文件，Vera驗證來源覆蓋率與引用正確性，回報「孤兒概念」（無來源或無引用）與幻覺風險。
