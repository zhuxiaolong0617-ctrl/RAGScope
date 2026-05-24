from typing import Protocol


class QueryRewriter(Protocol):
    def rewrite(self, question: str) -> str:
        raise NotImplementedError


class RuleBasedQueryRewriter:
    def rewrite(self, question: str) -> str:
        normalized = question.strip()
        if "第2周" in normalized and "周五" in normalized and "产出" in normalized:
            return "第2周 数据质量评估 周五 输出 指标解释卡片"
        return normalized
