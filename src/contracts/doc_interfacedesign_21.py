"""生成物（由 scripts/gen_doc_contracts.py 派生，勿手改）。

可执行契约：真实读取对应能力文档并断言结构完整性。
绑定路径：tests/test_doc_contracts.py import 本模块 → 符号命中 → impl 集合 → verified。

证据性质：本契约是文档一致性证据（结构 + 关键纪律 + 送达引用），
不是行为证据；verified 不等于「某条原则已改变工程选择」。
"""

from pathlib import Path

DOC = Path('skills/interface-design/SKILL.md')
REQUIRED_ANCHORS = ['# 界面與互動設計（Julia Dev Squad 原創）', '## 何時用', '## 一、產出物']
MIN_CHARS = 423
CRITICAL_RULES = ['每個畫面都要設計載入中、沒有資料、錯誤、無權限四種狀態', '線框只描述結構與層級；沒有實際渲染之前，不得宣稱外觀已經驗證', '不確定的部分列為待確認，不自行假設']
AGENT_ECHOES = ['agents/product-manager.md']


def contract_check(root: Path) -> None:
    p = root / DOC
    assert p.is_file(), f"契约失败：{DOC} 缺失"
    text = p.read_text(encoding="utf-8")
    assert len(text) >= MIN_CHARS, f"契约失败：{DOC} 内容过短（{len(text)} < {MIN_CHARS}）"
    for anchor in REQUIRED_ANCHORS:
        assert anchor in text, f"契约失败：{DOC} 缺锚点 {anchor!r}"
    for rule in CRITICAL_RULES:
        assert rule in text, f"契约失败：{DOC} 缺关键纪律 {rule[:60]!r}"
    skill_ref = DOC.parent.as_posix()
    for agent in AGENT_ECHOES:
        ap = root / agent
        assert ap.is_file(), f"契约失败：纪律未送达 {agent}（档案缺失）"
        assert skill_ref in ap.read_text(encoding="utf-8"), \
            f"契约失败：纪律未送达 {agent}（未引用 {skill_ref}）"
