"""生成物（由 scripts/gen_doc_contracts.py 派生，勿手改）。

可执行契约：真实读取对应能力文档并断言结构完整性。
绑定路径：tests/test_doc_contracts.py import 本模块 → 符号命中 → impl 集合 → verified。

证据性质：本契约是文档一致性证据（结构 + 关键纪律 + 送达引用），
不是行为证据；verified 不等于「某条原则已改变工程选择」。
"""

from pathlib import Path

DOC = Path('skills/orca-orchestration/SKILL.md')
REQUIRED_ANCHORS = ['# Orca 工作者編排（Julia × Orca）', '## 何時用', '## bot 群組與工作會話的分工']
MIN_CHARS = 1302
CRITICAL_RULES = ['只有 Julia 建立 Run 與派任務；worker 之間不互相通信', '每份規格必須自包含；worker 讀不到協調者的對話', '沒有實際執行證據的驗證不得算通過；實作者自評不得取代 Vera 的裁決']
AGENT_ECHOES = ['agents/julia-dev-team-lead.md']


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
