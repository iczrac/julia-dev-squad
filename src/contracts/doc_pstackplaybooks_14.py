"""生成物（由 scripts/gen_doc_contracts.py 派生，勿手改）。

可执行契约：真实读取对应能力文档并断言结构完整性。
绑定路径：tests/test_doc_contracts.py import 本模块 → 符号命中 → impl 集合 → verified。

证据性质：本契约是文档一致性证据（结构 + 关键纪律 + 送达引用），
不是行为证据；verified 不等于「某条原则已改变工程选择」。
"""

from pathlib import Path

DOC = Path('skills/pstack-playbooks/SKILL.md')
REQUIRED_ANCHORS = ['# pstack 嚴謹工程 Playbook（濃縮版）', '## 何時用', '## 自治與門禁優先序（本團隊改寫）']
MIN_CHARS = 1091
CRITICAL_RULES = ['本團隊的門禁優先序**唯一聲明點**見 `skills/self-evolution/SKILL.md`', '能用實驗決定的分歧就做原型，不要回頭問人']
AGENT_ECHOES = ['agents/julia-dev-team-lead.md', 'agents/release-engineer.md']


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
