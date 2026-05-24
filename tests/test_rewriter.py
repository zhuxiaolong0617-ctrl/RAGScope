from rag_app.rewriter import RuleBasedQueryRewriter


def test_rule_based_rewriter_expands_weekday_output_question():
    rewriter = RuleBasedQueryRewriter()

    rewritten = rewriter.rewrite("第2周周五要产出什么？")

    assert rewritten == "第2周 数据质量评估 周五 输出 指标解释卡片"


def test_rule_based_rewriter_leaves_unknown_questions_unchanged():
    rewriter = RuleBasedQueryRewriter()

    rewritten = rewriter.rewrite("推荐的职业路线有哪些？")

    assert rewritten == "推荐的职业路线有哪些？"
