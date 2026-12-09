---
name: visual-model
description: "Multi-view visual modeling for delivery-grade diagrams: system, engineering and knowledge views with fixed shape semantics and layout rules. Used by Archie in Workflow O and by Della for decks."
---

# visual-model — 多視角可視化建模

> 方法論來源：`sharptoolbox/visual-model`（CC BY 4.0）。本檔為濃縮重述，非原文複製。原始規範：https://github.com/sharptoolbox/visual-model 。完整署名見同目錄 `ATTRIBUTION.md`。

## 何時使用

需要產出**比 Mermaid 更穩定、更專業**的結構圖時：架構設計圖、系統工程五視圖、知識體系地圖。由Archie在 Phase 2 載入。

三套規範按對象選用，可單獨或組合：

| 規範 | 對象 | 核心產出 |
|------|------|----------|
| **SBR**（Structure-Behavior-Relation v2.0） | 通用複雜系統／軟體架構 | 結構、行為、關係三維；固定 1600×900 畫布、形狀語義、贝塞尔曲線防交叉 |
| **MBSE**（SysML） | 工程系統、需求可追溯 | 需求／功能／邏輯／物理／行為五層；需求圖、塊定義圖、內部塊圖、活動圖、狀態機圖 |
| **KSB**（Knowledge-System-Building v3.6） | 知識領域沉澱、學習地圖 | 三層遞進＋四圖聯動：中心雙側思維導圖、多維矩陣、力導向知識圖譜、學習路線圖 |

口訣：**SBR 畫系統、MBSE 畫工程、KSB 畫知識。**

## 核心方法

1. **先前置分析再畫圖**：先完成領域界定與元件抽象，再進入繪圖；不得一上來就拼圖形。
2. **形狀有語義**：同一張圖中形狀、線型、顏色各自代表固定含義，不得任意混用。
3. **佈局防交叉**：連線走贝塞尔曲線，節點均衡分佈，避免穿線與重疊。
4. **按需取用**：簡單流程仍用 Mermaid；只有需要交付級可視化時才套用本 Skill，避免拖慢小任務。

## 與本體建模的分工

- `ontology-modeling`：管**語義模型**（物件、行為、規則、事件…）與追溯門禁。
- `visual-model`：管**圖形表達**（如何把模型畫得清楚、專業、一致）。

兩者可串接：先用本體建模產出模型元文件，再用 SBR／MBSE 規範把模型可視化。

## 與團隊協作

Archie（architect）為主要使用者；交付簡報設計師（delivery-designer）在制作諮詢級簡報中的架構圖頁時沿用其形狀語義與佈局規則。
