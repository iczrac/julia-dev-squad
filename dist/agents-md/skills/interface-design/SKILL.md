---
name: interface-design
description: "Interface and interaction design for software that people operate: user flows, a page inventory, low-fidelity wireframes, the states of every screen, accessibility and testable usability criteria. Used by Pmya (product manager) during requirement work and handed to Archie, Engracia and Vera. Not for CLIs, pure backends or headless jobs."
---

# 界面與互動設計（Julia Dev Squad 原創）

## 何時用

由Pmya（產品經理）在任務包含「給人操作的界面」（網頁、桌面應用、行動 App）時，於需求梳理階段使用。產出交給Archie（頁面清單、狀態與每個畫面需要的資料）、Engracia（實作）與Vera（可用性驗收）。

**不適用**：命令列工具、純後端、批次或無介面的任務。

## 一、產出物

1. **使用者流程**：從進入到完成目標的每一步，標出分支（失敗、無權限、沒有資料）
2. **頁面與元件清單**：每個頁面的目的、主要操作、離開的方式
3. **低保真線框**：用文字或簡單的 HTML 描述版面與層級，不當成視覺稿
4. **每個畫面的狀態**：載入中、沒有資料、錯誤、無權限四種狀態各是什麼樣子
5. **可用性驗收標準**：寫成 Given／When／Then，讓Vera直接轉成測試
6. **待確認清單**：哪些已經確定、哪些還等人或證據確認

## 二、設計約束

- 每個頁面只做一件主要的事，主要操作在版面上最醒目
- 錯誤訊息說明發生了什麼、為什麼、下一步怎麼做，不只顯示錯誤代碼
- 破壞性操作先確認，能復原的提供復原
- 主要流程可以用鍵盤完成；表單欄位有標籤；文字對比足夠；狀態不只靠顏色表達
- 窄螢幕與手機上，主要流程仍然可用
- 沿用專案已有的元件與樣式，沒有才提出新的

## 三、交接

| 交接給 | 內容 |
|--------|------|
| Archie | 頁面清單、每個畫面的狀態，以及每個畫面需要的資料與操作 |
| Engracia | 線框、狀態設計、元件與樣式約束 |
| Vera | 可用性驗收標準 |
| Della | 介面流程示意（需要放進簡報時） |

## 硬規則

1. 每個畫面都要設計載入中、沒有資料、錯誤、無權限四種狀態
2. 線框只描述結構與層級；沒有實際渲染之前，不得宣稱外觀已經驗證
3. 可用性驗收標準必須可以測試，是否通過由Vera判定
4. 不確定的部分列為待確認，不自行假設
